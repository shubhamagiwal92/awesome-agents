# Build from the repo root:
#   docker build -f apps/__NAME__/Dockerfile -t __NAME__ .
FROM python:3.13-slim

RUN pip install --no-cache-dir uv==0.13.7 && useradd --create-home agent

WORKDIR /app
COPY apps/__NAME__/pyproject.toml apps/__NAME__/uv.lock ./
RUN uv sync --locked --no-dev --no-cache

COPY apps/__NAME__/src ./src
COPY plugins/__NAME__/skills/__NAME__/SKILL.md ./SKILL.md

ENV SKILL_PATH=/app/SKILL.md
USER agent
ENTRYPOINT ["/app/.venv/bin/python", "src/main.py"]
