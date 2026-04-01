FROM python:3.11-slim
WORKDIR /app

COPY agents/cosmology/deus_ex_machina/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agents/cosmology/deus_ex_machina/ .
COPY shared/ ./shared/

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
EXPOSE 8114

CMD ["python", "api.py"]
