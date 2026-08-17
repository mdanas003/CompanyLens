import json
from typing import Any

from openai import OpenAI

from config import (
    LLM_MODEL,
    OLLAMA_BASE_URL,
)
from prompts import (
    BROCHURE_SYSTEM_PROMPT,
    build_brochure_user_prompt,
    build_link_user_prompt,
    LINK_SYSTEM_PROMPT,
)


# ---------------------------------------------------------
# Ollama client
# ---------------------------------------------------------

ollama = OpenAI(
    base_url=OLLAMA_BASE_URL,
    api_key="ollama"
)


# ---------------------------------------------------------
# Link selection
# ---------------------------------------------------------

def select_relevant_links(
    company_name: str,
    website: str,
    links: list[str]
) -> list[dict[str, Any]]:
    """
    Ask Llama to select the most useful company pages.

    Returns structured JSON data.
    """

    if not links:
        return []

    user_prompt = build_link_user_prompt(
        company_name,
        website,
        links
    )

    print(
        f"Selecting relevant pages using {LLM_MODEL}..."
    )

    response = ollama.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": LINK_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        response_format={
            "type": "json_object"
        },
        temperature=0
    )

    result = (
        response
        .choices[0]
        .message
        .content
    )

    try:

        data = json.loads(
            result
        )

        return data.get(
            "links",
            []
        )

    except json.JSONDecodeError:

        print(
            "Llama returned invalid JSON."
        )

        return []


# ---------------------------------------------------------
# Brochure generation
# ---------------------------------------------------------

def stream_brochure(
    company_name: str,
    website: str,
    research_context: str
) -> str:
    """
    Generate the final CompanyLens profile
    using streaming output.
    """

    user_prompt = build_brochure_user_prompt(
        company_name,
        website,
        research_context
    )

    print(
        f"\nGenerating company profile using {LLM_MODEL}...\n"
    )

    stream = ollama.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {
                "role": "system",
                "content": BROCHURE_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        temperature=0.2,
        stream=True
    )

    response_text = ""

    for chunk in stream:

        content = (
            chunk
            .choices[0]
            .delta
            .content
        )

        if content:

            print(
                content,
                end="",
                flush=True
            )

            response_text += content

    print("\n")

    return response_text