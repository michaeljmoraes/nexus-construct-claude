FROM python:3.11-slim
WORKDIR /app

COPY agents/system/pesquisador/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shared/ ./shared/
COPY agents/system/pesquisador/ .

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 9006

CMD ["python", "api.py"]
