"""Lecture et réécriture d'un EPUB sans toucher aux images ni aux styles."""
import copy, html, posixpath, re, zipfile
from urllib.parse import unquote
from lxml import etree

BLOCKS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "blockquote", "td", "th",
          "caption", "figcaption", "dt", "dd", "div", "title", "text"}
OPAQUE = {"img", "br", "hr", "svg", "math", "code", "pre", "script", "style"}
PARSER = etree.XMLParser(resolve_entities=False, no_network=True, recover=True)


def name(el):
    return etree.QName(el).localname if isinstance(el.tag, str) else ""


def parse(data: bytes):
    # &nbsp; etc. ne sont pas du XML : on les convertit avant l'analyse
    def entity(m):
        if m[1] in (b"amp", b"lt", b"gt", b"quot", b"apos"):
            return m[0]
        return html.unescape(m[0].decode()).encode("utf-8")
    return etree.fromstring(re.sub(rb"&([A-Za-z][A-Za-z0-9]*);", entity, data), PARSER)


class Segment:
    """Un bloc de texte ; les balises internes deviennent <g1>..</g1> ou <x2/>."""
    def __init__(self, el):
        self.el, self.tags = el, {}
        self.source = self._encode(el)

    def _encode(self, el):
        out = html.escape(el.text or "", quote=False)
        for child in el:
            i = str(len(self.tags) + 1)
            if not name(child) or name(child) in OPAQUE:
                self.tags["x" + i] = child
                out += f"<x{i}/>"
            else:
                self.tags["g" + i] = child
                out += f"<g{i}>{self._encode(child)}</g{i}>"
            out += html.escape(child.tail or "", quote=False)
        return out

    def apply(self, translated: str) -> bool:
        try:
            root = etree.fromstring(f"<r>{translated}</r>")
        except etree.XMLSyntaxError:
            return False
        if sorted(e.tag for e in root.iterdescendants()) != sorted(self.tags):
            return False  # balise perdue ou dupliquée : on garde l'original

        def build(src, dst):
            dst.text = src.text
            for node in src:
                old = self.tags[node.tag]
                if node.tag[0] == "x":
                    new = copy.deepcopy(old)
                else:
                    new = etree.Element(old.tag, attrib=dict(old.attrib), nsmap=old.nsmap)
                    build(node, new)
                new.tail = node.tail
                dst.append(new)

        tail = self.el.tail
        for child in list(self.el):
            self.el.remove(child)
        build(root, self.el)
        self.el.tail = tail
        return True


def segments_of(root):
    found = []
    def walk(el):
        if name(el) in OPAQUE:
            return
        if name(el) in BLOCKS and not any(name(d) in BLOCKS for d in el.iterdescendants()):
            if any(c.isalpha() for c in "".join(el.itertext())):
                found.append(Segment(el))
            return
        for child in el:
            walk(child)
    walk(root)
    return found


class Book:
    def __init__(self, path):
        with zipfile.ZipFile(path) as z:
            self.files = {n: z.read(n) for n in z.namelist()}
        if "META-INF/encryption.xml" in self.files and b"EncryptedData" in self.files["META-INF/encryption.xml"]:
            enc = self.files["META-INF/encryption.xml"]
            if b"xmlenc#aes" in enc:
                raise ValueError("Ce livre est protégé par DRM : impossible de le traduire.")
        container = parse(self.files["META-INF/container.xml"])
        self.opf_path = container.find(".//{*}rootfile").get("full-path")
        self.opf = parse(self.files[self.opf_path])
        base = posixpath.dirname(self.opf_path)
        items = {i.get("id"): i for i in self.opf.findall(".//{*}manifest/{*}item")}

        def full(item):
            return posixpath.normpath(posixpath.join(base, unquote(item.get("href"))))

        self.chapters = [full(items[r.get("idref")])
                         for r in self.opf.findall(".//{*}spine/{*}itemref")
                         if r.get("idref") in items]
        self.tocs = [full(i) for i in items.values()
                     if "nav" in (i.get("properties") or "").split()
                     or i.get("media-type") == "application/x-dtbncx+xml"]

    def save(self, path, trees, lang_code):
        for n, root in trees.items():
            self.files[n] = etree.tostring(root.getroottree(), encoding="utf-8", xml_declaration=True)
        lang = self.opf.find(".//{*}metadata/{http://purl.org/dc/elements/1.1/}language")
        if lang is not None and lang_code:
            lang.text = lang_code
            self.files[self.opf_path] = etree.tostring(self.opf, encoding="utf-8", xml_declaration=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
            for n, data in self.files.items():
                if n != "mimetype":
                    z.writestr(n, data)
