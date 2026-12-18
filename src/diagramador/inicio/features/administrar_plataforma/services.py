"""Servicios del panel de administración global de la plataforma (solo administradores)."""
from __future__ import annotations

from django.conf import settings
from django.core.cache import cache
from django.db import connection

from diagramador.asistente_ia import api as asistente_ia_api
from diagramador.autenticacion import api as autenticacion_api
from diagramador.colaboracion import api as colaboracion_api


def _estado_redis() -> bool:
    try:
        cache.set("diagramador:admin:ping", "ok", timeout=10)
        return cache.get("diagramador:admin:ping") == "ok"
    except Exception:
        return False


def obtener_contexto_administracion(busqueda: str = "") -> dict:
    usuarios = autenticacion_api.listar_usuarios_plataforma(busqueda=busqueda)
    resumen_usuarios = autenticacion_api.resumen_usuarios_plataforma()
    salud_ia = asistente_ia_api.estado_salud()
    telemetria_ia = asistente_ia_api.obtener_telemetria_ia()
    matriz_roles_diagrama = colaboracion_api.obtener_matriz_permisos()

    motor_bd = connection.vendor
    nombre_bd = connection.settings_dict.get("NAME") or "SQLite"
    configuracion = [
        {
            "grupo": "Base de datos y caché",
            "items": [
                {"clave": "Motor SQL principal", "valor": f"{motor_bd} ({nombre_bd})", "ok": True},
                {"clave": "Extensión pgvector", "valor": "Habilitada" if getattr(settings, "PGVECTOR_ENABLED", False) else "Desactivada (respaldo local)", "ok": getattr(settings, "PGVECTOR_ENABLED", False)},
                {"clave": "Redis (Channels, bloqueos y caché)", "valor": "Operativo" if _estado_redis() else "Sin conexión (respaldo en memoria)", "ok": _estado_redis()},
                {"clave": "TTL de bloqueo por elemento", "valor": f"{getattr(settings, 'BLOQUEO_TTL_SEGUNDOS', 45)} segundos", "ok": True},
            ],
        },
        {
            "grupo": "Motor de Inteligencia Artificial (Chat, Visión y Voz)",
            "items": [
                {"clave": "Proveedor preferido (IA_PROVEEDOR)", "valor": salud_ia.get("configurado", "reglas"), "ok": True},
                {"clave": "Proveedor activo", "valor": salud_ia.get("proveedor_activo", "reglas"), "ok": salud_ia.get("proveedor_activo") != "reglas+rag (local)"},
                {"clave": "Modelo texto nube (AI_MODEL)", "valor": getattr(settings, "AI_MODEL", "—") or "No configurado", "ok": bool(getattr(settings, "AI_API_KEY", ""))},
                {"clave": "Modelo visión nube (AI_VISION_MODEL)", "valor": getattr(settings, "AI_VISION_MODEL", "—") or "No configurado", "ok": bool(salud_ia.get("vision_disponible"))},
                {"clave": "Modelo Ollama texto / contexto", "valor": f"{getattr(settings, 'OLLAMA_MODELO', 'qwen2.5-coder:3b')} · num_ctx={getattr(settings, 'OLLAMA_NUM_CTX', 4096)}", "ok": bool(salud_ia.get("proveedores", {}).get("ollama"))},
                {"clave": "Modelo Ollama visión / modo", "valor": f"{getattr(settings, 'OLLAMA_MODELO_VISION', 'qwen3-vl:2b')} · modo={getattr(settings, 'IA_VISION_MODO', 'directo')} · think={getattr(settings, 'OLLAMA_VISION_THINK', False)}", "ok": bool(salud_ia.get("proveedores", {}).get("ollama"))},
                {"clave": "Transcripción de voz", "valor": getattr(settings, "AI_TRANSCRIPTION_MODEL", "whisper") if salud_ia.get("whisper_disponible") else "Solo navegador (Web Speech)", "ok": bool(salud_ia.get("whisper_disponible"))},
            ],
        },
        {
            "grupo": "Enlaces públicos de entrega (Ficha QR / PDF)",
            "items": [
                {"clave": "PROYECTO_DEMO_URL", "valor": getattr(settings, "PROYECTO_DEMO_URL", "") or "Sin configurar (usa URL actual)", "ok": bool(getattr(settings, "PROYECTO_DEMO_URL", ""))},
                {"clave": "PROYECTO_REPOSITORIO_URL", "valor": getattr(settings, "PROYECTO_REPOSITORIO_URL", "") or "Sin configurar en .env", "ok": bool(getattr(settings, "PROYECTO_REPOSITORIO_URL", ""))},
                {"clave": "PROYECTO_DOCUMENTACION_URL", "valor": getattr(settings, "PROYECTO_DOCUMENTACION_URL", "") or "Sin configurar en .env", "ok": bool(getattr(settings, "PROYECTO_DOCUMENTACION_URL", ""))},
                {"clave": "PROYECTO_APK_URL", "valor": getattr(settings, "PROYECTO_APK_URL", "") or "Sin configurar en .env", "ok": bool(getattr(settings, "PROYECTO_APK_URL", ""))},
            ],
        },
    ]

    return {
        "usuarios": usuarios,
        "resumen_usuarios": resumen_usuarios,
        "salud_ia": salud_ia,
        "telemetria_ia": telemetria_ia,
        "configuracion": configuracion,
        "matriz_roles_diagrama": matriz_roles_diagrama,
        "busqueda": busqueda,
    }


def reindexar_base_vectorial() -> dict:
    return asistente_ia_api.reindexar_pgvector()


def crear_usuario_admin(*, nombre: str, correo: str, password: str, es_admin: bool = False) -> dict:
    return autenticacion_api.crear_usuario_plataforma(
        nombre=nombre, correo=correo, password=password, es_admin=es_admin
    )


def actualizar_usuario_admin(actor, usuario_id, *, accion: str) -> dict:
    return autenticacion_api.actualizar_usuario_plataforma(
        actor,
        usuario_id,
        alternar_admin=(accion == "alternar_admin"),
        alternar_activo=(accion == "alternar_activo"),
    )
