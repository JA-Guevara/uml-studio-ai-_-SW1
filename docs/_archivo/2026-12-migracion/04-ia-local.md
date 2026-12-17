# 04 · IA local

La IA es la **única pieza externa** del sistema. Son programas que corren en nuestra máquina y exponen una API HTTP. Django los usa mediante adaptadores, y si no están disponibles el sistema cae al **motor de reglas** en vez de dar error.

## 1. Componentes
| Pieza | Programa | Puerto | Modelo sugerido | Uso |
|---|---|---|---|---|
| Modelo de lenguaje | Ollama | 11434 | `qwen2.5-coder:3b` como principal y `qwen2.5-coder:1.5b` como respaldo en equipos modestos | Chat, texto → UML, recomendaciones |
| Visión | Ollama | 11434 | `qwen2.5vl:3b` o `qwen3-vl:2b` | Foto de un diagrama → UML |
| Voz → texto | faster-whisper o whisper.cpp server | 8178 (configurable) | `small`, en español, int8 en CPU | Comandos de voz en el diagramador |
| Alternativa | LM Studio (API compatible con OpenAI) | 1234 | Los mismos modelos en GGUF | Se elige desde `.env` |
| Nube opcional | Gemini | HTTPS | `gemini-2.5-flash` | Solo si se configura una clave |
| Embeddings semánticos | Ollama / API compatible | 11434 / HTTPS | `nomic-embed-text` / `gemini-embedding-001` | RAG con respaldo local de n-gramas |

## 2. Dónde vive en el código
Todo está en la app `asistente_ia`:

| Qué | Dónde |
|---|---|
| Reglas: intenciones, saneador, presupuesto de contexto | `domain/reglas.py` |
| Filtro de acciones propuestas | `domain/politica_acciones.py` |
| Contratos `ResultadoIA`, `AccionPlanificada` (16 tipos), `Recomendacion` | `domain/contratos.py` |
| Puertos `ProveedorLenguaje`, `Transcriptor`, `LectorVision` | `domain/puertos.py` |
| Adaptadores reales | `infrastructure/proveedores/`, `voz/`, `vision/` |
| Prompt del sistema | `infrastructure/prompts/sistema.md` |
| **Elección del adaptador según `.env`** | `contenedor.py` (el único que importa Ollama, LM Studio, Gemini o Whisper) |
| Casos de uso | `features/conversar_asistente`, `confirmar_acciones`, `editar_por_voz`, `imagen_a_diagrama` |

## 3. Flujo de una instrucción
Ejemplo: "crea la clase Paciente con nombre y fecha de nacimiento".

1. El navegador o el celular envía el texto, o el audio, a Django.
2. Si es audio, el `Transcriptor` (Whisper) lo convierte en texto **en nuestra máquina**.
3. El dominio sanea el texto (contra la inyección de instrucciones), detecta las intenciones y arma el contexto del diagrama, recortado si es muy grande.
4. Si es algo simple, lo resuelve el **motor de reglas** sin usar el modelo.
5. Si no, el adaptador de Ollama llama a `/api/chat` y solicita JSON con el esquema de `ResultadoIA` (`format`). En una consulta WebSocket, los adaptadores Ollama, Gemini, OpenAI-compatible y LM Studio solicitan streaming real. El borrador textual es visible solamente para su solicitante; las acciones no aparecen hasta completar y validar el JSON. Si el servidor no admite ese modo se conserva una respuesta completa como respaldo. La comprobación con proveedores reales está pendiente.
6. La salida se valida. Si no cumple, se reintenta con corrección; si vuelve a fallar, se pasa al siguiente modelo configurado (RNF10) y, en último caso, al motor de reglas.
7. `politica_acciones` revisa cada acción: tipo permitido, que la clase o el atributo exista y el nivel de riesgo.
8. Por WebSocket se muestran la respuesta y las acciones propuestas, y el usuario **confirma**.
9. `confirmar_acciones` llama a `diagramas.api.aplicar_cambios`. Diagramas guarda y emite la señal, colaboración la difunde y la bitácora la registra.

**Regla: el modelo propone y el backend decide.** Nunca se aplica un cambio sin confirmación del usuario.

## 4. Levantar la IA para pruebas (Windows)
```powershell
# 1. Instalar Ollama (https://ollama.com) y descargar los modelos
ollama pull qwen2.5-coder:3b
ollama pull qwen3-vl:2b
ollama pull nomic-embed-text

# 2. Comprobar que responde
curl http://127.0.0.1:11434/api/tags
```

En `.env` del proyecto:
```
IA_PROVEEDOR=ollama                # ollama | lm_studio | gemini | reglas
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODELO=qwen2.5-coder:3b
OLLAMA_MODELO_VISION=qwen3-vl:2b
OLLAMA_MODELOS_VISION_RESPALDO=qwen3-vl:2b,qwen2.5vl:3b,gemma3:4b,minicpm-v
OLLAMA_VISION_THINK=false
OLLAMA_VISION_NUM_CTX=4096
OLLAMA_VISION_NUM_PREDICT=1800
OLLAMA_VISION_MAX_PX=1280
OLLAMA_VISION_TIMEOUT=60
IA_VISION_MODO=directo
OLLAMA_MODELO_EMBEDDING=nomic-embed-text
WHISPER_URL=http://127.0.0.1:8178
```

La carpeta real de IA está separada del repositorio: `Mesa Examinadora/ia-local/` (hermana de `Proyecto/`). Consulta `../ia-local/README.md` desde `Proyecto` para levantar Ollama mediante `ia-encender.ps1`, comprobarlo con `ia-estado.ps1` y descargar modelos. Whisper y LM Studio se configuran como servicios independientes según el entorno disponible.

## 5. Celular conectado por USB
**Regla: el celular habla solo con Django, nunca directo con Ollama.** Así se respetan los permisos y nadie de la red toca la IA.

| Forma | Cómo |
|---|---|
| USB (recomendado) | `adb reverse tcp:8000 tcp:8000`. En el teléfono, `http://127.0.0.1:8000` es nuestra PC; también funciona para el WebSocket. |
| Wi-Fi | `daphne -b 0.0.0.0 -p 8000 ...`, agregar la IP de la PC en `ALLOWED_HOSTS` y abrir el firewall. |
| Emulador Android | `http://10.0.2.2:8000` |

## 6. App Flutter generada (CU14)
Es otro caso: es el **producto que genera el diagramador**.
- Su voz solicita reconocimiento offline de Android mediante `speech_to_text`; requiere que el dispositivo y el paquete de idioma lo soporten. No incluye un modelo Vosk empaquetado.
- El intérprete de intenciones se genera desde el diagrama (verbos crear, listar, modificar y eliminar; entidades y atributos).
- Consume el backend Spring Boot generado, que corre en nuestra PC: `adb reverse tcp:8080 tcp:8080`.
- Guarda los datos en SQLite con una cola de sincronización. Cuando hay red, envía la cola y descarga los cambios.
- Opcional: si una frase no se entiende, puede consultar la IA de la PC a través del backend.

### Chat del equipo y participación de IA

El botón Enviar publica un mensaje humano sin llamar al proveedor. Para consultar a la IA se usa `@IA` en el mensaje o Preguntar a IA; los comandos por voz y las explicaciones guiadas también son consultas explícitas. Los mensajes se comparten con el equipo mediante WebSocket; si se utiliza HTTP como respaldo se conserva la misma bandeja y se difunde el resultado. Los saludos dirigidos a IA se contestan localmente. El observador proactivo continúa funcionando según su configuración, sin depender de menciones.
