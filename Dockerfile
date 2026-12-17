FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY pyproject.toml ./
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./
COPY scripts ./scripts

RUN pip install --upgrade pip && \
    pip install --no-cache-dir . && \
    chmod +x /app/scripts/entrypoint.sh && \
    chown -R appuser:appgroup /app

USER appuser

CMD ["/app/scripts/entrypoint.sh"]
