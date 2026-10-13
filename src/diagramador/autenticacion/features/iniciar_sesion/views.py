"""Entrada HTTP del inicio de sesión (AutenticacionView, navegación CU02)."""
from __future__ import annotations

from django.conf import settings
from django.shortcuts import redirect, render, resolve_url
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

from diagramador.autenticacion.domain.errores import (
    AccesoBloqueado,
    CredencialesInvalidas,
)

from .forms import LoginForm
from .services import AutenticacionService


@method_decorator(
    [sensitive_post_parameters("password"), csrf_protect, never_cache],
    name="dispatch",
)
class AutenticacionView(View):
    """Muestra el formulario e inicia la sesión (iniciar)."""

    template_name = "autenticacion/login.html"

    def dispatch(self, request, *args, **kwargs):
        """Redirige al inicio si el usuario ya está autenticado."""
        if request.user.is_authenticated:
            return redirect(self._url_siguiente(request))
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        """Quien ya tiene sesión sigue a next; el resto ve el form."""
        return self._render(request, LoginForm(), self._url_siguiente(request))

    def post(self, request):
        """Valida el form e intenta iniciar sesión."""
        form = LoginForm(request.POST)
        if form.is_valid():
            try:
                AutenticacionService().iniciar_sesion(
                    request,
                    correo=form.cleaned_data["correo"],
                    password=form.cleaned_data["password"],
                )
            except CredencialesInvalidas as exc:
                form.add_error(None, exc.mensaje)
            except AccesoBloqueado as exc:
                form.add_error(None, exc.mensaje)
                return self._render(
                    request, form, self._url_siguiente(request), status=429, bloqueado=True
                )
            else:
                return redirect(self._url_siguiente(request))
        return self._render(request, form, self._url_siguiente(request))

    def _url_siguiente(self, request) -> str:
        """next solo si apunta a este sitio; si no, LOGIN_REDIRECT_URL."""
        url = request.POST.get("next") or request.GET.get("next") or ""
        if url and url_has_allowed_host_and_scheme(
            url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return url
        return resolve_url(settings.LOGIN_REDIRECT_URL)

    def _render(
        self,
        request,
        form: LoginForm,
        next_url: str,
        status: int = 200,
        bloqueado: bool = False,
    ):
        """Renderiza login.html con form, next y bloqueado."""
        return render(
            request,
            self.template_name,
            {"form": form, "next": next_url, "bloqueado": bloqueado},
            status=status,
        )
