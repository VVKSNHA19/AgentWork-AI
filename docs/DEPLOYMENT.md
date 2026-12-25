# Deployment options and security

## 1. Free local demonstration (recommended)
Follow README's Python commands. SQLite and BM25 require no hosted services. Use sample-only data. No monthly hosting or API subscription is necessary, though electricity and optional model downloads are your own costs. For an interview, share your screen and show all three workflows. This is the simplest path on Windows.

## 2. Local production-style Compose
Use Docker Compose as documented in README. PostgreSQL and FastAPI run in separate containers and communicate over their private network. The host binding is localhost-only. Validate by opening /api/health, running sales analytics, restarting the app and checking history. The provided Compose config was not executed in the packaging environment (no Docker). Keep database passwords URL-safe or percent-encode them in a customized connection string.

## 3. Hosted portfolio preview
Use a container host that supports Dockerfiles and a managed PostgreSQL instance. Check current pricing directly before signing up; free tiers and sleep limits can change. The host must route HTTPS to port 8000. Configure DATABASE_URL with the provider connection string (including any required sslmode), TOOL_TRANSPORT=mcp, GENERATOR=extractive, and a randomly generated APP_API_KEY. Do not upload .env. Ensure outbound traffic is appropriately restricted. A shared key is only a small demo gate; use synthetic data. Do not expose private documents or real business data.

A static host alone cannot run FastAPI, LangGraph or MCP subprocesses. Serverless systems may restrict long-lived subprocesses or local disk persistence; a small always-on container is easier. Direct transport is available for environments that cannot start MCP subprocesses, but document this honestly. Hosted SQLite on ephemeral storage loses history. PostgreSQL is preferable.

## 4. Release checklist
- Run pytest and evaluation with the same dependency versions.
- Build Docker image and smoke test each workflow and persistence.
- Rotate sample credentials; require HTTPS.
- Add identity, ownership checks, per-user data isolation, rate limits, request-size limits and backups.
- Add health/readiness checks for database and tools; the current health route reports configuration only.
- Keep logs free of user data and secrets. Review dependency advisories.
- Enable model monitoring and human review before connecting any real write action.
- Verify cleanup, restart and failure behavior. Never present the sandbox as a hardened enterprise system.

No public deployment or live hosted URL is included.
