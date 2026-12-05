"""LLM provider abstraction. `none` => no generation (retrieval-only mode, never fabricated)."""
import json
import os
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
        "Content-Type": "application/json", "User-Agent": "LawMindAI/1.0", "Accept": "application/json", "Authorization": f"Bearer {settings.LLM_API_KEY}"})
    try:
        proxy = os.environ.get("LLM_PROXY", "")
        opener = (urllib.request.build_opener(urllib.request.ProxyHandler({"https": proxy, "http": proxy}))
                  if proxy else urllib.request.build_opener())
        with opener.open(req, timeout=60) as r:
            return json.load(r)["choices"][0]["message"]["content"]
    except Exception as e:  # noqa
        raise LLMError(str(e)[:200])
