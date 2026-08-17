from models import (
    CompanyResearch,
    PageContent,
    RelevantLink,
)
from scraper import (
    fetch_website_contents,
    fetch_website_links,
)
from llm import select_relevant_links

from config import (
    MAX_CONTEXT_CHARS,
    MAX_RELEVANT_PAGES,
)


def research_company(
    company_name: str,
    website: str
) -> CompanyResearch:
    """
    Complete company research pipeline.

    1. Scrape homepage
    2. Discover links
    3. Ask Llama to select relevant links
    4. Scrape selected pages
    5. Aggregate research
    """

    print(
        "\n[1/4] Scraping company homepage..."
    )

    homepage_content = fetch_website_contents(
        website
    )

    if not homepage_content:

        raise RuntimeError(
            "Could not scrape the company homepage."
        )

    homepage = PageContent(
        url=website,
        content=homepage_content
    )

    print(
        "[2/4] Discovering website links..."
    )

    links = fetch_website_links(
        website
    )

    print(
        f"Found {len(links)} internal links."
    )

    print(
        "\n[3/4] Selecting relevant company pages..."
    )

    selected_links = select_relevant_links(
        company_name,
        website,
        links
    )

    # Limit the number of pages
    selected_links = selected_links[
        :MAX_RELEVANT_PAGES
    ]

    relevant_links = []

    for item in selected_links:

        url = item.get(
            "url",
            ""
        )

        link_type = item.get(
            "type",
            "company page"
        )

        reason = item.get(
            "reason",
            ""
        )

        if not url:
            continue

        # Only scrape URLs that were actually
        # discovered on the company website.
        if url not in links:
            continue

        relevant_links.append(
            RelevantLink(
                link_type=link_type,
                url=url,
                reason=reason
            )
        )

    print(
        f"Selected {len(relevant_links)} relevant pages."
    )

    for link in relevant_links:

        print(
            f"  - {link.link_type}: {link.url}"
        )

    print(
        "\n[4/4] Scraping selected pages..."
    )

    pages = []

    current_context_size = len(
        homepage_content
    )

    for link in relevant_links:

        # Keep total research context under control.
        if current_context_size >= MAX_CONTEXT_CHARS:
            break

        content = fetch_website_contents(
            link.url
        )

        if not content:
            continue

        remaining_chars = (
            MAX_CONTEXT_CHARS
            - current_context_size
        )

        content = content[
            :remaining_chars
        ]

        pages.append(
            PageContent(
                url=link.url,
                content=content
            )
        )

        current_context_size += len(
            content
        )

    return CompanyResearch(
        company_name=company_name,
        website=website,
        homepage=homepage,
        relevant_links=relevant_links,
        pages=pages
    )