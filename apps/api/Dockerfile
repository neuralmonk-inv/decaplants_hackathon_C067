FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY apps ./apps
COPY data ./data
COPY tools ./tools
COPY docs ./docs
COPY submission ./submission
COPY experiments/plan.json experiments/log.json experiments/workflow_trace.json ./experiments/

ENV PYTHONPATH=/app/src
ENV FASTEMBED_CACHE_PATH=/app/.cache/fastembed
RUN python -c "from fastembed import SparseTextEmbedding, TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5'); SparseTextEmbedding('Qdrant/bm25')"
EXPOSE 8080
CMD ["sh", "-c", "uvicorn apps.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
