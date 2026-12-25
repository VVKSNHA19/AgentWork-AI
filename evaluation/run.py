"""Offline smoke evaluation, not a benchmark of generalization."""
import json
import os
import tempfile
from pathlib import Path
from statistics import median
from fastapi.testclient import TestClient
from app.main import app

def main():
    cases=json.loads(Path(__file__).with_name("cases.json").read_text())
    results=[]
    os.environ["GENERATOR"]="extractive"
    os.environ["TOOL_TRANSPORT"]="direct"
    os.environ.pop("APP_API_KEY",None)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"]=str(Path(tmp)/"eval.db")
        with TestClient(app) as client:
            for case in cases:
                r=client.post("/api/runs",json={"question":case["question"]})
                r.raise_for_status()
                out=r.json()
                source=case.get("source")
                hit=any(h["source"]==source for h in out["evidence"]) if source else None
                first=bool(out["evidence"] and out["evidence"][0]["source"]==source) if source else None
                checks={"route":out["route"]==case["route"]}
                if source: checks["retrieval"]=hit
                if "contains" in case:checks["answer_contains"]=case["contains"].lower() in out["answer"].lower()
                if "status" in case:checks["status"]=case["status"]==out["status"]
                if "total" in case:checks["total"]=sum(x["revenue_inr"] for x in out["rows"])==case["total"]
                if case.get("abstain"):checks["abstained"]=out["generator"]=="abstained"
                results.append({"question":case["question"],"checks":checks,"hit_at_3":hit,
                                "hit_at_1":first,"passed":all(checks.values()),"latency_ms":out["latency_ms"]})
    retrieval=[r for r in results if r["hit_at_3"] is not None]
    summary={"cases":len(results),"passed":sum(r["passed"] for r in results),
             "route_accuracy":sum(r["checks"]["route"] for r in results)/len(results),
             "retrieval_cases":len(retrieval),
             "hit_at_3":sum(r["hit_at_3"] for r in retrieval)/len(retrieval),
             "hit_at_1":sum(r["hit_at_1"] for r in retrieval)/len(retrieval),
             "median_latency_ms":median(r["latency_ms"] for r in results),
             "mode":"extractive, direct tools, SQLite; synthetic hand-written cases"}
    report={"summary":summary,"results":results}
    Path(__file__).with_name("latest_results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(summary,indent=2))
    if summary["passed"]!=summary["cases"]:raise SystemExit(1)

if __name__=="__main__": main()
