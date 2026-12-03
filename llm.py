"""LLM calls: link selection (structured JSON) and profile generation."""

from __future__ import annotations

import json
import re
from typing import Any, Callable

from config import LLM_MODEL, OLLAMA_BASE_URL
from prompts import (
    BROCHURE_SYSTEM_PROMPT,
    LINK_SYSTEM_PROMPT,
    build_brochure_user_prompt,
    build_link_user_prompt,
)

MAX_PROMPT_LINKS = 120

_client = None


def client():
    """Create the OpenAI-compatible Ollama client on first use."""
    global _client
    if _client is None:
        from openai import OpenAI
        _client = OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama")
    return _client


def parse_links_json(text: str | None) -> list[dict[str, Any]] | None:
    """Parse the link-selection answer.

    Accepts a clean JSON object, JSON wrapped in prose or a ``` fence, or a
    bare JSON list. Returns None when nothing parseable is found.
    """
    if not text:
        return None
    candidates = [text]
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        candidates.append(fenced.group(1))
    start, end = text.find("{"), text.rfind("}")
    if 0 <= start < end:
        candidates.append(text[start:end + 1])
    start, end = text.find("["), text.rfind("]")
    if 0 <= start < end:
        candidates.append(text[start:end + 1])
    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except (json.JSONDecodeError, TypeError):
            continue
        if isinstance(data, dict):
            links = data.get("links")
            if isinstance(links, list):
                return links
        if isinstance(data, list):
            return data
    return None


def _chat(messages: list[dict], **kwargs) -> str:
    response = client().chat.completions.create(
        model=LLM_MODEL, messages=messages, **kwargs
    )
    return response.choices[0].message.content or ""


def select_relevant_links(
    company_name: str,
    website: str,
    links: list[str],
    chat: Callable[..., str] = _chat,
    retries: int = 1,
    prefilter: bool = True,
) -> list[dict[str, Any]]:
    """Ask the LLM to pick the most useful company pages (structured JSON).

    On an invalid answer the model is asked once more with the error; the
    caller falls back to a keyword ranker if this still returns [].
    """
    if prefilter:
        # Junk pages never help; dropping them first also keeps the prompt
        # inside a small local model's context window.
        from selection import is_junk
        links = [link for link in links if not is_junk(link)]
    links = links[:MAX_PROMPT_LINKS]
    if not links:
        return []
    messages = [
        {"role": "system", "content": LINK_SYSTEM_PROMPT},
        {"role": "user", "content": build_link_user_prompt(company_name, website, links)},
    ]
    for attempt in range(retries + 1):
        answer = chat(messages, response_format={"type": "json_object"},
                      temperature=0, max_tokens=1024)
        parsed = parse_links_json(answer)
        if parsed is not None:
            return parsed
        if attempt < retries:
            messages += [
                {"role": "assistant", "content": answer},
                {"role": "user", "content": (
                    "That was not valid JSON. Reply with only "
                    '{"links": [{"type": ..., "url": ..., "reason": ...}]}.'
                )},
            ]
    return []


def stream_brochure(
    company_name: str,
    website: str,
    research_context: str,
    echo: bool = True,
) -> str:
    """Generate the company profile, streaming tokens to stdout."""
    stream = client().chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": BROCHURE_SYSTEM_PROMPT},
            {"role": "user", "content": build_brochure_user_prompt(
                company_name, website, research_context)},
        ],
        temperature=0.2,
        stream=True,
    )
    parts = []
    for chunk in stream:
        content = chunk.choices[0].delta.content if chunk.choices else None
        if content:
            if echo:
                print(content, end="", flush=True)
            parts.append(content)
    if echo:
        print("\n")
    return "".join(parts)
