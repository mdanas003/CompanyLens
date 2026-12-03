from dataclasses import dataclass, field
from typing import List


@dataclass
class RelevantLink:
    """A website link selected as relevant to company research."""

    link_type: str
    url: str
    reason: str = ""
    selected_by: str = "llm"  # "llm" or "heuristic"


@dataclass
class PageContent:
    """Content scraped from a single webpage."""

    url: str
    content: str


@dataclass
class CompanyResearch:
    """Complete research collected from a company's website."""

    company_name: str
    website: str
    homepage: PageContent
    relevant_links: List[RelevantLink] = field(default_factory=list)
    pages: List[PageContent] = field(default_factory=list)
    discovered_links: int = 0
    timings: dict = field(default_factory=dict)

    @property
    def source_urls(self) -> List[str]:
        return [self.homepage.url] + [page.url for page in self.pages]

    def build_context(self) -> str:
        """Combine all collected website information into one context."""
        sections = [
            f"COMPANY: {self.company_name}",
            f"PRIMARY WEBSITE: {self.website}",
            f"\n=== SOURCE: {self.homepage.url} (homepage) ===\n{self.homepage.content}",
        ]
        for page in self.pages:
            sections.append(f"\n=== SOURCE: {page.url} ===\n{page.content}")
        return "\n".join(sections)
