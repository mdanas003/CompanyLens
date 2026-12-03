from bs4 import BeautifulSoup

import scraper
from scraper import extract_links, extract_text, fetch_page, fetch_pages

HTML = """
<html><head><title>Acme Robotics</title><style>.x{}</style></head>
<body>
  <nav><a href="/about">About</a><a href="/careers/">Careers</a></nav>
  <h1>Robots for warehouses</h1>
  <p>Acme builds picking robots.</p>
  <p>Acme builds picking robots.</p>
  <script>var tracking = 1;</script>
  <a href="https://www.acme.com/products">Products</a>
  <a href="https://acme.com/about#team">About again</a>
  <a href="https://twitter.com/acme">Twitter</a>
  <a href="mailto:hi@acme.com">Mail</a>
  <a href="/brochure.pdf">PDF</a>
  <a href="javascript:void(0)">JS</a>
  <a href="#top">Top</a>
  <a href="/">Home</a>
  <footer>Copyright 2026 <a href="/privacy">Privacy</a></footer>
</body></html>
"""

BASE = "https://acme.com"


def soup():
    return BeautifulSoup(HTML, "html.parser")


def test_extract_links_same_site_dedup_and_filters():
    assert extract_links(soup(), BASE) == [
        "https://acme.com/about",
        "https://acme.com/careers",
        "https://www.acme.com/products",
        "https://acme.com/privacy",
    ]


def test_extract_text_removes_noise_and_duplicates():
    title, text = extract_text(soup())
    assert title == "Acme Robotics"
    assert "Robots for warehouses" in text
    assert text.count("Acme builds picking robots.") == 1
    assert "tracking" not in text
    assert "Copyright" not in text  # footer removed


def test_extract_text_without_body():
    title, _ = extract_text(BeautifulSoup("<title>T</title>", "html.parser"))
    assert title == "T"


def test_fetch_page_ok(monkeypatch):
    monkeypatch.setattr(scraper, "fetch_html", lambda url: HTML)
    page = fetch_page(BASE)
    assert page.ok and page.title == "Acme Robotics"
    assert len(page.links) == 4
    assert page.content(20) == page.content()[:20]


def test_fetch_page_error_is_captured(monkeypatch):
    def boom(url):
        raise ValueError("not an HTML page (application/pdf)")
    monkeypatch.setattr(scraper, "fetch_html", boom)
    page = fetch_page(BASE)
    assert not page.ok and page.content() == "" and "HTML" in page.error


def test_fetch_pages_keeps_order_concurrently(monkeypatch):
    monkeypatch.setattr(scraper, "fetch_html",
                        lambda url: f"<html><title>{url}</title><body>x</body></html>")
    urls = [f"https://acme.com/p{i}" for i in range(10)]
    assert [page.title for page in fetch_pages(urls, workers=4)] == urls


def test_fetch_pages_sequential(monkeypatch):
    monkeypatch.setattr(scraper, "fetch_html",
                        lambda url: "<html><title>t</title><body>x</body></html>")
    assert len(fetch_pages(["https://a.com/1", "https://a.com/2"], workers=1)) == 2


def test_backwards_compatible_helpers(monkeypatch):
    monkeypatch.setattr(scraper, "fetch_html", lambda url: HTML)
    assert scraper.fetch_website_contents(BASE).startswith("Acme Robotics")
    assert len(scraper.fetch_website_links(BASE)) == 4
