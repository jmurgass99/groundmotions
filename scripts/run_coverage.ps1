# scripts/run_coverage.ps1
# Ejecuta la suite con cobertura y gate del 75% (configurado en pyproject.toml).
param(
    [string]$Markers = ""
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

$markerArg = if ($Markers) { @("-m", $Markers) } else { @() }

python -m pytest tests/ `
    --cov=seismicrecordsjm `
    --cov-report=term-missing `
    --cov-report=html `
    --cov-fail-under=75 `
    --timeout=60 `
    @markerArg

if ($LASTEXITCODE -ne 0) {
    Write-Host "Cobertura por debajo del umbral (75%) o tests fallidos." -ForegroundColor Red
    exit $LASTEXITCODE
}
Write-Host "OK: cobertura >= 75% y tests verdes." -ForegroundColor Green
