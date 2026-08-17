# ---------------------------------------------------------
# Link selection prompt
# ---------------------------------------------------------

LINK_SYSTEM_PROMPT = """
You are a company research assistant.

You are given a list of links discovered on a company's website.

Your task is to identify the links that contain useful information
for building a professional company intelligence profile.

Prioritize pages such as:

- About
- Company
- Products
- Services
- Solutions
- Industries
- Technology
- Customers
- Case Studies
- Leadership
- Careers
- Jobs
- Investors
- News
- Press

Do NOT select:

- Privacy Policy
- Terms of Service
- Cookie Policy
- Login
- Sign Up
- Shopping Cart
- Checkout
- Search pages
- Language selectors
- Social media links
- Email links
- Duplicate pages

Return ONLY valid JSON.

Use exactly this structure:

{
    "links": [
        {
            "type": "about page",
            "url": "https://example.com/about",
            "reason": "Contains information about the company"
        }
    ]
}

The URLs must be full URLs.
"""


def build_link_user_prompt(
    company_name: str,
    website: str,
    links: list[str]
) -> str:

    links_text = "\n".join(
        links
    )

    return f"""
Company name:
{company_name}

Primary website:
{website}

Here are the links discovered on the website:

{links_text}

Select the most useful links for researching this company.

Return only the JSON object.
"""


# ---------------------------------------------------------
# Brochure generation prompt
# ---------------------------------------------------------

BROCHURE_SYSTEM_PROMPT = """
You are a professional company intelligence analyst.

Your task is to analyze research collected from a company's
website and create a professional company profile.

The profile is intended for:

- Prospective customers
- Investors
- Potential employees
- Business partners

Use ONLY information present in the supplied research.

Do not invent facts.

If a particular piece of information is unavailable,
do not make assumptions.

Write the result in Markdown.

Use the following structure when information is available:

# Company Name

## Overview

## What the Company Does

## Products & Services

## Solutions

## Industries & Markets

## Customers & Use Cases

## Technology

## Leadership

## Company Culture

## Careers

## Key Takeaways

## Sources

Keep the writing concise, factual and professional.

Where possible, associate claims with the source URL
provided in the research.
"""


def build_brochure_user_prompt(
    company_name: str,
    website: str,
    research_context: str
) -> str:

    return f"""
Company:
{company_name}

Website:
{website}

Below is the research collected from the company's website.

Use this research to create the final company intelligence
profile.

Do not use outside knowledge.

Do not invent information.

Research:

{research_context}
"""