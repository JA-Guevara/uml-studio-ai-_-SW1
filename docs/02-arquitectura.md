# 02 · Arquitectura

## 1. Estilo
**Monolito modular** en Django, con tres ideas combinadas:

| Idea | Cómo se aplica |
|---|---|
| **Arquitectura que grita** | Cada app es un paquete del negocio (`diagramas`, `colaboracion`…) y cada carpeta de `features/` es un caso de uso. Al abrir el proyecto se ve **qué hace**, no con qué está hecho. |
| **Vertical slicing** | Un caso de uso vive completo en `features/<caso>/`: ruta, vista, formulario y servicio. |
| **Clean architecture** | Capas con dependencia hacia adentro: presentación → aplicación → dominio. La infraestructura implementa lo que el dominio pide. |

Fuera del proceso Django solo hay tres cosas:
- **PostgreSQL**: una sola base; el lienzo va en JSONB.
- **Redis**: capa de Channels y caché; en desarrollo puede ser en memoria.
- **IA local**: Ollama y Whisper, por HTTP.

## 2. Capas
| Capa | Dónde vive | Qué contiene | Puede importar |
|---|---|---|---|
| Presentación | `features/<caso>/urls.py`, `views.py`, `forms.py`, `consumers.py` · `templates/` · `static/` | Recibir la petición y responder | Su `services.py` |
| Aplicación | `features/<caso>/services.py` | El caso de uso: coordina reglas, persistencia y servicios externos | `domain/`, `infrastructure/models` de su app, puertos, `api.py` de otras apps |
| Dominio | `domain/` | Reglas, errores, contratos y puertos en **Python puro** | Nada fuera de `domain/` |
| Infraestructura | `infrastructure/` | Modelos ORM y adaptadores externos | `domain/` |

## 3. Plantilla de una app
Todas las apps tienen esta forma. Si una app no necesita un archivo, simplemente no lo tiene.

```
<app>/
├── apps.py
├── urls.py            ← junta las rutas de cada feature
├── routing.py         ← solo si tiene WebSocket: registra los consumers
├── models.py          ← solo reexporta los modelos de infrastructure/models (Django lo exige)
├── api.py             ← LA ÚNICA PUERTA: funciones y señales que otras apps pueden usar
├── contenedor.py      ← solo si usa un servicio externo: elige el adaptador según settings
├── admin.py           ← opcional
│
├── domain/
│   ├── reglas.py      ← reglas del negocio
│   ├── errores.py     ← errores del negocio
│   ├── contratos.py   ← datos que viajan entre capas (dataclasses / Pydantic)
│   └── puertos.py     ← interfaces (Protocol) para lo externo
│
├── features/
│   └── <caso>/
│       ├── urls.py
│       ├── views.py
│       ├── forms.py
│       ├── consumers.py   ← solo si el caso usa WebSocket
│       └── services.py    ← el caso de uso
│
├── infrastructure/
│   ├── models/        ← tablas (ORM) y managers
│   └── ...            ← adaptadores externos agrupados por tipo
│
├── migrations/
├── templates/<app>/
└── static/<app>/
```

## 4. Las 5 reglas
1. **La vista solo llama a su `services.py`.** Nada de lógica de negocio en vistas, formularios ni plantillas.
2. **`services.py` puede usar el ORM de su propia app directamente.** No se crean repositorios genéricos. Lo **externo** (IA, archivos, servicios HTTP) entra solo por un **puerto** definido en `domain/puertos.py`.
3. **Lo externo se importa en un solo archivo: `contenedor.py`.** Por ejemplo, Ollama, LM Studio, Gemini y Whisper solo se importan en `asistente_ia/contenedor.py`.
4. **Una app solo puede importar `otra_app.api`.** Nunca sus modelos, servicios ni dominio internos.
5. **`domain/` no importa Django** ni nada de `infrastructure/`.

Las cinco se verifican con **import-linter** (`pyproject.toml`). Si se rompe una, la verificación falla.

## 5. Comunicación entre apps
- **Llamada directa** a `otra_app.api` cuando se necesita una respuesta. Ejemplo: `asistente_ia` → `diagramas.api.aplicar_cambios(...)`.
- **Señales públicas** declaradas en `api.py` cuando solo se avisa de que algo pasó. Ejemplo: `diagramas` emite `diagrama_modificado`, que escuchan `colaboracion` (para difundirlo por WebSocket) y `bitacora` (para registrarlo).

```
asistente_ia ──api──► diagramas ──señal──► colaboracion (difunde por WS)
                                  └─señal──► bitacora (registra)
colaboracion ──api──► diagramas            (¿quién puede editar?)
generacion   ──api──► diagramas            (modelo UML para generar)
intercambio_xmi ─api─► diagramas           (leer o crear diagramas)
```

## 6. Ejemplo de un caso de uso (CU01)
```python
# features/registrar_usuario/services.py — aplicación
class RegistrarUsuarioService:
    def registrar(self, datos: DatosRegistro) -> Usuario:
        nombre = validar_nombre(datos.nombre)                 # dominio
        if Usuario.objects.existe_correo(datos.correo):        # ORM de su app
            raise CorreoYaRegistrado()                         # dominio
        return Usuario.objects.create_user(datos.correo, nombre, datos.password)

# features/registrar_usuario/views.py — presentación
class RegistroView(View):
    def post(self, request):
        form = RegistroForm(request.POST)
        if not form.is_valid():
            return render(request, "autenticacion/registro.html", {"form": form})
        RegistrarUsuarioService().registrar(form.a_datos())
        messages.success(request, "Cuenta creada. Ya puedes iniciar sesión.")
        return redirect("autenticacion:iniciar_sesion")
```

## 7. Ejemplo con algo externo (IA)
```python
# domain/puertos.py
class ProveedorLenguaje(Protocol):
    def completar(self, mensajes: list[dict]) -> ResultadoIA: ...

# contenedor.py — único lugar que conoce a Ollama
def proveedor_lenguaje() -> ProveedorLenguaje:
    if settings.IA_PROVEEDOR == "ollama":
        return ProveedorOllama(settings.OLLAMA_BASE_URL, settings.OLLAMA_MODELO)
    return ProveedorReglas()

# features/conversar_asistente/views.py
servicio = ConversarAsistenteService(contenedor.proveedor_lenguaje())
```

## 8. Convenciones
- Python 3.12, nombres y docstrings en español, type hints.
- Plantillas en `templates/<app>/<caso>.html`. Estáticos en `static/<app>/`.
- La interfaz usa HTMX y Alpine servidos desde `inicio/static/vendor/`, nunca desde un CDN.
- Colores solo con los tokens `--color-*`.
- Toasts para avisos, modal de confirmación antes de acciones destructivas y estado de carga en cada acción.
- Los formularios funcionan sin JavaScript.
- Logout solo por POST con CSRF.
- Ningún secreto en código, docs ni commits: todo va en `.env`.
