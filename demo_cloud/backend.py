"""Portfolio-only API bridge. Existing AgentWork backend remains unchanged."""
from __future__ import annotations

import atexit
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parents[1]
ROUTES = ("auto", "knowledge", "analytics", "draft")


class DemoError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Api:
    def __init__(self, url: str, key: str = ""):
        self.url = url.rstrip("/")
        parsed = urlsplit(self.url)
        if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("", "/"):
            raise DemoError("Configure a backend origin, without paths or credentials.")
        if not parsed.hostname or (parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")
        )):
            raise DemoError("Backend must use HTTPS or local loopback HTTP.")
        self.key = key
        self.opener = build_opener(NoRedirect())

    def request(self, method: str, path: str, payload=None, timeout=125):
        headers = {"Accept": "application/json"}
        if self.key:
            headers["X-API-Key"] = self.key
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = Request(self.url + path, data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=timeout) as res:
                raw = res.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise DemoError("Backend response exceeds the demo size limit.")
                result = json.loads(raw)
                if not isinstance(result, dict):
                    raise DemoError("Unexpected backend response format.")
                return result
        except HTTPError as exc:
            messages = {401: "Backend API key rejected.", 409: "The draft is no longer awaiting approval.",
                        422: "The backend rejected the input.", 503: "The workflow is unavailable; check backend logs."}
            raise DemoError(messages.get(exc.code, f"Backend HTTP error {exc.code}.")) from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise DemoError("Backend unavailable or returned invalid JSON. Check configuration and server logs.") from None

    def health(self, timeout=4):
        return self.request("GET", "/api/health", timeout=timeout)

    def run(self, question, route="auto"):
        question = question.strip()
        if not 3 <= len(question) <= 1000 or route not in ROUTES:
            raise DemoError("Enter 3–1000 characters and choose a valid route.")
        result = self.request("POST", "/api/runs", {"question": question, "route": route})
        if not isinstance(result.get("answer"), str) or not isinstance(result.get("id"), str):
            raise DemoError("Response missing required run fields.")
        return result

    def decide(self, run_id, decision):
        # Only accept a backend-generated UUID and a literal decision.
        import uuid
        try:
            run_id = str(uuid.UUID(run_id))
        except (ValueError, TypeError, AttributeError):
            raise DemoError("Invalid run identifier.") from None
        if decision not in ("approved", "rejected"):
            raise DemoError("Invalid decision.")
        return self.request("POST", f"/api/runs/{run_id}/decision", {"decision": decision})


class Backend:
    """One loopback process per Streamlit worker; ephemeral fictional-data DB."""
    def __init__(self):
        self.lock = threading.Lock()
        self.slots = threading.BoundedSemaphore(2)
        self.process = None
        self.temp = None
        self.api = None
        self.external = bool(os.getenv("AGENTWORK_API_URL", "").strip())
        atexit.register(self.close)

    def close(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=5)
            self.process = None
        self.api = None
        if self.temp is not None:
            self.temp.cleanup()
            self.temp = None

    def get(self):
        with self.lock:
            if self.external:
                if self.api is None:
                    self.api = Api(os.environ["AGENTWORK_API_URL"], os.getenv("APP_API_KEY", ""))
                return self.api
            if self.api and self.process and self.process.poll() is None:
                return self.api
            self.close()
            self.temp = tempfile.TemporaryDirectory(prefix="agentwork-demo-")
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            key = secrets.token_urlsafe(32)
            env = dict(os.environ)
            # Explicit defaults prevent .env from silently selecting paid/external modes.
            env.update(
                APP_API_KEY=key,
                DATABASE_URL=str(Path(self.temp.name) / "demo.db"),
                GENERATOR=os.getenv("DEMO_GENERATOR", "extractive"),
                RETRIEVAL_MODE=os.getenv("DEMO_RETRIEVAL_MODE", "bm25"),
                TOOL_TRANSPORT=os.getenv("DEMO_TOOL_TRANSPORT", "mcp"),
                MCP_TIMEOUT=os.getenv("DEMO_MCP_TIMEOUT", "45"),
                RETRIEVAL_STRICT="1",
            )
            try:
                self.process = subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                     "--port", str(port), "--log-level", "warning", "--no-access-log"],
                    cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                )
                self.api = Api(f"http://127.0.0.1:{port}", key)
                until = time.monotonic() + 45
                while time.monotonic() < until:
                    if self.process.poll() is not None:
                        break
                    try:
                        if self.api.health(timeout=1).get("status") == "ok":
                            return self.api
                    except DemoError:
                        pass
                    time.sleep(.35)
            except OSError:
                pass
            self.close()
            raise DemoError("Local FastAPI startup failed. Check dependencies and backend logs.")

    def execute(self, question, route):
        if not self.slots.acquire(blocking=False):
            raise DemoError("Demo is busy. Please retry shortly.")
        try:
            return self.get().run(question, route)
        finally:
            self.slots.release()
