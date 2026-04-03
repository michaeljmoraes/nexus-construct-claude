FROM python:3.11-slim
WORKDIR /app

COPY agents/system/arbitro/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shared/ ./shared/
COPY agents/system/arbitro/ .

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 9004

CMD ["python", "api.py"]
