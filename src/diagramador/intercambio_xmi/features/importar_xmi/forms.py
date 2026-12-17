"""Formulario para importar archivos XMI/XML de Enterprise Architect."""
from __future__ import annotations

from django import forms


class ImportarXMIForm(forms.Form):
    archivo = forms.FileField(
        label="Archivo XMI / XML de Enterprise Architect",
        help_text="Soporta XMI 1.1 exportado desde Enterprise Architect o desde este diagramador (máx. 5 MB).",
    )
    titulo = forms.CharField(
        label="Título del nuevo diagrama (opcional)",
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Si se deja vacío, toma el nombre del paquete XMI"}),
    )
    diagrama_destino = forms.CharField(
        label="Diagrama existente (opcional)",
        required=False,
        widget=forms.HiddenInput(),
    )
    modo_destino = forms.ChoiceField(
        label="Modo sobre diagrama existente",
        required=False,
        initial="fusionar",
        choices=[
            ("fusionar", "Fusionar (conserva las clases actuales y agrega las nuevas)"),
            ("reemplazar", "Reemplazar todo el contenido actual"),
        ],
    )

    def clean_archivo(self):
        archivo = self.cleaned_data["archivo"]
        if archivo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("El archivo XMI supera el límite de 5 MB.")
        return archivo
