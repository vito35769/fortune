FROM node:24-slim AS frontend
WORKDIR /build
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/scripts/ ./scripts/
RUN npm run scenes
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY scripts/serve.py scripts/report_store.py /app/scripts/
COPY --from=frontend /build/dist /app/web/dist
EXPOSE 8787
CMD ["python", "scripts/serve.py", "--reports", "/data", "--port", "8787"]
