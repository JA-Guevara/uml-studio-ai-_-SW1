# Levanta Ollama y descarga los modelos de ia_local\modelos.txt.
# Uso (desde la raíz del proyecto):  .\ia_local\iniciar_ollama.ps1
$ErrorActionPreference = "Stop"
$url = if ($env:OLLAMA_BASE_URL) { $env:OLLAMA_BASE_URL } else { "http://127.0.0.1:11434" }

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Host "Ollama no está instalado. Descárgalo de https://ollama.com/download y vuelve a ejecutar." -ForegroundColor Red
    exit 1
}

function Probar-Ollama {
    try { Invoke-RestMethod "$url/api/tags" -TimeoutSec 3 | Out-Null; return $true } catch { return $false }
}

if (-not (Probar-Ollama)) {
    Write-Host "Iniciando 'ollama serve'..."
    Start-Process -WindowStyle Hidden ollama -ArgumentList "serve"
    for ($i = 0; $i -lt 20 -and -not (Probar-Ollama); $i++) { Start-Sleep -Seconds 1 }
    if (-not (Probar-Ollama)) { Write-Host "Ollama no respondió en $url" -ForegroundColor Red; exit 1 }
}

$modelos = Get-Content "$PSScriptRoot\modelos.txt" |
    ForEach-Object { ($_ -split "#")[0].Trim() } | Where-Object { $_ }
foreach ($m in $modelos) {
    Write-Host "Descargando o verificando $m ..."
    ollama pull $m
}

$instalados = (Invoke-RestMethod "$url/api/tags").models.name
Write-Host "Ollama listo en $url. Modelos: $($instalados -join ', ')" -ForegroundColor Green
Write-Host "En .env usa: IA_PROVEEDOR=ollama  OLLAMA_BASE_URL=$url"
