"""Gunicorn settings. Run from backend/: gunicorn jobtracker.wsgi -c gunicorn.conf.py"""

from decouple import config

bind = config("GUNICORN_BIND", default="127.0.0.1:8000")
workers = config("GUNICORN_WORKERS", default=2, cast=int)
threads = config("GUNICORN_THREADS", default=4, cast=int)
timeout = config("GUNICORN_TIMEOUT", default=60, cast=int)
