FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/requirements.txt /app/requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 10001 appuser && \
    mkdir -p /app/data /app/docs /app/logs && \
    chown -R appuser:appuser /app

COPY --chown=appuser:appuser backend /app/backend
COPY --chown=appuser:appuser automation /app/automation

USER appuser

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
