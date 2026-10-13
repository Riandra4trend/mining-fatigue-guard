# Python services: the central API and the fleet simulator (one image, two commands in docker-compose.yml).
# The edge agent runs on the cab computer, not in this image.
FROM python:3.12-slim

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:${PATH}"

COPY --from=ghcr.io/astral-sh/uv:0.12.23 /uv /bin/uv

WORKDIR /app
COPY pyproject.toml uv.lock package.json .python-version ./
COPY contracts contracts
COPY edge edge
COPY central central
COPY simulator simulator
RUN uv sync --frozen --no-dev

RUN useradd --create-home --uid 10001 guard && mkdir -p /data && chown guard /data
USER guard

EXPOSE 8000
CMD ["python", "-m", "central_api", "serve"]
