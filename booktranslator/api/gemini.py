class Gemini:
    env = "GEMINI_API_KEY"
    models = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-4-argon"]

    def __init__(self, key, base_url=None, extra=None):
        from google import genai
        self.client = genai.Client(api_key=key, http_options={"timeout": 180_000})

    def complete(self, model, system, text):
        """Renvoie (réponse, tronquée)."""
        r = self.client.models.generate_content(
            model=model, contents=text,
            config={"system_instruction": system, "response_mime_type": "application/json"})
        cut = bool(r.candidates) and "MAX_TOKENS" in str(r.candidates[0].finish_reason)
        return r.text or "", cut

    def list_models(self):
        return [m.name.removeprefix("models/") for m in self.client.models.list()
                if "generateContent" in (m.supported_actions or [])]
