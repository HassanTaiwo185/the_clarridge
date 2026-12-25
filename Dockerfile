FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Production server: gunicorn instead of Django's development server (runserver), which is
# single-process, not hardened, and not meant for real traffic. Render passes the port in $PORT.
# 2 workers x 4 threads fits the 512 MB instance; --timeout covers slow Cloudinary uploads.
# (docker-compose.yml still uses runserver for local development, with auto-reload.)
CMD python manage.py migrate --noinput \
    && python manage.py collectstatic --noinput \
    && python manage.py create_default_superuser \
    && exec gunicorn config.wsgi:application \
        --bind 0.0.0.0:${PORT:-8000} \
        --workers ${WEB_CONCURRENCY:-2} \
        --threads 4 \
        --timeout 120 \
        --access-logfile - \
        --error-logfile -