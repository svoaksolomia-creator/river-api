# Образ для запуску RAG-агента (ЛР8) на Linux.
# На Windows Smart App Control блокує скомпільовані модулі LangGraph/LangChain,
# тому агент працює в контейнері.
FROM python:3.15-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=/usr/local/bin/python \
    UV_LINK_MODE=copy \
    PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
# --no-build: брати лише готові збірки бібліотек (wheels), нічого не компілювати
RUN uv sync --frozen --no-install-project --no-dev --group agent --no-build

COPY . .
ENTRYPOINT ["python", "-m", "river_agent"]