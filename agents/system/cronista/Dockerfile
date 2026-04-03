FROM python:3.11-slim
WORKDIR /app

COPY agents/system/cronista/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shared/ ./shared/
COPY agents/system/cronista/ .

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 9003

CMD ["python", "api.py"]
