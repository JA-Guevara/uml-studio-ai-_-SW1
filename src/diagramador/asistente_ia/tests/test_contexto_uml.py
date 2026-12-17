"""El proveedor debe recibir la semántica UML existente, no solo nombres."""

import json

from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA
from diagramador.asistente_ia.infrastructure.proveedores._base import construir_prompt_usuario


def test_contexto_preserva_enumeraciones_pk_roles_y_especificaciones():
    modelo = {
        "clases": [
            {"id": "e", "nombre": "Estado", "tipo_elemento": "enumeracion", "valores_enum": ["ACTIVO", "INACTIVO"]},
            {"id": "c", "nombre": "Cuenta", "tipo_elemento": "clase",
             "atributos": [{"nombre": "id", "tipo": "UUID", "es_clave_primaria": True}],
             "metodos": [{"nombre": "cerrar", "especificacion": {"precondiciones": ["Saldo cero"]}}]},
        ],
        "relaciones": [{"origen_id": "c", "destino_id": "e", "tipo": "dependencia", "rol_destino": "estado"}],
        "notas": [{"texto": "No eliminar cuentas activas", "conectada_a_id": "c"}],
    }
    contexto = ContextoConversacionIA(
        diagrama_id="d", titulo_diagrama="Prueba", mensaje_usuario="Analiza", usuario_nombre="QA", modelo=modelo,
    )
    prompt = construir_prompt_usuario(contexto)
    clases = json.loads(next(linea for linea in prompt.splitlines() if linea.startswith("Clases actuales: ")).split(": ", 1)[1])
    assert clases[0]["valores_enum"] == ["ACTIVO", "INACTIVO"]
    assert clases[1]["atributos"][0]["es_clave_primaria"] is True
    assert clases[1]["metodos"][0]["especificacion"] == {"precondiciones": ["Saldo cero"]}
    relaciones = json.loads(next(linea for linea in prompt.splitlines() if linea.startswith("Relaciones actuales: ")).split(": ", 1)[1])
    assert relaciones[0]["origen"] == "Cuenta" and relaciones[0]["destino"] == "Estado"
    assert relaciones[0]["rol_destino"] == "estado"
    assert "No eliminar cuentas activas" in prompt


def test_contexto_declara_truncamiento():
    contexto = ContextoConversacionIA(
        diagrama_id="d", titulo_diagrama="Prueba", mensaje_usuario="Analiza", usuario_nombre="QA",
        modelo={"clases": [{"id": str(i), "nombre": f"Clase{i}"} for i in range(26)]},
    )
    assert "clases 25/26" in construir_prompt_usuario(contexto)
