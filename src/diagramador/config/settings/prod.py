"""Producción: PostgreSQL (TLS), Redis (Channels, caché, bloqueos, Streams) y HTTPS detrás de Nginx."""
import os

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import SECRET_KEY, _env_bool

if not SECRET_KEY or SECRET_KEY.startswith("django-insecure"):
    raise ImproperlyConfigured("Define una DJANGO_SECRET_KEY segura.")

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    raise ImproperlyConfigured("Define DJANGO_ALLOWED_HOSTS con los dominios o IPs del servidor.")

database_url = os.environ.get("DATABASE_URL", "")
if not database_url.startswith(("postgres://", "postgresql://")):
    raise ImproperlyConfigured("Define DATABASE_URL con una conexión PostgreSQL.")

_db_conn_max_age = int(os.environ.get("DJANGO_DB_CONN_MAX_AGE", "0"))
DATABASES = {
    "default": dj_database_url.parse(
        database_url,
        conn_max_age=_db_conn_max_age,
        conn_health_checks=True,
    )
}
DATABASES["default"].setdefault("OPTIONS", {}).setdefault("sslmode", "require")
if DATABASES["default"]["OPTIONS"]["sslmode"] not in {"require", "verify-ca", "verify-full"}:
    raise ImproperlyConfigured("La conexión PostgreSQL debe usar TLS.")
DATABASES["default"]["OPTIONS"]["prepare_threshold"] = None
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True

if not os.environ.get("REDIS_URL"):
    raise ImproperlyConfigured("Define REDIS_URL en producción.")

REDIS_ENABLED = True
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.environ["REDIS_URL"],
    }
}

DEBUG = False
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

_usar_https = _env_bool("DJANGO_USAR_HTTPS", default=True)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = _usar_https
SESSION_COOKIE_SECURE = _usar_https
CSRF_COOKIE_SECURE = _usar_https
SECURE_HSTS_SECONDS = 31536000 if _usar_https else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
X_FRAME_OPTIONS = "DENY"
