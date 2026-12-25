# Architecture and engineering decisions

## Component diagram

![Component architecture](architecture.png)

The frontend is served from FastAPI to eliminate CORS and a separate Node build. Requests are input-validated by Pydantic. Each run uses a LangGraph state with route, evidence, output, warnings and trace. Actual MCP stdio sessions are opened per tool call; direct transport is an explicit faster baseline for evaluation, not a fake MCP protocol. The MCP process provides only search and aggregate tools, with no arbitrary SQL or write interface.

## Workflow and review lifecycle

![Workflow](workflow.png)

```mermaid
sequenceDiagram
  actor User
  participant API as FastAPI
  participant G as LangGraph
  participant T as MCP tools
  participant D as SQL storage
  User->>API: POST /api/runs
  API->>G: ainvoke(state)
  G->>T: search_documents or sales_summary
  T-->>G: evidence or rows
  G-->>API: response and trace
  API->>D: persist run
  API-->>User: result & status
  opt Draft awaits review
    User->>API: POST /decision
    API->>D: atomic compare-and-set update
    API-->>User: approved/rejected (no send)
  end
```

## State and persistence
- Runs: UUID, UTC created_at, JSON payload text, current status column.
- Sales: month, region, product, revenue in INR, orders; composite primary key.
- PostgreSQL/SQLite share compatible SQL, with adapter-specific bound value placeholders.
- Schema bootstraps at startup; no schema migration framework. A production version should use Alembic and a connection pool.
- The run record is persisted after completion, not a LangGraph checkpoint. An interrupted in-flight task is not resumable.
- Direct tool calls run via asyncio.to_thread; MCP stdio uses timeout and subprocess cleanup. SQL calls in API persistence remain synchronous; suitable for this demo only.

## Retrieval and generation
For each small document, tokenize, discard selected stop words, calculate BM25 with k1=1.2 and b=0.75, return positive-score top 3. Source IDs are filenames and citations are source-level, not page-level. Default extractive response displays the exact retrieved passages. Optional Ollama gets an evidence-conditioned prompt; citations are requested but not verified. No-hit abstention is only a lexical signal, not a calibrated confidence model. A user-provided question is untrusted; no model output is executed.

## Error handling and threat model
Input length/enum validation, API key check (when configured), read-only allow-listed aggregate query, no file upload, no browser-controlled source URLs, textContent rendering of model outputs, bounded MCP tool timeout, atomic approval. The system is not an enterprise security boundary: no per-user auth, rate limiting, tenancy, durable checkpoints, full prompt-injection defenses, monitoring, or encrypted storage. The model can return inaccurate text. Public users can see each other's runs if given a shared key; use synthetic data only.

## Next architectural changes
Separate worker and API, dedicated MCP transport services, pgvector hybrid retrieval, async DB pool, auth/roles, document-level ACLs, model output verification, approval identities, idempotency keys, structured logs/traces, rate limits and load testing.
