FROM node:22-alpine AS frontend
WORKDIR /app
COPY package.json package-lock.json ./
COPY scripts/copy-engine.js ./scripts/copy-engine.js
RUN npm ci
COPY index.html vite.config.js ./
COPY src ./src
COPY public ./public
COPY scripts ./scripts
RUN npm run build

FROM python:3.11-slim AS app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt
COPY backend/app /app/backend/app
COPY --from=frontend /app/dist /app/frontend-dist
RUN useradd --create-home --uid 1000 appuser && chown -R appuser:appuser /app/backend
USER appuser
WORKDIR /app/backend
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
