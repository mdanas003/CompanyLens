"""HTTP retrieval, HTML parsing and URL handling."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import urllib3.util.connection

from config import FETCH_WORKERS, FORCE_IPV4, MAX_PAGE_CHARS, REQUEST_TIMEOUT

if FORCE_IPV4:
    # On networks with a broken IPv6 route, urllib3 waits for the full timeout
    # on every IPv6 address before trying IPv4 (no "happy eyeballs").
    urllib3.util.connection.HAS_IPV6 = False

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}

# Tags whose text is never useful for research.
NOISE_TAGS = [
    "script", "style", "img", "input", "noscript", "svg",
    "iframe", "form", "button", "nav", "footer", "header",
]

SKIP_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".zip",
    ".mp4", ".mp3", ".css", ".js", ".xml", ".ico", ".woff", ".woff2",
)


def _session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    adapter = HTTPAdapter(max_retries=retry, pool_maxsize=FETCH_WORKERS * 2)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update(HEADERS)
    return session


SESSION = _session()


# ---------------------------------------------------------------------------
# URL utilities
# ---------------------------------------------------------------------------

def normalize_url(url: str) -> str:
    """Ensure a URL has an HTTP/HTTPS scheme and no trailing slash."""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url.rstrip("/")


def site_key(url: str) -> str:
    """Host without port and without a leading 'www.'."""
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def is_same_domain(base_url: str, target_url: str) -> bool:
    """True when both URLs are on the same site (www. and non-www. match)."""
    return site_key(base_url) == site_key(target_url) != ""


def canonical_url(url: str) -> str:
    """Canonical form used for de-duplication and for matching LLM output.

    Lower-cases scheme and host, drops 'www.', the fragment, the query string
    and any trailing slash, so that https://www.x.com/About/ and
    http://x.com/About map to the same key.
    """
    parsed = urlparse(url.strip())
    path = parsed.path.rstrip("/") or ""
    return urlunparse(("https", site_key(url), path, "", "", ""))


# ---------------------------------------------------------------------------
# Fetching and parsing
# ---------------------------------------------------------------------------

@dataclass
class Page:
    url: str
    title: str = ""
    text: str = ""
    links: list[str] = field(default_factory=list)
    error: str = ""

    @property
    def ok(self) -> bool:
        return not self.error

    def content(self, max_chars: int = MAX_PAGE_CHARS) -> str:
        return (self.title + "\n\n" + self.text)[:max_chars] if self.ok else ""


def fetch_html(url: str) -> str:
    response = SESSION.get(url, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "text/html")
    if "html" not in content_type:
        raise ValueError(f"not an HTML page ({content_type})")
    return response.text


def extract_text(soup: BeautifulSoup) -> tuple[str, str]:
    title = soup.title.get_text(strip=True) if soup.title else "No title found"
    body = soup.body
    if body is None:
        return title, ""
    for tag in body(NOISE_TAGS):
        tag.decompose()
    lines = (line.strip() for line in body.get_text(separator="\n").splitlines())
    seen: set[str] = set()
    kept = []
    for line in lines:
        # Drop empty lines and repeated boilerplate lines (menus, cookie text).
        if line and line not in seen:
            seen.add(line)
            kept.append(line)
    return title, "\n".join(kept)


def extract_links(soup: BeautifulSoup, base_url: str) -> list[str]:
    """Absolute, same-site, de-duplicated HTML links found on a page."""
    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(base_url + "/", href)
        parsed = urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue
        if not is_same_domain(base_url, absolute):
            continue
        if parsed.path.lower().endswith(SKIP_EXTENSIONS):
            continue
        clean = absolute.split("#")[0].rstrip("/")
        key = canonical_url(clean)
        if key in seen or key == canonical_url(base_url):
            continue
        seen.add(key)
        links.append(clean)
    return links


def fetch_page(url: str) -> Page:
    """Fetch a page once and return its title, readable text and links."""
    try:
        html = fetch_html(url)
    except Exception as error:  # network errors, HTTP errors, non-HTML
        return Page(url=url, error=str(error))
    soup = BeautifulSoup(html, "html.parser")
    links = extract_links(soup, url)  # before extract_text removes nav/footer
    title, text = extract_text(soup)
    return Page(url=url, title=title, text=text, links=links)


def fetch_pages(urls: list[str], workers: int = FETCH_WORKERS) -> list[Page]:
    """Fetch several pages concurrently, keeping the input order."""
    if workers <= 1 or len(urls) <= 1:
        return [fetch_page(url) for url in urls]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fetch_page, urls))


# Backwards-compatible helpers used by the original CLI.

def fetch_website_contents(url: str, max_chars: int = MAX_PAGE_CHARS) -> str:
    return fetch_page(url).content(max_chars)


def fetch_website_links(url: str) -> list[str]:
    return fetch_page(url).links
