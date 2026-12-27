# BookTranslator

Traduit des livres EPUB avec plusieurs clés d'API, qui se relaient en cas de panne.

## Installation (Windows, PowerShell)
    python -m venv "book translator"
    & ".\book translator\Scripts\Activate.ps1"
    pip install -r requirements.txt
    python main.py

Ou simplement `.\lancer.ps1`.

## Clés API
Ajoutez-les dans l'onglet « Clés API », ou copiez `api_keys.example.json` en `api_keys.json`.
Types : `openai_compatible`, `openai`, `gemini`, `anthropic`.
Les clés sont essayées dans l'ordre. Une clé en erreur est mise en pause ou écartée et la suivante
prend le relais. Le fichier est relu pendant la traduction.
`api_keys.json` est ignoré par Git : ne le publiez jamais.

## Arrêt et reprise
À l'arrêt (bouton, erreur, fermeture), un fichier `*_partiel.epub` est écrit : passages déjà
traduits, le reste en langue d'origine. Relancez avec les mêmes livre, langues, style et glossaire
pour continuer, même avec une autre clé ou un autre modèle.

## Limites
EPUB sans DRM uniquement.
