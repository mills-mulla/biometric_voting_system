import multiprocessing
import os

# Server socket — Render injects PORT, fallback to 8000 locally
bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"

# Workers — 2-4 x CPU cores is the standard recommendation
workers = int(os.environ.get("GUNICORN_WORKERS", multiprocessing.cpu_count() * 2 + 1))
worker_class = "sync"
threads = int(os.environ.get("GUNICORN_THREADS", 2))

# Timeouts
timeout = 120          # kill worker if silent for 120s (biometric processing can be slow)
graceful_timeout = 30  # time to finish in-flight requests on shutdown
keepalive = 5

# Logging
accesslog = "-"        # stdout
errorlog = "-"         # stderr
loglevel = os.environ.get("GUNICORN_LOG_LEVEL", "info")
access_log_format = '%(h)s "%(r)s" %(s)s %(b)s %(D)sµs'

# Process naming
proc_name = "bvs"

# Security — don't expose Gunicorn version
forwarded_allow_ips = "*"   # trust X-Forwarded-For from reverse proxy
secure_scheme_headers = {"X-Forwarded-Proto": "https"}

# Restart workers after this many requests to prevent memory leaks
max_requests = 1000
max_requests_jitter = 100
