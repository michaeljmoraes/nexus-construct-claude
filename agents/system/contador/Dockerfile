FROM python:3.11-slim
WORKDIR /app

COPY agents/system/contador/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shared/ ./shared/
COPY agents/system/contador/ .

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 9001

CMD ["python", "api.py"]
