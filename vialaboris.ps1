#!/usr/bin/env pwsh
# Vialaboris Madrid - Lanzador PowerShell (Windows/Linux/macOS con pwsh)
# Uso: ./vialaboris.ps1 listar --filtro "ingles"
#      ./vialaboris.ps1 certificados
#      ./vialaboris.ps1 solicitar --metodo permanente --modo navegador --curso "NOMBRE"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = $null
foreach ($candidate in @("python3", "python", "py")) {
    $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($cmd) { $py = $cmd.Source; break }
}
if (-not $py) {
    Write-Error "No se encontró Python. Instala Python 3 desde https://www.python.org/downloads/"
    exit 1
}
if ($py -match "py(\.exe)?$") {
    & $py -3 "$ScriptDir/vialaboris.py" @args
} else {
    & $py "$ScriptDir/vialaboris.py" @args
}
exit $LASTEXITCODE
