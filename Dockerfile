FROM node:24-slim AS frontend
WORKDIR /muestra/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/index.html frontend/tsconfig.json frontend/playwright.config.ts ./
COPY frontend/src ./src
COPY frontend/tests ./tests
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /muestra
COPY requirements.lock ./
RUN pip install --no-cache-dir -r requirements.lock
COPY firered ./firered
COPY migrations ./migrations
COPY --from=frontend /muestra/frontend/dist ./frontend/dist
USER 10001:10001
CMD ["sh", "-c", "python -m firered.preparar && exec python -m uvicorn firered.api:app --host 0.0.0.0 --port 8077"]
