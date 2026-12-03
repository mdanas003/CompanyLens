import json

import pytest

from llm import parse_links_json, select_relevant_links

GOOD = {"links": [{"type": "about page", "url": "https://a.com/about", "reason": "r"}]}


@pytest.mark.parametrize("text", [
    json.dumps(GOOD),
    "Here you go:\n" + json.dumps(GOOD) + "\nHope this helps",
    "```json\n" + json.dumps(GOOD) + "\n```",
    json.dumps(GOOD["links"]),
])
def test_parse_links_json_accepts_variants(text):
    assert parse_links_json(text) == GOOD["links"]


@pytest.mark.parametrize("text", [None, "", "no json here", '{"links": "x"}', "{broken"])
def test_parse_links_json_rejects(text):
    assert parse_links_json(text) is None


def test_select_returns_empty_for_no_links():
    assert select_relevant_links("A", "https://a.com", [], chat=lambda *a, **k: 1 / 0) == []


def test_select_retries_once_after_bad_json():
    answers = iter(["sorry, I cannot", json.dumps(GOOD)])
    calls = []

    def chat(messages, **kwargs):
        calls.append(list(messages))
        assert kwargs["temperature"] == 0
        return next(answers)

    result = select_relevant_links("A", "https://a.com", ["https://a.com/about"], chat=chat)
    assert result == GOOD["links"]
    assert len(calls) == 2
    assert "not valid JSON" in calls[1][-1]["content"]


def test_select_gives_up_after_retries():
    result = select_relevant_links("A", "https://a.com", ["https://a.com/x"],
                                   chat=lambda *a, **k: "nope", retries=2)
    assert result == []


def test_prompt_contains_all_links():
    seen = {}

    def chat(messages, **kwargs):
        seen["prompt"] = messages[1]["content"]
        return json.dumps(GOOD)

    links = [f"https://a.com/p{i}" for i in range(5)]
    select_relevant_links("Acme", "https://a.com", links, chat=chat)
    assert all(link in seen["prompt"] for link in links)
    assert "Acme" in seen["prompt"]
