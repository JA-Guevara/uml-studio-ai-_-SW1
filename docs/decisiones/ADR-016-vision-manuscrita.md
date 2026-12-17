# ADR-016 — Reconocimiento de diagramas UML manuscritos

**Fecha:** 2026-12-17. Estado: implementado y probado con Gemini; Ollama pendiente de ejecución en GPU.

## Decisión

Aceptar la fotografía original sin exigir edición previa. En creación de proyecto y chat IA se ofrecen giro en incrementos de 90°, contraste suave de manuscrito y restauración del archivo original; sin selección de ajuste se envían sus bytes sin modificación. La limpieza no binariza ni recorta automáticamente el dibujo. El adaptador determina PNG/JPEG/WebP por firma, limita 10 MB y, con Pillow instalado, verifica la imagen, corrige orientación EXIF y ajusta la resolución para cada motor (1920 px nube; 1280 px local, configurable). Pillow se añadió a las dependencias; el adaptador conserva la foto original cuando aún no está instalado.

El modelo visual transcribe cajas, atributos, métodos, enumeraciones, relaciones, multiplicidades y dudas en un contrato Pydantic `TranscripcionUML`. El normalizador infiere tipos solo cuando no están escritos y documenta esa inferencia. No agrega IDs, PK, clases ni relaciones ficticias. Las aristas sin extremos reconocidos se informan como duda. No se interpreta un encabezado ordinario de papel como una clase. Si el proveedor no devuelve una lectura válida, el sistema no crea un proyecto ficticio. Los resultados parciales se identifican en el resumen.

Ollama utiliza `/api/tags` para elegir modelos de visión instalados, formato JSON Schema, `think=false`, contexto 4096, salida 1800, timeout 60 s y `keep_alive` corto. `ollama` y `auto` prueban local antes de la nube. `IA_VISION_MODO=dos_pasos` añade una lectura provisional seguida de una segunda lectura estructurada contrastada con la imagen usando el mismo modelo vision (sin cargar simultáneamente otro modelo en 4 GB). El modo directo es predeterminado. No se garantiza que todas las cuantizaciones y tamaños de imagen quepan por completo en GPU; se debe medir `ollama ps` y el tiempo real.

En el chat de un diagrama existente se crean propuestas confirmables; en un proyecto nuevo se importan las operaciones y se guarda el resumen, motor, inferencias y dudas en el canal privado del propietario. Las llamadas a visión no mantienen transacciones de escritura abiertas. No se cambia la base de datos ni `.env` activo.

## Prueba de aceptación real

Se usó la fotografía JPEG original de un diagrama de ventas dibujado a mano en hoja cuadriculada, desde el endpoint HTTP de creación autenticado con una cuenta privada QA. Respuesta HTTP 200 tras la redirección al editor en 9,8 s. Motor efectivo: `gemini-vision:gemini-3.1-flash-lite`. Resultado persistido: seis clases, diecinueve atributos, cinco asociaciones; sin métodos inventados.

| Clase | Atributos reconocidos |
|---|---|
| Venta | Id, Monto total, fecha_venta, Estado |
| Cuota | Nro Cuota, Fecha_Ven, Monto, fecha |
| Cliente | CI, Nombre, Telefono |
| EstadoVenta | ID, Nombre |
| Transaccion | ID, fecha, Tipo |
| Adelanto | ID, monto, fecha |

Conectores: Venta 1–1..* Cuota; Venta 1–1 Cliente; Venta 1–1..1 EstadoVenta; Venta 1–1..1 Transaccion; Transaccion 1..1–1..1 Adelanto. La cantidad 1 es semánticamente equivalente a 1..1. Tipos inferidos como UUID, BigDecimal, LocalDate, Integer y String se registraron en la conversación privada. No se incorporó al repositorio la fotografía ni sus datos personales.

## Verificación

Ruff limpio, 38 pruebas Node aprobadas. Se añadieron pruebas de transcripción completa, aristas sin caja, no invención, rechazo de archivo inválido, prioridad y parámetros locales. No se pudieron ejecutar pytest ni `manage.py check` desde la sesión aislada por acceso al intérprete base del entorno virtual; el servidor real respondió. Ollama estaba apagado; los manifiestos de qwen3-vl:2b y qwen2.5-coder:3b existen, pero no se ha medido la inferencia local. No se certifica cualquier foto ilegible o todo tipo de diagrama fuera del alcance de diagramas de clases UML.
