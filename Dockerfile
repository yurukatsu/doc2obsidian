# ==========================================================================
# Build stage: install Python dependencies only (proxy active)
# ==========================================================================
FROM python:3.13-slim AS build

ARG HTTP_PROXY=""
ARG HTTPS_PROXY=""
ARG NO_PROXY=""
ENV http_proxy=${HTTP_PROXY} \
    https_proxy=${HTTPS_PROXY} \
    no_proxy=${NO_PROXY}

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_CACHE=1

WORKDIR /app

COPY pyproject.toml uv.lock* ./
RUN uv sync --no-dev --no-install-project

COPY src/ src/
COPY README.md ./
RUN uv sync --no-dev

# ==========================================================================
# Runtime stage: no proxy, no uv, minimal image
# ==========================================================================
FROM python:3.13-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        tesseract-ocr \
        libmagic1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=build /app/.venv .venv
COPY src/ src/

EXPOSE 8000

CMD ["/app/.venv/bin/uvicorn", "doc2obsidian.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
