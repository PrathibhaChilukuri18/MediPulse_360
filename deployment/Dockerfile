FROM node:24-alpine AS frontend-build

WORKDIR /build

COPY frontend/package*.json ./
RUN npm ci

COPY frontend/ ./

ENV VITE_API_URL=/api

RUN npm run build


FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=10000

WORKDIR /app

COPY backend/requirements.txt requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 10001 appuser && \
    mkdir -p /app/data /app/docs /app/logs && \
    chown -R appuser:appuser /app

COPY --chown=appuser:appuser backend /app/backend
COPY --chown=appuser:appuser automation /app/automation
COPY --chown=appuser:appuser docs /app/docs

COPY --chown=appuser:appuser deployment/bootstrap.py /app/deployment/bootstrap.py
COPY --chown=appuser:appuser deployment/render_app.py /app/deployment/render_app.py

COPY --chown=appuser:appuser deployment/fixtures/ml /app/data/gold/ml

COPY --from=frontend-build --chown=appuser:appuser /build/dist /app/frontend/dist

RUN groupadd -g 1000 rendersecrets && usermod -aG rendersecrets appuser

RUN groupadd -g 1000 rendersecrets && usermod -aG rendersecrets appuser

USER appuser

EXPOSE 10000

CMD ["sh", "-c", "python -m deployment.bootstrap && exec python -m uvicorn deployment.render_app:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1"]

