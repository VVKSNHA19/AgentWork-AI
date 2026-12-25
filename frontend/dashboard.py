
import os
import requests
import streamlit as st

st.set_page_config(
    page_title="AgentWork AI",
    page_icon="🤖",
    layout="wide"
)

BASE_URL = os.getenv(
    "AGENTWORK_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

headers = {}
api_key = os.getenv("APP_API_KEY")

if api_key:
    headers["x-api-key"] = api_key


def api(method, path, payload=None):
    response = requests.request(
        method,
        f"{BASE_URL}{path}",
        json=payload,
        headers=headers,
        timeout=180
    )
    response.raise_for_status()
    return response.json()


st.title("🤖 AgentWork AI")
st.caption("Intelligent Enterprise Automation Platform")

with st.sidebar:
    st.header("System information")

    try:
        health = api("GET", "/api/health")
        st.success("Backend connected")
        st.write("Generator:", health.get("generator"))
        st.write("Transport:", health.get("transport"))
    except requests.RequestException as exc:
        st.error(f"Backend unavailable: {exc}")

    st.divider()
    st.write("FastAPI • LangGraph • MCP")
    st.write("Hybrid RAG • PostgreSQL • Docker")

    st.caption("Local evaluation: 10/10")
    st.caption("Docker functional evaluation: 11/11")

tab1, tab2 = st.tabs([
    "Agent Workspace",
    "Run History"
])

with tab1:
    route = st.selectbox(
        "Select agent",
        ["auto", "knowledge", "analytics", "draft"]
    )

    question = st.text_area(
        "Enter your question",
        placeholder="Can I get my money back?",
        max_chars=1000
    )

    if st.button("Execute Agent", type="primary"):
        if len(question.strip()) < 3:
            st.warning("Enter a valid question.")
        else:
            try:
                with st.spinner("Executing agent workflow..."):
                    st.session_state["result"] = api(
                        "POST",
                        "/api/runs",
                        {
                            "question": question.strip(),
                            "route": route
                        }
                    )
            except requests.RequestException as exc:
                st.error(str(exc))

    result = st.session_state.get("result")

    if result:
        st.divider()

        c1, c2, c3 = st.columns(3)

        c1.metric("Route", result.get("route", "N/A"))
        c2.metric("Status", result.get("status", "N/A"))
        c3.metric(
            "Latency",
            f"{result.get('latency_ms', 0)} ms"
        )

        st.subheader("Agent Response")
        st.write(result.get("answer", ""))

        st.caption(
            f"Generator: {result.get('generator', 'N/A')}"
        )

        for warning in result.get("warnings") or []:
            st.warning(warning)

        evidence = result.get("evidence") or []

        if evidence:
            with st.expander("Source Evidence", expanded=True):
                for item in evidence:
                    st.markdown(
                        f"**{item.get('source', 'Source')}**"
                    )
                    st.write(item.get("passage", ""))
                    st.caption(
                        f"Retrieval score: {item.get('score')}"
                    )

        rows = result.get("rows") or []

        if rows:
            st.subheader("Analytics Results")
            st.dataframe(rows, use_container_width=True)

        with st.expander("Agent Execution Trace"):
            for index, step in enumerate(
                result.get("trace") or [], 1
            ):
                st.write(f"{index}. {step}")

        if result.get("status") == "awaiting_approval":
            st.warning("Human approval required")

            run_id = result.get("run_id") or result.get("id")

            if run_id:
                left, right = st.columns(2)

                approve = left.button("Approve Draft")
                reject = right.button("Reject Draft")

                if approve or reject:
                    decision = (
                        "approved" if approve else "rejected"
                    )

                    try:
                        api(
                            "POST",
                            f"/api/runs/{run_id}/decision",
                            {"decision": decision}
                        )

                        st.session_state["result"] = api(
                            "GET",
                            f"/api/runs/{run_id}"
                        )

                        st.rerun()

                    except requests.RequestException as exc:
                        st.error(str(exc))
            else:
                st.error("Run ID missing from API response.")

        with st.expander("Raw API Response"):
            st.json(result)

with tab2:
    st.subheader("Previous Agent Runs")

    if st.button("Load Run History"):
        try:
            history = api("GET", "/api/runs")

            if isinstance(history, list):
                st.dataframe(
                    history,
                    use_container_width=True
                )
            else:
                st.json(history)

        except requests.RequestException as exc:
            st.error(str(exc))
