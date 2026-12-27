class OpenAIApi:
    """OpenAI et tous les services compatibles (OpenRouter, Nvidia...)."""
    models = []

    def __init__(self, key, base_url=None, extra=None):
        from openai import OpenAI
        self.client = OpenAI(api_key=key, base_url=base_url or None, max_retries=0, timeout=180)
        self.extra = extra or None

    def complete(self, model, system, text):
        r = self.client.chat.completions.create(
            model=model, extra_body=self.extra,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": text}])
        if not r.choices:  # certains services renvoient une erreur avec un statut 200
            raise RuntimeError("réponse vide du service")
        choice = r.choices[0]
        return choice.message.content or "", choice.finish_reason == "length"

    def list_models(self):
        return sorted(m.id for m in self.client.models.list())
