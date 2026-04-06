FROM python:3.11-slim
WORKDIR /app

# Copy shared libraries first
COPY shared /app/shared

# Copy program files
COPY agents/programas/calculadora/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agents/programas/calculadora . 

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV PYTHONIOENCODING=UTF-8
ENV LANG C.UTF-8

EXPOSE 8201
CMD ["python", "api.py"]
