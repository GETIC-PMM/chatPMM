FROM python:3.12-slim-bookworm AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_LINK_MODE=copy
ENV UV_COMPILE_BYTECODE=1
ENV UV_INSECURE_HOST=pip.cpic.tcu.gov.br

WORKDIR /app

# Instala apenas as dependências, isso pode reduz bastante o tempo de build
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --no-dev --no-editable

# Instala o restante do programa sem as suas dependências a fim de otimizar o uso do
# cache layer
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=./src,target=./src \
    uv sync --frozen --no-dev --no-editable

FROM registry.rancher.tcu.gov.br/aplicacoes/openai-azure-backend-base-image:sha-e4018dc

RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN which pdftotext && echo "pdftotext is installed" || echo "pdftotext is NOT installed"

COPY --from=builder /app/.venv /app/.venv
COPY ./resources/MODELO.docx /app/resources/MODELO.docx
COPY ./src /app/src

ENV PATH="/app/.venv/bin:/root/.local/bin:/opt/libreoffice24.2/program:$PATH"

ENTRYPOINT ["fastapi", "run", "src/main.py"]
