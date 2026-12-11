FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TICKET_DB=/data/tickets.sqlite3 \
    PORT=8000
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY --from=frontend /build/dist ./frontend/dist
CMD ["sh", "-ec", "if [ ! -f \"$TICKET_DB\" ]; then python -m backend.manage seed; fi; exec python -m uvicorn backend.app:create_default_app --factory --host 0.0.0.0 --port \"$PORT\""]
