FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps that some Python wheels need at runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy backend source. data/readmes/ ships baked in so the bot can rebuild
# its Chroma collection on cold start without needing a GitHub PAT in prod.
COPY . .

# Render injects PORT; default to 8000 for local docker run.
ENV PORT=8000 \
    CHROMA_PERSIST_DIR=/var/data/chroma_db \
    SQLITE_DB_PATH=/var/data/chatbot.db \
    ANONYMIZED_TELEMETRY=False

RUN mkdir -p /var/data

EXPOSE 8000

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
