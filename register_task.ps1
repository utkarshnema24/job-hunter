# Registers the daily JobHunter task without using the Create Basic Task wizard.
# Run this in PowerShell:  powershell -ExecutionPolicy Bypass -File .\register_task.ps1

$ErrorActionPreference = "Stop"

$dir    = "C:\Users\utkar\Documents\Claude project\Job_Hunting"
$bat    = Join-Path $dir "run_daily.bat"
$taskName = "JobHunter Daily"

if (-not (Test-Path $bat)) {
    Write-Error "Could not find $bat"
}

# Remove an existing task with the same name (ignore error if none)
try { Unregister-ScheduledTask -TaskName $taskName -Confirm:$false } catch {}

$action  = New-ScheduledTaskAction -Execute $bat -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -Daily -At 8:00AM
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -DontStopIfGoingOnBatteries `
    -AllowStartIfOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 60)

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "Runs JobHunter AI every morning and writes the digest to the digests folder."

Write-Host ""
Write-Host "Task '$taskName' registered successfully." -ForegroundColor Green
Write-Host "Schedule: every day at 8:00 AM"
Write-Host ""
Write-Host "Test it now with:  Start-ScheduledTask -TaskName '$taskName'"
Write-Host "Check results in:  $dir\logs\run.log"
