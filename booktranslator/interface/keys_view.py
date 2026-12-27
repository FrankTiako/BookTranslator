"""Onglet de gestion des clés."""
import json
import queue
import threading
from tkinter import filedialog, messagebox
import tkinter as tk
import customtkinter as ctk

from ..api import PROVIDERS, client_for
from ..config.keys import load_profiles, save_profiles
from . import theme as t


class KeysView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=t.BG)
        self.index, self.status, self.models_q = None, {}, queue.Queue()
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.list = ctk.CTkScrollableFrame(self, fg_color=t.BG)
        self.list.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        self.list.columnconfigure(0, weight=1)

        form = ctk.CTkFrame(self, fg_color=t.PANEL, corner_radius=14, width=380)
        form.grid(row=0, column=1, sticky="ns")
        self.vars = {k: tk.StringVar() for k in ("name", "type", "base_url", "model", "api_key", "extra")}
        t.title(form, "Profil de clé").pack(fill="x", padx=18, pady=(16, 8))
        for key, text in (("name", "Nom"), ("type", "Type"), ("base_url", "Adresse (si compatible OpenAI)"),
                          ("api_key", "Clé API"), ("model", "Modèle"), ("extra", "Options (JSON, facultatif)")):
            t.label(form, text).pack(fill="x", padx=18)
            if key == "type":
                w = t.combo(form, self.vars[key], list(PROVIDERS), width=340, state="readonly")
            elif key == "model":
                w = self.model_box = t.combo(form, self.vars[key], [], width=340)
            else:
                w = t.entry(form, self.vars[key], width=340, show="•" if key == "api_key" else "")
            w.pack(padx=18, pady=(0, 6))
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=8)
        t.button(row, "Enregistrer", self.save, primary=True, width=120).pack(side="left")
        t.button(row, "Lister les modèles", self.list_models, width=130).pack(side="left", padx=8)
        row2 = ctk.CTkFrame(form, fg_color="transparent")
        row2.pack(fill="x", padx=18, pady=(0, 16))
        t.button(row2, "Nouveau", lambda: self.edit(None), width=100).pack(side="left")
        t.button(row2, "Importer un JSON", self.import_json, width=140).pack(side="left", padx=8)
        self.edit(None)
        self.render()
        self.after(200, self.poll)

    def profiles(self):
        try:
            return load_profiles()
        except (OSError, ValueError) as e:
            messagebox.showerror("Clés API", f"api_keys.json est mal écrit :\n{e}")
            return None

    def render(self):
        for w in self.list.winfo_children():
            w.destroy()
        profiles = self.profiles()
        if not profiles:
            t.label(self.list, "Aucune clé. Ajoutez un profil ou importez un fichier JSON.").grid(sticky="w")
            return
        for i, p in enumerate(profiles):
            card = ctk.CTkFrame(self.list, fg_color=t.PANEL, corner_radius=10)
            card.grid(row=i, column=0, sticky="ew", pady=4)
            card.columnconfigure(0, weight=1)
            state = self.status.get(json.dumps(p, sort_keys=True), "prête")
            if not p.get("enabled", True):
                state = "désactivée"
            t.label(card, f"{p.get('name', 'sans nom')}   {state}",
                    t.ORANGE if state == "active" else t.WHITE, 13).grid(row=0, column=0, sticky="w", padx=12)
            t.label(card, p.get("model", "")[:48]).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 6))
            for col, (text, cmd) in enumerate((
                    ("↑", lambda i=i: self.change(i, "up")),
                    ("Activer" if not p.get("enabled", True) else "Couper", lambda i=i: self.change(i, "toggle")),
                    ("Modifier", lambda i=i: self.edit(i)),
                    ("Supprimer", lambda i=i: self.change(i, "delete"))), 1):
                t.button(card, text, cmd, width=30 if text == "↑" else 74).grid(
                    row=0, column=col, rowspan=2, padx=3, pady=8)

    def change(self, i, action):
        ps = self.profiles()
        if ps is None:
            return
        if action == "up" and i:
            ps[i - 1], ps[i] = ps[i], ps[i - 1]
        elif action == "toggle":
            ps[i]["enabled"] = not ps[i].get("enabled", True)
        elif action == "delete":
            if not messagebox.askyesno("Clés API", f"Supprimer « {ps[i].get('name')} » ?"):
                return
            del ps[i]
        save_profiles(ps)
        self.edit(None)
        self.render()

    def edit(self, i):
        self.index = i
        ps = self.profiles() if i is not None else None
        p = ps[i] if ps else {"type": "openai_compatible"}
        for key, var in self.vars.items():
            var.set(p.get(key, ""))
        self.vars["extra"].set(json.dumps(p["extra_options"]) if p.get("extra_options") else "")
        self.model_box.configure(values=[])

    def read_form(self):
        p = {k: v.get().strip() for k, v in self.vars.items() if k != "extra" and v.get().strip()}
        extra = self.vars["extra"].get().strip()
        if extra:
            p["extra_options"] = json.loads(extra)
        return p

    def save(self):
        ps = self.profiles()
        if ps is None:
            return
        try:
            p = self.read_form()
        except ValueError:
            return messagebox.showerror("Clés API", "Les options ne sont pas un JSON valide.")
        if not all(p.get(k) for k in ("name", "type", "api_key", "model")):
            return messagebox.showerror("Clés API", "Nom, type, clé et modèle sont requis.")
        if p["type"] == "openai_compatible" and not p.get("base_url"):
            return messagebox.showerror("Clés API", "Indiquez l'adresse du service.")
        if self.index is None:
            ps.append(p)
        else:
            ps[self.index] = p | {"enabled": ps[self.index].get("enabled", True)}
        save_profiles(ps)
        self.edit(None)
        self.render()

    def import_json(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        ps = self.profiles()
        if not path or ps is None:
            return
        try:
            with open(path, encoding="utf-8-sig") as f:
                new = json.load(f)
            if not isinstance(new, list) or not all(isinstance(p, dict) and p.get("type") in PROVIDERS for p in new):
                raise ValueError("il faut une liste de profils avec un « type » connu")
        except (OSError, ValueError) as e:
            return messagebox.showerror("Clés API", f"Import impossible : {e}")
        save_profiles(ps + [p for p in new if p not in ps])
        self.render()

    def list_models(self):
        try:
            p = self.read_form()
        except ValueError:
            p = {}

        def work():
            try:
                self.models_q.put((True, client_for(p).list_models()))
            except Exception as e:
                self.models_q.put((False, str(e)))

        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        while not self.models_q.empty():
            ok, value = self.models_q.get()
            if ok:
                self.model_box.configure(values=value)
                messagebox.showinfo("Clés API", f"{len(value)} modèles dans la liste « Modèle ».")
            else:
                messagebox.showerror("Clés API", f"Liste impossible : {value[:300]}")
        self.after(200, self.poll)
