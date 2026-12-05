# 🎧 Clause

<p align="center">
  <strong>AI-Powered Customer Support Agent → Agentic RAG with Hybrid Search, Orders MCP & Next.js UI</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white" alt="Python 3.13+">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/LangGraph-1.2+-blueviolet" alt="LangGraph">
  <img src="https://img.shields.io/badge/Qdrant-Hybrid_Search-DC382D" alt="Qdrant">
  <img src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white" alt="Next.js 16">
  <img src="https://img.shields.io/badge/License-All_Rights_Reserved-blue" alt="License">
</p>

<p align="center">
  A full-stack <strong>agentic RAG customer support application</strong> that ingests the Clause Shop Customer Policy Handbook into a Qdrant hybrid vector store (dense + BM25 sparse), connects to a PostgreSQL-backed Orders MCP server, and exposes an async <strong>LangGraph</strong> tool-calling agent behind FastAPI and a <strong>Next.js 16</strong> chat console — all running on swappable LLMs with zero vendor lock-in.
</p>

<p align="center">
  <a href="#-getting-started">Getting Started</a> ·
  <a href="#-api-endpoints">API</a> ·
  <a href="#-configuration">Configuration</a> ·
  <a href="#-evaluation">Evaluation</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-roadmap">Roadmap</a>
</p>

---

## ✨ Features

- 🤖 **Agentic RAG** — Async LangGraph tool-calling loop that decides when and what to search
- 🔍 **Hybrid Retrieval** — Dense embeddings (nomic-embed-text) + BM25 sparse search via Qdrant
- 🔌 **Orders MCP Integration** — FastMCP orders server backed by PostgreSQL (`get_orders`), wired into `ClauseAgent`
- 💬 **Conversation Memory** — Async SQLite-backed persistence (`AsyncSqliteSaver`) with per-thread history
- 🖥️ **Web Chat Console** — Next.js 16 + React 19 UI with pinned/recent threads, tool cards, source chips, voice dictation, offline queue, and light/dark theme
- 🛡️ **Guardrails** — Staff-only content filtered at ingestion; out-of-scope questions refused
- 🔄 **Swappable LLMs** — Google Gemini, Ollama, OpenAI, Anthropic — change with one env var
- 📊 **Eval Harness** — 22 golden test cases measuring correctness, retrieval, refusal, and leak rates
- 🧩 **Middleware Pipeline** — Model call limits, tool call limits, and long-context summarization
- 📝 **Versioned Prompts** — A/B test system prompts (`v1`–`v4`) without code changes

## 🏗️ Architecture

```
 ┌─────────────────────────────────────────────────────────────────────────┐
 │                        Clause Full-Stack Flow                           │
 │                                                                         │
 │  Browser (Next.js 16) ──► /api/chat ──► FastAPI /ask ──► ClauseAgent    │
 │                                                             │           │
 │                       ┌─────────────────────────────────────┴────────┐  │
 │                       ▼                                              ▼  │
 │               search_handbook tool                        get_orders MCP│
 │                       │                                              │  │
 │                       ▼                                              ▼  │
 │               Qdrant Hybrid Search                        FastMCP Server│
 │               (dense + BM25 sparse)                       (PostgreSQL)  │
 │                       │                                              │  │
 │                       └──────────────────► LLM ◄─────────────────────┘  │
 │                                             │                           │
 │                                             ▼                           │
 │                                    Middleware Pipeline                  │
 │                                    ├─ Model call limit                  │
 │                                    ├─ Tool call limit                   │
 │                                    └─ Summarization                     │
 │                                             │                           │
 │                                             ▼                           │
 │                                    AsyncSqliteSaver (memory.db)         │
 └─────────────────────────────────────────────────────────────────────────┘

 Ingestion Pipeline (offline, run once):
   PDF ──► PyPDFLoader ──► Staff-only filter ──► RecursiveCharacterTextSplitter
       ──► nomic-embed-text (dense) + Qdrant/bm25 (sparse) ──► Qdrant collection
```

## 🛠 Tech Stack

| Layer                       | Technology                                                            |
| --------------------------- | --------------------------------------------------------------------- |
| **Language**          | Python 3.13                                                           |
| **Package Manager**   | [uv](https://docs.astral.sh/uv/)                                       |
| **API Framework**     | FastAPI                                                               |
| **Agent Framework**   | LangGraph (`create_agent` with tool-calling loop)                   |
| **LLM Orchestration** | LangChain (core, community, ollama, google-genai, qdrant)             |
| **LLM Provider**      | Google Gemini (`gemini-3.5-flash-lite`) — swappable                |
| **Embeddings**        | `nomic-embed-text` via Ollama (768-dim) + `Qdrant/bm25` (sparse)  |
| **Retrieval**         | Qdrant hybrid search (dense cosine + BM25 sparse)                     |
| **Memory**            | `AsyncSqliteSaver` (`aiosqlite`) LangGraph checkpoint (per-thread)     |
| **Middleware**        | LangChain agent middleware — call limits, summarization              |
| **Guardrails**        | Staff-only content filtering at ingestion time                        |
| **Evaluation**        | Custom golden-set harness: correctness, retrieval, refusal, leak rate |
| **Config**            | pydantic-settings (`.env` with `CLAUSE_` prefix)                  |
| **Prompts**           | Versioned markdown files (`v1`–`v4`) loaded at runtime             |
| **MCP & Database**    | `FastMCP` + `langchain[mcp]` (`MCPAdapter`) + PostgreSQL (`psycopg`) |
| **Frontend**          | Next.js 16 (App Router), React 19, Tailwind CSS 4, Lucide icons       |

## 📁 Project Structure

```
clause/
├── api/                              # Backend (FastAPI + LangGraph agent)
│   ├── app/
│   │   ├── main.py                   # FastAPI app — async lifespan & /ask
│   │   ├── cli.py                    # Async interactive CLI (agent mode)
│   │   ├── core/
│   │   │   ├── config.py             # Settings via pydantic-settings
│   │   │   └── logging.py            # Logging setup
│   │   ├── llm/
│   │   │   └── models.py             # Chat model factory
│   │   ├── prompts/
│   │   │   ├── loaders.py            # Versioned prompt loader
│   │   │   └── support/system/       # v1.md, v2.md, v3.md, v4.md
│   │   ├── rag/
│   │   │   ├── vector_store.py       # Qdrant hybrid vector store
│   │   │   └── cleaning.py           # Document cleaning
│   │   ├── schemas/
│   │   │   ├── base.py               # Shared Pydantic base
│   │   │   ├── agent.py              # Request/response models
│   │   │   └── retrieval.py          # Source model
│   │   ├── services/
│   │   │   ├── agent.py              # ClauseAgent — async loop + MCP tools
│   │   │   ├── chat.py               # RAGService — legacy RAG
│   │   │   └── ingestion.py          # PDF → Qdrant pipeline
│   │   ├── tools/
│   │   │   ├── knowledge/
│   │   │   │   └── handbook.py       # search_handbook tool
│   │   │   └── mcp/
│   │   │       └── orders.py         # Orders MCPAdapter client
│   │   ├── guardrails/
│   │   │   └── pii.py                # PII detection (WIP)
│   │   └── middleware/
│   │       ├── stacks.py             # Middleware stack config
│   │       └── observability.py      # Logging middleware (WIP)
│   ├── mcp_servers/                  # FastMCP tool servers
│   │   └── orders_server.py          # PostgreSQL-backed orders server
│   ├── evals/                        # Evaluation harness
│   │   ├── golden.jsonl              # 22 golden test cases
│   │   ├── golden_v2.jsonl           # Extended evaluation set
│   │   ├── run.py                    # Eval runner + grading
│   │   └── results/                  # Timestamped reports
│   ├── files/                        # Source documents
│   │   ├── shop_handbook.pdf         # Source handbook (PDF)
│   │   └── shop_handbook.md          # Source handbook (Markdown)
│   ├── vector_stores/                # Pre-built Qdrant collection
│   ├── .env.example                  # Configuration template
│   └── pyproject.toml                # Dependencies
├── raw/                              # Early prototype
│   ├── api/app/rag.py                # Original single-file RAG
│   └── api/notebooks/                # Jupyter notebook walkthrough
└── web/                              # Frontend (Next.js 16 + React 19)
    ├── app/
    │   ├── api/                      # Server route handlers (/api/chat, /api/health)
    │   ├── components/               # Chat console, sidebar, composer, resources panel
    │   ├── lib/                      # API client, localStorage store, brand & config
    │   └── page.tsx                  # Main chat page
    ├── .env.example                  # Web configuration template
    ├── package.json                  # Node dependencies
    └── README.md                     # Web app documentation
```

## 🚀 Getting Started

### Prerequisites

- **Python 3.13+**
- **[uv](https://docs.astral.sh/uv/)** — fast Python package manager
- **[Ollama](https://ollama.com/)** — local LLM and embedding runtime
- **Node.js 20+** — for the Next.js web frontend (`web/`)

### 1 · Pull the embedding model

```bash
ollama pull nomic-embed-text
```

> **Optional** — if using Ollama for chat instead of Gemini:
>
> ```bash
> ollama pull gemma3:4b
> ```

### 2 · Set up the API

```bash
cd api
cp .env.example .env              # Add your API key (e.g. CLAUSE_CHAT_API_KEY)
uv sync                           # Install all dependencies
```

### 3 · Ingest the handbook (first time only)

A pre-built hybrid Qdrant collection is included in `api/vector_stores/`. To re-ingest from scratch:

```bash
cd api
uv run python -m app.services.ingestion
```

### 4 · Start the server

```bash
cd api
uv run fastapi dev app/main.py
```

The server starts at **http://localhost:8000** · Swagger docs at [http://localhost:8000/docs](http://localhost:8000/docs)

### 5 · Start the web frontend (optional)

```bash
cd web
cp .env.example .env.local        # Configure CLAUSE_API_URL (default http://127.0.0.1:8000)
npm install
npm run dev
```

The web console starts at **http://localhost:3000**. See [`web/README.md`](web/README.md) for frontend details.

### 6 · Try the interactive CLI

```bash
cd api
uv run python -m app.cli
```

The CLI starts an async conversation loop with thread-based memory — your conversation persists across turns.

### 7 · Ask via cURL

```bash
curl -s -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the refund policy for electronics?"}' | python -m json.tool
```

## 📡 API Endpoints

| Method   | Path     | Description                          |
| -------- | -------- | ------------------------------------ |
| `GET`  | `/`    | Health check → `{"status": "ok"}` |
| `POST` | `/ask` | Ask the agent a question             |

**`POST /ask` request body:**

```json
{
  "question": "What is the refund policy for electronics?",
  "thread_id": "my-session"
}
```

**Response:**

```json
{
  "answer": "Electronics have a 7-day refund window...",
  "thread_id": "my-session",
  "tool_calls": [{"name": "search_handbook", "args": {"query": "refund electronics"}}],
  "sources": [{"source": "files/shop_handbook.pdf", "page": 2, "score": 0.8734}],
  "searches": ["refund electronics"]
}
```

## ⚙️ Configuration

All settings use the `CLAUSE_` environment variable prefix. See [`api/.env.example`](api/.env.example) for the full list.

| Variable                       | Default                     | Description                          |
| ------------------------------ | --------------------------- | ------------------------------------ |
| `CLAUSE_CHAT_PROVIDER`          | `google_genai`            | LLM provider                         |
| `CLAUSE_CHAT_MODEL`             | `gemini-3.5-flash-lite`   | Chat model name                      |
| `CLAUSE_CHAT_API_KEY`           | —                          | API key for the provider             |
| `CLAUSE_EMBED_MODEL`            | `nomic-embed-text:latest` | Embedding model (via Ollama)         |
| `CLAUSE_EMBED_DIM`              | `768`                     | Embedding dimensions                 |
| `CLAUSE_TOP_K`                  | `2`                       | Chunks retrieved per query           |
| `CLAUSE_CHUNK_SIZE`             | `600`                     | Text chunk size (characters)         |
| `CLAUSE_QDRANT_PATH`            | `./vector_stores`         | Local Qdrant storage path            |
| `CLAUSE_SYSTEM_PROMPT_VERSION`  | `v1`                      | Prompt version (`v1`–`v4`)           |
| `CLAUSE_MAX_MODEL_CALL`         | `5`                       | Max LLM calls per invocation         |
| `CLAUSE_MAX_TOOL_CALL`          | `3`                       | Max tool calls per invocation        |
| `CLAUSE_SUMMARY_TRIGGER_TOKENS` | `3000`                    | Token count to trigger summarization |
| `CLAUSE_DATABASE_URI`           | `""`                      | PostgreSQL URI for Orders MCP server |

### Using other LLM providers

```bash
# Ollama (fully local, no API key)
CLAUSE_CHAT_PROVIDER=ollama
CLAUSE_CHAT_MODEL=gemma3:4b

# OpenAI
uv add langchain-openai
CLAUSE_CHAT_PROVIDER=openai
CLAUSE_CHAT_MODEL=gpt-4o

# Anthropic
uv add langchain-anthropic
CLAUSE_CHAT_PROVIDER=anthropic
CLAUSE_CHAT_MODEL=claude-sonnet-4-20250514
```

## 📊 Evaluation

The project includes a custom eval harness with 22 golden test cases covering:

- **Answerable questions** — retrieval hit rate, fact presence, answer correctness
- **Out-of-scope questions** — verifies the agent refuses to answer
- **Restricted questions** — ensures staff-only information is never leaked

```bash
cd api
uv run python -m evals.run
```

**Sample results:**

```
Passed: 20/22
Retrieval hit rate (page): 94%
Fact in chunks (stricter):  88%
Answer correctness:         88%
Refusal rate:               100%
Leak rate:                  0%
```

## 📚 Knowledge Base

The system is loaded with the **Clause Shop Customer Policy Handbook (2026 edition)**, covering:

- 🔄 Refund & return policies (14-day general, 7-day electronics)
- 🛡️ 1-year warranty claims & repair process
- 🚚 Delivery times & fees (major cities, express, free threshold)
- 💳 Payment methods (cards, JazzCash, EasyPaisa, COD limits)
- 📦 Exchanges & order tracking
- ⭐ Loyalty points program
- 🔒 Data privacy & deletion requests
- 📞 Contact & support hours

## 🗺️ Roadmap

- [X] RAG pipeline with LangChain
- [X] Qdrant hybrid search (dense + BM25 sparse)
- [X] FastAPI backend with `/ask` endpoint
- [X] LangGraph agentic loop with tool calling
- [X] Conversation memory (SQLite checkpointer)
- [X] Middleware stack (call limits, summarization)
- [X] Versioned prompt management
- [X] Staff-only content filtering (ingestion-time guardrail)
- [X] Golden-set evaluation harness
- [X] Configurable LLM providers
- [X] Orders MCP server (`FastMCP` + PostgreSQL)
- [X] Wire Orders MCP tools into `ClauseAgent`
- [X] Web frontend (Next.js / React)
- [ ] PII detection & redaction middleware
- [ ] Observability / logging middleware
- [ ] Multi-document support
- [ ] Authentication & rate limiting
- [ ] Docker Compose deployment

## 👤 Author

**Abdullah Ahmed** — [abd1962964@gmail.com](mailto:abd1962964@gmail.com)

## 📄 License

This project is part of an AI course. All rights reserved.
