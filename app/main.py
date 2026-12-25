import os
import secrets
import time
import uuid
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.config import ROOT
from app import store
from app.workflow import graph

logger = logging.getLogger("agentwork")
@asynccontextmanager
async def lifespan(app):
    store.initialize()
    yield

app = FastAPI(title="AgentWork AI",version="0.1.0",lifespan=lifespan)

def authorize(x_api_key: str | None = Header(default=None)):
    required = os.getenv("APP_API_KEY", "")
    if required and not secrets.compare_digest(x_api_key or "", required):
        raise HTTPException(401,"Invalid API key")

class Task(BaseModel):
    question: str = Field(min_length=3,max_length=1000)
    route: Literal["auto","knowledge","analytics","draft"] = "auto"

class Decision(BaseModel):
    decision: Literal["approved","rejected"]

@app.get("/api/health")
def health():
    return {"status":"ok","generator":os.getenv("GENERATOR","extractive"),
            "transport":os.getenv("TOOL_TRANSPORT","mcp")}

@app.post("/api/runs",dependencies=[Depends(authorize)])
async def create_run(task:Task):
    q = task.question.strip()
    if len(q)<3:
        raise HTTPException(422,"Enter a meaningful question.")
    start = time.perf_counter()
    try:
        result = await graph.ainvoke({"question":q,"requested_route":task.route})
        run = {"id":str(uuid.uuid4()),"created_at":datetime.now(timezone.utc).isoformat(),
               "latency_ms":round((time.perf_counter()-start)*1000), "evidence":[], "rows":[],
               "warnings":[], **result}
        store.save(run)
        return run
    except Exception:
        logger.exception("Workflow failed")
        raise HTTPException(503,"Workflow failed; check the server logs and configuration.") from None

@app.get("/api/runs",dependencies=[Depends(authorize)])
def list_runs():
    return store.history()

@app.get("/api/runs/{run_id}",dependencies=[Depends(authorize)])
def get_run(run_id:str):
    run=store.get(run_id)
    if not run:
        raise HTTPException(404,"Run not found")
    return run

@app.post("/api/runs/{run_id}/decision",dependencies=[Depends(authorize)])
def decision(run_id:str,body:Decision):
    if not store.get(run_id):
        raise HTTPException(404,"Run not found")
    run=store.decide(run_id,body.decision)
    if not run:
        raise HTTPException(409,"Run is not awaiting approval")
    return run

app.mount("/",StaticFiles(directory=ROOT/"app"/"static",html=True),name="frontend")
