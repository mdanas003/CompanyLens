from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from config import (
    MAX_PAGE_CHARS,
    REQUEST_TIMEOUT,
)


# ---------------------------------------------------------
# HTTP configuration
# ---------------------------------------------------------

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 "
        "(KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}


# ---------------------------------------------------------
# URL utilities
# ---------------------------------------------------------

def normalize_url(url: str) -> str:
    """
    Ensure a URL has an HTTP/HTTPS protocol.
    """

    url = url.strip()

    if not url.startswith(
        ("http://", "https://")
    ):
        url = "https://" + url

    return url.rstrip("/")


def is_same_domain(
    base_url: str,
    target_url: str
) -> bool:
    """
    Check whether two URLs belong to the same domain.
    """

    base_domain = urlparse(
        base_url
    ).netloc.lower()

    target_domain = urlparse(
        target_url
    ).netloc.lower()

    return base_domain == target_domain


# ---------------------------------------------------------
# Fetch webpage
# ---------------------------------------------------------

def fetch_html(url: str) -> str:
    """
    Fetch raw HTML from a webpage.
    """

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    return response.text


# ---------------------------------------------------------
# Extract website contents
# ---------------------------------------------------------

def fetch_website_contents(
    url: str,
    max_chars: int = MAX_PAGE_CHARS
) -> str:
    """
    Return the title and readable text from a webpage.
    """

    try:

        html = fetch_html(url)

        soup = BeautifulSoup(
            html,
            "html.parser"
        )

        title = (
            soup.title.get_text(strip=True)
            if soup.title
            else "No title found"
        )

        if soup.body:

            for irrelevant in soup.body([
                "script",
                "style",
                "img",
                "input",
                "noscript",
                "svg",
                "iframe",
                "form",
                "button"
            ]):
                irrelevant.decompose()

            text = soup.body.get_text(
                separator="\n",
                strip=True
            )

        else:
            text = ""

        result = (
            title
            + "\n\n"
            + text
        )

        return result[:max_chars]

    except requests.RequestException as error:

        print(
            f"Failed to fetch {url}: {error}"
        )

        return ""

    except Exception as error:

        print(
            f"Failed to process {url}: {error}"
        )

        return ""


# ---------------------------------------------------------
# Extract links
# ---------------------------------------------------------

def fetch_website_links(
    url: str
) -> list[str]:
    """
    Return absolute links found on the webpage.

    Only HTTP/HTTPS links are returned.
    """

    try:

        html = fetch_html(url)

        soup = BeautifulSoup(
            html,
            "html.parser"
        )

        links = []

        for anchor in soup.find_all(
            "a",
            href=True
        ):

            href = anchor.get(
                "href"
            )

            if not href:
                continue

            href = href.strip()

            # Ignore non-web links
            if href.startswith(
                (
                    "#",
                    "mailto:",
                    "tel:",
                    "javascript:"
                )
            ):
                continue

            absolute_url = urljoin(
                url,
                href
            )

            parsed = urlparse(
                absolute_url
            )

            if parsed.scheme not in (
                "http",
                "https"
            ):
                continue

            # CompanyLens researches the same website
            if not is_same_domain(
                url,
                absolute_url
            ):
                continue

            # Remove URL fragments
            clean_url = absolute_url.split(
                "#"
            )[0].rstrip("/")

            if clean_url not in links:
                links.append(
                    clean_url
                )

        return links

    except requests.RequestException as error:

        print(
            f"Failed to fetch links from {url}: {error}"
        )

        return []

    except Exception as error:

        print(
            f"Failed to extract links: {error}"
        )

        return []