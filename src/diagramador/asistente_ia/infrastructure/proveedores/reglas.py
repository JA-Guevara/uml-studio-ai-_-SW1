"""Proveedor determinista en español: funciona 100% sin servicios externos y como respaldo final."""
from __future__ import annotations

from diagramador.asistente_ia.domain.contratos import (
    ContextoConversacionIA,
    ResultadoIA,
)
from diagramador.asistente_ia.domain.reglas import (
    clasificar_intencion,
    explicar_tema_tutor,
    parsear_comandos_deterministas,
)


class ProveedorReglas:
    nombre = "reglas"

    def disponible(self) -> bool:
        return True

    def generar_respuesta(self, contexto: ContextoConversacionIA) -> ResultadoIA:
        intencion = clasificar_intencion(contexto.mensaje_usuario)

        if intencion == "saludo":
            return ResultadoIA(respuesta="¡Hola! ¿En qué te ayudo con el diagrama?", motor=self.nombre, intencion=intencion)

        # 1. Consulta de equipo: «¿qué hizo cada uno?»
        if intencion == "coordinate_team":
            aportes = (contexto.actividad_equipo or {}).get("aportes_por_usuario") or []
            if not aportes:
                return ResultadoIA(
                    modo="message",
                    respuesta="Todavía no hay actividad registrada en la bitácora de este diagrama.",
                    motor=self.nombre,
                    intencion=intencion,
                )
            lineas = [f"Resumen de actividad en «{contexto.titulo_diagrama}»:"]
            for ap in aportes:
                acciones_txt = "; ".join(ap.get("ultimas_acciones") or [])
                lineas.append(
                    f"• {ap['nombre']}: {ap['total_cambios']} cambios recientes"
                    + (f" ({acciones_txt})" if acciones_txt else "")
                )
            return ResultadoIA(
                modo="message",
                respuesta="\n".join(lineas),
                motor=self.nombre,
                intencion=intencion,
            )

        # 2. Revisión QA del modelo actual
        if intencion == "review_model":
            val = contexto.validacion or {}
            puntaje = val.get("puntaje", 100)
            hallazgos = val.get("hallazgos") or []
            if not hallazgos:
                return ResultadoIA(
                    modo="message",
                    respuesta=(
                        f"Revisión QA completada para «{contexto.titulo_diagrama}»: "
                        f"puntaje {puntaje}/100 sin observaciones críticas. El modelo está listo para XMI y generación de código."
                    ),
                    motor=self.nombre,
                    intencion=intencion,
                )
            lineas = [f"Diagnóstico QA ({puntaje}/100) con {len(hallazgos)} observaciones:"]
            for h in hallazgos[:6]:
                lineas.append(
                    f"• [{h.get('severidad', 'info').upper()}] {h.get('mensaje')} — {h.get('sugerencia', '')}"
                )
            return ResultadoIA(
                modo="message",
                respuesta="\n".join(lineas),
                motor=self.nombre,
                intencion=intencion,
            )

        # 3. Una pregunta de tutor jamás se convierte en una propuesta de cambios.
        if intencion == "tutor":
            explicacion = explicar_tema_tutor(contexto.mensaje_usuario, contexto.validacion)
            if explicacion:
                return ResultadoIA(modo="message", respuesta=explicacion, motor=self.nombre, intencion="tutor")

        acciones = [] if intencion == "tutor" else parsear_comandos_deterministas(contexto.mensaje_usuario, contexto.modelo)
        if acciones:
            resumen = "\n".join(f"• {a.explicacion}" for a in acciones)
            return ResultadoIA(
                modo="ops",
                respuesta=(
                    f"Propongo {len(acciones)} cambio(s) en «{contexto.titulo_diagrama}». "
                    f"Revisa y pulsa Confirmar para aplicarlos al lienzo:\n{resumen}"
                ),
                acciones=acciones,
                motor=self.nombre,
                intencion="modify_uml",
            )

        # 4. Modo Tutor / RAG vectorial
        if intencion == "tutor":
            frags = contexto.fragmentos_rag or []
            if frags:
                principal = frags[0]
                fuentes = [f["titulo"] for f in frags]
                return ResultadoIA(
                    modo="message",
                    respuesta=f"**{principal['titulo']}**\n\n{principal['contenido']}",
                    motor=f"{self.nombre}+rag",
                    intencion="tutor",
                    fuentes_rag=fuentes,
                )
            return ResultadoIA(
                modo="question", motor=self.nombre, intencion="tutor",
                respuesta="¿Qué tema quieres aprender? Puedo explicar relaciones UML, multiplicidades, atributos, métodos, reglas de negocio y avisos QA.",
            )

        # 5. Respuesta orientadora cuando no se reconoce comando exacto
        clases = [c.get("nombre", "") for c in (contexto.modelo.get("clases") or [])]
        listado = ", ".join(clases[:8]) if clases else "ninguna clase todavía"
        return ResultadoIA(
            modo="question",
            respuesta=(
                f"Actualmente el diagrama «{contexto.titulo_diagrama}» tiene: {listado}.\n"
                "Puedo ayudarte con comandos como:\n"
                "• «Crea la clase Factura con total Double y fecha LocalDate, y relaciónala con Cliente composición 1 a 0..*»\n"
                "• «Agrega el atributo telefono String a Cliente»\n"
                "• «Revisa el modelo» o «¿Qué hizo cada uno?»\n"
                "• «Explícame la diferencia entre composición y agregación»"
            ),
            motor=self.nombre,
            intencion="conversacion",
        )
