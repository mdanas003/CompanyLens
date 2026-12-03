import pytest

from scraper import canonical_url, is_same_domain, normalize_url, site_key


@pytest.mark.parametrize("raw, expected", [
    ("example.com", "https://example.com"),
    ("  example.com/  ", "https://example.com"),
    ("http://example.com/", "http://example.com"),
    ("https://example.com/about/", "https://example.com/about"),
])
def test_normalize_url(raw, expected):
    assert normalize_url(raw) == expected


@pytest.mark.parametrize("url, key", [
    ("https://www.Example.com/x", "example.com"),
    ("http://example.com:8080/", "example.com"),
    ("https://blog.example.com", "blog.example.com"),
    ("not a url", ""),
])
def test_site_key(url, key):
    assert site_key(url) == key


@pytest.mark.parametrize("a, b, same", [
    ("https://example.com", "https://www.example.com/about", True),
    ("https://EXAMPLE.com", "http://example.com/x", True),
    ("https://example.com", "https://blog.example.com", False),
    ("https://example.com", "https://example.org", False),
    ("https://example.com", "https://evil-example.com", False),
    ("", "", False),
])
def test_is_same_domain(a, b, same):
    assert is_same_domain(a, b) is same


@pytest.mark.parametrize("a, b", [
    ("https://www.example.com/About/", "http://example.com/About"),
    ("https://example.com/careers?ref=nav", "https://example.com/careers"),
    ("https://example.com/team#top", "https://example.com/team/"),
    ("https://example.com/", "https://example.com"),
])
def test_canonical_url_equal(a, b):
    assert canonical_url(a) == canonical_url(b)


def test_canonical_url_keeps_depth():
    assert canonical_url("https://x.com/a/b") != canonical_url("https://x.com/a")
