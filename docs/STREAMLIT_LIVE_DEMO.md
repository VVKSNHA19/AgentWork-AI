# AgentWork AI — portfolio live demo

Repository inspected: https://github.com/VVKSNHA19/AgentWork-AI
Observed main commit: 841ac7237224bbe0a693456b047db7bb91f4e52c.

This add-on is designed for that source tree. It does not touch app/, frontend/dashboard.py, the existing Dockerfile, compose.yaml, root requirements or evaluation artifacts. It uses real existing routes from app/main.py: GET /api/health, POST /api/runs and POST /api/runs/{id}/decision. Its visualization follows app/workflow.py. Tool names are mapped from the specialist implementation, not invented raw MCP telemetry. Repository results are loaded from BOM-tolerant final_evaluation_results.txt and final_test_results.txt.

## 1. Install locally (Windows PowerShell)

Download and extract the zip. Copy the **demo_cloud** directory and **docs/STREAMLIT_LIVE_DEMO.md** into the current AgentWork-AI repository. Do not overwrite any pre-existing demo_cloud directory without reviewing it.

Open normal PowerShell:

```powershell
cd E:\Partition_Tools\AgentWork-AI
git status
git remote -v
git switch -c portfolio-live-demo
```

If the branch exists, run git switch portfolio-live-demo instead. Check the extracted directory paths before copying. The example assumes the ZIP is saved in Downloads and extracted to AgentWork_AI_Demo_Addon:

```powershell
$src = "$HOME\Downloads\AgentWork_AI_Demo_Addon"
Test-Path "$src\demo_cloud\streamlit_app.py"
Copy-Item "$src\demo_cloud" . -Recurse
Copy-Item "$src\docs\STREAMLIT_LIVE_DEMO.md" .\docs\
Test-Path .\demo_cloud\streamlit_app.py
```

Both Test-Path checks must be True. If necessary, adjust $src to the actual extracted directory. If you have not yet created .venv:

```powershell
py -3.12 -m venv .venv
```

Then use the environment directly, no execution-policy change needed:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\demo_cloud\requirements.txt
.\.venv\Scripts\python.exe -m pip install -r .\requirements-dev.txt
.\.venv\Scripts\python.exe -m compileall -q .\demo_cloud
Push-Location .\demo_cloud
..\.venv\Scripts\python.exe -m unittest -v test_bridge.py
Pop-Location
.\.venv\Scripts\python.exe -m pytest -q
```

Run the existing evaluation only if you want a fresh local measurement. It may update repository artifacts, so review git diff and never overwrite committed benchmark results unintentionally:

```powershell
.\.venv\Scripts\python.exe -m evaluation.run
```

### Start the new demo

```powershell
Remove-Item Env:AGENTWORK_API_URL -ErrorAction SilentlyContinue
$env:DEMO_GENERATOR = "extractive"
$env:DEMO_RETRIEVAL_MODE = "bm25"
$env:DEMO_TOOL_TRANSPORT = "mcp"
.\.venv\Scripts\python.exe -m streamlit run .\demo_cloud\streamlit_app.py
```

Open http://localhost:8501. The demo starts the existing Uvicorn backend on a random loopback port, creates an ephemeral SQLite database and uses an internal random API key. No separate backend command or Gemini API key is needed. No public history endpoint is used; only the current session's 12 recent interactions are shown. The backend may still record questions temporarily. Use only fictional input. Stop with Ctrl+C.

### Optional: use existing FastAPI server instead

Terminal 1:

```powershell
cd E:\Partition_Tools\AgentWork-AI
$env:GENERATOR = "extractive"
$env:RETRIEVAL_MODE = "bm25"
$env:TOOL_TRANSPORT = "mcp"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```powershell
cd E:\Partition_Tools\AgentWork-AI
$env:AGENTWORK_API_URL = "http://127.0.0.1:8000"
# If the backend was configured with APP_API_KEY, set the SAME key here privately.
.\.venv\Scripts\python.exe -m streamlit run .\demo_cloud\streamlit_app.py
```

Use only a trusted, fictional-data backend. External production backends require HTTPS. Never commit .env, secrets.toml, database files, or API keys. Do not allow user-controlled backend URLs. The external backend controls its own retention and configuration.

## 2. Acceptance checks before sharing

| Test | Expected |
|---|---|
| Sidebar health | status ok, transport mcp, generator extractive |
| Refund policy | knowledge route, actual source filename/passage and ranking score |
| Sales revenue by region | analytics route, actual SQL summary and rows |
| Draft an email explaining refund policy | draft route, awaiting_approval; approve/reject updates status, no sending |
| quasar zephyr xenolith | knowledge route, evidence abstention in default BM25 mode |
| Route visualization | selected specialist highlighted from returned route |
| Evaluation tab | reads committed data, not a live benchmark |
| Clear this session | clears displayed chat, does not erase backend records |
| Second private browser window | no other user's session history displayed |
| Restart | new ephemeral local SQLite database in embedded mode |

Do not claim cloud benchmark results until independently measured. Committed artifacts at inspected revision: 10/10 cases, 100% routing, 7 retrieval cases with Hit@1 and Hit@3 = 100%, median evaluation latency 1,020 ms in direct-tool extractive SQLite mode. Previous tests: 9 passed, 1 skipped. They do not establish production accuracy.

## 3. Push only added files

```powershell
git status --short
git add demo_cloud docs/STREAMLIT_LIVE_DEMO.md
git diff --cached --stat
git diff --cached
git commit -m "Add standalone Streamlit portfolio live demo"
git push -u origin portfolio-live-demo
```

Inspect staged output before committing. Avoid committing keys or local database files. Deploy from the feature branch; merging to main is not required. Once verified, use a pull request if you want to merge.

## 4. Streamlit Community Cloud

1. Open https://share.streamlit.io/ and sign in with GitHub.
2. Choose Create app / Deploy a public app from GitHub.
3. Repository: VVKSNHA19/AgentWork-AI.
4. Branch: portfolio-live-demo.
5. Main file path: demo_cloud/streamlit_app.py.
6. Choose Python 3.12 in Advanced settings. The entrypoint requirements file includes the root backend dependencies.
7. Choose an available subdomain, e.g. agentwork-ai-vivek. No URL is guaranteed until deployed.
8. Default mode needs no secrets. Optional explicit defaults:
```toml
DEMO_GENERATOR = "extractive"
DEMO_RETRIEVAL_MODE = "bm25"
DEMO_TOOL_TRANSPORT = "mcp"
```
9. Deploy and inspect logs. Wait for the sidebar's backend health. Execute the acceptance checks above and repeat from an incognito window.
10. Copy the actual public Streamlit URL into your resume and LinkedIn.

Docs: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
Dependencies: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies
Secrets: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management

**Cloud limitations:** This design uses a child Uvicorn process and MCP subprocesses, which require the host to permit subprocess spawning and loopback connections. Host resource limits, dependency availability, process cleanup and live behavior need testing. A cloud sleep/restart clears ephemeral data. If the platform cannot run the backend child process, deploy a separate HTTPS backend using the existing repo Dockerfile and configure AGENTWORK_API_URL and APP_API_KEY as Streamlit secrets instead. A shared API key is not production user authentication. Do not publish real customer or personal data. No hosted deployment was performed in preparation of this add-on.

## 5. Optional Docker demo

Build from the repository root with Docker Desktop running:

```powershell
docker build -f demo_cloud/Dockerfile -t agentwork-portfolio-demo .
docker run --rm -p 127.0.0.1:8501:8501 agentwork-portfolio-demo
```

Open http://localhost:8501. This does not replace the original Docker/Compose setup. The new Dockerfile was not built in the preparation environment.

## 6. Optional Gemini / hybrid mode (private testing)

The actual repository has Gemini integration, BM25 and semantic/hybrid retrieval in app/generator.py and app/retrieval.py. Default demo is intentionally extractive + BM25 and avoids API charges or credentials. If you want Gemini and hybrid search, use your own privately configured key, verify actual available generation and embedding model IDs against app/embeddings.py and app/generator.py, then set DEMO_GENERATOR=gemini and DEMO_RETRIEVAL_MODE=hybrid. Configure relevant model environment variables as supported by those files. The add-on sets RETRIEVAL_STRICT=1 in embedded mode so errors do not silently switch to BM25. Generation may return an explicitly labelled extractive fallback. Revert to defaults if cloud quota, billing, models or transport fail. Do not make paid API calls available to anonymous users without authentication and rate limits.

## 7. Troubleshooting

- Dependency resolution failure: use Python 3.12; check error log for exact conflicting or unavailable pin in root requirements; do not blindly upgrade working versions.
- Backend startup failure: look at terminal/Cloud logs; check root app/ and data/ are present and dependencies installed.
- MCP timeout: inspect logs; as a diagnostic only, set DEMO_TOOL_TRANSPORT=direct and restart the Streamlit process. The sidebar must then report direct; do not claim a live MCP call in that mode.
- Backend external 401: set the matching server-side APP_API_KEY (never expose it in the UI).
- Streamlit network errors: wait for startup, confirm port and health, or use external HTTPS backend.
- Metrics unavailable: ensure the named two committed files exist in repo root; never substitute guessed numbers.

## 8. Validation of the add-on itself

The Python source passed syntax compilation and five stdlib tests against a local HTTP stub (API contract, authorization error, input validation, decision endpoint and BOM-tolerant metrics parser). The actual repo clone was unavailable in the preparation environment due to a TLS certificate failure; repository files and contracts were inspected through the public GitHub browser. Streamlit and LangGraph were not installed in that environment. Therefore, no actual end-to-end workflow or browser rendering, Docker build, cloud deployment, or remote git push is claimed. Run the local acceptance checks before deployment.
