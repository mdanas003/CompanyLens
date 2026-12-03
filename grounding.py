"""Checks that a generated profile stays grounded in the scraped research.

* Citation check: every URL the profile cites must be one of the scraped sources.
* Number check: every number in the profile (years, counts, money, percentages)
  must appear somewhere in the research context.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from scraper import canonical_url

URL_RE = re.compile(r"https?://[^\s)\]>\"'`]+")
NUMBER_RE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?(?![\w])")


@dataclass
class GroundingReport:
    cited_urls: int = 0
    grounded_urls: int = 0
    numbers: int = 0
    grounded_numbers: int = 0
    ungrounded: list[str] = field(default_factory=list)

    @property
    def url_precision(self) -> float:
        return self.grounded_urls / self.cited_urls if self.cited_urls else 1.0

    @property
    def number_precision(self) -> float:
        return self.grounded_numbers / self.numbers if self.numbers else 1.0


def _norm_number(text: str) -> str:
    return text.replace(",", "")


def check_grounding(profile: str, context: str, sources: list[str]) -> GroundingReport:
    report = GroundingReport()
    source_keys = {canonical_url(url) for url in sources}
    for url in set(match.rstrip(".,;:") for match in URL_RE.findall(profile)):
        report.cited_urls += 1
        if canonical_url(url) in source_keys:
            report.grounded_urls += 1
        else:
            report.ungrounded.append(url)

    context_numbers = {_norm_number(n) for n in NUMBER_RE.findall(context)}
    # Numbers inside URLs are checked by the citation check, not here.
    profile_text = URL_RE.sub(" ", profile)
    for number in set(NUMBER_RE.findall(profile_text)):
        value = _norm_number(number)
        if len(value) < 2:  # list markers, "1 product" etc. are too noisy
            continue
        report.numbers += 1
        if value in context_numbers:
            report.grounded_numbers += 1
        else:
            report.ungrounded.append(number)
    return report
