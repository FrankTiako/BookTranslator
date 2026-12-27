"""Profils d'API, stockés dans api_keys.json à la racine du projet."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "api_keys.json"


def load_profiles():
    """Lève ValueError si le fichier est mal écrit : on ne l'écrase jamais en silence."""
    if not FILE.exists():
        return _from_env()
    data = json.loads(FILE.read_text("utf-8-sig"))
    if not isinstance(data, list) or not all(isinstance(p, dict) for p in data):
        raise ValueError("api_keys.json doit contenir une liste de profils [ {...}, {...} ]")
    return data


def save_profiles(profiles):
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(profiles, indent=2, ensure_ascii=False), "utf-8")
    os.replace(tmp, FILE)


def _from_env():
    """Reprend les clés de l'ancien fichier .env."""
    env, found = ROOT / ".env", []
    if env.exists():
        for line in env.read_text("utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            kind, model = {"GEMINI_API_KEY": ("gemini", "gemini-3.8-flash"),
                           "ANTHROPIC_API_KEY": ("anthropic", "claude-sonnet-5-6"),
                           "OPENAI_API_KEY": ("openai", "")}.get(name.strip(), (None, ""))
            if kind and value.strip():
                found.append({"name": kind.title(), "type": kind, "model": model, "api_key": value.strip()})
    return found
