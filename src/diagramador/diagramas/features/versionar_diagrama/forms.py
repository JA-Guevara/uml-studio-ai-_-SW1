"""Formularios de versionar_diagrama (CU06)."""
from __future__ import annotations

from django import forms


class CrearVersionForm(forms.Form):
    nombre = forms.CharField(
        label="Nombre de la versión",
        min_length=2,
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": "Ej. v1.0 · Modelo base con reglas"}),
    )
    descripcion = forms.CharField(
        label="Notas de esta versión",
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Qué cambios incluye (opcional)"}),
    )
