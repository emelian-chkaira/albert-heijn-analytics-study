# One container with everything, for hosting a public demo on Render (see render.yaml).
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

COPY backend/grocery grocery
COPY backend/open_data open_data

# Run without administrator rights; only data and models are writable.
RUN useradd --create-home app && mkdir data artifacts && chown app data artifacts
USER app
RUN python -m grocery.pipeline.run

COPY --from=web /app/dist web
# Settings for a server with 512 MB of memory. Document search needs its own model, so it is off.
ENV PUBLIC_DEMO=true FRONTEND_DIR=/app/web DOCUMENT_SEARCH=false \
    QUERY_MEMORY_LIMIT=64MB QUERY_THREADS=1 \
    SKLEARN_WORKING_MEMORY=32 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=2
EXPOSE 8080
CMD ["sh", "-c", "uvicorn grocery.api.app:app --host 0.0.0.0 --port ${PORT:-8080}"]
