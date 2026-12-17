"""Formulario de opciones técnicas del generador Spring Boot + Flutter."""
from __future__ import annotations

from django import forms


class OpcionesGeneracionForm(forms.Form):
    paquete_java = forms.CharField(
        label="Paquete base Java",
        initial="com.diagramador.app",
        max_length=80,
    )
    nombre_artefacto = forms.CharField(
        label="Artifact ID (Maven)",
        initial="backend-uml",
        max_length=60,
    )
    puerto_servidor = forms.IntegerField(
        label="Puerto Spring Boot",
        min_value=1024,
        max_value=65535,
        initial=8080,
    )
    nombre_paquete_flutter = forms.CharField(
        label="Paquete Dart / Flutter",
        initial="app_uml_generada",
        max_length=60,
    )
