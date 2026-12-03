"""Live evaluation of CompanyLens on real company websites.

For each site it measures:
* link selection by the LLM alone: how many proposed URLs were invented
  (not found on the site), matched only after canonicalisation, or junk pages;
* the guarded selection used by the pipeline;
* page fetch time, sequential vs. concurrent;
* profile grounding: cited URLs and numbers that are found in the sources.

    python eval/run_eval.py                 # all sites in eval/sites.txt
    python eval/run_eval.py --limit 3 --no-profile

Results go to eval/results/<date>.json and a summary is printed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import LLM_MODEL, MAX_CONTEXT_CHARS, MAX_RELEVANT_PAGES  # noqa: E402
from grounding import check_grounding  # noqa: E402
from llm import select_relevant_links, stream_brochure  # noqa: E402
from models import CompanyResearch, PageContent  # noqa: E402
from scraper import canonical_url, fetch_page, fetch_pages, normalize_url  # noqa: E402
from selection import guard_selection, is_junk  # noqa: E402


def evaluate_site(name: str, url: str, profile: bool) -> dict:
    url = normalize_url(url)
    row: dict = {"company": name, "url": url}
    home = fetch_page(url)
    if not home.ok or not home.links:
        row["error"] = home.error or "no internal links"
        return row
    row["links_discovered"] = len(home.links)

    t = time.perf_counter()
    proposed = select_relevant_links(name, url, home.links, prefilter=False)
    row["llm_selection_s"] = round(time.perf_counter() - t, 2)
    exact = set(home.links)
    canon = {canonical_url(link) for link in home.links}
    urls = [str(item.get("url", "")) for item in proposed if isinstance(item, dict)]
    row["llm_json_ok"] = bool(proposed)
    row["llm_proposed"] = len(urls)
    row["llm_exact_match"] = sum(u in exact for u in urls)
    row["llm_canonical_only"] = sum(u not in exact and canonical_url(u) in canon for u in urls)
    row["llm_invented"] = sum(canonical_url(u) not in canon for u in urls)
    row["llm_junk"] = sum(canonical_url(u) in canon and is_junk(u) for u in urls)
    row["llm_duplicates"] = len(urls) - len({canonical_url(u) for u in urls})

    t = time.perf_counter()
    piped = select_relevant_links(name, url, home.links)  # pipeline: prefiltered prompt
    row["pipeline_selection_s"] = round(time.perf_counter() - t, 2)
    row["pipeline_llm_invented"] = sum(
        canonical_url(str(i.get("url", ""))) not in canon for i in piped if isinstance(i, dict))
    chosen = guard_selection(piped, home.links, MAX_RELEVANT_PAGES)
    row["guarded_selected"] = len(chosen)
    row["guarded_junk"] = sum(is_junk(link.url) for link in chosen)
    row["guarded_by_heuristic"] = sum(link.selected_by == "heuristic" for link in chosen)
    row["original_code_would_keep"] = sum(u in exact for u in urls[:MAX_RELEVANT_PAGES])

    targets = [link.url for link in chosen]
    t = time.perf_counter()
    fetch_pages(targets, workers=1)
    row["fetch_sequential_s"] = round(time.perf_counter() - t, 2)
    t = time.perf_counter()
    pages = fetch_pages(targets, workers=6)
    row["fetch_concurrent_s"] = round(time.perf_counter() - t, 2)
    row["pages_fetched_ok"] = sum(page.ok for page in pages)

    if profile:
        research = CompanyResearch(name, url, PageContent(url, home.content()))
        size = len(research.homepage.content)
        for page in pages:
            content = page.content()[: max(0, MAX_CONTEXT_CHARS - size)]
            if content:
                research.pages.append(PageContent(page.url, content))
                size += len(content)
        context = research.build_context()
        t = time.perf_counter()
        text = stream_brochure(name, url, context, echo=False)
        row["profile_s"] = round(time.perf_counter() - t, 2)
        report = check_grounding(text, context, research.source_urls)
        row.update(
            profile_chars=len(text),
            cited_urls=report.cited_urls,
            cited_urls_grounded=report.grounded_urls,
            numbers=report.numbers,
            numbers_grounded=report.grounded_numbers,
            ungrounded=report.ungrounded,
        )
    return row


def summarise(rows: list[dict]) -> dict:
    ok = [r for r in rows if "error" not in r]
    total = lambda key: sum(r.get(key, 0) for r in ok)  # noqa: E731
    proposed = total("llm_proposed")
    summary = {
        "model": LLM_MODEL,
        "sites": len(rows),
        "sites_ok": len(ok),
        "links_discovered": total("links_discovered"),
        "llm_json_ok_sites": sum(r["llm_json_ok"] for r in ok),
        "llm_proposed": proposed,
        "llm_exact_match": total("llm_exact_match"),
        "llm_canonical_only": total("llm_canonical_only"),
        "llm_invented": total("llm_invented"),
        "llm_junk": total("llm_junk"),
        "pipeline_llm_invented": total("pipeline_llm_invented"),
        "guarded_selected": total("guarded_selected"),
        "guarded_junk": total("guarded_junk"),
        "guarded_by_heuristic": total("guarded_by_heuristic"),
        "original_code_would_keep": total("original_code_would_keep"),
        "fetch_sequential_s": round(total("fetch_sequential_s"), 2),
        "fetch_concurrent_s": round(total("fetch_concurrent_s"), 2),
        "pages_fetched_ok": total("pages_fetched_ok"),
    }
    if ok and summary["fetch_concurrent_s"]:
        summary["fetch_speedup"] = round(summary["fetch_sequential_s"] / summary["fetch_concurrent_s"], 2)
    with_profile = [r for r in ok if "profile_s" in r]
    if with_profile:
        cited = sum(r["cited_urls"] for r in with_profile)
        nums = sum(r["numbers"] for r in with_profile)
        summary.update(
            profiles=len(with_profile),
            profile_median_s=round(statistics.median(r["profile_s"] for r in with_profile), 1),
            cited_urls=cited,
            cited_urls_grounded=sum(r["cited_urls_grounded"] for r in with_profile),
            numbers=nums,
            numbers_grounded=sum(r["numbers_grounded"] for r in with_profile),
        )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sites", default=str(ROOT / "eval" / "sites.txt"))
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--no-profile", action="store_true")
    args = parser.parse_args()

    sites = [line.split(",", 1) for line in Path(args.sites).read_text().splitlines()
             if line.strip() and not line.startswith("#")]
    if args.limit:
        sites = sites[: args.limit]
    rows = []
    for name, url in sites:
        name, url = name.strip(), url.strip()
        try:
            row = evaluate_site(name, url, profile=not args.no_profile)
        except Exception as error:  # keep going; record the failure
            row = {"company": name, "url": url, "error": repr(error)}
        rows.append(row)
        print(json.dumps(row), flush=True)

    summary = summarise(rows)
    out = ROOT / "eval" / "results"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{dt.date.today().isoformat()}.json"
    path.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    print("\nSUMMARY", json.dumps(summary, indent=2))
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
