FROM python:3.11-slim
WORKDIR /app

COPY agents/cosmology/zelador/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agents/cosmology/zelador/ .
COPY shared/ ./shared/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 9002

CMD ["python", "api.py"]
