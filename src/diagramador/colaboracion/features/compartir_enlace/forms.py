"""Formulario para crear enlaces compartidos con vencimiento y QR."""
from __future__ import annotations

from django import forms


class CrearEnlaceCompartidoForm(forms.Form):
    etiqueta = forms.CharField(
        label="Etiqueta o propósito",
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ej. Revisión docente · 2.º parcial"}),
    )
    tipo = forms.ChoiceField(
        label="Modalidad del enlace",
        choices=[
            ("solo_lectura", "Vista pública de solo lectura (sin iniciar sesión)"),
            ("unirse_colaboracion", "Enlace para unirse como colaborador (requiere cuenta)"),
        ],
        initial="solo_lectura",
    )
    rol_otorgado = forms.ChoiceField(
        label="Rol al unirse (si es enlace colaborativo)",
        choices=[
            ("editor", "Editor"),
            ("lector", "Lector"),
        ],
        initial="editor",
    )
    dias_vigencia = forms.IntegerField(
        label="Vigencia (días)",
        min_value=1,
        max_value=365,
        initial=14,
    )
    max_usos = forms.IntegerField(
        label="Límite de usos (opcional)",
        required=False,
        min_value=1,
        max_value=500,
        widget=forms.NumberInput(attrs={"placeholder": "Ilimitado"}),
    )
