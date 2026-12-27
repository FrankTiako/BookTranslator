class Claude:
    env = "ANTHROPIC_API_KEY"
    models = ["claude-sonnet-5-6", "claude-haiku-5-5", "claude-opus-5-6"]

    def __init__(self, key, base_url=None, extra=None):
        import anthropic
        self.client = anthropic.Anthropic(api_key=key, base_url=base_url or None,
                                          max_retries=0, timeout=180)

    def complete(self, model, system, text):
        r = self.client.messages.create(
            model=model, max_tokens=16000, system=system,
            messages=[{"role": "user", "content": text}])
        out = "".join(b.text for b in r.content if b.type == "text")
        return out, r.stop_reason == "max_tokens"

    def list_models(self):
        return [m.id for m in self.client.models.list()]
