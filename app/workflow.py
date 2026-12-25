"""LangGraph supervisor + specialist routing; drafting always requires approval."""
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from app.tools import call_tool
from app.generator import answer

class State(TypedDict, total=False):
    question: str
    requested_route: str
    route: str
    group: str
    answer: str
    evidence: list
    rows: list
    status: str
    generator: str
    warnings: list
    trace: list[str]

def supervisor(s: State):
    q = s["question"].lower()
    route = s["requested_route"]
    if route == "auto":
        if any(w in q for w in ("draft", "email", "reply")):
            route = "draft"
        elif any(w in q for w in ("sales", "revenue", "orders")):
            route = "analytics"
        else:
            route = "knowledge"
    group = "month" if "month" in q else "product" if "product" in q else "region"
    return {"route": route, "group":group, "trace":["supervisor → " + route]}

async def knowledge(s: State):
    hits = await call_tool("search_documents", {"query": s["question"]})
    output, mode, warnings = await answer(s["question"], hits)
    return {"answer":output, "evidence":hits, "generator":mode, "warnings":warnings,
            "status":"completed", "trace":s["trace"]+["document retrieval", "grounded response"]}

async def analytics(s: State):
    rows = await call_tool("sales_summary", {"group":s["group"]})
    total = sum(row["revenue_inr"] for row in rows)
    return {"rows":rows, "answer":f"Sample sales grouped by {s['group']}. Total revenue: INR {total:,}.",
            "status":"completed", "generator":"sql_template", "trace":s["trace"]+["allow-listed SQL aggregation"]}

async def draft(s: State):
    # No real sending capability. Evidence is attached to the draft; extractive baseline is reproducible.
    hits = await call_tool("search_documents", {"query":s["question"]})
    body, mode, warnings = await answer(s["question"], hits)
    return {"answer":"Subject: Follow-up on your request\n\nHello,\n\n"+body+"\n\nRegards,\nSupport team",
            "evidence":hits, "generator":mode, "warnings":warnings,
            "status":"awaiting_approval","trace":s["trace"]+["document retrieval","draft creation","review required"]}

def validate(s: State):
    if not s.get("answer"):
        raise ValueError("Empty agent output")
    return {"trace":s["trace"]+["response validation"]}

builder = StateGraph(State)
for name, node in [("supervisor",supervisor),("knowledge",knowledge),("analytics",analytics),("draft",draft),("validate",validate)]:
    builder.add_node(name,node)
builder.add_edge(START,"supervisor")
builder.add_conditional_edges("supervisor",lambda s:s["route"],{"knowledge":"knowledge","analytics":"analytics","draft":"draft"})
for node in ("knowledge","analytics","draft"):
    builder.add_edge(node,"validate")
builder.add_edge("validate",END)
graph = builder.compile()
