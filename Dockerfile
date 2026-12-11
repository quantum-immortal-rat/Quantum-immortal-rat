FROM node:24-bookworm-slim AS frontend
WORKDIR /build
COPY package.json package-lock.json ./
COPY frontend/package.json frontend/package.json
RUN npm ci
COPY frontend frontend
COPY scripts scripts
COPY backend backend
COPY behavior behavior
COPY quantum quantum
COPY vision vision
COPY verification verification
COPY tests tests
COPY deploy deploy
COPY worker worker
COPY .github .github
COPY pyproject.toml requirements.lock LICENSE .env.example .gitignore .dockerignore Dockerfile docker-compose.yml alembic.ini ./
COPY models models
COPY docs docs
COPY README.md README.md
COPY CONTRIBUTING.md SECURITY.md CITATION.cff .gitattributes Start-ImmortalRat.cmd ./
RUN npm run build

FROM python:3.11-slim-bookworm AS backend
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgomp1 ffmpeg && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml LICENSE alembic.ini ./
COPY backend backend
COPY behavior behavior
COPY quantum quantum
COPY vision vision
COPY verification verification
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir '.[learning,quantum]'
COPY models models
COPY frontend/public/research frontend/public/research
COPY --from=frontend /build/dist dist
RUN useradd --uid 10001 --create-home lab && mkdir -p /data && chown lab:lab /data
USER lab
EXPOSE 8000
CMD ["sh","-c","alembic upgrade head && exec uvicorn backend.app:app --host 0.0.0.0 --port 8000 --workers 1 --ws-max-size 4096 --no-access-log"]

FROM nginx:1.28-alpine AS web
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=frontend /build/dist /usr/share/nginx/html
EXPOSE 8080
