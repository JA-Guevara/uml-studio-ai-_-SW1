"""Las URLs antiguas y las nuevas deben apuntar al mismo equipo del diagrama."""
from uuid import uuid4

from django.urls import resolve, reverse


def test_equipo_alias_resuelve_vista_colaboradores():
    identificador = uuid4()
    equipo = reverse("colaboracion:equipo", args=[identificador])
    colaboradores = reverse("colaboracion:colaboradores", args=[identificador])
    assert equipo.endswith("/equipo/")
    assert resolve(equipo).func is resolve(colaboradores).func
    assert resolve(equipo).kwargs["diagrama_id"] == identificador
