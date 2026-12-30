# 🌾 Hybrid RAG GenAI Chatbot

**Webpage ingestion · Vector search · Keyword search · Knowledge graph · AI-powered Q&A**

A Streamlit application that converts public HTML webpages into Markdown, builds retrieval indexes, and answers questions using retrieved source evidence.

[Overview](#overview) · [Architecture](#architecture) · [Installation](#installation) · [Usage](#usage) · [Limitations](#limitations)

---

## Overview

The application integrates FAISS, BM25 and Neo4j in a single webpage. The default source is the [TNAU Paddy Schemes webpage](https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html).

### Key features

| Feature | Description |
|---|---|
| Web scraping | Extract public HTML using Requests and BeautifulSoup |
| Markdown | Preserve readable headings, links and tables; preview and download |
| FAISS | Semantic retrieval using OpenAI embeddings |
| BM25 | Keyword-based retrieval |
| RRF | Reciprocal rank-based combination of search results |
| Self-RAG | Optional simplified relevance grading |
| Corrective RAG | Optional evidence sufficiency check and one local retrieval retry |
| Neo4j | Project-scoped entity and relationship extraction |
| Chatbot | Evidence-grounded answers and optional retrieved-source display |

## Architecture

```mermaid
flowchart TD
    A[Public webpage URL] --> B[HTML extraction and cleaning]
    B --> C[Markdown file]
    C --> D[FAISS vector index]
    C --> E[BM25 keyword index]
    C --> F[Neo4j knowledge graph]
    Q[User question] --> D
    Q --> E
    Q --> F
    D --> G[Rank-based retrieval]
    E --> G
    G --> H[Optional Self-RAG and CRAG]
    H --> I[Combined evidence]
    F --> I
    I --> J[GPT-4o-mini]
    J --> K[Answer and sources]
```

## Project structure

```text
project/
├── app.py             # Streamlit interface and webpage extraction
├── rag_app.py         # FAISS, BM25, rank fusion and optional grading
├── graph_app.py       # Neo4j extraction, reload and retrieval
├── requirements.txt  # Python dependencies
├── README.md         # Project documentation
├── .env              # Create locally; never commit credentials
└── data/             # Generated automatically for Markdown files
```

## Technology stack

| Layer | Technology |
|---|---|
| User interface | Streamlit |
| HTML processing | Requests, BeautifulSoup, markdownify |
| Document processing | LangChain text splitters |
| Embeddings | OpenAI `text-embedding-3-small` |
| Chat and extraction | OpenAI `gpt-4o-mini`, temperature 0 |
| Vector and keyword retrieval | FAISS, rank-bm25 |
| Knowledge graph | Neo4j Python driver |
| Structured outputs | Pydantic |
| Configuration | python-dotenv, certifi |

## Installation

### 1. Prepare the environment (Windows / VS Code)

Back up existing project files and Neo4j graph data before proceeding. Open the project folder in VS Code and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Configure credentials

Create a `.env` file in the project root. The following values are placeholders; use your own credentials.

```dotenv
OPENAI_API_KEY=your_openai_api_key
NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password
NEO4J_DATABASE=neo4j
GRAPH_PROJECT=Hybrid_RAG_GenAI_Chatbot
```

Keep the database name `neo4j` unless another database has been created. `GRAPH_PROJECT` is a logical namespace, not a separate database. Do not commit `.env` to source control.

### 3. Launch the application

```powershell
streamlit run app.py
```

Open the local URL displayed by Streamlit (typically `http://localhost:8501`).

## Usage

### Step 1 — Scrape URL and generate Markdown

Enter a public HTTP/HTTPS webpage URL and select **Scrape & Generate Markdown**. The application validates the destination, downloads HTML, removes unnecessary elements and converts the main content and tables into Markdown.

- Select **Download Markdown** to save a copy.
- Expand **Preview Markdown** to see the first 12,000 characters.
- Files are saved as `data/webpage_<12-character URL hash>.md`.
- Loading a new document resets the session's indexes, graph readiness and chat history.

### Step 2 — Build or reload retrieval indexes

Select **Build FAISS + BM25** to index the full Markdown document in memory. Select the number of graph chunks (1–1,000; default 5), then select **Delete Project Graph & Reload** to extract facts and replace the configured project's graph.

> **Warning:** Graph reload deletes existing nodes tagged with the configured project and their attached relationships. Back up graph data first.

### Step 3 — Query using Hybrid RAG

Enable the desired retrieval options and enter a question in the chat input.

| Control | Default | Behavior |
|---|---|---|
| FAISS | On | Semantic search |
| BM25 | On | Keyword search |
| Neo4j | On | Graph search when graph is ready |
| RRF fusion | On | Reciprocal rank scoring with constant 60; off uses constant 0, still combining rankings |
| Self-RAG grading | Off | Filter chunks by model-graded relevance |
| Corrective RAG | Off | Check sufficiency and retry locally once if needed |
| Show sources | On | Display retrieved chunks and graph records |

Example questions (not verified answers):

- What agricultural schemes are described on the webpage?
- What eligibility criteria are mentioned?
- What benefits or subsidies are listed for farmers?

## Retrieval implementation

- Both backends split Markdown into 1,000-character chunks with 200-character overlap.
- FAISS and BM25 return up to four combined chunks by default.
- Neo4j extracts structured entities and relationships, then searches using up to ten model-generated keywords and returns up to 25 records.
- The answer model receives combined evidence truncated to 30,000 characters and is instructed to answer only from evidence, cite chunk IDs when available, and identify unknown information.
- When no evidence is retrieved, the application asks the user to build indexes or try another question.

## Knowledge graph design

```mermaid
flowchart LR
    A[Entity] -->|MENTIONED_IN| C[Chunk]
    A -->|RELATED_TO| B[Entity]
```

Entities and chunks carry the `project` property. Chunks also carry source and chunk identifiers. Relationships store extracted kinds and descriptions.

Graph extraction is staged before database replacement. Deletion and insertion occur in one managed transaction; failed transactions roll back. Legacy nodes without a matching project property are not deleted. Avoid cross-project relationships and never run an unrestricted graph deletion on a shared database.

## Troubleshooting

| Issue | Action |
|---|---|
| Missing credentials | Verify `.env` and restart the app |
| Redirect rejected | Enter the final public HTML URL |
| Unsupported content | Use an HTML page, not a PDF or login-protected page |
| No evidence found | Build the selected indexes and check retrieval toggles |
| Neo4j connection failure | Verify URI, username, password and database |
| Incomplete graph coverage | Increase the graph chunk count and reload, considering API cost |

## Limitations

- One public HTML webpage at a time; redirects, non-HTML content, private network destinations and pages over 2 MB are rejected. JavaScript-rendered content is not supported by the scraper.
- The URL fetcher is intended for local learning, not hardened public deployment; DNS re-resolution risk remains.
- FAISS and BM25 are session-memory indexes; Neo4j persists in the database.
- Graph searches are project-scoped, but the entity and relationship match is not strictly filtered by source ID; concurrent sessions sharing a project may interfere with each other.
- Self-RAG and CRAG are simplified implementations, not full research implementations.
- OpenAI API calls may incur charges. Extracted facts and generated answers can contain errors. Verify historical scheme amounts and eligibility against current official sources.
- Dependency versions are not pinned in the supplied requirements file.

---

*Documentation based on the supplied `app.py`, `rag_app.py`, `graph_app.py`, `requirements.txt` and original README. Runtime execution and external service connectivity have not been verified.*
