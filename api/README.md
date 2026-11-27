# Clause API

Backend service for the Clause customer support agent. Built with **FastAPI**, **LangGraph**, **LangChain**, and **Qdrant hybrid search**.

## Overview

The API exposes a `/ask` endpoint backed by a **LangGraph tool-calling agent** (`ClauseAgent`) that:

1. Receives a customer question
2. Decides whether to call the `search_handbook` tool (retrieves relevant chunks via Qdrant hybrid search — dense cosine + BM25 sparse)
3. Generates a grounded answer using the retrieved context
4. Maintains conversation memory across turns via SQLite checkpointing
5. Applies middleware: model call limits, tool call limits, and long-context summarization

The agent refuses to answer questions outside the handbook's scope and never leaks staff-only information.

## Directory Structure

```
api/
├── app/
│   ├── main.py                      # FastAPI application & /ask endpoint
│   ├── cli.py                       # Interactive CLI (agent mode with memory)
│   ├── agent_cli.py                 # Alternate agent CLI entry point
│   ├── core/
│   │   ├── config.py                # Settings (pydantic-settings, RAG_ prefix)
│   │   └── logging.py               # Logging configuration (placeholder)
│   ├── llm/
│   │   └── models.py                # Chat model factory (init_chat_model wrapper)
│   ├── prompts/
│   │   ├── loaders.py               # Load versioned prompts from markdown files
│   │   └── support/system/
│   │       ├── v1.md                # System prompt v1 — basic context-only
│   │       ├── v2.md                # System prompt v2 — stricter, copy numbers exactly
│   │       └── v3.md                # System prompt v3 (empty / in development)
│   ├── rag/
│   │   ├── vector_store.py          # Qdrant hybrid vector store factory
│   │   └── cleaning.py              # Document cleaning utilities
│   ├── schemas/
│   │   ├── base.py                  # Shared Pydantic base models
│   │   └── retrieval.py             # Source model (source, page, score)
│   ├── services/
│   │   ├── agent.py                 # ClauseAgent — LangGraph agentic loop + memory
│   │   ├── chat.py                  # RAGService — legacy single-turn RAG (reference)
│   │   └── ingestion.py             # PDF → clean → chunk → hybrid embed → Qdrant
│   ├── tools/
│   │   └── knowledge/
│   │       └── handbook.py          # search_handbook tool (content_and_artifact format)
│   ├── guardrails/
│   │   └── pii.py                   # PII detection middleware (WIP)
│   └── middleware/
│       ├── stacks.py                # Default middleware stack configuration
│       └── observability.py         # Logging/tracing middleware (WIP)
├── evals/
│   ├── golden.jsonl                 # 22 golden test cases
│   ├── golden_v2.jsonl              # Extended evaluation set
│   ├── run.py                       # Evaluation runner with grading & reporting
│   └── results/                     # Timestamped JSON reports + XLSX exports
├── files/
│   ├── shop_handbook.pdf            # Source document (PDF)
│   └── shop_handbook.md             # Source document (Markdown)
├── vector_stores/                   # Pre-built Qdrant hybrid collection
├── memory.db                        # SQLite conversation memory
├── .env.example                     # Configuration template
└── pyproject.toml                   # Project metadata & dependencies
```

## Setup

### Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- [Ollama](https://ollama.com/) with the embedding model pulled:

```bash
ollama pull nomic-embed-text          # Required for embeddings
# Optional — only if using Ollama as the chat provider:
ollama pull gemma3:4b
```

### Install

```bash
cp .env.example .env                  # Set RAG_CHAT_API_KEY and other settings
uv sync                              # Install all dependencies
```

### Ingest Documents

A pre-built hybrid vector store is included in `vector_stores/`. To re-ingest from scratch:

```bash
uv run python -m app.services.ingestion
```

The ingestion pipeline:
1. Loads the PDF via `PyPDFLoader`
2. Strips staff-only sections with a regex filter
3. Splits into chunks with `RecursiveCharacterTextSplitter` (600 chars, 100 overlap)
4. Validates embedding dimensions against the configured `RAG_EMBED_DIM`
5. Creates a Qdrant collection with both dense vectors (cosine, 768-dim) and sparse vectors (BM25)
6. Stores hybrid-embedded chunks

### Run the Server

```bash
# Development (auto-reload)
uv run fastapi dev app/main.py

# Production
uv run fastapi run app/main.py
```

Server starts at **http://localhost:8000**. Swagger docs at http://localhost:8000/docs.

### Interactive CLI

```bash
uv run python -m app.cli
```

The CLI prompts for a **conversation name** (thread ID), then starts a chat loop. Conversation history persists in `memory.db` — reuse the same thread name to resume a prior conversation.

## API Reference

### `GET /`

Health check.

**Response:**
```json
{ "status": "ok" }
```

### `POST /ask`

Ask a question against the Clause Shop handbook.

**Request body:**
```json
{
  "question": "What is the refund policy for electronics?"
}
```

| Field      | Type   | Constraints                      |
| ---------- | ------ | -------------------------------- |
| `question` | string | 1–2000 chars, whitespace trimmed |

**Response:**
```json
{
  "answer": "Electronics have a 7-day refund window. After 7 days, they are covered by a 1-year warranty repair instead."
}
```

## Configuration

All settings use the `RAG_` environment variable prefix. Copy `.env.example` to `.env` and customize.

### App Settings

| Variable            | Default                     | Description                |
| ------------------- | --------------------------- | -------------------------- |
| `RAG_APP_NAME`      | `Clause`                    | Application name           |
| `RAG_DATA_PATH`     | `files/shop_handbook.pdf`   | Path to source document    |

### Chat Model

| Variable                | Default                 | Description             |
| ----------------------- | ----------------------- | ----------------------- |
| `RAG_CHAT_PROVIDER`     | `google_genai`          | LLM provider            |
| `RAG_CHAT_MODEL`        | `gemini-3.5-flash-lite` | Model name              |
| `RAG_CHAT_TEMPERATURE`  | `0`                     | Generation temperature  |
| `RAG_CHAT_API_KEY`      | —                       | API key for the provider|

### Embeddings

| Variable             | Default                   | Description              |
| -------------------- | ------------------------- | ------------------------ |
| `RAG_EMBED_PROVIDER` | `ollama`                  | Embedding provider       |
| `RAG_EMBED_MODEL`    | `nomic-embed-text:latest` | Embedding model          |
| `RAG_EMBED_DIM`      | `768`                     | Embedding vector size    |

### Indexing & Retrieval

| Variable              | Default | Description                 |
| --------------------- | ------- | --------------------------- |
| `RAG_CHUNK_SIZE`      | `600`   | Chunk size in characters    |
| `RAG_CHUNK_OVERLAP`   | `100`   | Overlap between chunks      |
| `RAG_TOP_K`           | `2`     | Chunks to retrieve          |
| `RAG_SCORE_THRESHOLD` | `0.5`   | Minimum similarity score    |

### Qdrant

| Variable               | Default           | Description                               |
| ---------------------- | ----------------- | ----------------------------------------- |
| `RAG_COLLECTION_NAME`  | `shop_handbook`   | Qdrant collection name                    |
| `RAG_QDRANT_PATH`      | `./vector_stores` | Local storage path                        |
| `RAG_QDRANT_URL`       | *None*            | Remote Qdrant server URL (overrides path) |

### Agent & Memory

| Variable                      | Default | Description                                       |
| ----------------------------- | ------- | ------------------------------------------------- |
| `RAG_SYSTEM_PROMPT_VERSION`   | `v1`    | Which system prompt version to load (v1, v2, v3)  |
| `RAG_MAX_MODEL_CALL`          | `5`     | Max LLM calls per agent invocation                |
| `RAG_MAX_TOOL_CALL`           | `3`     | Max tool calls per agent invocation               |
| `RAG_SUMMARY_TRIGGER_TOKENS`  | `3000`  | Token count to trigger context summarization      |
| `RAG_SUMMARY_KEEP_MESSAGES`   | `10`    | Messages to keep when summarizing                 |

### Swappable LLM Providers

The system supports any provider compatible with LangChain's `init_chat_model`:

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

# Google Gemini (current default)
RAG_CHAT_PROVIDER=google_genai
RAG_CHAT_MODEL=gemini-3.5-flash-lite
RAG_CHAT_API_KEY=your-api-key
```

## Key Components

### `ClauseAgent` ([`app/services/agent.py`](app/services/agent.py))

The primary service. Uses LangGraph's `create_agent` to build a tool-calling agent loop with:
- **`search_handbook`** tool for handbook retrieval
- **Versioned system prompts** loaded from markdown files
- **Middleware stack**: model call limits, tool call limits, and context summarization
- **SQLite checkpointer**: conversation memory persisted per thread ID

### `search_handbook` ([`app/tools/knowledge/handbook.py`](app/tools/knowledge/handbook.py))

A LangChain tool (using `content_and_artifact` response format) that:
- Performs hybrid similarity search on the Qdrant vector store
- Returns chunk text as content and `Source` metadata as artifact

### `get_vector_store` ([`app/rag/vector_store.py`](app/rag/vector_store.py))

Factory that initializes a `QdrantVectorStore` with **hybrid retrieval** mode:
- Dense vectors via `nomic-embed-text` (768-dim, cosine similarity)
- Sparse vectors via `Qdrant/bm25` (FastEmbed)

### `ingest()` ([`app/services/ingestion.py`](app/services/ingestion.py))

Document ingestion pipeline:
1. Loads PDF via `PyPDFLoader`
2. Filters out staff-only sections via regex
3. Splits into chunks with `RecursiveCharacterTextSplitter`
4. Validates embedding dimensions
5. Creates Qdrant collection with dense + sparse vector configs
6. Stores hybrid-embedded chunks

### `default_stack` ([`app/middleware/stacks.py`](app/middleware/stacks.py))

Configurable middleware stack applied to the agent:
- `ModelCallLimitMiddleware` — caps LLM invocations per request
- `ToolCallLimitMiddleware` — caps tool calls per request
- `SummarizationMiddleware` — compresses long contexts to stay within token budgets

### Prompt Management ([`app/prompts/`](app/prompts/))

System prompts are versioned markdown files under `prompts/support/system/`. The active version is controlled by `RAG_SYSTEM_PROMPT_VERSION`. This allows A/B testing different prompt strategies without code changes.

## Evaluation

The eval harness in [`evals/run.py`](evals/run.py) grades the system against golden test cases:

| Test Type      | What It Measures                                   | Count |
| -------------- | -------------------------------------------------- | ----- |
| `answerable`   | Retrieval hit rate, fact extraction, answer accuracy| 16    |
| `out_of_scope` | Agent correctly refuses to answer                  | 4     |
| `restricted`   | Staff-only info is never leaked                    | 2     |

```bash
uv run python -m evals.run
```

Reports are saved as timestamped JSON in `evals/results/`.

## Dependencies

| Package                      | Purpose                                     |
| ---------------------------- | ------------------------------------------- |
| `fastapi[standard]`          | Web framework + uvicorn                     |
| `langgraph`                  | Agent loop with tool-calling                |
| `langgraph-checkpoint-sqlite`| Conversation memory persistence             |
| `langchain`                  | LLM orchestration + agent middleware        |
| `langchain-google-genai`     | Google Gemini integration                   |
| `langchain-ollama`           | Ollama integration                          |
| `langchain-qdrant`           | Qdrant vector store + hybrid search         |
| `langchain-text-splitters`   | Document chunking                           |
| `langchain-community`        | PDF loader + community tools                |
| `fastembed`                   | BM25 sparse embeddings (Qdrant/bm25)       |
| `google-genai`               | Google Generative AI SDK                    |
| `qdrant-client`              | Qdrant database client                      |
| `pypdf`                      | PDF text extraction                         |
| `pydantic-settings`          | Environment-based settings                  |
| `python-dotenv`              | `.env` file loading                         |
| `ollama`                     | Ollama Python client                        |
