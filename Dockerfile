FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# System deps: psycopg2, opencv (headless), deepface
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY bvs/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bvs/ .

# Make entrypoint executable
RUN chmod +x render-start.sh

EXPOSE ${PORT}

# render-start.sh: migrate → collectstatic → gunicorn
CMD ["./render-start.sh"]
