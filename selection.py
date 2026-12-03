"""Guards around LLM link selection.

The LLM proposes pages; this module makes the final choice safe:
* only URLs that were really discovered on the site are kept (no invented URLs),
* LLM output is matched to discovered URLs by canonical form, so small changes
  such as a trailing slash, 'www.' or 'http' do not drop a good page,
* pages that never help a company profile (legal, login, cart, ...) are removed,
* if the LLM returns nothing usable, a keyword ranker picks the pages instead.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from models import RelevantLink
from scraper import canonical_url

# Path words that mark a page as useless for a company profile.
JUNK_WORDS = {
    "privacy", "terms", "tos", "cookie", "cookies", "legal", "gdpr", "imprint",
    "impressum", "login", "log-in", "signin", "sign-in", "signup", "sign-up",
    "register", "account", "cart", "checkout", "search", "password", "logout",
    "unsubscribe", "sitemap", "feed", "rss", "status", "dpa", "subprocessors",
    "accessibility", "disclaimer", "preferences",
}

# Path words that mark a page as useful, with a weight.
USEFUL_WORDS = {
    "about": 10, "company": 9, "about-us": 10, "team": 8, "leadership": 8,
    "mission": 7, "story": 6, "careers": 8, "jobs": 7, "join": 5, "hiring": 6,
    "product": 8, "products": 8, "platform": 7, "solutions": 7, "solution": 7,
    "services": 7, "features": 6, "technology": 6, "how-it-works": 6,
    "customers": 7, "case-studies": 7, "customer-stories": 7, "industries": 6,
    "use-cases": 6, "pricing": 5, "investors": 6, "press": 5, "news": 5,
    "newsroom": 5, "blog": 3, "research": 4, "partners": 4, "security": 2,
}

LANGUAGE_PREFIX = re.compile(r"^/(?:[a-z]{2})(?:-[a-z]{2})?(?=/|$)", re.I)


def path_words(url: str) -> list[str]:
    path = urlparse(url).path.lower()
    return [word for word in re.split(r"[/_.]+", path) if word]


def is_junk(url: str) -> bool:
    words = path_words(url)
    parts = {part for word in words for part in word.split("-")}
    if any(word in JUNK_WORDS for word in words) or parts & JUNK_WORDS:
        return True
    # language variants of the home page, e.g. /de or /fr-fr
    path = urlparse(url).path
    return bool(LANGUAGE_PREFIX.fullmatch(path.rstrip("/")))


def heuristic_score(url: str) -> int:
    words = path_words(url)
    if not words or is_junk(url):
        return 0
    score = max((USEFUL_WORDS.get(word, 0) for word in words), default=0)
    if score and len(words) > 2:  # deep pages (single blog posts) are weaker
        score -= 2 * (len(words) - 2)
    return max(score, 0)


def heuristic_select(links: list[str], limit: int) -> list[RelevantLink]:
    ranked = sorted(
        ((heuristic_score(url), index, url) for index, url in enumerate(links)),
        key=lambda item: (-item[0], item[1]),
    )
    return [
        RelevantLink(link_type="company page", url=url,
                     reason="keyword match", selected_by="heuristic")
        for score, _, url in ranked[:limit] if score > 0
    ]


def guard_selection(
    proposed: list[dict],
    discovered: list[str],
    limit: int,
    fallback: bool = True,
) -> list[RelevantLink]:
    """Turn raw LLM link proposals into a safe, de-duplicated selection."""
    by_key = {canonical_url(url): url for url in discovered}
    chosen: list[RelevantLink] = []
    seen: set[str] = set()
    for item in proposed:
        if not isinstance(item, dict):
            continue
        key = canonical_url(str(item.get("url", "")))
        url = by_key.get(key)
        if url is None or key in seen or is_junk(url):
            continue
        seen.add(key)
        chosen.append(RelevantLink(
            link_type=str(item.get("type", "company page")),
            url=url,
            reason=str(item.get("reason", "")),
        ))
        if len(chosen) == limit:
            return chosen
    if fallback and len(chosen) < limit:
        rest = [url for url in discovered if canonical_url(url) not in seen]
        if not chosen:
            chosen = heuristic_select(rest, limit)
    return chosen
