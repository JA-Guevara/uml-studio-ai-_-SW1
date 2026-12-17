# Levanta el servidor de voz a texto (whisper.cpp) en el puerto de WHISPER_URL (por defecto 8178).
# Requisitos: descargar whisper.cpp para Windows (https://github.com/ggml-org/whisper.cpp/releases)
# y el modelo ggml-small.bin en ia_local\whisper\ (ver README.md).
# Uso:  .\ia_local\iniciar_whisper.ps1
$ErrorActionPreference = "Stop"
$carpeta = Join-Path $PSScriptRoot "whisper"
$servidor = Get-ChildItem $carpeta -Recurse -Include "whisper-server.exe", "server.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
$modelo = Join-Path $carpeta "ggml-small.bin"

if (-not $servidor) { Write-Host "No encontré whisper-server.exe en $carpeta" -ForegroundColor Red; exit 1 }
if (-not (Test-Path $modelo)) { Write-Host "Falta el modelo $modelo" -ForegroundColor Red; exit 1 }

Write-Host "Whisper escuchando en http://127.0.0.1:8178 (idioma español)" -ForegroundColor Green
& $servidor.FullName -m $modelo --host 127.0.0.1 --port 8178 -l es
