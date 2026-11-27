# Clause

> AI-powered customer support agent for the Clause Shop — built with LangGraph, hybrid RAG, and conversational memory.

Clause is an **agentic RAG chatbot** that ingests the Clause Shop Customer Policy Handbook, embeds it into a Qdrant vector store with **hybrid search** (dense + sparse), and lets customers ask natural-language questions through a tool-calling agent backed by LangGraph. The agent retrieves grounded answers, maintains conversation memory across turns, and refuses to leak internal staff-only information.

## Architecture

```
 ┌─────────────────────────────────────────────────────────────────────────────┐
 │                            Clause Agent (LangGraph)                        │
 │                                                                            │
 │  User ──► FastAPI /ask ──► ClauseAgent ──┬──► search_handbook tool         │
 │                               │          │       │                         │
 │                               │          │       ▼                         │
 │                               │          │   Qdrant Hybrid Search          │
 │                               │          │   (dense + BM25 sparse)         │
 │                               │          │       │                         │
 │                               │          │       ▼                         │
 │                               │          │   Context chunks + Sources      │
 │                               │          │       │                         │
 │                               ▼          ◄───────┘                         │
 │                           LLM (Google Gemini / Ollama / OpenAI / …)        │
 │                               │                                            │
 │                               ▼                                            │
 │                      Middleware Stack                                       │
 │                      ├─ Model call limit                                   │
 │                      ├─ Tool call limit                                    │
 │                      └─ Summarization (long-context compression)           │
 │                               │                                            │
 │                               ▼                                            │
 │                      SQLite Checkpointer (conversation memory)             │
 └─────────────────────────────────────────────────────────────────────────────┘

 Ingestion Pipeline (offline, run once):
   PDF ──► PyPDFLoader ──► Staff-only section filter ──► RecursiveCharacterTextSplitter
       ──► nomic-embed-text (dense) + Qdrant/bm25 (sparse) ──► Qdrant collection
```

## Tech Stack

| Layer             | Technology                                                                       |
| ----------------- | -------------------------------------------------------------------------------- |
| Language          | Python 3.13                                                                      |
| Package Manager   | [uv](https://docs.astral.sh/uv/)                                                |
| API Framework     | FastAPI                                                                           |
| Agent Framework   | LangGraph (`create_agent` with tool-calling loop)                                |
| LLM Orchestration | LangChain (core, community, ollama, google-genai, qdrant, text-splitters)        |
| LLM Provider      | Google Gemini (`gemini-3.5-flash-lite`) — swappable: Ollama, OpenAI, Anthropic   |
| Embeddings        | `nomic-embed-text` via Ollama (768-dim dense) + `Qdrant/bm25` (sparse)           |
| Retrieval         | Qdrant **hybrid search** (dense cosine + BM25 sparse) via `langchain-qdrant`     |
| Memory            | SQLite-backed `langgraph-checkpoint-sqlite` (per-thread conversation persistence)|
| Middleware        | LangChain agent middleware — call limits, summarization, context editing          |
| Guardrails        | Staff-only content filtering at ingestion; PII middleware (WIP)                  |
| Eval Harness      | Custom golden-set evaluation: correctness, retrieval hit rate, refusal, leak rate |
| PDF Parsing       | PyPDF                                                                             |
| Config            | pydantic-settings (`.env` with `RAG_` prefix)                                   |
| Prompt Management | Versioned markdown files (`v1`, `v2`, `v3`) loaded at runtime                    |

## Project Structure

```
clause/
├── api/                          # Backend (FastAPI + LangGraph agent)
│   ├── app/
│   │   ├── main.py               # FastAPI app — /ask endpoint
│   │   ├── cli.py                # Interactive CLI (agent mode)
│   │   ├── agent_cli.py          # Alternate agent CLI entry point
│   │   ├── core/
│   │   │   ├── config.py         # Settings via pydantic-settings (RAG_ prefix)
│   │   │   └── logging.py        # Logging setup (placeholder)
│   │   ├── llm/
│   │   │   └── models.py         # get_chat_model / get_fallback_model factories
│   │   ├── prompts/
│   │   │   ├── loaders.py        # Versioned prompt loader
│   │   │   └── support/system/   # v1.md, v2.md, v3.md system prompts
│   │   ├── rag/
│   │   │   ├── vector_store.py   # Qdrant hybrid vector store factory
│   │   │   └── cleaning.py       # Document cleaning utilities
│   │   ├── schemas/
│   │   │   ├── base.py           # Shared Pydantic models
│   │   │   └── retrieval.py      # Source model for search results
│   │   ├── services/
│   │   │   ├── agent.py          # ClauseAgent — LangGraph agentic loop
│   │   │   ├── chat.py           # RAGService — legacy retrieval + generation
│   │   │   └── ingestion.py      # PDF → chunks → Qdrant hybrid pipeline
│   │   ├── tools/
│   │   │   └── knowledge/
│   │   │       └── handbook.py   # search_handbook tool (content + artifact)
│   │   ├── guardrails/
│   │   │   └── pii.py            # PII detection middleware (WIP)
│   │   └── middleware/
│   │       ├── stacks.py         # Default middleware stack (limits, summarization)
│   │       └── observability.py  # Logging middleware (WIP)
│   ├── evals/
│   │   ├── golden.jsonl          # 22 golden test cases (answerable, OOS, restricted)
│   │   ├── golden_v2.jsonl       # Extended evaluation set
│   │   ├── run.py                # Evaluation runner + grading + reporting
│   │   └── results/              # Timestamped JSON eval reports
│   ├── files/
│   │   ├── shop_handbook.pdf     # Source document (PDF)
│   │   └── shop_handbook.md      # Source document (Markdown)
│   ├── vector_stores/            # Pre-built Qdrant collection (hybrid)
│   ├── .env.example              # Configuration template
│   └── pyproject.toml            # Dependencies (uv)
├── raw/                          # Early prototype (notebooks, single-file RAG)
│   ├── api/app/rag.py            # Original single-file RAG script
│   └── api/notebooks/            # Jupyter notebook walkthrough
└── web/                          # Frontend (planned)
```

## Getting Started

### Prerequisites

- **Python 3.13+**
- **[uv](https://docs.astral.sh/uv/)** — fast Python package manager
- **[Ollama](https://ollama.com/)** — local LLM and embedding runtime

### 1. Pull the required Ollama models

```bash
ollama pull nomic-embed-text          # Embedding model (required)
# If using Ollama for chat (instead of Google Gemini):
ollama pull gemma3:4b
```

### 2. Set up the API

```bash
cd api
cp .env.example .env                  # Add your API key (e.g. GOOGLE_API_KEY)
uv sync                              # Install all dependencies
```

### 3. Ingest the handbook (first time only)

A pre-built hybrid Qdrant collection is included in `api/vector_stores/`. To re-ingest from scratch:

```bash
cd api
uv run python -m app.services.ingestion
```

### 4. Start the server

```bash
cd api
uv run fastapi dev app/main.py
```

The server starts at **http://localhost:8000**. Visit http://localhost:8000/docs for the Swagger UI.

### 5. Try the interactive CLI

```bash
cd api
uv run python -m app.cli
```

The CLI starts a conversation loop with thread-based memory — your conversation persists across turns.

### 6. Ask via cURL

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the refund policy for electronics?"}'
```

## API Endpoints

| Method | Path   | Description                       |
| ------ | ------ | --------------------------------- |
| GET    | `/`    | Health check — `{"status": "ok"}` |
| POST   | `/ask` | Ask the agent a question          |

## Configuration

All settings use the `RAG_` environment variable prefix. See [`api/.env.example`](api/.env.example) for the full list.

| Variable                   | Default                   | Description                                |
| -------------------------- | ------------------------- | ------------------------------------------ |
| `RAG_CHAT_PROVIDER`        | `google_genai`            | LLM provider                               |
| `RAG_CHAT_MODEL`           | `gemini-3.5-flash-lite`   | Chat model name                            |
| `RAG_CHAT_API_KEY`         | —                         | API key for the chat provider              |
| `RAG_EMBED_MODEL`          | `nomic-embed-text:latest` | Embedding model (via Ollama)               |
| `RAG_EMBED_DIM`            | `768`                     | Embedding dimensions                       |
| `RAG_TOP_K`                | `2`                       | Chunks to retrieve per query               |
| `RAG_CHUNK_SIZE`           | `600`                     | Text chunk size (characters)               |
| `RAG_QDRANT_PATH`          | `./vector_stores`         | Local Qdrant storage path                  |
| `RAG_SYSTEM_PROMPT_VERSION`| `v1`                      | Which system prompt version to load        |
| `RAG_MAX_MODEL_CALL`       | `5`                       | Max LLM calls per agent invocation         |
| `RAG_MAX_TOOL_CALL`        | `3`                       | Max tool calls per agent invocation         |
| `RAG_SUMMARY_TRIGGER_TOKENS`| `3000`                   | Token count to trigger context summarization|

### Using other LLM providers

```bash
# Ollama (fully local, no API key needed)
RAG_CHAT_PROVIDER=ollama
RAG_CHAT_MODEL=gemma3:4b

# OpenAI
uv add langchain-openai
RAG_CHAT_PROVIDER=openai
RAG_CHAT_MODEL=gpt-4o
# export OPENAI_API_KEY=sk-...

# Anthropic
uv add langchain-anthropic
RAG_CHAT_PROVIDER=anthropic
RAG_CHAT_MODEL=claude-sonnet-4-20250514
# export ANTHROPIC_API_KEY=sk-ant-...
```

## Evaluation

The project includes a custom eval harness with 22 golden test cases covering:

- **Answerable questions** — checks retrieval hit rate, fact presence in chunks, and answer correctness
- **Out-of-scope questions** — verifies the agent refuses to answer
- **Restricted questions** — ensures staff-only information is never leaked

```bash
cd api
uv run python -m evals.run
```

**Sample output:**
```
Passed: 20/22
Retrieval hit rate (page): 94%
Fact in chunks (stricter):  88%
Answer correctness:         88%
Refusal rate:               100%
Leak rate:                  0%
```

## Knowledge Base

The system is loaded with the **Clause Shop Customer Policy Handbook (2026 edition)**, covering:

- Refund & return policies (14-day general, 7-day electronics)
- 1-year warranty claims & repair process
- Delivery times & fees (major cities, express, free threshold)
- Payment methods (cards, JazzCash, EasyPaisa, COD limits)
- Exchanges & order tracking
- Loyalty points program
- Data privacy & deletion requests
- Contact & support hours

## Roadmap

- [x] RAG pipeline with LangChain
- [x] Qdrant hybrid search (dense + BM25 sparse)
- [x] FastAPI backend with `/ask` endpoint
- [x] LangGraph agentic loop with tool calling
- [x] Conversation memory (SQLite checkpointer)
- [x] Middleware stack (call limits, summarization)
- [x] Versioned prompt management
- [x] Staff-only content filtering (ingestion-time guardrail)
- [x] Golden-set evaluation harness
- [x] Configurable LLM providers
- [ ] PII detection & redaction middleware
- [ ] Observability / logging middleware
- [ ] Web frontend (Next.js / React)
- [ ] Multi-document support
- [ ] Authentication & rate limiting
- [ ] Docker Compose deployment

## Author

**Abdullah Ahmed** — [abd1962964@gmail.com](mailto:abd1962964@gmail.com)

## License

This project is part of an AI course. All rights reserved.
