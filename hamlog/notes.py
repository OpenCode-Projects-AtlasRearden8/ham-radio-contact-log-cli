"""Optional note drafting through an OpenAI-compatible local endpoint."""

from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request
from urllib.parse import urlparse

from .models import Contact

DEFAULT_ENDPOINT = "http://localhost:11434/v1"
DEFAULT_MODEL = "llama3.2"


class NoteDraftError(RuntimeError):
    """Raised when an optional AI note cannot be drafted."""

    __slots__ = ()


def build_prompt(contact: Contact) -> str:
    lines = [
        "Draft a short note for this amateur radio contact log.",
        "Use only the facts below. Do not invent names, locations, equipment, weather, or health details.",
        "Write 2-3 friendly, factual sentences.",
        "",
        f"Callsign: {contact.callsign}",
        f"Date: {contact.qso_date.isoformat()}",
        f"Band: {contact.band}",
        f"Mode: {contact.mode}",
        f"Signal report sent/received: {contact.rst_sent} / {contact.rst_rcvd}",
        f"QSL status: {contact.qsl}",
    ]
    if contact.country:
        lines.append(f"Country: {contact.country}")
    if contact.state:
        lines.append(f"State: {contact.state}")
    if contact.grid:
        lines.append(f"Grid: {contact.grid}")
    if contact.notes:
        lines.append(f"Existing notes to polish without adding facts: {contact.notes}")
    return "\n".join(lines)


def _chat_url(endpoint: str) -> str:
    base = endpoint.strip().rstrip("/")
    parsed = urlparse(base)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise NoteDraftError(
            "The AI endpoint must start with http:// or https:// "
            "(for example http://localhost:11434/v1)."
        )
    if base.endswith("/chat/completions"):
        return base
    return f"{base}/chat/completions"


def draft_note(
    contact: Contact,
    *,
    endpoint: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    timeout: float = 30.0,
) -> str:
    resolved_endpoint = endpoint or os.environ.get("HAMLOG_LLM_ENDPOINT") or DEFAULT_ENDPOINT
    resolved_model = model or os.environ.get("HAMLOG_LLM_MODEL") or DEFAULT_MODEL
    resolved_key = api_key or os.environ.get("HAMLOG_API_KEY") or ""
    url = _chat_url(resolved_endpoint)

    payload = {
        "model": resolved_model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a friendly amateur radio logging assistant. "
                    "Write concise, factual contact notes and never invent details."
                ),
            },
            {"role": "user", "content": build_prompt(contact)},
        ],
        "temperature": 0.4,
        "max_tokens": 220,
    }
    headers = {"Content-Type": "application/json"}
    if resolved_key:
        headers["Authorization"] = f"Bearer {resolved_key}"

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise NoteDraftError(
            f"The AI endpoint returned HTTP {exc.code}. "
            "Check the endpoint URL and model name."
        ) from exc
    except (TimeoutError, socket.timeout) as exc:
        raise NoteDraftError(
            "The AI endpoint timed out. Check that the model is loaded and try again."
        ) from exc
    except urllib.error.URLError as exc:
        raise NoteDraftError(
            f"Could not reach the AI endpoint at {url}. "
            "Is Ollama running? Try: ollama serve"
        ) from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise NoteDraftError("The AI endpoint returned something that was not JSON.") from exc

    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise NoteDraftError(
            "The AI endpoint replied, but the response did not contain a chat completion."
        ) from exc

    if not isinstance(content, str) or not content.strip():
        raise NoteDraftError("The AI endpoint returned an empty note.")
    return content.strip()
