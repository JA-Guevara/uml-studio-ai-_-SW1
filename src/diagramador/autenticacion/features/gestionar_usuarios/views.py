"""Vista delgada de autocompletado de usuarios registrados para invitaciones."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from . import services


@login_required
@require_GET
def buscar_usuarios_view(request):
    q = (request.GET.get("q") or "").strip()
    resultados = services.buscar_usuarios_activos(q, excluir_id=request.user.pk, limite=8)
    return JsonResponse({"usuarios": resultados})
