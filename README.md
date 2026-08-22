# CompanyLens AI

CompanyLens AI is an LLM-powered company intelligence and brochure generation platform that researches a company's website, identifies relevant company pages, aggregates the collected information, and generates a structured company profile for prospective customers, investors, recruits, and business partners.

## Features

- Web scraping with Requests and BeautifulSoup
- HTML parsing and content extraction
- Internal website link discovery
- LLM-based selection of relevant company pages
- Structured JSON output
- Multi-stage LLM workflow
- Context aggregation from multiple pages
- Source-aware research context
- Company intelligence profile generation
- Streaming Markdown generation
- Local LLM inference with Llama 3.2
- Ollama's OpenAI-compatible API
- Automatic Markdown profile storage

## Architecture

```text
             Company Name + Website
                       |
                       v
               +---------------+
               | Website       |
               | Scraper       |
               +-------+-------+
                       |
                Homepage + Links
                       |
                       v
               +---------------+
               | Llama 3.2     |
               | Link Research |
               +-------+-------+
                       |
                Structured JSON
                       |
                       v
              Relevant Page URLs
                       |
                       v
               +---------------+
               | Website       |
               | Scraper       |
               +-------+-------+
                       |
                 Page Contents
                       |
                       v
              Context Aggregation
                       |
                       v
               +---------------+
               | Llama 3.2     |
               | Profile       |
               | Generation    |
               +-------+-------+
                       |
                   Streaming
                       |
                       v
              Company Intelligence
                    Profile
                       |
                       v
                Markdown File
```

## How It Works

CompanyLens uses a two-stage LLM workflow.

### Stage 1 — Relevant Page Selection

The website scraper discovers internal links from the company's website. These links are passed to Llama 3.2, which identifies the pages that are most useful for company research.

Typical pages include:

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
- Investors
- News

The model returns structured JSON containing the selected URLs, page type, and reasoning.

### Stage 2 — Company Profile Generation

The selected pages are scraped and combined with the homepage into a single research context.

The aggregated context is passed to a second Llama 3.2 call, which generates a professional Markdown company profile.

The generated profile can contain:

- Overview
- What the Company Does
- Products & Services
- Solutions
- Industries & Markets
- Customers & Use Cases
- Technology
- Leadership
- Company Culture
- Careers
- Key Takeaways
- Sources

The response is streamed to the terminal and saved as a Markdown file.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application |
| Requests | HTTP requests and website retrieval |
| BeautifulSoup | HTML parsing and content extraction |
| Ollama | Local LLM runtime |
| Llama 3.2 | Company research and profile generation |
| OpenAI Python SDK | OpenAI-compatible interface to Ollama |
| python-dotenv | Environment configuration |
| Markdown | Generated company profiles |

## Project Structure

```text
CompanyLens/
│
├── app.py
├── config.py
├── scraper.py
├── llm.py
├── prompts.py
├── researcher.py
├── models.py
│
├── output/
│   └── .gitkeep
│
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
└── README.md
```

## File Responsibilities

**`app.py`**  
Main application entry point. Handles user input, starts the research pipeline, generates the profile, and saves the result.

**`config.py`**  
Stores application configuration such as the Ollama endpoint, model name, scraping limits, context limits, and output directory.

**`scraper.py`**  
Handles HTTP requests, HTML parsing, text extraction, link discovery, URL normalization, same-domain validation, and duplicate removal.

**`llm.py`**  
Handles communication with Llama through Ollama, including structured JSON responses and streaming profile generation.

**`prompts.py`**  
Contains the system and user prompts used for link selection and company profile generation.

**`researcher.py`**  
Orchestrates the research pipeline: homepage scraping, link discovery, LLM-based page selection, selected-page scraping, and research aggregation.

**`models.py`**  
Defines the structured data models used throughout CompanyLens: `RelevantLink`, `PageContent`, and `CompanyResearch`.

## Installation

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd CompanyLens
```

### 2. Create a Virtual Environment

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## Ollama Setup

Install Ollama and download Llama 3.2:

```bash
ollama pull llama3.2
```

Start Ollama if it is not already running:

```bash
ollama serve
```

CompanyLens communicates with Ollama through:

```text
http://localhost:11434/v1
```

No paid OpenAI API key is required for the default configuration.

## Configuration

Create a `.env` file in the project root:

```env
OLLAMA_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2

REQUEST_TIMEOUT=15
MAX_PAGE_CHARS=2000
MAX_RELEVANT_PAGES=8
MAX_CONTEXT_CHARS=18000

OUTPUT_DIRECTORY=output
```

## Running the Application

```bash
python app.py
```

Example:

```text
==========================================
             CompanyLens AI
   Company Intelligence & Research
==========================================

Enter company name: NVIDIA
Enter company website: https://nvidia.com
```

CompanyLens will then:

1. Scrape the company homepage.
2. Discover internal website links.
3. Ask Llama 3.2 to select relevant pages.
4. Validate and scrape the selected pages.
5. Aggregate the collected research.
6. Ask Llama 3.2 to generate the company profile.
7. Stream the generated profile to the terminal.
8. Save the final profile as a Markdown file.

## Output

Generated profiles are stored in the `output/` directory:

```text
output/
└── nvidia_company_profile.md
```

## Example Workflow

```text
Company Website
      |
      v
HTML Retrieval
      |
      v
BeautifulSoup Parsing
      |
      v
Internal Link Discovery
      |
      v
Llama 3.2
"Which pages are relevant?"
      |
      v
Structured JSON
      |
      v
Selected Pages
      |
      v
Additional Web Scraping
      |
      v
Research Context
      |
      v
Llama 3.2
"Generate the company profile"
      |
      v
Streaming Markdown
      |
      v
company_profile.md
```

## Design Principles

### Local-First LLM

CompanyLens uses Ollama and Llama 3.2 as the default model, allowing the LLM workflow to run locally without requiring a paid model API.

### Multi-Stage LLM Workflow

Instead of asking one LLM call to perform everything, CompanyLens separates:

```text
Page Selection
      ↓
Web Research
      ↓
Context Aggregation
      ↓
Profile Synthesis
```

### Structured Outputs

The page-selection stage uses structured JSON so that the application can reliably process the LLM's decisions.

### Context Control

CompanyLens limits individual page content and the total research context to prevent unnecessarily large LLM inputs.

### Source Awareness

Each scraped page remains associated with its original URL, allowing the final research context to retain the source of the collected information.

### Separation of Responsibilities

The application separates website scraping, research orchestration, LLM communication, prompt management, and data modeling into independent modules.

## Future Extensions

- Web-based UI
- Company-to-company comparison
- Competitive intelligence
- Company scoring
- PDF brochure generation
- HTML export
- Improved handling of JavaScript-heavy websites
- Additional local LLM models
- Investor/customer/recruiter-specific research modes
- Persistent company research
- Historical company intelligence tracking

## Project Objective

CompanyLens demonstrates how conventional software engineering and LLM capabilities can be combined into an end-to-end company research system.

```text
Web Scraping
     +
LLM Reasoning
     +
Structured Outputs
     +
Context Aggregation
     +
LLM Synthesis
     +
Streaming
     =
Company Intelligence Platform
```

## License

This project is intended for educational, portfolio, and research purposes.
