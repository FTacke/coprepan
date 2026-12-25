<#
.SYNOPSIS
    Plan, install, inspect or remove the user-owned Windows Task Scheduler entry for the weekly complete integrity check of the
    CO.PRE.PAN runtime workspace (scripts/integrity_check.py, decision CPD-0077). WRITTEN, NEVER RUN BY ITS AUTHOR: registering it is
    the operator's act. This script does nothing unless -Install or -Uninstall is given.

.DESCRIPTION
    One task, COPREPAN_WorkspaceIntegrity, run as the interactive user with RunLevel Limited (no elevation): pythonw.exe
    scripts\integrity_check.py complete --if-due.

    Weekly check, daily trigger. The slot is Saturday 10:00 local time; the task is triggered every day at 10:00 and the script does
    nothing unless no complete check has started since the last slot. So:
      - computer off or user not logged on at the slot: StartWhenAvailable starts it when the machine is back; if that start is
        lost too, the next day's trigger does it;
      - computer busy (under 8 GiB free commit, PAUSE_IO, a quiet window of the resource policy, another check running): the run is
        deferred, noted in <RUNTIME>\checks\integrity\runs.log, and tried again the next day;
      - interrupted (shutdown, task stopped, crash): no receipt is written; the next trigger carries on from what was already
        verified (within 72 hours, else it starts again);
      - never run at all: `integrity_check.py status`, `intake_operator.py status`, `storage_contract.py status` and each intake
        report say the complete check is missing or old. Nothing is held by that.

    Paths come from the checkout's .env (install from the MAIN CO.PRE.PAN checkout, which holds it): COPREPAN_WORKSPACE_ROOT must be
    set and reachable. The check reads the local workspace only; it needs no share and no network. No secret is placed in the task.

.PARAMETER Install    Register the task (idempotent: replaces a task of the same name).
.PARAMETER Uninstall  Remove the task.
.PARAMETER Status     Print state, last result and next run of the task (the default).
.PARAMETER Plan       Print the executable, arguments and trigger that -Install would register; registers nothing.
.PARAMETER Pythonw    The windowless interpreter to run (default: <checkout>\.venv\Scripts\pythonw.exe; refused if it does not exist).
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
$Script = Join-Path $RepoRoot 'scripts\integrity_check.py'
$TaskName = 'COPREPAN_WorkspaceIntegrity'

function Read-DotEnv {
    $file = Join-Path $RepoRoot '.env'
    if (-not (Test-Path -LiteralPath $file)) { throw "no .env in ${RepoRoot}: install from the main CO.PRE.PAN checkout (it holds the storage roots)" }
    $values = @{}
    foreach ($line in [System.IO.File]::ReadAllLines($file)) {
        $t = $line.Trim()
        if ($t -eq '' -or $t.StartsWith('#') -or -not $t.Contains('=')) { continue }
        $i = $t.IndexOf('=')
        $values[$t.Substring(0, $i).Trim()] = $t.Substring($i + 1).Trim().Trim('"').Trim("'")
    }
    return $values
}

function Get-Interpreter {
    $candidate = $Pythonw
    if (-not $candidate) { $candidate = Join-Path $RepoRoot '.venv\Scripts\pythonw.exe' }
    if (-not (Test-Path -LiteralPath $candidate)) { throw "the windowless interpreter is missing ($candidate): give -Pythonw (never a default guess)" }
    return $candidate
}

function Test-Runtime {
    $envValues = Read-DotEnv
    $value = $envValues['COPREPAN_WORKSPACE_ROOT']
    if (-not $value) { throw "COPREPAN_WORKSPACE_ROOT is unset in ${RepoRoot}\.env: refused (an unset root is never a default)" }
    if (-not (Test-Path -LiteralPath $value -PathType Container)) { throw "COPREPAN_WORKSPACE_ROOT ($value) is unreachable: refused" }
    return $value
}

if ($Plan -or $Install) {
    $exe = Get-Interpreter
    $runtime = Test-Runtime
    $arguments = '"' + $Script + '" complete --if-due'
    if ($Plan) {
        Write-Host "$TaskName [daily 10:00, runs when the weekly slot (Saturday 10:00) is open; StartWhenAvailable, IgnoreNew, limit 12 h]: $exe $arguments"
        Write-Host "log: $runtime\checks\integrity\runs.log"
    }
    else {
        $action = New-ScheduledTaskAction -Execute $exe -Argument $arguments -WorkingDirectory $RepoRoot
        $trigger = New-ScheduledTaskTrigger -Daily -At '10:00'
        $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 12) `
            -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
        $principal = New-ScheduledTaskPrincipal -UserId $env:UserName -LogonType Interactive -RunLevel Limited
        Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
            -Description 'CO.PRE.PAN weekly complete integrity check; see scripts/install_integrity_task.ps1' -Force | Out-Null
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
