"""Rutas de autenticación móvil: /login, /logout, /me."""
from __future__ import annotations

from ninja import Router, Status

from diagramador.autenticacion import api as auth_api
from diagramador.movil.domain.contratos import (
    CambioPasswordEntrada,
    ErrorSalida,
    LoginEntrada,
    LoginSalida,
    MensajeOkSalida,
    PerfilSalida,
)
from diagramador.movil.features.iniciar_sesion import services

router = Router(tags=["Autenticación"])


@router.get("/salud", auth=None)
def salud_movil(request):
    return services.salud_movil()


@router.post("/login", auth=None, response={200: LoginSalida, 401: ErrorSalida, 429: ErrorSalida})
def login_movil(request, payload: LoginEntrada):
    try:
        datos = services.iniciar_sesion_movil(
            request,
            correo=payload.correo,
            password=payload.password,
            dispositivo=payload.dispositivo,
        )
        return Status(200, datos)
    except auth_api.AccesoBloqueado as exc:
        return Status(429, {"detalle": str(exc)})
    except auth_api.CredencialesInvalidas as exc:
        return Status(401, {"detalle": str(exc)})


@router.post("/logout", response={200: MensajeOkSalida})
def logout_movil(request):
    return Status(200, services.cerrar_sesion_movil(getattr(request, "token_movil", None)))


@router.get("/me", response={200: PerfilSalida})
def perfil_movil(request):
    return Status(200, services.obtener_perfil_movil(request.auth, request.token_movil))


@router.post("/password", response={200: MensajeOkSalida, 400: ErrorSalida, 429: ErrorSalida})
def cambiar_password(request, payload: CambioPasswordEntrada):
    from django.core.exceptions import ValidationError

    try:
        return Status(200, services.cambiar_password_movil(request, request.auth, payload.actual, payload.nueva))
    except auth_api.AccesoBloqueado as exc:
        return Status(429, {"detalle": str(exc)})
    except auth_api.CredencialesInvalidas:
        return Status(400, {"detalle": "La contraseña actual es incorrecta."})
    except ValidationError as exc:
        return Status(400, {"detalle": " ".join(exc.messages)})
