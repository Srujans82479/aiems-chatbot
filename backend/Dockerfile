FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.cache/huggingface

COPY requirements.txt .
RUN grep -vE '^(pytest|ruff)' requirements.txt > requirements.prod.txt \
    && pip install --no-cache-dir -r requirements.prod.txt \
    && rm requirements.prod.txt

RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /app/data /app/knowledge_base /app/.cache/huggingface \
    && chown -R appuser:appuser /app

COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser knowledge_base ./knowledge_base

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
