"""Formulario para subir imágenes de pizarras o bocetos UML."""
from __future__ import annotations

from django import forms


class SubirImagenUMLForm(forms.Form):
    imagen = forms.FileField(label="Imagen UML (PNG, JPG, WebP)")

    def clean_imagen(self):
        img = self.cleaned_data["imagen"]
        if img.size > 10 * 1024 * 1024:
            raise forms.ValidationError("La imagen supera el límite de 10 MB.")
        return img
