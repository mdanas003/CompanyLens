import pytest

from selection import guard_selection, heuristic_score, heuristic_select, is_junk

DISCOVERED = [
    "https://acme.com/about",
    "https://acme.com/careers",
    "https://acme.com/privacy-policy",
    "https://acme.com/login",
    "https://acme.com/products/picker",
    "https://acme.com/blog/2026/05/some-long-post",
    "https://acme.com/de",
    "https://acme.com/customers",
]


@pytest.mark.parametrize("url, junk", [
    ("https://acme.com/privacy-policy", True),
    ("https://acme.com/privacy", True),
    ("https://acme.com/legal/terms", True),
    ("https://acme.com/login", True),
    ("https://acme.com/cart", True),
    ("https://acme.com/de", True),
    ("https://acme.com/fr-fr", True),
    ("https://acme.com/about", False),
    ("https://acme.com/careers", False),
])
def test_is_junk(url, junk):
    assert is_junk(url) is junk


def test_heuristic_prefers_about_over_blog_post():
    assert heuristic_score("https://acme.com/about") > heuristic_score(
        "https://acme.com/blog/2026/05/some-long-post")
    assert heuristic_score("https://acme.com/") == 0
    assert heuristic_score("https://acme.com/login") == 0


def test_heuristic_select_order_and_limit():
    chosen = heuristic_select(DISCOVERED, 3)
    assert [c.url for c in chosen] == [
        "https://acme.com/about",
        "https://acme.com/careers",
        "https://acme.com/products/picker",
    ]
    assert all(c.selected_by == "heuristic" for c in chosen)


def test_guard_drops_invented_and_junk_urls():
    proposed = [
        {"type": "about", "url": "https://acme.com/about", "reason": "r"},
        {"type": "made up", "url": "https://acme.com/investors"},
        {"type": "login", "url": "https://acme.com/login"},
    ]
    chosen = guard_selection(proposed, DISCOVERED, 8)
    assert [c.url for c in chosen] == ["https://acme.com/about"]
    assert chosen[0].selected_by == "llm"


def test_guard_matches_canonical_variants():
    proposed = [{"url": "http://www.acme.com/careers/"}, {"url": "https://acme.com/about?x=1"}]
    chosen = guard_selection(proposed, DISCOVERED, 8)
    assert [c.url for c in chosen] == ["https://acme.com/careers", "https://acme.com/about"]


def test_guard_dedups_and_limits():
    proposed = [{"url": "https://acme.com/about"}] * 3 + [
        {"url": "https://acme.com/careers"}, {"url": "https://acme.com/customers"}]
    chosen = guard_selection(proposed, DISCOVERED, 2)
    assert [c.url for c in chosen] == ["https://acme.com/about", "https://acme.com/careers"]


def test_guard_ignores_malformed_items():
    proposed = ["https://acme.com/about", None, {"url": None}, {"no": "url"}]
    chosen = guard_selection(proposed, DISCOVERED, 3)
    assert chosen and all(c.selected_by == "heuristic" for c in chosen)


def test_guard_falls_back_when_llm_returns_nothing():
    chosen = guard_selection([], DISCOVERED, 2)
    assert [c.url for c in chosen] == ["https://acme.com/about", "https://acme.com/careers"]


def test_guard_without_fallback():
    assert guard_selection([], DISCOVERED, 2, fallback=False) == []
