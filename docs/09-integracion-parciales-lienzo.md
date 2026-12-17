# Integración de los parciales: funcionalidad de modelado y XMI

Fecha: 2026-12-17. Proyecto destino: `Mesa Examinadora/Proyecto`. Se revisaron las fuentes antiguas solamente en lectura; no se incorporó un segundo frontend o backend.

## Referencias reales y correspondencia

| Origen de la función | Proyecto Django | Evaluación y siguiente comprobación |
|---|---|---|
| Primer parcial, `front_diag_clases/components/canvas/ClassEditModal.tsx` y `UmlClassNode.tsx` | Doble clic sobre una clase y botón de edición contextual en el inspector; componente `edicion_directa.js` | Edita nombre, estereotipo, visibilidades, atributos, enumeraciones, métodos y parámetros. Usa borrador, historial y guardado existentes. Probar visualmente con tipos UML, teclado y permisos de lector. |
| Primer parcial, `UmlEdge.tsx`, `RelationTypePickerModal.tsx`, `UmlNoteNode.tsx` | Paleta, conectores, inspector de relaciones y notas del lienzo existente | Probar selección, relación dirigida, roles, cardinalidad, clase asociativa y notas a distintas escalas. No duplicar el estado del editor. |
| Segundo parcial, `frontend/src/modules/modelado_uml_inteligente/components/LienzoUMLConjunto.tsx`, herramientas y store | SVG/Alpine, revisiones, bloqueo y colaboración del Django actual | Conservar el lienzo como superficie central: crear/mover/redimensionar, conectar, editar y eliminar desde él. Probar con dos pestañas y lector. Hay trabajo paralelo en herramientas y ruteo; no se certifica su comportamiento visual con pruebas de unidad. |
| Segundo parcial, `exportar.xml` y backend `modelado_uml/engine/xmi.py` | `intercambio_xmi` en Django | El archivo original declara cuatro clases y dos asociaciones, con clase asociativa y geometría. Se adoptan identificadores GUID por documento, conID/associationclass y objetos gráficos de conectores. Se añade una prueba de lectura del original si está disponible. |
| Invitaciones y equipo | Rutas de colaboración | `equipo/?tab=qr` resuelve ahora la vista de colaboradores existente; conserva la query. Comprobar pantalla, selector QR y permisos de propietario/editor/lector. |

Las referencias no implican copiar las interfaces de herramientas propietarias ni reintroducir React/FastAPI. El modelo canónico sigue siendo el UML 2.5 de Django; Enterprise Architect utiliza XMI 1.1 con información adicional para el intercambio.

## Prueba de aceptación (pendiente en entorno real)

1. Desde la cuenta propietaria, crear un modelo de prueba: dos clases, interfaz, enumeración, atributos privados/públicos, método con parámetros y tipo de retorno; editar por doble clic y guardar. Cancelar otra edición y comprobar que no cambia el modelo.
2. Crear y editar relaciones, roles y cardinalidad, realizar conexión asociativa y agregar una nota. Probar zoom, paneo, redimensionado, undo/redo y eliminación confirmada.
3. Abrir el mismo modelo en otra sesión de editor y otra de lector; bloquear una clase, editar modelos independientes y comprobar que cambios remotos no pisan un borrador abierto.
4. Abrir equipo y gestión de QR desde el lienzo; comprobar QR, invitación pendiente, permisos y revocación.
5. Abrir menú XMI; comprobar que la vista previa se produce mediante la URL Django y guarda primero los cambios pendientes. Descargar el XMI; confirmar que no es HTML ni JSON, sino XML con XMI 1.1.
6. En Enterprise Architect real, importar el archivo en un paquete desechable mediante Model Exchange / Import XMI. Abrir el diagrama importado, revisar clases/métodos/enums, herencia, conexiones, etiquetas, cardinalidades, clase asociativa, notas y posiciones. Exportar desde EA y reimportar en un diagrama nuevo del Django. Registrar versión de EA y diferencias.
7. Ejecutar `deploy/verificar_entrega.ps1` con el Python del venv operativo. No acceder a la VM ni modificar diagramas de trabajo para estas pruebas.

## Evidencia de esta revisión

- 17/17 pruebas de Node (incluye edición contextual, XMI, conflicto remoto, relaciones y pruebas de trabajo paralelo).
- Ruff en los módulos revisados correcto; se escribieron pruebas Python de ruta, XML, original del parcial y HTTP.
- El XML histórico fue inspeccionado con un analizador XML independiente.
- La sesión aislada no puede ejecutar el Python base del venv; Django y la importación de XMI en Enterprise Architect real siguen pendientes. No se confunde el roundtrip interno con certificación de compatibilidad de EA. Tampoco se certifica XMI 2.1.

## Actualización: recorrido real del 17-12-2026

Con aprobación se creó un proyecto QA privado en el servidor local, sin datos de usuarios existentes. El navegador confirmó los flujos de modelado directo, movimiento de grupo, deshacer en guardado pendiente, creación por puerto, reconexión, nueva clase vacía y cambio de ancho. Se corrigió y volvió a probar el selector de destino; el inspector ya no desborda horizontalmente en la resolución probada (1280 × 720). El proyecto final quedó guardado con seis clases y cinco relaciones, revisión 11. Vista previa XMI XML y pantalla equipo/QR también verificadas. El caso de un segundo usuario real y la importación en EA no se han ejecutado.
