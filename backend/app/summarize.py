"""Turn paper abstracts into one or two plain-language sentences."""
import re

import httpx

from .config import settings

PROMPT = (
    "Summarize this research paper for an undergraduate deciding whether to join the lab. "
    "Two plain sentences, no jargon, no preamble.\n\nTitle: {title}\n\nAbstract: {abstract}"
)


def extractive(abstract: str, max_chars: int = 280) -> str:
    sents = re.split(r"(?<=[.!?])\s+", abstract.strip())
    out = ""
    for s in sents:
        if len(out) + 1 + len(s) > max_chars and out:
            break
        out = f"{out} {s}".strip()
    return out if len(out) <= max_chars else out[: max_chars - 1].rstrip() + "…"


def summarize(title: str, abstract: str | None, client: httpx.Client | None = None) -> str:
    if not abstract:
        return ""
    if not settings.anthropic_api_key:
        return extractive(abstract)
    client = client or httpx.Client(timeout=30)
    try:
        r = client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": settings.summary_model,
                "max_tokens": 200,
                "messages": [{"role": "user", "content": PROMPT.format(title=title, abstract=abstract[:4000])}],
            },
        )
        r.raise_for_status()
        return r.json()["content"][0]["text"].strip()
    except (httpx.HTTPError, KeyError, IndexError):
        return extractive(abstract)
