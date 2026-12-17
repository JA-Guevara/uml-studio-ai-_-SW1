"""Formulario para personalizar el tema visual Flutter (ThemeV2)."""
from __future__ import annotations

from django import forms


class TemaFlutterForm(forms.Form):
    nombre_app = forms.CharField(max_length=40, required=False)
    url_api_base = forms.CharField(max_length=200, required=False)
    preset = forms.CharField(max_length=40, required=False)
    modo_oscuro = forms.BooleanField(required=False)
