import os

from config import OUTPUT_DIRECTORY
from researcher import research_company
from llm import stream_brochure
from scraper import normalize_url


def create_output_directory():
    """
    Create the output directory if it does not exist.
    """

    os.makedirs(
        OUTPUT_DIRECTORY,
        exist_ok=True
    )


def create_filename(
    company_name: str
) -> str:
    """
    Convert company name into a safe filename.
    """

    filename = (
        company_name
        .strip()
        .lower()
        .replace(" ", "_")
    )

    safe_characters = (
        "abcdefghijklmnopqrstuvwxyz"
        "0123456789_-"
    )

    filename = "".join(
        character
        for character in filename
        if character in safe_characters
    )

    return (
        filename
        + "_company_profile.md"
    )


def save_profile(
    company_name: str,
    profile: str
) -> str:
    """
    Save the generated profile as Markdown.
    """

    create_output_directory()

    filename = create_filename(
        company_name
    )

    filepath = os.path.join(
        OUTPUT_DIRECTORY,
        filename
    )

    with open(
        filepath,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(profile)

    return filepath


def main():

    print(
        "=========================================="
    )

    print(
        "             CompanyLens AI"
    )

    print(
        "   Company Intelligence & Research"
    )

    print(
        "=========================================="
    )

    company_name = input(
        "\nEnter company name: "
    ).strip()

    website = input(
        "Enter company website: "
    ).strip()

    if not company_name:
        print(
            "Company name cannot be empty."
        )
        return

    if not website:
        print(
            "Website cannot be empty."
        )
        return

    website = normalize_url(
        website
    )

    try:

        # -------------------------------------------------
        # Research
        # -------------------------------------------------

        research = research_company(
            company_name,
            website
        )

        # -------------------------------------------------
        # Build context
        # -------------------------------------------------

        context = research.build_context()

        print(
            f"\nResearch context collected: "
            f"{len(context):,} characters."
        )

        # -------------------------------------------------
        # Generate brochure
        # -------------------------------------------------

        profile = stream_brochure(
            company_name,
            website,
            context
        )

        # -------------------------------------------------
        # Save profile
        # -------------------------------------------------

        filepath = save_profile(
            company_name,
            profile
        )

        print(
            "=========================================="
        )

        print(
            f"Company profile saved to:\n{filepath}"
        )

        print(
            "=========================================="
        )

    except Exception as error:

        print(
            f"\nCompanyLens failed: {error}"
        )


if __name__ == "__main__":
    main()