# AI School Intelligence — Production image
# Built with multi-stage: builder + runtime for smaller final image.

FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install build deps for psycopg2 / Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip wheel --wheel-dir=/wheels -r requirements.txt


FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings

WORKDIR /app

# Runtime libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 libjpeg62-turbo zlib1g \
    && rm -rf /var/lib/apt/lists/*

# Copy wheels from builder
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir --no-index --find-links=/wheels /wheels/* \
    && rm -rf /wheels

# Copy project
COPY . /app/

# Collect static
RUN mkdir -p /app/staticfiles /app/media \
    && DJANGO_DEBUG=False python manage.py collectstatic --noinput || true

EXPOSE 8000

# Run migrations + gunicorn
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py seed_data && gunicorn -c gunicorn.py config.wsgi:application"]
