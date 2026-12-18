"""Desarrollo local conectado a PostgreSQL y Redis cuando están en .env."""
import os

import dj_database_url

from .base import *  # noqa: F403
from .base import BASE_DIR, INSTALLED_APPS, REDIS_ENABLED, REDIS_URL, SECRET_KEY

INSTALLED_APPS = ["daphne", *INSTALLED_APPS]

SECRET_KEY = SECRET_KEY or "django-insecure-solo-desarrollo-local"
DEBUG = True
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",")
    if host.strip()
]
# Alias del equipo anfitrión desde el emulador Android; solo desarrollo.
if "10.0.2.2" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append("10.0.2.2")
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

if os.environ.get("DATABASE_URL"):
    _db_conn_max_age = int(os.environ.get("DJANGO_DB_CONN_MAX_AGE", "0"))
    DATABASES = {
        "default": dj_database_url.parse(
            os.environ["DATABASE_URL"],
            conn_max_age=_db_conn_max_age,
            conn_health_checks=True,
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

if REDIS_ENABLED and REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
