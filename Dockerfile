FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_CACHE_DIR=/home/appuser/.cache/uv

WORKDIR /app

RUN pip install --no-cache-dir uv
RUN useradd --create-home --shell /bin/bash appuser
RUN mkdir -p /home/appuser/.cache/uv && chown -R appuser:appuser /home/appuser/.cache

COPY pyproject.toml uv.lock* ./
COPY README.md ./
COPY alembic ./alembic
COPY alembic.ini ./
COPY app ./app
COPY scraper ./scraper
COPY scrape.py ./

RUN uv sync --frozen --no-dev

RUN chown -R appuser:appuser /home/appuser/.cache /app

EXPOSE 8000

USER appuser

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
