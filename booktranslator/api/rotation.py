"""Relais entre les clés : pause, mise à l'écart, reprise."""
import json
import queue
import threading
import time

from . import client_for
from ..config.keys import load_profiles


class Cancelled(Exception):
    pass


class NoKeyLeft(Exception):
    pass


def _ident(p):
    return json.dumps(p, sort_keys=True)


class KeyPool:
    def __init__(self, log, stop, status=lambda ident, text: None):
        self.log, self.stop, self.status = log, stop, status
        self.state, self.clients, self.current = {}, {}, None
        self.profiles = []

    def refresh(self):
        """Relit le fichier : une clé corrigée pendant la traduction est prise en compte."""
        try:
            self.profiles = [p for p in load_profiles()
                             if p.get("enabled", True) and p.get("api_key") and p.get("model")]
        except (OSError, ValueError) as e:
            self.log(f"api_keys.json illisible, ancienne liste conservée : {e}")

    def _run(self, profile, system, text):
        """Appel dans un fil séparé pour que « Arrêter » réponde tout de suite."""
        box = queue.Queue()
        ident = _ident(profile)

        def work():
            try:
                if ident not in self.clients:
                    self.clients[ident] = client_for(profile)
                box.put((True, self.clients[ident].complete(profile["model"], system, text)))
            except Exception as e:
                box.put((False, e))

        threading.Thread(target=work, daemon=True).start()
        while True:
            if self.stop():
                raise Cancelled
            try:
                ok, value = box.get(timeout=0.2)
            except queue.Empty:
                continue
            if ok:
                return value
            raise value

    def complete(self, system, text):
        while True:
            if self.stop():
                raise Cancelled
            self.refresh()
            alive = [p for p in self.profiles
                     if not self.state.get(_ident(p), {}).get("dead")]
            if not alive:
                raise NoKeyLeft("Aucune clé utilisable. Vérifiez l'onglet « Clés API ».")
            now = time.monotonic()
            ready = [p for p in alive if self.state.get(_ident(p), {}).get("until", 0) <= now]
            if not ready:
                time.sleep(0.5)
                continue
            profile = ready[0]
            ident, name = _ident(profile), profile.get("name", "sans nom")
            if self.current != ident:
                self.current = ident
                self.log(f"Clé utilisée : {name} ({profile['model']})")
            self.status(ident, "active")
            try:
                result = self._run(profile, system, text)
            except (Cancelled, ImportError):
                raise
            except Exception as e:
                self._failed(ident, name, e)
                continue
            self.state.pop(ident, None)
            return result

    def _failed(self, ident, name, error):
        code = getattr(error, "status_code", None) or getattr(error, "code", None)
        st = self.state.setdefault(ident, {"strikes": 0})
        st["strikes"] += 1
        limit = 1 if code in (401, 402, 403) else 3 if code in (400, 404, 422) else 6
        reason = f"erreur {code}" if code else type(error).__name__
        if st["strikes"] >= limit:
            st["dead"] = True
            self.status(ident, "écartée")
            self.log(f"{name} écartée ({reason}) : {str(error)[:160]}")
        else:
            wait = min(30 * st["strikes"], 120)
            st["until"] = time.monotonic() + wait
            self.status(ident, "en pause")
            self.log(f"{name} en pause {wait} s ({reason}).")
