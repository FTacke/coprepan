<#
.SYNOPSIS
    Plan, install, inspect or remove the user-owned Windows Task Scheduler entry for the backup of the runtime state that exists
    only on the workstation (scripts/state_backup.py run, decision CPD-0078).

.DESCRIPTION
    One task, COPREPAN_StateBackup, run as the interactive user with RunLevel Limited: daily 13:30, caught up when the machine was
    off (StartWhenAvailable). The copy to the second disk needs no share; the copy to the share is deferred by the script outside
    its allowed times and made by a later run. Target and mirror are derived from the checkout's .env (install from the MAIN
    CO.PRE.PAN checkout): <parent of COPREPAN_BACKUP_ROOT>\state_backup and <COPREPAN_PRESERVATION_ROOT>\state_backup.

.PARAMETER Install    Register the task (idempotent).
.PARAMETER Uninstall  Remove the task.
.PARAMETER Status     Print state, last result and next run (the default).
.PARAMETER Plan       Print what -Install would register; registers nothing.
.PARAMETER Pythonw    The windowless interpreter to run (required for -Plan and -Install).
#>
[CmdletBinding()]
param(
    [switch]$Install,
    [switch]$Uninstall,
    [switch]$Status,
    [switch]$Plan,
    [string]$Pythonw
)

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Script = Join-Path $RepoRoot 'scripts\state_backup.py'
$TaskName = 'COPREPAN_StateBackup'

function Read-DotEnv {
    $file = Join-Path $RepoRoot '.env'
    if (-not (Test-Path -LiteralPath $file)) { throw "no .env in ${RepoRoot}: install from the main CO.PRE.PAN checkout" }
    $values = @{}
    foreach ($line in [System.IO.File]::ReadAllLines($file)) {
        $t = $line.Trim()
        if ($t -eq '' -or $t.StartsWith('#') -or -not $t.Contains('=')) { continue }
        $i = $t.IndexOf('=')
        $values[$t.Substring(0, $i).Trim()] = $t.Substring($i + 1).Trim().Trim('"').Trim("'")
    }
    return $values
}

if ($Plan -or $Install) {
    if (-not $Pythonw -or -not (Test-Path -LiteralPath $Pythonw)) { throw "give -Pythonw, the windowless interpreter (never a default guess)" }
    $values = Read-DotEnv
    foreach ($name in 'COPREPAN_WORKSPACE_ROOT', 'COPREPAN_BACKUP_ROOT', 'COPREPAN_PRESERVATION_ROOT') {
        if (-not $values[$name]) { throw "$name is unset in ${RepoRoot}\.env: refused" }
    }
    $target = Join-Path (Split-Path -Parent $values['COPREPAN_BACKUP_ROOT']) 'state_backup'
    $mirror = Join-Path $values['COPREPAN_PRESERVATION_ROOT'] 'state_backup'
    $arguments = '"' + $Script + '" --log "' + (Join-Path $target 'runs.log') + '" run --runtime "' + $values['COPREPAN_WORKSPACE_ROOT'] +
        '" --target "' + $target + '" --mirror "' + $mirror + '"'
    if ($Plan) {
        Write-Host "$TaskName [daily 13:30; StartWhenAvailable, IgnoreNew, limit 12 h]: $Pythonw $arguments"
    }
    else {
        $action = New-ScheduledTaskAction -Execute $Pythonw -Argument $arguments -WorkingDirectory $RepoRoot
        $trigger = New-ScheduledTaskTrigger -Daily -At '13:30'
        $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 12) `
            -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
        $principal = New-ScheduledTaskPrincipal -UserId $env:UserName -LogonType Interactive -RunLevel Limited
        Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
            -Description 'CO.PRE.PAN backup of the workstation-only state; see scripts/install_state_backup_task.ps1' -Force | Out-Null
        Write-Host "registered $TaskName"
    }
}
if ($Uninstall) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "removed $TaskName"
}
if ($Status -or -not ($Install -or $Uninstall -or $Plan)) {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if (-not $task) { Write-Host "$TaskName is not installed" }
    else {
        $info = Get-ScheduledTaskInfo -TaskName $TaskName
        Write-Host "$TaskName state=$($task.State) last_run=$($info.LastRunTime) last_result=$($info.LastTaskResult) next_run=$($info.NextRunTime)"
    }
}
