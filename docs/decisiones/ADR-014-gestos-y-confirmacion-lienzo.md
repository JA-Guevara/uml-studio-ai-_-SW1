# ADR-014 - Gestos provisionales y confirmación de cambios del lienzo

- Fecha: 2026-12-17
- Estado: implementado y verificado con prueba local de navegador, sujeto a pruebas multiusuario y modelos grandes.
- Extiende ADR-007, ADR-008 y ADR-013.

## Contexto
El arrastre no finalizaba al soltar sobre una clase: su manejador de mouseup detenía la propagación. Un clic sin movimiento creaba historial. El trabajo paralelo cambió las tarjetas a HTML/Alpine sobre conectores SVG, evitando la dependencia de plantillas HTML dentro del espacio de nombres SVG. La prueba real encontró una segunda carrera: la difusíon de una revisión y los valores normalizados por el servidor podían confundirse con una edición ajena al deshacer mientras la petición HTTP estaba pendiente.

## Decisión
- Un único ciclo pointerdown / pointermove.window / pointerup.window, con pointercancel y Escape. Los movimientos y redimensiones viven en un borrador de geometría que dibuja el elemento y sus relaciones; solo al soltar se registra un paso de historial y se programa el PATCH.
- Selección individual y múltiple por modificadores o marco; paneo con mano, espacio o botón central; zoom anclado al cursor; ajuste a vista incluye notas. Agrupar, alinear, reconectar extremos y eliminar con confirmación usan el mismo historial y permisos.
- Los conectores se renderizan en SVG mediante DOM; las tarjetas de clases y notas son HTML/Alpine, con dimensiones explícitas acordes con la geometría. No se cambia el formato de dominio ni se introduce un framework adicional.
- Un ACK exitoso se toma como confirmación normalizada del envío. Los cambios locales **posteriores** se reaplican por entidad y campo antes de la siguiente persistencia. Las difusiones WebSocket que llegan durante el PATCH se ponen en espera y se procesan tras conocer la revisión confirmada. Las revisiones remotas genuinas siguen usando el mecanismo de tres vías y no se ocultan conflictos reales.

## Consecuencias
- Evita persistir borradores transitivos, duplicar historial con clics y mostrar falsos conflictos al deshacer.
- La geometría de la vista responde a los gestos sin intervención del servidor hasta confirmar; la API conserva control de revisión y bloqueo.
- Se mantiene el límite actual de historial y el criterio de cancelar interacciones si otro usuario modifica/bloquea la geometría antes de soltar.
- Pendientes: pruebas de carga en modelos grandes, gestos táctiles y concurrencia en sesiones de usuarios diferentes, paridad visual de SVG/PNG con la capa HTML, y verificación en Enterprise Architect externo.
