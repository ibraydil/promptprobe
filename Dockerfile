FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src src
COPY demo_target demo_target
RUN uv sync --frozen --no-dev --extra demo
EXPOSE 8000
HEALTHCHECK --interval=2s --start-period=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uv", "run", "--no-sync", "uvicorn", "demo_target.app:app", "--host", "0.0.0.0", "--port", "8000"]
