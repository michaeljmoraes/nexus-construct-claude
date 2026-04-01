FROM python:3.11-slim
WORKDIR /app

COPY agents/cosmology/arquiteto/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agents/cosmology/arquiteto/ .
COPY shared/ ./shared/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 8100

CMD ["python", "api.py"]
