FROM python:3.11-slim
WORKDIR /app

COPY agents/story/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agents/story/ .
COPY shared/ ./shared/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 8001

CMD ["python", "api.py"]
