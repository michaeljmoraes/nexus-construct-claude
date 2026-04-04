FROM python:3.11-slim
WORKDIR /app

COPY agents/flynn/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agents/flynn/ .
COPY shared/ ./shared/
COPY tools/nx_agent_creation_checklist.py ./tools/nx_agent_creation_checklist.py
COPY scripts/temp_tools/monitor_creation_flow.py ./scripts/temp_tools/monitor_creation_flow.py

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 8090
EXPOSE 8091

CMD ["python", "api.py"]
