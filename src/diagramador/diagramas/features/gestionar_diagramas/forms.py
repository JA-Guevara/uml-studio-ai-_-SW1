"""Formularios de gestionar_diagramas (CU04)."""
from __future__ import annotations

from django import forms

from diagramador.diagramas.domain.contratos import DatosCrearDiagrama
from diagramador.diagramas.domain.modelo_uml import PLANTILLAS_CATALOGO


class CrearDiagramaForm(forms.Form):
    titulo = forms.CharField(
        label="Título del diagrama",
        min_length=2,
        max_length=150,
        widget=forms.TextInput(
            attrs={"placeholder": "Ej. Sistema de Ventas", "autocomplete": "off"}
        ),
    )
    descripcion = forms.CharField(
        label="Descripción",
        required=False,
        max_length=500,
        widget=forms.Textarea(
            attrs={"rows": 2, "placeholder": "Contexto o alcance del modelo (opcional)"}
        ),
    )
    plantilla = forms.ChoiceField(
        label="Plantilla inicial",
        choices=[(k, v["nombre"]) for k, v in PLANTILLAS_CATALOGO.items()],
        initial="vacio",
    )

    def a_datos(self) -> DatosCrearDiagrama:
        return DatosCrearDiagrama(
            titulo=self.cleaned_data["titulo"],
            descripcion=self.cleaned_data.get("descripcion", ""),
            plantilla=self.cleaned_data.get("plantilla", "vacio"),
        )


class RenombrarDiagramaForm(forms.Form):
    titulo = forms.CharField(label="Nuevo título", min_length=2, max_length=150)
    descripcion = forms.CharField(label="Descripción", required=False, max_length=500)
