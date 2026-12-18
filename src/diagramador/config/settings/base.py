"""Configuración común; secretos suministrados por el ambiente."""
import os
from pathlib import Path

import django
from dotenv import load_dotenv

from .redis_channels import host_redis_channels

BASE_DIR = Path(__file__).resolve().parents[4]
load_dotenv(BASE_DIR / ".env", override=False)


def _env_bool(clave: str, default: bool = False) -> bool:
    valor = os.environ.get(clave)
    if valor is None:
        return default
    return valor.strip().lower() in {"1", "true", "si", "sí", "yes", "on"}


def _env_list(clave: str, default: list[str] | None = None) -> list[str]:
    crudo = os.environ.get(clave, "")
    items = [item.strip() for item in crudo.split(",") if item.strip()]
    return items if items else list(default or [])


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
DEBUG = False
ALLOWED_HOSTS = []
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "diagramador.inicio.apps.InicioConfig",
    "diagramador.autenticacion.apps.AutenticacionConfig",
    "diagramador.diagramas.apps.DiagramasConfig",
    "diagramador.colaboracion.apps.ColaboracionConfig",
    "diagramador.asistente_ia.apps.AsistenteIaConfig",
    "diagramador.intercambio_xmi.apps.IntercambioXmiConfig",
    "diagramador.generacion.apps.GeneracionConfig",
    "diagramador.bitacora.apps.BitacoraConfig",
    "diagramador.movil.apps.MovilConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "diagramador.config.urls"
WSGI_APPLICATION = "diagramador.config.wsgi.application"
ASGI_APPLICATION = "diagramador.config.asgi.application"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
AUTH_USER_MODEL = "autenticacion.Usuario"
LOGIN_URL = "autenticacion:iniciar_sesion"
LOGIN_REDIRECT_URL = "inicio:inicio"
LOGOUT_REDIRECT_URL = "autenticacion:iniciar_sesion"
SESSION_COOKIE_AGE = 60 * 60 * 8
LANGUAGE_CODE = "es"
TIME_ZONE = "America/La_Paz"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = []

# --- Redis, Channels y colaboración ---
REDIS_URL = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
REDIS_ENABLED = _env_bool("REDIS_ENABLED", default=bool(os.environ.get("REDIS_URL")))
REDIS_KEY_PREFIX = os.environ.get("REDIS_KEY_PREFIX", "diagramador")
REDIS_CHANGE_LOG_MAXLEN = int(os.environ.get("REDIS_CHANGE_LOG_MAXLEN", "10000"))
BLOQUEO_TTL_SEGUNDOS = int(os.environ.get("BLOQUEO_TTL_SEGUNDOS", "60"))
PGVECTOR_ENABLED = _env_bool("PGVECTOR_ENABLED", default=False)

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [host_redis_channels(REDIS_URL)],
            "capacity": 1500,
            "expiry": 15,
        },
    }
}

# --- IA externa y respaldos (solo asistente_ia/contenedor.py los instanciará) ---
AI_API_KEY = os.environ.get("AI_API_KEY", "").strip()
AI_BASE_URL = os.environ.get("AI_BASE_URL", "").strip().rstrip("/")
AI_MODEL = os.environ.get("AI_MODEL", "gemini-3.5-flash-lite").strip()
AI_FALLBACK_MODELS = _env_list(
    "AI_FALLBACK_MODELS",
    ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-4-hydrogen"],
)
AI_VISION_MODEL = os.environ.get("AI_VISION_MODEL", "gemini-3.1-flash-lite").strip()
AI_TRANSCRIPTION_MODEL = os.environ.get("AI_TRANSCRIPTION_MODEL", "gemini-3.5-transcribe").strip()
AI_TIMEOUT = float(os.environ.get("AI_TIMEOUT") or os.environ.get("IA_TIMEOUT_SEGUNDOS", "30"))
AI_MAX_TOKENS = int(os.environ.get("AI_MAX_TOKENS", "4096"))

_proveedor_defecto = "openai_compatible" if (AI_API_KEY and AI_BASE_URL) else "reglas"
IA_PROVEEDOR = (os.environ.get("IA_PROVEEDOR") or _proveedor_defecto).strip().lower()
IA_PROACTIVA_ACTIVA = _env_bool("IA_PROACTIVA_ACTIVA", default=True)
IA_PROACTIVA_MIN_CAMBIOS = int(os.environ.get("IA_PROACTIVA_MIN_CAMBIOS", "5"))
IA_PROACTIVA_COOLDOWN_SEGUNDOS = int(os.environ.get("IA_PROACTIVA_COOLDOWN_SEGUNDOS", "120"))
IA_TIMEOUT_SEGUNDOS = AI_TIMEOUT

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODELO = os.environ.get("OLLAMA_MODELO", "qwen2.5-coder:3b")
OLLAMA_NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", "4096"))
OLLAMA_NUM_PREDICT = int(os.environ.get("OLLAMA_NUM_PREDICT", "1200"))
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "10m")
OLLAMA_MODELO_EMBEDDING = os.environ.get("OLLAMA_MODELO_EMBEDDING", "nomic-embed-text")
AI_EMBEDDING_MODEL = os.environ.get("AI_EMBEDDING_MODEL", "gemini-embedding-001")
OLLAMA_MODELO_VISION = os.environ.get("OLLAMA_MODELO_VISION", "qwen3-vl:2b")
OLLAMA_MODELOS_VISION_RESPALDO = _env_list("OLLAMA_MODELOS_VISION_RESPALDO", ["qwen3-vl:2b", "qwen2.5vl:3b", "gemma3:4b", "minicpm-v"])
OLLAMA_VISION_THINK = _env_bool("OLLAMA_VISION_THINK", False)
OLLAMA_VISION_NUM_CTX = int(os.environ.get("OLLAMA_VISION_NUM_CTX", "4096"))
OLLAMA_VISION_NUM_PREDICT = int(os.environ.get("OLLAMA_VISION_NUM_PREDICT", "1800"))
OLLAMA_VISION_MAX_PX = int(os.environ.get("OLLAMA_VISION_MAX_PX", "768"))
OLLAMA_VISION_TIMEOUT = float(os.environ.get("OLLAMA_VISION_TIMEOUT", "60"))
IA_VISION_MAX_PX = int(os.environ.get("IA_VISION_MAX_PX", "1920"))
IA_VISION_MODO = os.environ.get("IA_VISION_MODO", "directo").strip().lower()
OLLAMA_MODELOS_RESPALDO = _env_list(
    "OLLAMA_MODELOS_RESPALDO",
    ["qwen2.5-coder:1.5b"],
)

LM_STUDIO_BASE_URL = os.environ.get("LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1").rstrip("/")
LM_STUDIO_MODELO = os.environ.get("LM_STUDIO_MODELO", "qwen2.5-coder-7b-instruct")

WHISPER_URL = os.environ.get("WHISPER_URL", "http://127.0.0.1:8178").rstrip("/")
WHISPER_MODELO = os.environ.get("WHISPER_MODELO", "small")
WHISPER_IDIOMA = os.environ.get("WHISPER_IDIOMA", "es")

_gemini_keys = _env_list("GEMINI_API_KEYS")
if not _gemini_keys and os.environ.get("GEMINI_API_KEY", "").strip():
    _gemini_keys = [os.environ["GEMINI_API_KEY"].strip()]
GEMINI_API_KEYS = _gemini_keys
GEMINI_API_KEY = _gemini_keys[0] if _gemini_keys else ""
GEMINI_MODELOS = _env_list(
    "GEMINI_MODELOS",
    ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"],
)
GEMINI_BASE_URL = os.environ.get(
    "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com"
).rstrip("/")
GEMINI_COOLDOWN_429_SEGUNDOS = int(os.environ.get("GEMINI_COOLDOWN_429_SEGUNDOS", "45"))

# --- Correo SMTP opcional (Django 6.1 MAILERS; sin EMAIL_HOST usa consola) ---
_email_host = os.environ.get("EMAIL_HOST", "").strip()
_email_user = os.environ.get("EMAIL_HOST_USER", "").strip()
SMTP_CONFIGURADO = bool(_email_host)
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "").strip() or _email_user or "no-reply@diagramador.local"
if django.VERSION >= (6, 1):
    if _email_host:
        MAILERS = {
            "default": {
                "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
                "OPTIONS": {
                    "host": _email_host,
                    "port": int(os.environ.get("EMAIL_PORT", "587")),
                    "username": _email_user,
                    "password": os.environ.get("EMAIL_HOST_PASSWORD", ""),
                    "use_tls": _env_bool("EMAIL_USE_TLS", default=True),
                    "use_ssl": _env_bool("EMAIL_USE_SSL", default=False),
                    "timeout": int(os.environ.get("EMAIL_TIMEOUT", "8")),
                },
            }
        }
    else:
        MAILERS = {"default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"}}
else:
    EMAIL_BACKEND = (
        "django.core.mail.backends.smtp.EmailBackend"
        if _email_host
        else "django.core.mail.backends.console.EmailBackend"
    )
    if _email_host:
        EMAIL_HOST = _email_host
        EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
        EMAIL_HOST_USER = _email_user
        EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
        EMAIL_USE_TLS = _env_bool("EMAIL_USE_TLS", default=True)
        EMAIL_USE_SSL = _env_bool("EMAIL_USE_SSL", default=False)
        EMAIL_TIMEOUT = int(os.environ.get("EMAIL_TIMEOUT", "8"))

# --- Web Push VAPID (opcional) ---
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "")
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "")
VAPID_SUBJECT = os.environ.get("VAPID_SUBJECT", "mailto:admin@diagramador.local")

# --- Enlaces públicos para la ficha de entrega con QR ---
PROYECTO_REPOSITORIO_URL = os.environ.get("PROYECTO_REPOSITORIO_URL", "")
PROYECTO_DOCUMENTACION_URL = os.environ.get("PROYECTO_DOCUMENTACION_URL", "")
PROYECTO_DEMO_URL = os.environ.get("PROYECTO_DEMO_URL", "")
PROYECTO_APK_URL = os.environ.get("PROYECTO_APK_URL", "")

# --- API Móvil v1 (Bearer Token SHA-256) ---
TOKEN_MOVIL_DIAS = int(os.environ.get("TOKEN_MOVIL_DIAS", "30"))
