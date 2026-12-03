import os 
from dotenv import load_dotenv
load_dotenv(override=True)
# ---------------------------------------------------------
# Ollama configuration
# ---------------------------------------------------------
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434/v1"
)

LLM_MODEL = os.getenv(
    "LLM_MODEL",
    "llama3.2"
)

# ---------------------------------------------------------
# Scraping configuration
# ---------------------------------------------------------

REQUEST_TIMEOUT = int(
    os.getenv(
        "REQUEST_TIMEOUT",
        "15"
    )
)

MAX_PAGE_CHARS = int(
    os.getenv(
        "MAX_PAGE_CHARS",
        "2000"
    )
)

MAX_RELEVANT_PAGES = int(
    os.getenv(
        "MAX_RELEVANT_PAGES",
        "8"
    )
)

MAX_CONTEXT_CHARS = int(
    os.getenv(
        "MAX_CONTEXT_CHARS",
        "18000"
    )
)


FETCH_WORKERS = int(
    os.getenv(
        "FETCH_WORKERS",
        "6"
    )
)


FORCE_IPV4 = os.getenv(
    "FORCE_IPV4",
    "1"
) == "1"


# ---------------------------------------------------------
# Output configuration
# ---------------------------------------------------------

OUTPUT_DIRECTORY = os.getenv(
    "OUTPUT_DIRECTORY",
    "output"
)
