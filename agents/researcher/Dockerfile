FROM python:3.11-slim
WORKDIR /app

COPY agents/researcher/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agents/researcher/ .
COPY shared/ ./shared/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 8002

CMD ["python", "api.py"]
