"""AI prompt-to-site generation.

Generates a complete, self-contained HTML landing page from a natural-language
prompt and streams the HTML back chunk-by-chunk. The LLM provider is selected
via the ``LLM_PROVIDER`` env var:

    ollama  -> local model, free, no API key (default)
    gemini  -> Google Gemini free tier (needs GEMINI_API_KEY)
    groq    -> Groq free tier (needs GROQ_API_KEY)
    claude  -> Anthropic Claude, paid (needs ANTHROPIC_API_KEY)

All providers stream and share the same system/user prompt, so switching is a
one-line .env change with no behavioural difference for the rest of the app.
"""

import json
from collections.abc import Iterator

import httpx

from .config import get_settings

settings = get_settings()

# Versioned, in-code so it's reviewable and (for Claude) cache-friendly.
SYSTEM_PROMPT = """\
You are an expert web designer and front-end engineer. You generate beautiful, \
modern, conversion-focused marketing landing pages as a SINGLE self-contained \
HTML document.

Strict output rules:
- Output ONLY raw HTML. No markdown, no code fences, no commentary before or after.
- Start the response with <!DOCTYPE html> and end with </html>.
- The page MUST be fully self-contained and work when opened directly in a browser.
- Load Tailwind via the Play CDN: <script src="https://cdn.tailwindcss.com"></script>.
- Load fonts from Google Fonts via <link> when useful.
- No external images that require accounts. Use inline SVG, CSS gradients, or \
https://images.unsplash.com/ URLs that are publicly hosted.
- Do NOT include forms that post to a real backend; contact forms may be visual \
only (e.g. mailto: links) or use a # action.

Design quality bar:
- A strong hero section with a clear headline, subheadline, and primary CTA.
- Logical sections: features/benefits, social proof or testimonials, pricing or \
call-to-action, and a footer.
- Cohesive color palette and type scale appropriate to the business. Avoid generic \
purple-on-white "AI slop" aesthetics — give it real character fit to the brief.
- Responsive (mobile-first), accessible semantic HTML, hover/focus states, and \
subtle transitions.
"""

USER_TEMPLATE = """\
Create a complete landing page for the following:

{prompt}

Remember: output only the raw HTML document, nothing else."""

# Read timeout per chunk — generous because models can pause mid-generation.
_TIMEOUT = httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=10.0)


class ProviderError(RuntimeError):
    """Raised when the configured provider is misconfigured or unreachable."""


def provider_status() -> tuple[bool, str]:
    """Return (ready, human-readable status) for the configured provider."""
    p = settings.llm_provider.lower()
    if p == "ollama":
        return True, "ollama (local — ensure `ollama serve` is running)"
    if p == "gemini":
        return bool(settings.gemini_api_key), "gemini (free tier)"
    if p == "groq":
        return bool(settings.groq_api_key), "groq (free tier)"
    if p == "claude":
        return bool(settings.anthropic_api_key), "claude (paid)"
    return False, f"unknown provider '{settings.llm_provider}'"


def stream_site_html(prompt: str) -> Iterator[str]:
    """Yield chunks of generated HTML from the configured provider."""
    user_msg = USER_TEMPLATE.format(prompt=prompt)
    p = settings.llm_provider.lower()
    if p == "ollama":
        yield from _stream_ollama(user_msg)
    elif p == "gemini":
        yield from _stream_gemini(user_msg)
    elif p == "groq":
        yield from _stream_groq(user_msg)
    elif p == "claude":
        yield from _stream_claude(user_msg)
    else:
        raise ProviderError(f"Unknown LLM_PROVIDER '{settings.llm_provider}'")


# ---- Ollama (local, free, no key) ----
def _stream_ollama(user_msg: str) -> Iterator[str]:
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    payload = {
        "model": settings.ollama_model,
        "stream": True,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
    }
    try:
        with httpx.stream("POST", url, json=payload, timeout=_TIMEOUT) as r:
            if r.status_code != 200:
                r.read()
                raise ProviderError(
                    f"Ollama returned {r.status_code}. Is it running and is the "
                    f"model '{settings.ollama_model}' pulled? (`ollama pull {settings.ollama_model}`)"
                )
            for line in r.iter_lines():
                if not line:
                    continue
                data = json.loads(line)
                chunk = data.get("message", {}).get("content", "")
                if chunk:
                    yield chunk
    except httpx.ConnectError as exc:
        raise ProviderError(
            f"Could not reach Ollama at {settings.ollama_base_url}. "
            "Install it (https://ollama.com), run `ollama serve`, and "
            f"`ollama pull {settings.ollama_model}`."
        ) from exc


# ---- Google Gemini (free tier) ----
def _stream_gemini(user_msg: str) -> Iterator[str]:
    if not settings.gemini_api_key:
        raise ProviderError("GEMINI_API_KEY is not set.")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:streamGenerateContent?alt=sse"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_msg}]}],
    }
    headers = {"x-goog-api-key": settings.gemini_api_key}
    with httpx.stream("POST", url, json=payload, headers=headers, timeout=_TIMEOUT) as r:
        if r.status_code != 200:
            r.read()
            raise ProviderError(f"Gemini returned {r.status_code}: {r.text[:300]}")
        for line in r.iter_lines():
            if not line or not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            data = json.loads(body)
            for cand in data.get("candidates", []):
                for part in cand.get("content", {}).get("parts", []):
                    text = part.get("text")
                    if text:
                        yield text


# ---- Groq (free tier, OpenAI-compatible) ----
def _stream_groq(user_msg: str) -> Iterator[str]:
    if not settings.groq_api_key:
        raise ProviderError("GROQ_API_KEY is not set.")
    yield from _stream_openai_compatible(
        url="https://api.groq.com/openai/v1/chat/completions",
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        user_msg=user_msg,
    )


def _stream_openai_compatible(
    url: str, api_key: str, model: str, user_msg: str
) -> Iterator[str]:
    payload = {
        "model": model,
        "stream": True,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
    }
    headers = {"Authorization": f"Bearer {api_key}"}
    with httpx.stream("POST", url, json=payload, headers=headers, timeout=_TIMEOUT) as r:
        if r.status_code != 200:
            r.read()
            raise ProviderError(f"Provider returned {r.status_code}: {r.text[:300]}")
        for line in r.iter_lines():
            if not line or not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            data = json.loads(body)
            for choice in data.get("choices", []):
                chunk = choice.get("delta", {}).get("content")
                if chunk:
                    yield chunk


# ---- Anthropic Claude (paid) ----
def _stream_claude(user_msg: str) -> Iterator[str]:
    if not settings.anthropic_api_key:
        raise ProviderError("ANTHROPIC_API_KEY is not set.")
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    with client.messages.stream(
        model=settings.claude_model,
        max_tokens=64000,
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user_msg}],
    ) as stream:
        for text in stream.text_stream:
            yield text


def clean_html(raw: str) -> str:
    """Strip any stray markdown fences the model may have added."""
    text = raw.strip()
    if text.startswith("```"):
        newline = text.find("\n")
        if newline != -1:
            text = text[newline + 1 :]
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
    return text.strip()
