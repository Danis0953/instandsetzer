# Baut Instandsetzer.exe (Ordner dist\Instandsetzer). Auf dem Windows-PC in PowerShell im Repository-Ordner ausführen:
#   powershell -ExecutionPolicy Bypass -File packaging\build.ps1
param([string]$SumatraVersion = "3.6.1")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

function Check($was) { if ($LASTEXITCODE -ne 0) { throw "$was fehlgeschlagen (Exit-Code $LASTEXITCODE)" } }

if (-not (Test-Path .venv)) { py -3.12 -m venv .venv; Check "Python-Umgebung anlegen" }
.\.venv\Scripts\python.exe -m pip install --upgrade pip; Check "pip aktualisieren"
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" pyinstaller; Check "Pakete installieren"

# SumatraPDF (portabel) zum Drucken
$sumatra = "packaging\SumatraPDF.exe"
if (-not (Test-Path $sumatra)) {
  $zip = "$env:TEMP\sumatra.zip"
  Invoke-WebRequest "https://www.sumatrapdfreader.org/dl/rel/$SumatraVersion/SumatraPDF-$SumatraVersion-64.zip" -OutFile $zip
  Expand-Archive $zip -DestinationPath "$env:TEMP\sumatra" -Force
  Copy-Item (Get-ChildItem "$env:TEMP\sumatra\*.exe" | Select-Object -First 1).FullName $sumatra
}

.\.venv\Scripts\python.exe -m pytest -q -p no:warnings -m "not tesseract"
if ($LASTEXITCODE -ne 0) { throw "Tests fehlgeschlagen" }

.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --name Instandsetzer --noconsole `
  --add-data "web;web" --add-data "app\fonts;app\fonts" `
  --add-binary "$sumatra;." `
  --collect-binaries pylibdmtx --collect-submodules uvicorn `
  run.py
Check "PyInstaller"

Write-Host "Fertig: dist\Instandsetzer\Instandsetzer.exe"
