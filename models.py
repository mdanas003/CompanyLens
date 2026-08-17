from dataclasses import dataclass, field
from typing import List

@dataclass
class RelevantLink:
    """
    A website link selected by the LLM as relevant
    to company research.
    """
    link_type: str
    url: str
    reason: str = "" 

class PageContent:
    """
    Content scraped from a single webpage.
    """

    url: str
    content: str

@dataclass
class CompanyResearch:
    """
    Complete research collected from a company's website.
    """

    company_name: str
    website: str
    homepage: PageContent
    relevant_links: List[RelevantLink] = field(
        default_factory=list
    )
    pages: List[PageContent] = field(
        default_factory=list
    )


    def build_context(self) -> str:
        """
        Combine all collected website information
        into one context for the synthesis LLM.
        """

        sections = []

        sections.append(
            f"COMPANY: {self.company_name}"
        )

        sections.append(
            f"PRIMARY WEBSITE: {self.website}"
        )

        sections.append(
            "\n=== HOMEPAGE ===\n"
            + self.homepage.content
        )

        for page in self.pages:

            sections.append(
                f"\n=== SOURCE: {page.url} ===\n"
                + page.content
            )

        return "\n".join(sections)








































