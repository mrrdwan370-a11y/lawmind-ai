"""LLM provider abstraction. `none` => no generation (retrieval-only mode, never fabricated)."""
import json
import urllib.request

from django.conf import settings


class LLMError(Exception):
    pass


def configured():
    return settings.LLM_PROVIDER == "openai_compatible" and bool(settings.LLM_API_KEY)


def complete(system: str, messages: list, temperature=0.1, max_tokens=1800) -> str:
    if not configured():
        raise LLMError("llm_not_configured")
    body = json.dumps({"model": settings.LLM_MODEL, "temperature": temperature, "max_tokens": max_tokens,
                       "messages": [{"role": "system", "content": system}] + messages}).encode()
    req = urllib.request.Request(settings.LLM_BASE_URL.rstrip("/") + "/chat/completions", data=body, headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {settings.LLM_API_KEY}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)["choices"][0]["message"]["content"]
    except Exception as e:  # noqa
        raise LLMError(str(e)[:200])
