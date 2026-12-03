"""CompanyLens AI command line.

    python app.py                                   # asks for name and website
    python app.py --name "Anthropic" --url anthropic.com
"""

from __future__ import annotations

import argparse
import json
import os
import re

from config import LLM_MODEL, OUTPUT_DIRECTORY
from grounding import check_grounding
from llm import stream_brochure
from researcher import research_company
from scraper import normalize_url


def create_filename(company_name: str, suffix: str = "_company_profile.md") -> str:
    """Convert a company name into a safe file name."""
    base = re.sub(r"[^a-z0-9_-]", "", company_name.strip().lower().replace(" ", "_"))
    return (base or "company") + suffix


def save_text(filename: str, text: str) -> str:
    os.makedirs(OUTPUT_DIRECTORY, exist_ok=True)
    path = os.path.join(OUTPUT_DIRECTORY, filename)
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)
    return path


def run(company_name: str, website: str) -> dict:
    website = normalize_url(website)
    research = research_company(company_name, website)
    context = research.build_context()
    print(f"\nResearch context: {len(context):,} characters from "
          f"{len(research.source_urls)} pages.")
    print(f"\nGenerating the company profile with {LLM_MODEL}...\n")
    profile = stream_brochure(company_name, website, context)
    grounding = check_grounding(profile, context, research.source_urls)

    report = {
        "company": company_name,
        "website": website,
        "model": LLM_MODEL,
        "links_discovered": research.discovered_links,
        "pages_used": research.source_urls,
        "context_chars": len(context),
        "timings_s": {k: round(v, 2) for k, v in research.timings.items()},
        "grounding": {
            "cited_urls": grounding.cited_urls,
            "cited_urls_from_sources": grounding.grounded_urls,
            "numbers": grounding.numbers,
            "numbers_found_in_sources": grounding.grounded_numbers,
            "ungrounded": grounding.ungrounded,
        },
    }
    profile_path = save_text(create_filename(company_name), profile)
    report_path = save_text(create_filename(company_name, "_report.json"),
                            json.dumps(report, indent=2))
    print("=" * 42)
    print(f"Profile: {profile_path}\nReport:  {report_path}")
    if grounding.ungrounded:
        print(f"Check these (not found in the sources): {', '.join(grounding.ungrounded)}")
    print("=" * 42)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="CompanyLens AI company profiles")
    parser.add_argument("--name", help="company name")
    parser.add_argument("--url", help="company website")
    args = parser.parse_args()

    print("=" * 42 + "\n             CompanyLens AI\n   Company Intelligence & Research\n" + "=" * 42)
    name = args.name or input("\nEnter company name: ").strip()
    url = args.url or input("Enter company website: ").strip()
    if not name or not url:
        print("Company name and website are required.")
        return
    try:
        run(name, url)
    except Exception as error:
        print(f"\nCompanyLens failed: {error}")


if __name__ == "__main__":
    main()
