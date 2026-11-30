FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.6 /uv /uvx /bin/

WORKDIR /app

# Install Python dependencies first for better layer caching
COPY backend/pyproject.toml backend/uv.lock /app/backend/
RUN uv sync --project /app/backend --frozen --no-dev

# Copy application source, workflows, and model knowledge
COPY backend/app /app/backend/app
COPY workflows /app/workflows
COPY knowledge /app/knowledge

RUN mkdir -p /app/storage

ENV PYTHONPATH=/app/backend \
    PYTHONUNBUFFERED=1 \
    ATELIER_HOST=0.0.0.0 \
    ATELIER_PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

CMD ["/app/backend/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
