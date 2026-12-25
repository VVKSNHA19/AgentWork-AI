import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import store
from app.retrieval import retrieve

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv("DATABASE_URL",str(tmp_path/"test.db"))
    monkeypatch.setenv("TOOL_TRANSPORT","direct")
    monkeypatch.setenv("GENERATOR","extractive")
    monkeypatch.delenv("APP_API_KEY",raising=False)
    with TestClient(app) as c:
        yield c

def run(client,question,route="auto"):
    response=client.post("/api/runs",json={"question":question,"route":route})
    assert response.status_code==200,response.text
    return response.json()

def test_rag(client):
    result=run(client,"What is the refund policy?")
    assert result["route"]=="knowledge"
    assert result["evidence"][0]["source"]=="refunds.txt"
    assert "14 calendar days" in result["answer"]
    assert client.get("/api/runs/"+result["id"]).json()["id"]==result["id"]

def test_abstention(client):
    result=run(client,"quasar zephyr xenolith")
    assert result["generator"]=="abstained"
    assert not result["evidence"]

def test_analytics(client):
    result=run(client,"Show sales revenue by region")
    assert result["route"]=="analytics"
    assert result["rows"]==[{"label":"East","revenue_inr":340000,"orders":130},
                            {"label":"West","revenue_inr":440000,"orders":190}]

def test_review(client):
    result=run(client,"Draft an email about refunds")
    assert result["status"]=="awaiting_approval"
    path="/api/runs/"+result["id"]+"/decision"
    assert client.post(path,json={"decision":"approved"}).json()["status"]=="approved"
    assert client.post(path,json={"decision":"rejected"}).status_code==409
    assert client.get("/api/runs").json()[0]["status"]=="approved"

def test_reject(client):
    result=run(client,"Draft email about refund policy")
    assert client.post("/api/runs/"+result["id"]+"/decision",json={"decision":"rejected"}).json()["status"]=="rejected"

def test_invalid(client):
    assert client.post("/api/runs",json={"question":"  ","route":"unknown"}).status_code==422
    assert client.get("/api/runs/nonexistent").status_code==404
    with pytest.raises(KeyError):
        store.aggregate("region; DROP TABLE sales")

def test_api_key(client,monkeypatch):
    monkeypatch.setenv("APP_API_KEY","test-secret")
    assert client.get("/api/runs").status_code==401
    assert client.get("/api/runs",headers={"X-API-Key":"test-secret"}).status_code==200

def test_mcp(client,monkeypatch):
    monkeypatch.setenv("TOOL_TRANSPORT","mcp")
    r=run(client,"What is the refund policy?")
    assert r["evidence"][0]["source"]=="refunds.txt"
    r=run(client,"Sales by product")
    assert sum(x["revenue_inr"] for x in r["rows"])==780000

def test_frontend(client):
    assert "AgentWork" in client.get("/").text
    assert client.get("/app.js").status_code==200

def test_postgres(monkeypatch):
    url=os.getenv("TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Set TEST_POSTGRES_URL to a dedicated empty test database")
    monkeypatch.setenv("DATABASE_URL",url)
    monkeypatch.setenv("TOOL_TRANSPORT","direct")
    with TestClient(app) as client:
        result=run(client,"Sales by region")
        assert sum(r["revenue_inr"] for r in result["rows"])==780000
        assert client.get("/api/runs/"+result["id"]).json()["id"]==result["id"]
