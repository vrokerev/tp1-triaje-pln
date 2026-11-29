FROM python:3.12-slim

WORKDIR /app

# Dependencias del sistema para psycopg/OCR si aplica
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.lock /app/backend/requirements.lock
RUN pip install --no-cache-dir -r /app/backend/requirements.lock

COPY backend /app/backend
RUN pip install --no-cache-dir --no-deps -e /app/backend

ENV PYTHONPATH=/app/backend

CMD ["sh", "-c", "alembic -c /app/backend/alembic.ini upgrade head && python -m app.demo_credentials && python -m app.demo_supervisor && uvicorn app.main:create_app --factory --app-dir backend --host 0.0.0.0 --port ${PORT:-10000}"]
