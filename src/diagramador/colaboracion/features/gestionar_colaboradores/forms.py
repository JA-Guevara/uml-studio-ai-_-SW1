"""Formularios para invitar colaboradores y actualizar roles."""
from __future__ import annotations

from django import forms


class InvitarColaboradorForm(forms.Form):
    correo = forms.EmailField(
        label="Correo electrónico del colaborador",
        widget=forms.EmailInput(
            attrs={"placeholder": "companero@uagrm.edu.bo", "autocomplete": "email"}
        ),
    )
    rol = forms.ChoiceField(
        label="Rol asignado",
        choices=[("editor", "Editor (puede modelar y usar IA)"), ("lector", "Lector (solo consulta y exportación)")],
        initial="editor",
    )
    mensaje = forms.CharField(
        label="Mensaje opcional",
        required=False,
        max_length=280,
        widget=forms.TextInput(attrs={"placeholder": "Ej. Te invito a modelar el módulo de ventas"}),
    )


class CambiarRolForm(forms.Form):
    rol = forms.ChoiceField(
        label="Rol",
        choices=[("editor", "Editor"), ("lector", "Lector")],
    )
