from .claude import Claude
from .gemini import Gemini
from .openai_api import OpenAIApi

PROVIDERS = {"openai_compatible": OpenAIApi, "openai": OpenAIApi, "gemini": Gemini, "anthropic": Claude}


def client_for(profile):
    return PROVIDERS[profile["type"]](profile["api_key"], profile.get("base_url"),
                                      profile.get("extra_options"))
