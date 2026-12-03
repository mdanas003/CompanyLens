"""Company research pipeline: crawl, select pages, aggregate context."""

from __future__ import annotations

import time
from typing import Callable

from config import FETCH_WORKERS, MAX_CONTEXT_CHARS, MAX_RELEVANT_PAGES
from llm import select_relevant_links
from models import CompanyResearch, PageContent
from scraper import fetch_page, fetch_pages
from selection import guard_selection


def research_company(
    company_name: str,
    website: str,
    selector: Callable[[str, str, list[str]], list[dict]] = select_relevant_links,
    workers: int = FETCH_WORKERS,
    log: Callable[[str], None] = print,
) -> CompanyResearch:
    """
    1. Fetch the homepage once (text + links)
    2. Ask the LLM to pick relevant pages (JSON), then guard the choice
    3. Fetch the selected pages concurrently
    4. Aggregate the context within MAX_CONTEXT_CHARS
    """
    timings: dict[str, float] = {}
    t0 = time.perf_counter()

    log("\n[1/3] Fetching the homepage...")
    home = fetch_page(website)
    if not home.ok or not home.content():
        raise RuntimeError(f"Could not scrape the company homepage: {home.error}")
    homepage = PageContent(url=website, content=home.content())
    log(f"Found {len(home.links)} internal links.")
    timings["homepage_s"] = time.perf_counter() - t0

    log("[2/3] Selecting relevant company pages...")
    t1 = time.perf_counter()
    proposed = selector(company_name, website, home.links)
    relevant = guard_selection(proposed, home.links, MAX_RELEVANT_PAGES)
    timings["selection_s"] = time.perf_counter() - t1
    log(f"Selected {len(relevant)} relevant pages.")
    for link in relevant:
        log(f"  - {link.link_type} [{link.selected_by}]: {link.url}")

    log("[3/3] Fetching the selected pages...")
    t2 = time.perf_counter()
    fetched = fetch_pages([link.url for link in relevant], workers=workers)
    timings["pages_s"] = time.perf_counter() - t2

    pages: list[PageContent] = []
    size = len(homepage.content)
    for page in fetched:
        if size >= MAX_CONTEXT_CHARS:
            break
        content = page.content()[: MAX_CONTEXT_CHARS - size]
        if content:
            pages.append(PageContent(url=page.url, content=content))
            size += len(content)
    timings["total_s"] = time.perf_counter() - t0

    return CompanyResearch(
        company_name=company_name,
        website=website,
        homepage=homepage,
        relevant_links=relevant,
        pages=pages,
        discovered_links=len(home.links),
        timings=timings,
    )
