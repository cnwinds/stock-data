FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md /app/
COPY services /app/services
COPY shared /app/shared
COPY scripts /app/scripts
COPY docs /app/docs
COPY sql /app/sql
COPY .env.example /app/.env.example

RUN pip install --no-cache-dir --upgrade pip setuptools wheel \
    && pip install --no-cache-dir -e .

CMD ["uvicorn", "services.api.app.main:app", "--host", "0.0.0.0", "--port", "8080"]
