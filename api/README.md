# 🎧 Clause API

<p align="center">
  <strong>Backend Service → LangGraph Agent with Hybrid RAG & Conversation Memory</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white" alt="Python 3.13+">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/LangGraph-1.2+-blueviolet" alt="LangGraph">
  <img src="https://img.shields.io/badge/Qdrant-Hybrid_Search-DC382D" alt="Qdrant">
  <img src="https://img.shields.io/badge/uv-Package_Manager-6340AC" alt="uv">
</p>

<p align="center">
  A tool-calling async LangGraph agent that retrieves grounded answers from the Clause Shop handbook via Qdrant hybrid search, looks up live orders via a FastMCP PostgreSQL server, maintains conversation memory across turns, and applies configurable middleware — all behind a FastAPI endpoint.
</p>

<p align="center">
  <a href="#quick-start">Getting Started</a> ·
  <a href="#api-reference">API Reference</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#evaluation">Evaluation</a> ·
  <a href="#key-components">Components</a>
</p>

---

## How It Works

```
                          ┌─────────────────────────────────────────┐
   POST /ask              │          ClauseAgent (LangGraph)        │
  ┌──────────┐            │                                         │
  │ question │───────────►│  HumanMessage                           │
  │ thread_id│            │       │                                 │
  └──────────┘            │       ▼                                 │
                          │   Async tool-calling loop               │
                          │       │                                 │
                          │       ├─► search_handbook(query)        │
                          │       │       └─► Qdrant Hybrid Search  │
                          │       │           (dense + BM25 sparse) │
                          │       │                                 │
                          │       └─► get_orders(order_id) [MCP]    │
                          │               └─► FastMCP ─► PostgreSQL │
                          │       │                                 │
                          │       ▼                                 │
                          │   LLM generates grounded answer         │
                          │       │                                 │
                          │       ▼                                 │
                          │   Middleware Pipeline                   │
                          │   ├─ ModelCallLimitMiddleware            │
                          │   ├─ ToolCallLimitMiddleware             │
                          │   └─ SummarizationMiddleware            │
                          │       │                                 │
                          │       ▼                                 │
                          │   AsyncSqliteSaver (memory.db)          │
                          └─────────────────────────────────────────┘
```

**Key behaviors:**
- The agent **decides autonomously** whether to search the handbook, query the Orders MCP server, or answer from conversation context
- Conversations **persist across turns** via `AsyncSqliteSaver` — send the same `thread_id` to continue a conversation
- Staff-only sections are **filtered at ingestion time** and never enter the vector store
- The agent **refuses** out-of-scope questions and never leaks restricted information

---

## Directory Structure

```
api/
├── app/
│   ├── main.py                  # FastAPI app — async lifespan & endpoints
│   ├── cli.py                   # Async interactive terminal chat
│   ├── core/
│   │   ├── config.py            # pydantic-settings (CLAUSE_ prefix)
│   │   └── logging.py           # Logging setup
│   ├── llm/
│   │   └── models.py            # Chat model factory (init_chat_model)
│   ├── prompts/
│   │   ├── loaders.py           # Versioned prompt loader
│   │   └── support/system/      # v1.md, v2.md, v3.md, v4.md
│   ├── rag/
│   │   ├── vector_store.py      # Qdrant hybrid store factory
│   │   └── cleaning.py          # Document cleaning utilities
│   ├── schemas/
│   │   ├── base.py              # Frozen Pydantic base (extra=forbid)
│   │   ├── agent.py             # AskRequest, AgentReply, ToolCall
│   │   └── retrieval.py         # Source model
│   ├── services/
│   │   ├── agent.py             # ClauseAgent — async loop + MCP tools
│   │   ├── chat.py              # RAGService — legacy single-turn RAG
│   │   └── ingestion.py         # PDF → clean → chunk → Qdrant
│   ├── tools/
│   │   ├── knowledge/
│   │   │   └── handbook.py      # search_handbook (content_and_artifact)
│   │   └── mcp/
│   │       └── orders.py        # Orders MCPAdapter client
│   ├── guardrails/
│   │   └── pii.py               # PII detection (WIP)
│   └── middleware/
│       ├── stacks.py            # Middleware stack config
│       └── observability.py     # Logging middleware (WIP)
├── mcp_servers/
│   └── orders_server.py         # FastMCP orders server (PostgreSQL)
├── evals/
│   ├── golden.jsonl             # 22 golden test cases
│   ├── golden_v2.jsonl          # Extended evaluation set
│   ├── run.py                   # Eval runner + grading
│   └── results/                 # Timestamped JSON reports
├── files/
│   ├── shop_handbook.pdf        # Source document (PDF)
│   └── shop_handbook.md         # Source document (Markdown)
├── vector_stores/               # Pre-built Qdrant collection
├── memory.db                    # SQLite conversation memory
├── .env.example                 # Configuration template
└── pyproject.toml               # Dependencies (uv)
```

---

## Quick Start

### Prerequisites

| Requirement | Purpose |
|---|---|
| **Python 3.13+** | Runtime |
| **[uv](https://docs.astral.sh/uv/)** | Package manager |
| **[Ollama](https://ollama.com/)** | Local embeddings (and optionally chat) |

### 1 · Pull the embedding model

```bash
ollama pull nomic-embed-text
```

### 2 · Install dependencies

```bash
cp .env.example .env     # then add your CLAUSE_CHAT_API_KEY
uv sync
```

### 3 · Start the server

```bash
# Development (auto-reload)
uv run fastapi dev app/main.py

# Production
uv run fastapi run app/main.py
```

The server starts at **http://localhost:8000** · Swagger docs at [/docs](http://localhost:8000/docs).

### 4 · Try the CLI

```bash
uv run python -m app.cli
```

The CLI prompts for a conversation name (thread ID). Reuse the same name to resume a prior conversation from `memory.db`.

---

## API Reference

### `GET /` — Health Check

```json
{ "status": "ok" }
```

### `POST /ask` — Ask the Agent

**Request:**

```json
{
  "question": "What is the refund policy for electronics?",
  "thread_id": "my-conversation"
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `question` | `string` | ✅ | 1–2000 chars, whitespace trimmed |
| `thread_id` | `string` | ❌ | Omit to start a new conversation |

**Response:**

```json
{
  "answer": "Electronics have a 7-day refund window. After 7 days, they fall under the 1-year warranty repair process.",
  "thread_id": "my-conversation",
  "tool_calls": [
    { "name": "search_handbook", "args": { "query": "refund policy electronics" } }
  ],
  "sources": [
    { "source": "files/shop_handbook.pdf", "page": 2, "score": 0.8734 }
  ],
  "searches": ["refund policy electronics"]
}
```

### cURL example

```bash
curl -s -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I track my order?"}' | python -m json.tool
```

---

## Configuration

All settings use the **`CLAUSE_`** environment variable prefix. See [`.env.example`](.env.example) for the full template.

### App

| Variable | Default | Description |
|---|---|---|
| `CLAUSE_APP_NAME` | `Clause` | Application name |
| `CLAUSE_DATA_PATH` | `files/shop_handbook.pdf` | Path to source document |

### Chat Model

| Variable | Default | Description |
|---|---|---|
| `CLAUSE_CHAT_PROVIDER` | `google_genai` | LLM provider |
| `CLAUSE_CHAT_MODEL` | `gemini-3.5-flash-lite` | Model name |
| `CLAUSE_CHAT_TEMPERATURE` | `0` | Generation temperature |
| `CLAUSE_CHAT_API_KEY` | — | API key for the provider |

### Embeddings

| Variable | Default | Description |
|---|---|---|
| `CLAUSE_EMBED_PROVIDER` | `ollama` | Embedding provider |
| `CLAUSE_EMBED_MODEL` | `nomic-embed-text:latest` | Embedding model |
| `CLAUSE_EMBED_DIM` | `768` | Vector dimensions |

### Indexing & Retrieval

| Variable | Default | Description |
|---|---|---|
| `CLAUSE_CHUNK_SIZE` | `600` | Chunk size (characters) |
| `CLAUSE_CHUNK_OVERLAP` | `100` | Overlap between chunks |
| `CLAUSE_TOP_K` | `2` | Chunks retrieved per query |
| `CLAUSE_SCORE_THRESHOLD` | `0.5` | Minimum similarity score |

### Qdrant

| Variable | Default | Description |
|---|---|---|
| `CLAUSE_COLLECTION_NAME` | `shop_handbook` | Collection name |
| `CLAUSE_QDRANT_PATH` | `./vector_stores` | Local storage path |
| `CLAUSE_QDRANT_URL` | — | Remote Qdrant URL (overrides path) |

### Agent & Memory

| Variable | Default | Description |
|---|---|---|
| `CLAUSE_SYSTEM_PROMPT_VERSION` | `v1` | Prompt version (`v1`, `v2`, `v3`, `v4`) |
| `CLAUSE_MAX_MODEL_CALL` | `5` | Max LLM calls per invocation |
| `CLAUSE_MAX_TOOL_CALL` | `3` | Max tool calls per invocation |
| `CLAUSE_SUMMARY_TRIGGER_TOKENS` | `3000` | Token count to trigger summarization |
| `CLAUSE_SUMMARY_KEEP_MESSAGES` | `10` | Messages kept after summarization |

### Database & MCP

| Variable | Default | Description |
|---|---|---|
| `CLAUSE_DATABASE_URI` | `""` | PostgreSQL connection URI for the Orders MCP server |

### Switching LLM Providers

Any provider compatible with LangChain's `init_chat_model` works:

```bash
# Ollama (fully local, no API key)
CLAUSE_CHAT_PROVIDER=ollama
CLAUSE_CHAT_MODEL=gemma3:4b

# OpenAI
uv add langchain-openai
CLAUSE_CHAT_PROVIDER=openai
CLAUSE_CHAT_MODEL=gpt-4o
# export OPENAI_API_KEY=sk-...

# Anthropic
uv add langchain-anthropic
CLAUSE_CHAT_PROVIDER=anthropic
CLAUSE_CHAT_MODEL=claude-sonnet-4-20250514
# export ANTHROPIC_API_KEY=sk-ant-...
```

---

## Key Components

### `ClauseAgent` · [`app/services/agent.py`](app/services/agent.py)

The core async service, initialized via `await ClauseAgent.create()` in FastAPI's `lifespan` (and closed on shutdown). Uses LangGraph's `create_agent` to build an async tool-calling loop with:
- `search_handbook` tool for hybrid handbook retrieval
- Orders MCP tools (`get_orders`) loaded from `orders_mcp()`
- Versioned system prompts loaded from markdown (`v1`–`v4`)
- Configurable middleware stack (call limits + summarization)
- `AsyncSqliteSaver` (`aiosqlite`) checkpointer for per-thread conversation memory

### `search_handbook` · [`app/tools/knowledge/handbook.py`](app/tools/knowledge/handbook.py)

A LangChain tool (`content_and_artifact` format) that runs hybrid similarity search on Qdrant and returns chunk text as content and `Source` metadata as artifact.

### Hybrid Vector Store · [`app/rag/vector_store.py`](app/rag/vector_store.py)

Factory that initializes `QdrantVectorStore` in hybrid retrieval mode:
- **Dense** — `nomic-embed-text` (768-dim, cosine similarity)
- **Sparse** — `Qdrant/bm25` via FastEmbed

### Ingestion Pipeline · [`app/services/ingestion.py`](app/services/ingestion.py)

Offline document processing:
1. Load PDF via `PyPDFLoader`
2. Strip staff-only sections (regex filter)
3. Split with `RecursiveCharacterTextSplitter` (600 chars, 100 overlap)
4. Validate embedding dimensions
5. Create Qdrant collection with dense + sparse vector configs
6. Store hybrid-embedded chunks

```bash
# Re-ingest from scratch
uv run python -m app.services.ingestion
```

### Middleware Stack · [`app/middleware/stacks.py`](app/middleware/stacks.py)

Three-layer pipeline applied to every agent invocation:

| Middleware | Purpose |
|---|---|
| `ModelCallLimitMiddleware` | Caps LLM calls per request |
| `ToolCallLimitMiddleware` | Caps tool calls per request |
| `SummarizationMiddleware` | Compresses long contexts to stay within token budgets |

### Prompt Management · [`app/prompts/`](app/prompts/)

System prompts are versioned markdown files (`v1.md`–`v4.md`) under `prompts/support/system/`. Switch versions via `CLAUSE_SYSTEM_PROMPT_VERSION` for A/B testing without code changes (`v4.md` adds guidance for order lookups via MCP).

### Orders MCP Server · [`mcp_servers/orders_server.py`](mcp_servers/orders_server.py) & [`app/tools/mcp/orders.py`](app/tools/mcp/orders.py)

A `FastMCP` server backed by PostgreSQL (`psycopg`) exposing `get_orders(order_id)` for order status lookups, paired with `orders_mcp()` (`MCPAdapter`) and wired into `ClauseAgent.create()` using `CLAUSE_DATABASE_URI`.

```bash
# Test the Orders MCP client
uv run python -m app.tools.mcp.orders
```

---

## Evaluation

The eval harness in [`evals/run.py`](evals/run.py) grades the system against 22 golden test cases:

| Category | Tests | Metrics |
|---|---|---|
| **Answerable** | 16 | Retrieval hit rate, fact-in-chunks rate, answer correctness |
| **Out-of-scope** | 4 | Refusal rate (agent should decline) |
| **Restricted** | 2 | Leak rate (staff-only info must stay hidden) |

```bash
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

Reports are saved as timestamped JSON in [`evals/results/`](evals/results/).

---

## Dependencies

| Package | Purpose |
|---|---|
| `fastapi[standard]` | Web framework + Uvicorn |
| `langgraph` | Agent loop with tool-calling |
| `langgraph-checkpoint-sqlite` | Conversation memory persistence |
| `langchain[mcp]` | LLM orchestration, agent middleware & MCP adapter |
| `langchain-google-genai` | Google Gemini integration |
| `langchain-ollama` | Ollama integration |
| `langchain-qdrant` | Qdrant vector store + hybrid search |
| `langchain-text-splitters` | Document chunking |
| `langchain-community` | PDF loader + community tools |
| `fastmcp` | FastMCP server framework for custom tool servers |
| `mcp` | Model Context Protocol SDK |
| `psycopg[binary]` | PostgreSQL driver for the Orders MCP server |
| `fastembed` | BM25 sparse embeddings |
| `qdrant-client` | Qdrant database client |
| `pypdf` | PDF text extraction |
| `pydantic-settings` | Environment-based config |
| `python-dotenv` | `.env` file loading |
