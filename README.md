# AgentWork AI

**A production-oriented, local-first AI workflow portfolio starter**

A supervisor routes business requests to a document specialist, a data-analysis specialist or a draft specialist. It uses LangGraph, real MCP tool calls, BM25 retrieval, a relational database, a FastAPI API and a responsive browser workspace. Human approval is recorded for drafts; absolutely no email is sent.

**Portfolio owner:** Vivek Sinha | NLP · Generative AI · AI/ML Engineering

![Architecture](docs/architecture.png)

## Quick start (Windows / macOS / Linux)

Requirements: Python 3.12, a terminal, and internet access once for package installation. No API key, GPU, Node.js or paid subscription required for the default workflow.

Extract the archive and open the AgentWork-AI folder in VS Code. Run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If PowerShell blocks script activation, use `.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt` and `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` instead. On macOS/Linux use `source .venv/bin/activate` before installation.

Open **http://127.0.0.1:8000** (workspace) or **http://127.0.0.1:8000/docs** (OpenAPI). Default settings: MCP stdio, SQLite, extractive response mode. The sample database is initialized at startup. Stop using Ctrl+C.

Try:
1. "What is the refund policy?" → source evidence.
2. "Show sales revenue by region" → SQL aggregation, chart, orders.
3. "Draft an email explaining the refund policy" → review queue; approve or reject; persisted status.
4. "quasar zephyr xenolith" → refusal to answer without retrieved evidence.

## PostgreSQL and Docker

Install Docker Desktop or Docker Engine with Compose. From the project root:
```powershell
Copy-Item .env.example .env
docker compose up --build
```
On macOS/Linux use `cp .env.example .env`. Browse the same URL. Postgres is not exposed on a host port; Compose uses a named volume. Change the local demo password (URL-safe letters/digits recommended) before a shared deployment. Stop with `docker compose down`. Only use `docker compose down -v` if you want to erase all stored data. Docker Compose starts the database first, then initializes the schema/sample rows.

## Optional genuine generative AI

Install Ollama locally and pull a small model: `ollama pull qwen2.5:3b`. Hardware and download size vary; this is an example model, not a bundled dependency. Ensure Ollama is running. In PowerShell, before starting Uvicorn:
```powershell
$env:GENERATOR="ollama"
$env:OLLAMA_MODEL="qwen2.5:3b"
$env:OLLAMA_URL="http://localhost:11434"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Bash: `export GENERATOR=ollama OLLAMA_MODEL=qwen2.5:3b OLLAMA_URL=http://localhost:11434`.
For Compose set these values in .env; use host.docker.internal and make Ollama accessible to the container only if appropriate. Default extractive mode costs no model tokens. The optional LLM is not executed in the packaged verification, and its factual claims/citations are not automatically verified. On failure the system returns evidence with a warning, not invented claims.

## Architecture and implemented scope

| Capability | Status |
|---|---|
| LangGraph conditional routing with three specialists and validation node | Implemented & tested |
| Real MCP server/client via stdio with two read-only tools | Implemented & tested |
| BM25 sparse retrieval, source passages and no-hit abstention | Implemented & tested (small corpus) |
| Extractive source response and optional Ollama generation adapter | Baseline tested; local model integration not live-tested |
| Fixed, allow-listed SQL aggregation | Implemented & tested on SQLite |
| PostgreSQL schema, seed and persistence path | Implemented; integration test supplied, not executed locally |
| Approval/rejection with atomic status transition, history | Implemented & tested; no external side effects |
| Modern same-origin HTML/CSS/JS dashboard | Implemented; API/static asset tests and JS syntax checked; live browser rendering not verified |
| Docker/Compose and CI configuration | Supplied; container build and hosted CI not run here |
| API key option and input validation | Implemented & tested; not multi-user auth |
| Embedding/vector search, hybrid retrieval, reranking and file upload | Planned |
| Dynamic LLM-driven agent planning, multi-agent collaboration and durable workflow checkpoints | Planned |
| Real email and write-capable tools, OAuth, user roles, audit identity | Planned |
| Prompt-injection evaluation, PII redaction, observability and rate limits | Planned |

This is a routed specialist workflow, not an autonomous workforce. A deterministic router is deliberately predictable and testable. Approval is simulated, not delivery. RAG uses lexical BM25, not embeddings. Source passages are returned verbatim in the offline extractive baseline. Weak lexical matches can still produce irrelevant hits.

## Tests and evaluation

```bash
python -m pytest -q
python -m evaluation.run
```

Packaged verification: **9 passed, 1 skipped** (PostgreSQL integration; dedicated test DB needed). Tests include a genuine MCP subprocess and API flow, no-hit retrieval, approval replay, invalid input, authentication, and static asset serving. The CI workflow provisions a dedicated PostgreSQL service for the integration test; run it yourself on GitHub.

Smoke evaluation: **10/10 cases passed; 7/7 retrieval cases hit their expected first source; 10/10 routes correct**. Median workflow latency in that run: **3 ms** (direct tools, local SQLite and extractive baseline, excludes browser and MCP overhead). See [raw results](evaluation/latest_results.json). These are explicitly hand-authored, tiny synthetic examples; not independent production accuracy, hallucination rate, scalability or a comparison against other models. Re-run and report your own machine's measured results.

## API

| Method | Endpoint | Action |
|---|---|---|
| GET | /api/health | Configuration status |
| POST | /api/runs | question + route (auto, knowledge, analytics, draft) |
| GET | /api/runs | Most recent 20 runs |
| GET | /api/runs/{id} | Fetch a persisted run |
| POST | /api/runs/{id}/decision | approved or rejected |

Example PowerShell:
```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/runs -ContentType application/json -Body '{"question":"Show sales revenue by region"}'
```
For protected routes supply `X-API-Key`. The web interface accepts the key in memory only. See /docs for schema.

## Repository map

```
app/
  main.py            FastAPI endpoints and static frontend
  workflow.py        LangGraph state, router and specialist nodes
  retrieval.py       BM25 retrieval
  tool_server.py     MCP tools
  tools.py           MCP stdio client / direct adapter
  generator.py       Extractive baseline + Ollama
  store.py           SQL storage and fixed aggregate queries
  static/            Responsive browser frontend
data/                Five fictional policies and six sales rows
tests/               API, graph, MCP and DB tests
evaluation/          Ten fixtures, runner, measured results
docs/                Architecture, deployment, interview prep
.github/workflows/   CI definition
```

## Deployment and responsible use

See [deployment guide](docs/DEPLOYMENT.md) and [architecture details](docs/ARCHITECTURE.md). Do not expose the demo publicly with sensitive data: the optional shared API key is not multi-tenant access control; history reveals all demo tasks to any authorized caller. Use fictional data only. No cloud account or key is bundled. Use a secret manager, HTTPS, proper auth, per-user isolation, throttling, backups and security testing before production deployment. This is a portfolio starter, not a production-certified service.

## Career assets

- [Technical interview questions](docs/INTERVIEW.md)
- [Resume bullets and LinkedIn post](docs/PORTFOLIO.md)
- [Next development milestones](docs/ROADMAP.md)

Read and understand the code, personalize the project, run tests, and record your own live demo before claiming implementation experience. No job or salary outcome is implied.

MIT License; fictional policies and sales data are provided solely for this demonstration.
