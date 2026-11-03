FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

WORKDIR /app

# Install system dependencies (curl for healthchecks if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . /app/

# Create non-root system user with valid home directory and adjust permissions
RUN addgroup --system --gid 1001 wintergroup \
    && adduser --system --uid 1001 --ingroup wintergroup --home /home/winteruser winteruser \
    && mkdir -p /home/winteruser /app/staticfiles \
    && chmod +x /app/entrypoint.sh \
    && chown -R winteruser:wintergroup /home/winteruser /app

# Collect static assets into /app/staticfiles for WhiteNoise serving
RUN DJANGO_DEBUG=True python manage.py collectstatic --noinput \
    && chown -R winteruser:wintergroup /app/staticfiles

USER winteruser
ENV HOME=/home/winteruser

EXPOSE 8000

# Entrypoint script handles migrations and starting Gunicorn
CMD ["/app/entrypoint.sh"]
