FROM python:3.11-slim
WORKDIR /app

COPY agents/cosmology/oraculo/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agents/cosmology/oraculo/ .
COPY shared/ ./shared/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 8101

CMD ["python", "api.py"]
