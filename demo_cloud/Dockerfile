FROM python:3.12-slim
WORKDIR /opt/agentwork
COPY requirements.txt ./requirements.txt
COPY demo_cloud/requirements.txt ./demo_cloud/requirements.txt
RUN python -m pip install --no-cache-dir -r demo_cloud/requirements.txt
COPY app ./app
COPY data ./data
COPY final_evaluation_results.txt final_test_results.txt ./
COPY demo_cloud ./demo_cloud
RUN useradd --create-home --uid 10001 demo
USER demo
ENV PYTHONUNBUFFERED=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
EXPOSE 8501
CMD ["python","-m","streamlit","run","demo_cloud/streamlit_app.py","--server.address=0.0.0.0","--server.port=8501","--server.headless=true"]
