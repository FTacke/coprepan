<#
.SYNOPSIS
    Plan, install, inspect or remove the user-owned Windows Task Scheduler entry that keeps the CO.PRE.PAN preservation worker alive
    (scripts/preservation_worker_supervisor.py supervise). WRITTEN, NEVER RUN BY ITS AUTHOR: registering it is the operator's act (D-W5
    of docs/intake/preservation_async_design_2026-12-19.md). This script does nothing unless -Install or -Uninstall is given.

.DESCRIPTION
    One task, COPREPAN_PreservationWorker, run as the interactive user with RunLevel Limited (no elevation): pythonw.exe
    scripts\preservation_worker_supervisor.py supervise. The supervisor starts one worker child, starts it again after a crash with a
    bounded backoff (10 s doubling to 300 s, at most 8 falls in a row), refuses a second instance, and ends when the STOP file appears.
    The worker never writes the ledger, never contacts a publisher, and holds at every gate the controller's inline path honoured
    (the share's back-off, CO.RA.PAN's observation and quiet windows, PAUSE_IO, the RUNTIME free-space floor).

    Trigger: at logon of the user (no time trigger on purpose: a clean `preservation_worker_supervisor.py stop` ends the supervisor and
    removes its STOP file, and a repeating trigger would start a worker again behind the operator's disarm). MultipleInstances
    IgnoreNew, no execution time limit, restart on failure at most 3 times a minute apart (a start that is refused as "already
    running" exits 3 and is therefore tried again at most three times, then left).

    CPD-0068 (local-first): the running intake's own scheduled tick now ENSURES the worker (`preservation_worker_supervisor.py ensure
    --intake <id>`, every few minutes: it starts the supervisor iff no worker is alive and no operator STOP stands, and never clears a
    STOP). So after a reboot an intake that is still running brings the worker back by itself, and this at-logon task is NOT needed for
    that. It stays useful in exactly one case: no intake is running (finished or disarmed) but preservation work is left -- inbox or
    receipts not empty, pending spool records, or packs still PRESERVATION_PENDING after a share outage -- so that nothing is left
    waiting for the next intake to start. A STOP file left from before the reboot keeps the worker down in both paths (the existing
    stale-STOP rule; `start --clear-stale-stop` is the operator's). This file was only edited, never run, and registers nothing.

    Paths come from the checkout's .env (install from the MAIN CO.PRE.PAN checkout, which holds it): the RUNTIME role
    COPREPAN_WORKSPACE_ROOT must be set and reachable (refused otherwise: an unset root is never a default). The worker's log lies under
    <RUNTIME>\work\preservation_worker\supervisor\supervisor.log. No secret is placed in the task.

    The arm and disarm order is in the supervisor's docstring: readiness pre-arm, supervisor start, only then the intake; at the end the
    controller drains and finalizes, then `stop --intake ID --require-drained`, then readiness post-disarm. `-Plan` prints what -Install
    would register and registers nothing; `-Status` (the default) reads the task and registers nothing.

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
$Script = Join-Path $RepoRoot 'scripts\preservation_worker_supervisor.py'
$TaskName = 'COPREPAN_PreservationWorker'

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
    $arguments = '"' + $Script + '" supervise'
    if ($Plan) {
        Write-Host "$TaskName [at logon of $env:UserName, no time limit, MultipleInstances IgnoreNew, restart on failure 3 x 1 min]: $exe $arguments"
        Write-Host "log: $runtime\work\preservation_worker\supervisor\supervisor.log"
    }
    else {
        $action = New-ScheduledTaskAction -Execute $exe -Argument $arguments -WorkingDirectory $RepoRoot
        $trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:UserName
        $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
            -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
        $principal = New-ScheduledTaskPrincipal -UserId $env:UserName -LogonType Interactive -RunLevel Limited
        Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
            -Description 'CO.PRE.PAN preservation worker supervisor; see scripts/install_preservation_worker_task.ps1' -Force | Out-Null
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
