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
EXPOSE 8000
CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
