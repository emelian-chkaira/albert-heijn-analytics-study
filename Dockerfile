# One container with everything, for hosting a public demo (for example Google Cloud Run).
# For local development use docker-compose.yml instead.
#
# The data and models are built while the image is built, so the server starts quickly and
# every restart begins from the same clean state.

# Stage 1: the web pages.
FROM node:22-alpine AS web
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend .
RUN npm run build

# Stage 2: API, data, models and the built pages.
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"

ENV EMBEDDING_MODEL=BAAI/bge-small-en-v1.5 MODELS_DIR=/app/models KNOWLEDGE_ROOT=/app/knowledge
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('${EMBEDDING_MODEL}', cache_dir='/app/models')"

COPY backend/grocery grocery
COPY backend/open_data open_data
# The documents that "Document search" reads.
COPY README.md knowledge/README.md
COPY docs/build-journal.html knowledge/docs/build-journal.html
COPY backend/open_data/README.md knowledge/backend/open_data/README.md

# Run without administrator rights; only data and models are writable.
RUN useradd --create-home app && mkdir data artifacts && chown app data artifacts
USER app
RUN python -m grocery.pipeline.run && python -m grocery.pipeline.index_docs

COPY --from=web /app/dist web
ENV PUBLIC_DEMO=true FRONTEND_DIR=/app/web
EXPOSE 8080
CMD ["sh", "-c", "uvicorn grocery.api.app:app --host 0.0.0.0 --port ${PORT:-8080}"]
