from __future__ import annotations

import os
import sys
import time
from pathlib import Path
import streamlit as st

# Streamlit Community Cloud starts at repo root; support local direct launches too.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from backend import Backend, DemoError
from metrics import read_evaluation, read_tests, pct, count

st.set_page_config(page_title="AgentWork AI | Enterprise workflow lab", page_icon="⚙️", layout="wide")
# Streamlit secrets are operator-owned; only explicit configuration names are read.
try:
    for name in ("DEMO_GENERATOR", "DEMO_RETRIEVAL_MODE", "DEMO_TOOL_TRANSPORT",
                 "DEMO_MCP_TIMEOUT", "AGENTWORK_API_URL", "APP_API_KEY",
                 "GEMINI_API_KEY", "GEMINI_MODEL", "GEMINI_EMBEDDING_MODEL",
                 "SEMANTIC_THRESHOLD"):
        if name in st.secrets and name not in os.environ:
            os.environ[name] = str(st.secrets[name])
except FileNotFoundError:
    pass

EXAMPLES = {
    "Refund policy": "What is the refund policy?",
    "Sales by region": "Show sales revenue by region",
    "Draft for review": "Draft an email explaining the refund policy",
    "No evidence": "quasar zephyr xenolith",
}
REPO = "https://github.com/VVKSNHA19/AgentWork-AI"

@st.cache_resource
def backend():
    return Backend()


def graph_dot(route=None):
    nodes = {"start": "Request", "supervisor": "Supervisor", "knowledge": "Knowledge\nDocument retrieval",
             "analytics": "Analytics\nSQL aggregation", "draft": "Draft\nHuman review required",
             "validate": "Validate response", "end": "Result"}
    active = {"start", "supervisor", route, "validate", "end"} if route in ("knowledge", "analytics", "draft") else set()
    out = ['digraph {', 'rankdir=TB; bgcolor="transparent";',
           'node [shape=box style="rounded,filled" fontname="Arial" fontcolor="#0F172A" margin="0.17,0.1"];',
           'edge [color="#94A3B8"];']
    for name, label in nodes.items():
        color = "#C7F0E3" if name in active else "#E8EEF6"
        border = "#0F766E" if name in active else "#94A3B8"
        label = label.replace(chr(10), r"\n")
        out.append(f'{name} [label="{label}" fillcolor="{color}" color="{border}"];')
    edges = [("start","supervisor"), *[("supervisor", r) for r in ("knowledge","analytics","draft")],
             *[(r,"validate") for r in ("knowledge","analytics","draft")], ("validate","end")]
    for a,b in edges:
        if a in active and b in active:
            out.append(f'{a} -> {b} [color="#0F766E" penwidth=2.4];')
        else:
            out.append(f"{a} -> {b};")
    return "\n".join(out+["}"])


def render_run(run, index):
    c1, c2, c3 = st.columns(3)
    c1.metric("Route", run.get("route", "—"))
    c2.metric("Status", run.get("status", "—"))
    latency = run.get("latency_ms")
    c3.metric("Workflow latency", f"{latency} ms" if isinstance(latency, (float,int)) else "—")
    st.text(run.get("answer", "No answer returned."))
    st.caption(f"Response mode: {run.get('generator', 'not reported')}")
    for warning in run.get("warnings") or []:
        st.warning(str(warning))
    with st.expander("Evidence and retrieval scores", expanded=bool(run.get("evidence"))):
        evidence = run.get("evidence") or []
        if not evidence:
            st.info("No document evidence returned for this run.")
        for item in evidence:
            if isinstance(item, dict):
                st.text(f"Source: {item.get('source', 'not reported')}  |  score: {item.get('score', 'not reported')}")
                st.text(str(item.get("passage", "")))
            else:
                st.text(str(item))
        if evidence:
            st.caption("Retrieval ranking scores are not calibrated probabilities.")
    rows = run.get("rows") or []
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
        if all(isinstance(r,dict) and isinstance(r.get("revenue_inr"), (int,float)) for r in rows):
            import pandas as pd
            frame = pd.DataFrame(rows)
            label = next((k for k in ("group","region","month","product") if k in frame.columns), None)
            if label is not None:
                st.bar_chart(frame, x=label, y="revenue_inr")
    trace = run.get("trace") or []
    with st.expander("LangGraph execution trace and tool details"):
        if trace:
            for step in trace:
                st.text(str(step))
        else:
            st.caption("Trace was not returned.")
        # Tool names are mapped from inspected workflow implementation, not fabricated telemetry.
        route = run.get("route")
        tool = {"knowledge":"search_documents", "analytics":"sales_summary", "draft":"search_documents"}.get(route)
        if tool:
            st.code(tool, language=None)
            st.caption("Tool name inferred from the executed specialist's source code. Raw MCP events and per-tool timing are not exposed by the existing API.")
        st.json({k:run[k] for k in ("route","group","status","generator","trace","latency_ms") if k in run})
    if run.get("status") == "awaiting_approval":
        st.warning("Draft awaiting human review. Approval records a decision only; no email is sent.")
        a,b = st.columns(2)
        for col, decision, label in ((a,"approved","Approve draft"),(b,"rejected","Reject draft")):
            if col.button(label, key=f"{run['id']}-{decision}", width="stretch"):
                try:
                    updated = backend().get().decide(run["id"],decision)
                    st.session_state.messages[index]["run"] = {**run, **updated}
                    st.rerun()
                except DemoError as exc:
                    st.error(str(exc))

with st.sidebar:
    st.header("AgentWork AI")
    st.caption("Vivek Sinha · Portfolio demonstration")
    st.link_button("Source code on GitHub", REPO)
    st.divider()
    health = {}
    try:
        health = backend().get().health()
        if health.get("status") == "ok":
            st.success("FastAPI connected")
        else:
            st.warning("Backend did not report ready.")
    except DemoError as exc:
        st.error(str(exc))
    st.text(f"Transport: {health.get('transport','not available')}")
    st.text(f"Generator: {health.get('generator','not available')}")
    if not backend().external:
        st.caption("Configured retrieval: " + os.getenv("DEMO_RETRIEVAL_MODE","bm25") + " · temporary SQLite")
    else:
        st.caption("External backend; retrieval configuration not reported by the health endpoint.")
    st.divider()
    st.caption("Fictional sample data only. Do not enter sensitive or personal information. Queries may be stored temporarily by the backend.")
    if st.button("Clear this session", width="stretch"):
        st.session_state.messages = []
        st.rerun()

st.title("Enterprise workflow lab")
st.caption("LangGraph routing · grounded retrieval · SQL analytics · human-in-the-loop review")
workspace, evaluation, architecture = st.tabs(["Workspace", "Evaluation", "Architecture"])

if "messages" not in st.session_state:
    st.session_state.messages = []

with workspace:
    chat, flow = st.columns([1.75,1], gap="large")
    with chat:
        route = st.selectbox("Route", ["auto","knowledge","analytics","draft"], help="Auto uses the deterministic supervisor in the existing LangGraph workflow.")
        st.caption("Each question runs independently. Conversation history is displayed, not supplied to the model.")
        st.markdown("**Try an example**")
        choices = st.columns(2)
        example = None
        for i,(label,question) in enumerate(EXAMPLES.items()):
            if choices[i%2].button(label, key=f"example-{i}", width="stretch"):
                example = question
        question = st.chat_input("Ask a question about the sample enterprise data", max_chars=1000)
        prompt = question or example
        if prompt:
            now = time.monotonic()
            if now - st.session_state.get("last_request", -1000) < 2:
                st.warning("Please wait two seconds between requests.")
            else:
                st.session_state.last_request = now
                with st.spinner("Executing the existing FastAPI workflow..."):
                    try:
                        run = backend().execute(prompt, route)
                        st.session_state.messages.append({"question":prompt,"run":run})
                        st.session_state.messages = st.session_state.messages[-12:]
                    except DemoError as exc:
                        st.error(str(exc))
        if not st.session_state.messages:
            st.info("Choose a sample query or enter your own to see the actual workflow response.")
        for i,item in enumerate(st.session_state.messages):
            with st.chat_message("user"):
                st.text(item["question"])
            with st.chat_message("assistant"):
                render_run(item["run"],i)
    with flow:
        st.subheader("Routing map")
        latest = st.session_state.messages[-1]["run"] if st.session_state.messages else {}
        st.graphviz_chart(graph_dot(latest.get("route")), width="stretch")
        st.caption("Graph topology follows app/workflow.py. Highlight = returned route, not real-time node telemetry.")
        if latest.get("trace"):
            for step in latest["trace"]:
                st.text(str(step))

with evaluation:
    st.subheader("Committed evaluation evidence")
    data = read_evaluation()
    test = read_tests()
    if not data:
        st.warning("final_evaluation_results.txt is missing or invalid; no metrics shown.")
    cols = st.columns(4)
    cols[0].metric("Cases passed", f'{count(data.get("passed"))}/{count(data.get("cases"))}')
    cols[1].metric("Routing accuracy", pct(data.get("route_accuracy")))
    cols[2].metric("Hit@1", pct(data.get("hit_at_1")))
    cols[3].metric("Hit@3", pct(data.get("hit_at_3")))
    a,b,c = st.columns(3)
    a.metric("Retrieval cases", count(data.get("retrieval_cases")))
    latency = data.get("median_latency_ms")
    b.metric("Median evaluation latency", f"{latency:g} ms" if isinstance(latency,(int,float)) else "—")
    c.metric("Tests passed", count(test.get("passed")))
    st.caption(f"Tests skipped: {count(test.get('skipped'))} · evaluation mode: {data.get('mode','not recorded')}")
    st.info("Reported repository artifacts, not live reruns or cloud benchmarks. Small hand-written synthetic evaluation suite; live workflow latency is shown separately.")
    st.markdown(f"[Evaluation file]({REPO}/blob/main/final_evaluation_results.txt) · [Test file]({REPO}/blob/main/final_test_results.txt)")
    if data:
        with st.expander("Raw evaluation record"):
            st.json(data)

with architecture:
    st.subheader("Application architecture")
    st.markdown("Streamlit → FastAPI → LangGraph → read-only tools → fictional documents / sample sales database.")
    st.graphviz_chart(graph_dot(), width="stretch")
    st.markdown("""
**Knowledge:** document search and evidence-grounded answer.
**Analytics:** allow-listed SQL aggregation, not arbitrary SQL.
**Draft:** retrieval and draft creation; approval is recorded, never sent.
**Validation:** checks for a nonempty answer; it does not independently verify factual correctness.
""")
    st.caption("Default demo: extractive responses, BM25, MCP stdio and ephemeral SQLite. Optional Gemini/semantic modes require explicit operator configuration and verification. This is a portfolio prototype, not a production multi-tenant system.")
