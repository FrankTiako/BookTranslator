"""Fenêtre principale."""
import queue
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

from ..config.keys import load_profiles
from ..traduction.translator import Translator, Cancelled
from . import theme as t
from .keys_view import KeysView
from .tranches import Shelf

LANGS = {"Français": "fr", "Anglais": "en", "Espagnol": "es", "Allemand": "de",
         "Italien": "it", "Portugais": "pt", "Arabe": "ar", "Chinois": "zh",
         "Japonais": "ja", "Russe": "ru", "Swahili": "sw"}


class App(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=t.BG)
        self.title("BookTranslator")
        self.geometry("1120x740")
        self.minsize(980, 660)
        self.q, self.cancel = queue.Queue(), threading.Event()
        self.running, self.closing = False, False

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(18, 10))
        t.title(head, "BookTranslator", 24).pack(side="left")
        self.tabs = ctk.CTkSegmentedButton(
            head, values=["Traduction", "Clés API"], command=self.switch, height=34,
            fg_color=t.PANEL, unselected_color=t.PANEL, selected_color=t.ORANGE,
            selected_hover_color=t.ORANGE, unselected_hover_color=t.LINE, text_color=t.WHITE)
        self.tabs.pack(side="right")
        self.tabs.set("Traduction")

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self.work_view = ctk.CTkFrame(body, fg_color=t.BG)
        self.keys_view = KeysView(body)
        for view in (self.keys_view, self.work_view):
            view.grid(row=0, column=0, sticky="nsew")
        self.work_view.tkraise()
        self.build_settings()
        self.build_progress()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(100, self.poll)

    def build_settings(self):
        side = ctk.CTkScrollableFrame(self.work_view, width=320, fg_color=t.PANEL, corner_radius=14)
        side.pack(side="left", fill="y", padx=(0, 20))
        self.src, self.dst = tk.StringVar(), tk.StringVar()
        self.source, self.target = tk.StringVar(value="auto"), tk.StringVar(value="Français")
        self.chunk, self.chapters = tk.StringVar(value="4000"), tk.StringVar(value="0")
        self.toc = tk.BooleanVar(value=True)

        def add(text, widget):
            if text:
                t.label(side, text).pack(fill="x", padx=8, pady=(8, 2))
            widget.pack(fill="x", padx=8)
            return widget

        add("Livre EPUB", t.button(side, "Choisir un livre", self.pick))
        self.book_name = t.label(side, "Aucun livre choisi", t.WHITE)
        add("", self.book_name)
        add("Fichier traduit", t.entry(side, self.dst))
        add("Langue d’origine", t.combo(side, self.source, ["auto", *LANGS]))
        add("Langue cible", t.combo(side, self.target, list(LANGS)))
        add("Caractères par lot", t.entry(side, self.chunk))
        add("Nombre de chapitres (0 = tous)", t.entry(side, self.chapters))
        add("", ctk.CTkCheckBox(side, text="Traduire la table des matières", variable=self.toc,
                                fg_color=t.ORANGE, hover_color=t.PEACH, text_color=t.WHITE)
            ).pack_configure(pady=12)
        self.style = add("Style et contexte", t.textbox(side, 70))
        self.glossary = add("Glossaire (mot = traduction)", t.textbox(side, 90))

    def build_progress(self):
        main = ctk.CTkFrame(self.work_view, fg_color="transparent")
        main.pack(side="left", fill="both", expand=True)
        self.percent = ctk.CTkLabel(main, text="0 %", text_color=t.WHITE, anchor="w",
                                    font=t.font(56, family="Georgia"))
        self.percent.pack(fill="x")
        self.state_label = t.label(main, "Choisissez un livre pour commencer.", t.PEACH, 13)
        self.state_label.pack(fill="x", pady=(0, 14))
        self.shelf = Shelf(main)
        self.shelf.pack(fill="x")
        bar = ctk.CTkFrame(main, fg_color="transparent")
        bar.pack(side="bottom", fill="x", pady=(12, 0))
        self.go = t.button(bar, "Traduire", self.start, primary=True, width=170)
        self.go.pack(side="right")
        self.stop_btn = t.button(bar, "Arrêter", self.stop, width=120, state="disabled")
        self.stop_btn.pack(side="right", padx=10)
        t.label(main, "Journal").pack(fill="x", pady=(14, 4))
        self.logbox = t.textbox(main, 120)
        self.logbox.pack(fill="both", expand=True)
        self.logbox.configure(state="disabled")

    def switch(self, value):
        if value == "Clés API":
            self.keys_view.render()
            self.keys_view.tkraise()
        else:
            self.work_view.tkraise()

    def pick(self):
        path = filedialog.askopenfilename(filetypes=[("EPUB", "*.epub")])
        if path:
            p = Path(path)
            self.src.set(path)
            self.dst.set(str(p.with_name(p.stem + "_traduit.epub")))
            self.book_name.configure(text=p.name[:42])
            if not self.running:
                self.state_label.configure(text="Prêt à traduire.")
                self.percent.configure(text="0 %")
                self.shelf.show([])

    def error(self, message):
        messagebox.showerror("BookTranslator", message)

    def start(self):
        src, dst, target = self.src.get(), self.dst.get().strip(), self.target.get().strip()
        if not (Path(src).is_file() and dst and target):
            return self.error("Choisissez un livre, un fichier de sortie et une langue.")
        if Path(src).resolve() == Path(dst).resolve():
            return self.error("Choisissez une autre sortie que l’original.")
        try:
            chunk, chapters = int(self.chunk.get()), int(self.chapters.get())
        except ValueError:
            return self.error("Entrez des nombres entiers.")
        try:
            profiles = load_profiles()
        except (OSError, ValueError) as e:
            return self.error(f"api_keys.json est mal écrit : {e}")
        if not any(p.get("enabled", True) and p.get("api_key") and p.get("model") for p in profiles):
            return self.error("Ajoutez une clé avec son modèle dans l’onglet « Clés API ».")
        options = dict(target=target, source=self.source.get(), chunk=max(chunk, 500),
                       style=self.style.get("1.0", "end"), glossary=self.glossary.get("1.0", "end"),
                       stop=self.cancel.is_set,
                       log=lambda m: self.q.put(("log", m)),
                       status=lambda i, s: self.q.put(("key", (i, s))),
                       progress=lambda a, b, c: self.q.put(("progress", (a, b, c))))
        args = (src, dst, LANGS.get(target, ""), max(chapters, 0), self.toc.get())
        self.cancel.clear()
        self.keys_view.status.clear()
        self.running = True
        self.go.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.state_label.configure(text="Traduction en cours…")

        def work():
            end = "Terminé. Le livre est prêt."
            try:
                Translator(**options).run(*args)
            except Cancelled:
                end = "Arrêté. Cliquez sur Reprendre pour continuer."
            except Exception as e:
                end = "Interrompu. Voir le journal."
                self.q.put(("log", f"Erreur : {e}"))
            self.q.put(("end", end))

        threading.Thread(target=work, daemon=True).start()

    def stop(self):
        self.cancel.set()
        self.state_label.configure(text="Arrêt et sauvegarde…")

    def close(self):
        if self.running:  # on laisse le temps d'écrire le livre partiel
            self.closing = True
            self.stop()
        else:
            self.destroy()

    def poll(self):
        while not self.q.empty():
            kind, value = self.q.get()
            if kind == "log":
                self.logbox.configure(state="normal")
                self.logbox.insert("end", value + "\n")
                self.logbox.see("end")
                self.logbox.configure(state="disabled")
            elif kind == "progress":
                done, total, chapters = value
                self.percent.configure(text=f"{done * 100 // max(total, 1)} %")
                self.state_label.configure(text=f"{done} passages sur {total}")
                self.shelf.show(chapters)
            elif kind == "key":
                ident, state = value
                self.keys_view.status[ident] = state
                if self.tabs.get() == "Clés API":
                    self.keys_view.render()
            else:
                self.running = False
                self.state_label.configure(text=value)
                self.go.configure(state="normal", text="Reprendre" if value.startswith(("Arrêté", "Inter")) else "Traduire")
                self.stop_btn.configure(state="disabled")
                if self.closing:
                    return self.destroy()
        self.after(100, self.poll)
