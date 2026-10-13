"""Entrada HTTP del registro (RegistroView y validación en vivo HTMX)."""
from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

from diagramador.autenticacion.domain.errores import CorreoYaRegistrado

from .forms import RegistroForm
from .services import RegistrarUsuarioService


@method_decorator(
    [
        sensitive_post_parameters("password", "confirmacion"),
        csrf_protect,
        never_cache,
    ],
    name="dispatch",
)
class RegistroView(View):
    """Muestra el formulario y crea la cuenta (iniciar / continuar)."""

    template_name = "autenticacion/registro.html"

    def dispatch(self, request, *args, **kwargs):
        """Quien ya tiene sesión no vuelve a registrarse."""
        if request.user.is_authenticated:
            return redirect(settings.LOGIN_REDIRECT_URL)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        """iniciar(): muestra RegistroForm vacío."""
        return self._render(request, RegistroForm())

    def post(self, request):
        """continuar(): valida, registra y redirige al login."""
        form = RegistroForm(request.POST)
        if form.is_valid():
            try:
                RegistrarUsuarioService().registrar(form.a_datos())
            except CorreoYaRegistrado as exc:
                form.add_error("correo", exc.mensaje)
            else:
                messages.success(request, "Cuenta creada. Ya puedes iniciar sesión.")
                return redirect("autenticacion:iniciar_sesion")
        return self._render(request, form)

    def _render(self, request, form: RegistroForm, status: int = 200):
        """Renderiza la plantilla con el formulario."""
        return render(
            request, self.template_name, {"form": form}, status=status
        )


@method_decorator([csrf_protect, never_cache], name="dispatch")
class ValidarCampoRegistroView(View):
    """Responde validación en vivo con HTMX para campos individuales del registro."""

    CAMPOS = ("nombre", "correo")
    http_method_names = ["post"]

    def post(self, request, campo: str):
        """Valida nombre o correo sin procesar contraseñas."""
        if campo not in self.CAMPOS:
            raise Http404("Campo no permitido para validación dinámica.")

        form = RegistroForm(request.POST)
        form.is_valid()
        errores = list(form.errors.get(campo, []))
        ok = None

        if campo == "correo" and not errores:
            correo = form.cleaned_data.get("correo", "").strip()
            if correo:
                try:
                    RegistrarUsuarioService().validar_correo(correo)
                except CorreoYaRegistrado as exc:
                    errores.append(exc.mensaje)
                else:
                    ok = "Correo disponible"
        elif campo == "nombre" and not errores:
            nombre = form.cleaned_data.get("nombre", "").strip()
            if len(nombre) >= 2:
                ok = "Nombre válido"

        return render(
            request,
            "autenticacion/parciales/feedback_campo.html",
            {"errores": errores, "ok": ok},
        )
