"""Manager de creación de usuarios del ORM; identifica por correo normalizado."""
from __future__ import annotations

from django.contrib.auth.base_user import BaseUserManager

from diagramador.autenticacion.domain.reglas_registro import (
    normalizar_correo,
    normalizar_nombre,
)


class UsuarioManager(BaseUserManager):
    """Crea usuarios por correo y consulta disponibilidad de correo."""

    use_in_migrations = True

    def _crear_usuario(
        self,
        correo: str,
        nombre: str,
        password: str | None,
        **campos: object,
    ):
        """Normaliza, cifra la contraseña con set_password y guarda."""
        if not correo:
            raise ValueError("El usuario debe tener un correo.")
        correo = normalizar_correo(correo)
        nombre = normalizar_nombre(nombre)
        usuario = self.model(correo=correo, nombre=nombre, **campos)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(
        self,
        correo: str,
        nombre: str,
        password: str | None = None,
        **campos: object,
    ):
        """Crea un usuario normal; sin privilegios de staff."""
        campos.setdefault("is_staff", False)
        campos.setdefault("is_superuser", False)
        return self._crear_usuario(correo, nombre, password, **campos)

    def create_superuser(
        self,
        correo: str,
        nombre: str,
        password: str | None = None,
        **campos: object,
    ):
        """Crea un superusuario para /admin/; exige is_staff e is_superuser en True."""
        campos.setdefault("is_staff", True)
        campos.setdefault("is_superuser", True)
        if not campos["is_staff"] or not campos["is_superuser"]:
            raise ValueError("El superusuario debe tener is_staff e is_superuser en True.")
        return self._crear_usuario(correo, nombre, password, **campos)

    def get_by_natural_key(self, correo: str):
        """Busca por correo normalizado; el login acepta mayúsculas."""
        return self.get(correo=normalizar_correo(correo))

    def existe_correo(self, correo: str) -> bool:
        """Indica si el correo ya está registrado."""
        return self.filter(correo=normalizar_correo(correo)).exists()
