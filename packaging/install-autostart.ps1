# Richtet den Instandsetzer auf dem Werkstatt-PC ein. Als Administrator ausführen:
#   powershell -ExecutionPolicy Bypass -File packaging\install-autostart.ps1
param(
  [string]$ProgrammOrdner = "C:\Programme-Instandsetzer",
  [string]$DatenOrdner = "C:\Instandsetzer",
  [int]$Port = 8080
)
$ErrorActionPreference = "Stop"
$quelle = Join-Path (Split-Path $PSScriptRoot -Parent) "dist\Instandsetzer"
if (-not (Test-Path $quelle)) { throw "Zuerst packaging\build.ps1 ausführen." }

New-Item -ItemType Directory -Force $ProgrammOrdner, $DatenOrdner | Out-Null
Copy-Item "$quelle\*" $ProgrammOrdner -Recurse -Force
[Environment]::SetEnvironmentVariable("INSTANDSETZER_ROOT", $DatenOrdner, "Machine")
[Environment]::SetEnvironmentVariable("INSTANDSETZER_PORT", "$Port", "Machine")

# Autostart bei Anmeldung
$exe = Join-Path $ProgrammOrdner "Instandsetzer.exe"
$action = New-ScheduledTaskAction -Execute $exe
$trigger = New-ScheduledTaskTrigger -AtLogOn
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName "Instandsetzer" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null

# Firewall: nur im privaten Netz (Werkstatt-WLAN)
if (-not (Get-NetFirewallRule -DisplayName "Instandsetzer" -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -DisplayName "Instandsetzer" -Direction Inbound -Protocol TCP -LocalPort $Port -Profile Private -Action Allow | Out-Null
}

Start-ScheduledTask -TaskName "Instandsetzer"
Start-Sleep 5
Get-Content (Join-Path $DatenOrdner "Daten\ADRESSE.txt")
