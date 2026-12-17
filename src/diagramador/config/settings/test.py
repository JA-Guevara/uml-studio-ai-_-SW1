"""Pruebas aisladas: nunca conectan PostgreSQL, Redis ni proveedores de la VM."""
import django

from .base import *  # noqa: F403

SECRET_KEY = "django-insecure-exclusivo-para-pruebas"
DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.PBKDF2PasswordHasher"]
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
REDIS_ENABLED = False
REDIS_URL = ""
PGVECTOR_ENABLED = False
IA_PROVEEDOR = "reglas"
IA_PROACTIVA_ACTIVA = False
AI_API_KEY = ""
AI_BASE_URL = ""
GEMINI_API_KEYS = []
GEMINI_API_KEY = ""
VAPID_PRIVATE_KEY = ""
VAPID_PUBLIC_KEY = ""
if django.VERSION >= (6, 1):
    MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}
else:
    EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
