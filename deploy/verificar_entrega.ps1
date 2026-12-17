param([switch]$IntegracionGenerada, [switch]$Flutter, [switch]$APK)

$ErrorActionPreference = 'Stop'
$proyecto = Split-Path -Parent $PSScriptRoot
$anteriorJava = $env:RUN_GENERATED_INTEGRATION
$anteriorFlutter = $env:RUN_GENERATED_FLUTTER
$anteriorAPK = $env:RUN_GENERATED_APK
$anteriorProbes = $env:RUN_EXTERNAL_PROBES
$anteriorVectorProbe = $env:RUN_PGVECTOR_PROBE

function Ejecutar([string]$Programa, [string[]]$Argumentos) {
    Write-Host "`n> $Programa $($Argumentos -join ' ')"
    & $Programa @Argumentos
    if ($LASTEXITCODE -ne 0) {
        throw "Verificación fallida ($LASTEXITCODE): $Programa $($Argumentos -join ' ')"
    }
}

Push-Location -LiteralPath $proyecto
try {
    $python = Join-Path $proyecto 'venv\Scripts\python.exe'
    $ruff = Join-Path $proyecto 'venv\Scripts\ruff.exe'
    $linter = Join-Path $proyecto 'venv\Scripts\lint-imports.exe'
    $settings = 'diagramador.config.settings.test'
    Ejecutar $python @('--version')
    Ejecutar $python @('manage.py', 'check', "--settings=$settings")
    Ejecutar $python @('manage.py', 'makemigrations', '--check', '--dry-run', "--settings=$settings")
    Ejecutar $ruff @('check', '.', '--no-cache')
    Ejecutar $linter @()

    if ($IntegracionGenerada -and (-not (Get-Command mvn -ErrorAction SilentlyContinue) -or -not (Get-Command java -ErrorAction SilentlyContinue))) {
        throw 'La integración Java requiere Maven y JDK 17 accesibles en PATH.'
    }
    if (($Flutter -or $APK) -and -not (Get-Command flutter -ErrorAction SilentlyContinue)) {
        throw 'La integración móvil requiere Flutter accesible en PATH.'
    }
    $env:RUN_EXTERNAL_PROBES = '0'
    $env:RUN_PGVECTOR_PROBE = '0'
    $env:RUN_GENERATED_INTEGRATION = if ($IntegracionGenerada) { '1' } else { '0' }
    $env:RUN_GENERATED_FLUTTER = if ($Flutter -or $APK) { '1' } else { '0' }
    $env:RUN_GENERATED_APK = if ($APK) { '1' } else { '0' }
    Ejecutar $python @('-m', 'pytest', "--ds=$settings", '-q', '-rs')
    $pruebasEditor = @(Get-ChildItem -LiteralPath 'src/diagramador' -Recurse -Filter '*.test.cjs' | ForEach-Object FullName)
    if ($pruebasEditor.Count -gt 0) { Ejecutar 'node' (@('--test') + $pruebasEditor) }
    Write-Host "`nPruebas automatizadas completadas. Revisar las pruebas omitidas y la sección «Verificación» de docs/DOCUMENTACION.md."
} finally {
    $env:RUN_GENERATED_INTEGRATION = $anteriorJava
    $env:RUN_GENERATED_FLUTTER = $anteriorFlutter
    $env:RUN_GENERATED_APK = $anteriorAPK
    $env:RUN_EXTERNAL_PROBES = $anteriorProbes
    $env:RUN_PGVECTOR_PROBE = $anteriorVectorProbe
    Pop-Location
}
