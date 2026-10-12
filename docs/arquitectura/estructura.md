# Estructura del monolito modular

Referencia: documentación versión 3 de OneDrive, apartados 10.5 y 13.2.
Esta adaptación conserva PAQ-01–PAQ-07 y CU01–CU18.
Autenticación corresponde a Cuentas en el documento; Generación reúne los dos
generadores de PAQ-06. No se han modificado los documentos fuente de OneDrive.

| Módulo | Paquete del análisis | Casos de uso |
| --- | --- | --- |
| inicio | Carcasa de presentación | Inicio, base HTML, navbar, mensajes, CSS y JS globales |
| autenticacion | PAQ-01 Cuentas | CU01–CU03 |
| diagramas | PAQ-02 | CU04–CU06, CU17 |
| colaboracion | PAQ-03 | CU07, CU08, CU15, CU16 |
| asistente_ia | PAQ-04 | CU09, CU10 |
| intercambio_xmi | PAQ-05 | CU11, CU12 |
| generacion | PAQ-06 | CU13 backend y CU14 móvil |
| bitacora | PAQ-07 | CU18 |

## Organización

El código importable vive en src/diagramador/. La raíz conserva manage.py, pyproject.toml,
variables de ejemplo, documentación, deploy/ y tests/ de integración entre módulos.
Las referencias Python usan diagramador.<modulo>; las etiquetas de Django conservan
inicio, autenticacion, diagramas y los demás nombres existentes.
DJANGO_SETTINGS_MODULE es diagramador.config.settings.dev o diagramador.config.settings.prod.
La raíz de datos, .env y staticfiles sigue siendo Proyecto/, no src/diagramador/.
El proyecto requiere instalación editable para desarrollo; no se modifica sys.path manualmente.


config/ es un paquete Python técnico, no una app de Django ni un paquete del análisis.
deploy/ contiene plantillas de Nginx y systemd; no es un paquete Python.
inicio/ es una app de presentación sin modelos.
inicio/templates/ contiene base.html, components/ e inicio/inicio.html.
inicio/static/ contiene css/global.css, js/global.js y js/lienzo/.
Las utilidades técnicas anteriores de shared/ están en config/utils/, sin negocio.

Cada módulo del negocio mantiene domain/, application/ports/, features/ e infrastructure/.
application/use_cases/<caso>.py contiene la lógica de cada acción.
features/<caso>/ contiene vistas, formularios y rutas, sin duplicar casos de uso.
Esta organización combina módulos por negocio con separación por capas;
el ejemplo original de cortes verticales del documento agrupaba también el caso de uso en features/.
models.py expone a Django los modelos ORM de infraestructura; migrations/ está en la raíz.
No se mantienen admin.py, wiring.py ni public.py vacíos. Se añadirán cuando exista
una necesidad concreta de administración, ensamblaje o interfaz entre módulos.

generacion/ es una sola app con una sola colección de migraciones.
Sus slices son features/generar_backend/ y features/generar_movil/.
Las reglas específicas se separan en domain/backend/ y domain/movil/.
Las plantillas de código están en templates_codigo/backend/ y templates_codigo/movil/.
Los recursos HTML específicos de cada módulo permanecen en su propia app.

## Dependencias y estado

El dominio no importa Django, config ni infraestructura.
config/utils/ no importa módulos del negocio.
Las comprobaciones automáticas iniciales cubren esas dos reglas.
Solo inicio tiene una vista funcional; autenticación, colaboración, IA, XMI,
generación y bitácora permanecen pendientes.
Implementar autenticacion.Usuario y configurar AUTH_USER_MODEL antes de migrate.
Supabase, Redis y el despliegue siguen sin conectarse ni ejecutarse.

## Archivos __init__.py

Se conserva __init__.py en diagramador/, sus paquetes y migrations/ para el
descubrimiento de paquetes y migraciones. No se crea en src/, deploy/, docs/,
templates/, static/ ni tests/ de la raíz.

## Autenticación

autenticacion/ conserva apps.py, models.py, urls.py y migrations/.
domain/ contiene reglas_registro.py y errors.py.
application/ports/ contiene repositorio_usuarios.py y proveedor_identidad.py.
application/use_cases/ contiene registrar_usuario, iniciar_sesion, cerrar_sesion,
iniciar_sesion_social y gestionar_perfil.
features/ separa las entradas web de cada acción.
infrastructure/persistence/ contiene managers, modelos y repositorio.
infrastructure/identity/google.py implementará el proveedor externo.
templates/autenticacion/ y tests/ completan el módulo.
Los archivos nuevos son marcadores, no una autenticación implementada.
models.py importará Usuario y CuentaExterna cuando esas clases existan.
