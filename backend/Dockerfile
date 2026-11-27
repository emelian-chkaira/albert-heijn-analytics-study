# Build from the project folder (see docker-compose.yml), because the image also carries
# the README and build journal that the assistant searches.
FROM python:3.12-slim

# uv installs the exact versions pinned in uv.lock.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app

# Dependencies first: this layer is cached until pyproject.toml or uv.lock change.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"

# Download the Hugging Face embedding model once, at build time (about 130 MB),
# so the container never needs the internet to start. Cached until the model changes.
ARG EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('${EMBEDDING_MODEL}', cache_dir='/app/models')"

COPY backend/grocery grocery
COPY backend/open_data open_data

# The documents the assistant searches (paths mirror the project layout).
COPY README.md knowledge/README.md
COPY docs/build-journal.html knowledge/docs/build-journal.html
COPY backend/open_data/README.md knowledge/backend/open_data/README.md
ENV KNOWLEDGE_ROOT=/app/knowledge MODELS_DIR=/app/models EMBEDDING_MODEL=${EMBEDDING_MODEL}
EXPOSE 8000

# On first start the database is empty, so the pipeline fills it (about a minute).
# On later starts --if-empty skips it. The document index is rebuilt on every start
# (a few seconds), so it always matches the documents in this image.
CMD ["sh", "-c", "python -m grocery.pipeline.run --if-empty && python -m grocery.pipeline.index_docs && uvicorn grocery.api.app:app --host 0.0.0.0 --port 8000"]
