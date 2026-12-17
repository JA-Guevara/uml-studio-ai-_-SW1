# IA local

Es la única pieza externa del diagramador: corre en tu PC y Django la usa por HTTP.
Si no está levantada, el sistema sigue funcionando con el motor de reglas (o con Gemini si hay clave).
Explicación completa: [`docs/DOCUMENTACION.md`](../docs/DOCUMENTACION.md), sección «Inteligencia artificial».

| Pieza | Programa | Dirección | Variable en `.env` |
|---|---|---|---|
| Lenguaje (chat, texto a UML) | Ollama | `http://127.0.0.1:11434` | `OLLAMA_BASE_URL`, `OLLAMA_MODELO` |
| Visión (foto a UML) | Ollama | igual | `OLLAMA_MODELO_VISION` |
| Embeddings (RAG) | Ollama | igual | `OLLAMA_MODELO_EMBEDDING` |
| Voz a texto | whisper.cpp | `http://127.0.0.1:8178` | `WHISPER_URL`, `WHISPER_MODELO`, `WHISPER_IDIOMA` |
| Alternativa | LM Studio | `http://127.0.0.1:1234/v1` | `LM_STUDIO_BASE_URL`, `LM_STUDIO_MODELO` |

## 1. Ollama
```powershell
.\ia_local\iniciar_ollama.ps1     # inicia Ollama y descarga los modelos de modelos.txt
```
Después, en `.env`: `IA_PROVEEDOR=ollama`.

## 2. Whisper (voz)
1. Descarga whisper.cpp para Windows y descomprímelo en `ia_local\whisper\`.
2. Descarga `ggml-small.bin` (modelo multilingüe) en `ia_local\whisper\`.
3. Ejecuta `.\ia_local\iniciar_whisper.ps1`.

La carpeta `ia_local\whisper\` no se sube a git (binarios y modelos pesados).

## 3. Proveedor de IA en `.env`
`IA_PROVEEDOR` acepta `ollama`, `lm_studio`, `openai_compatible` (Gemini u otro compatible) o `reglas`.
La cadena de respaldo y la rotación de modelos se arman en `src/diagramador/asistente_ia/contenedor.py`.

## 4. Celular por USB
```powershell
adb reverse tcp:8000 tcp:8000     # el celular habla con Django, nunca directo con Ollama
```
