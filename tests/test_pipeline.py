import pytest

import researcher
import scraper
from app import create_filename
from grounding import check_grounding
from models import CompanyResearch, PageContent

SITE = {
    "https://acme.com": "<html><title>Acme</title><body><p>Founded in 2019.</p>"
                        "<a href='/about'>a</a><a href='/careers'>c</a><a href='/privacy'>p</a>"
                        "</body></html>",
    "https://acme.com/about": "<html><title>About</title><body><p>We have 120 staff.</p></body></html>",
    "https://acme.com/careers": "<html><title>Careers</title><body><p>Join us.</p></body></html>",
}

QUIET = {"log": lambda message: None}


@pytest.fixture
def fake_site(monkeypatch):
    def fetch_html(url):
        if url not in SITE:
            raise ValueError("404")
        return SITE[url]
    monkeypatch.setattr(scraper, "fetch_html", fetch_html)


def test_research_company_end_to_end(fake_site):
    def selector(name, site, links):
        return [{"type": "about", "url": "https://acme.com/about"},
                {"type": "invented", "url": "https://acme.com/investors"}]
    research = researcher.research_company("Acme", "https://acme.com", selector=selector, **QUIET)
    assert research.discovered_links == 3
    assert [link.url for link in research.relevant_links] == ["https://acme.com/about"]
    assert research.source_urls == ["https://acme.com", "https://acme.com/about"]
    context = research.build_context()
    assert "120 staff" in context and "Founded in 2019" in context
    assert set(research.timings) == {"homepage_s", "selection_s", "pages_s", "total_s"}


def test_research_uses_fallback_when_llm_fails(fake_site):
    research = researcher.research_company("Acme", "https://acme.com",
                                           selector=lambda *a: [], **QUIET)
    assert {link.url for link in research.relevant_links} == {
        "https://acme.com/about", "https://acme.com/careers"}


def test_research_raises_when_homepage_fails(fake_site):
    with pytest.raises(RuntimeError):
        researcher.research_company("X", "https://nothing.example",
                                    selector=lambda *a: [], **QUIET)


def test_context_limit(fake_site, monkeypatch):
    monkeypatch.setattr(researcher, "MAX_CONTEXT_CHARS", 30)
    research = researcher.research_company("Acme", "https://acme.com",
                                           selector=lambda *a: [], **QUIET)
    total = len(research.homepage.content) + sum(len(p.content) for p in research.pages)
    assert total <= max(30, len(research.homepage.content))


def test_build_context_marks_sources():
    research = CompanyResearch("A", "https://a.com", PageContent("https://a.com", "home"),
                               pages=[PageContent("https://a.com/about", "about")])
    context = research.build_context()
    assert "=== SOURCE: https://a.com (homepage) ===" in context
    assert "=== SOURCE: https://a.com/about ===" in context


@pytest.mark.parametrize("name, expected", [
    ("Acme Robotics", "acme_robotics_company_profile.md"),
    ("  Acme & Co.  ", "acme__co_company_profile.md"),
    ("!!!", "company_company_profile.md"),
])
def test_create_filename(name, expected):
    assert create_filename(name) == expected


def test_grounding_flags_unsupported_urls_and_numbers():
    context = "Acme was founded in 2019 and has 1,200 customers. https://acme.com/about"
    profile = ("Founded in 2019 with 1200 customers and 45 offices. "
               "Source: https://acme.com/about/ and https://acme.com/investors.")
    report = check_grounding(profile, context, ["https://acme.com", "https://acme.com/about"])
    assert (report.cited_urls, report.grounded_urls) == (2, 1)
    assert (report.numbers, report.grounded_numbers) == (3, 2)
    assert "45" in report.ungrounded
    assert report.url_precision == 0.5


def test_grounding_empty_profile():
    report = check_grounding("", "ctx", [])
    assert report.url_precision == 1.0 and report.number_precision == 1.0
