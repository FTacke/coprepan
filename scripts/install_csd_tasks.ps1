<#
.SYNOPSIS
    Install, inspect, plan or remove the user-owned Windows Task Scheduler entries of the CO.PRE.PAN Canonical Scientific
    Dataset (CSD) press (scripts/csd_press.py). This script never runs by itself; registering is the operator's act (D1).

.DESCRIPTION
    Six tasks, each running `pythonw.exe scripts\csd_press.py --log <status>\<task>.log <command> ...` from the CSD
    environment (<parent of the checkout>\envs\corapan_csd_v1, the pinned pyarrow/duckdb; refused if missing), as the
    interactive user with RunLevel Limited (no elevation), MultipleInstances IgnoreNew. No secret is placed in a task.

    Paths come from the checkout's .env (install from the MAIN CO.PRE.PAN checkout, which holds it): the RUNTIME role
    COPREPAN_WORKSPACE_ROOT (store <ws>\csd\store, work index <ws>\csd\index.sqlite, status <ws>\csd\status, ledger
    <ws>\scientific\processing.jsonl; activation decision D2) and the BACKUP role COPREPAN_BACKUP_ROOT. An unset or
    unreachable root is a refusal, never a default.

    The CSD backup root (D7) is given explicitly with -CsdBackupRoot and is refused when it lies inside COPREPAN_BACKUP_ROOT:
    that root is the preservation backup (its BACKUP_ROOT.json states that nothing in it is deleted by a tool, and its
    verification lists everything beyond its baseline), while the daily CSD backup prunes its own older copies. It must be
    reachable and on another volume than the workspace. Where it lies is a storage decision, not this script's.

    Task                   Command                          Trigger (local time, Europe/Berlin)      Limit
    COPREPAN_CSDCycle      cycle --state-after 21:00        every 15 min at :12 :27 :42 :57           2 h
    COPREPAN_CSDCompact    compact-due --index <index>      daily 20:50                               1 h 20 min
    COPREPAN_CSDBackup     backup --to-root <CsdBackupRoot> daily 22:20                               2 h 50 min
                           --lasting
    COPREPAN_CSDPreserve   preserve --backup-root           Mon-Fri 12:00                             none
                           <CsdBackupRoot> --to-root
                           <CsdPreservationRoot> --lasting
    COPREPAN_CSDReconcile  reconcile                        weekly Wednesday 19:50                    1 h
    COPREPAN_CSDLifecycle  lifecycle --keep-last 8          weekly Thursday 19:50                     30 min

    ONE LASTING COPY PER MEDIUM (CPD-0089, order of 30.12.2026): <CsdBackupRoot>\lasting and <CsdPreservationRoot>\lasting are
    supplemented with what is new; an unchanged file is never written again and nothing is removed. Once the lasting copy is
    verified, the command refuses another dated full copy. The dated copies that exist stay until a separate release.
    ONE WORKING STATE A DAY: with --state-after 21:00 the cycles still run every 15 minutes, but ordinary news waits for the state of
    the evening; it is frozen by the first cycle after 21:00 and is in the backup of 22:20. A withdrawal never waits. Before a release
    run the cycle without the option.

    Why these times (registered tasks read on 2026-12-17; config/resource_policy.json; CPD-0033/0035/0060):
    * Session D's processing tick (CoPrepan-ScientificProcessing) starts every 15 min at :04 :19 :34 :49 and processes at
      most one batch of 500 documents (measured 0.65-0.83 s per document, CPD-0060). The cycle starts 8 minutes later
      (:12 :27 :42 :57), "offset from Session D's run" (activation guide section 2), so a batch has usually been appended
      when the cycle reads the ledger; an incomplete last line simply waits for the next cycle. :12 also stays clear of
      CO.RA.PAN's CSD tick (:07 :22 :37 :52 in its installer). The cycle runs around the clock: it reads the RUNTIME role
      and writes the CSD store on the same local volume, never the share; Session D stops between documents in the quiet
      windows (CPD-0060), so a cycle there reads no new ledger lines.
    * The jobs that take the store's writer lock (compact-due, backup) and the weekly read-only controls run in the evening:
      outside every quiet window of CO.PRE.PAN's policy (daily 01:15-07:45 CO.RA.PAN backup reconcile, daily 03:15-04:30
      CO.RA.PAN LocalStorageMaintenance, Sunday 02:15-07:00 CO.RA.PAN RepositoryHealth/HistoricBackup), outside the weekday
      maintenance slot and share protection (Mon-Fri from 08:00 COPREPAN_PreservationBackup, CPD-0035; share protection
      Mon-Fri 08:00-11:30 as stated in the activation brief of 2026-12-17)
      and away from CO.RA.PAN's 07:00 wave tasks. Each starts 8 minutes after a cycle slot (:42 -> :50, :12 -> :20) and
      its execution limit ends it before the next job or before the 01:15 night window (backup: 22:20 + 2 h 50 = 01:10).
      Compaction runs before the backup so the day's copy is the compacted store.
    * A writer job that outlasts the 7 minutes to the next cycle slot makes that cycle end BLOCKED_LOCK (a live writer; it
      counts no failure, the next slot proceeds). The backup holds the lock only while copying, not while it verifies.
    * The daily and weekly tasks do NOT start when available after a missed slot: a catch-up after a boot could fall into a
      quiet window. A missed backup day is visible in <CsdBackupRoot>\backup_log.jsonl; the cycle does start when available.
    * Reconcile and lifecycle are read-only and remove nothing (weekly, weekdays: no CO.PRE.PAN maintenance at the weekend).
    Local-first PRESERVATION (operator decision of 2026-12-17, both corpora): the protection copy is built ONCE, locally, by
    COPREPAN_CSDBackup (22:20, verified, BACKUP_VERIFIED.json); COPREPAN_CSDPreserve then transfers THAT verified copy to
    PRESERVATION (its own COPY_ID and evidence, verified by itself; PRESERVE_VERIFIED.json) instead of
    building a second copy from the working store. Until it has run, the verified copy is a PENDING PROTECTION JOB (D: only):
    full protection exists only when both copies are verified (`csd_press.py preserve-status` shows it; a backlog older than
    pending.max_age_hours = 72 h of config/resource_policy.json is a warning).
    * Why Mon-Fri 12:00: the backup holds D: from 22:20 to 01:10 at the latest and the night windows run 01:15-07:45 (daily),
      03:15-04:30 and Sunday 02:15-07:00, so a night slot would either overlap the backup or fall into a window; 07:45-08:00 is
      too short to transfer anything; Mon-Fri 08:00-11:30 is the share protection window (COPREPAN_PreservationBackup from 08:00,
      its 90-minute budget). 12:00 is the first slot after it, 30 minutes of margin, outside every quiet window, and the
      calendar of CPD-0035 (no CO.PRE.PAN share maintenance at the weekend, when CO.RA.PAN processes its large holdings) is
      honoured by the trigger itself: a Friday-night copy is preserved on Monday (about 62 h, inside the 72 h bound).
    * The command re-checks the windows, the pause file, CO.RA.PAN's share state (COPREPAN_SIBLING_PRESERVATION_STATE) and the
      share gate before it touches the share and between files, paces the transfer to the policy's backup byte rate (2 MiB/s)
      and stops at the policy's minutes (90; 30 while the share is slow but usable). A hold ends the run with exit 3; what has
      arrived stays, the next run carries on, and the pending job stands until then.
    * Limit 2 h 30 min: the copy phase is capped at 90 minutes by the policy (about 0.7 GB at 2 MiB/s is about 6 minutes), the
      verification reads the new copy once from the share (about 0.7 GB at 6-10 MB/s is a few minutes; allowed up to an hour),
      retention removes at most one older copy. Not measured on the productive share yet.
    The durations are NOT measured on the productive store yet: the limits are scenario assumptions to revisit after the
    first week of csd_cycle_log.jsonl and backup_log.jsonl.

    Exit codes of the commands (Last Result): 0 OK; 1 FAILED / VERIFY_FAILED / COPY_FAILED; 3 blocked (a person may act);
    2 a usage error.

.PARAMETER Install    Register all six tasks (idempotent: replaces tasks of the same names).
.PARAMETER Uninstall  Remove all six tasks.
.PARAMETER Status     Print state, last result and next run of each task (the default).
.PARAMETER Plan       Print what -Install would register (executable, arguments, trigger); registers nothing.
.PARAMETER CsdBackupRoot  With -Install or -Plan: the existing directory that receives the dated CSD copies (D7).
.PARAMETER CsdPreservationRoot  With -Install or -Plan: the directory on PRESERVATION that receives the preserved CSD copies.
    It must lie under COPREPAN_PRESERVATION_ROOT (refused otherwise, and refused inside COPREPAN_BACKUP_ROOT or on the volume of
    the CSD backup root); default <COPREPAN_PRESERVATION_ROOT>\csd (CPD-0014: the share is the interim primary PRESERVATION).
    Only its parent has to exist; the first run creates it.
#>
[CmdletBinding()]
param(
    [switch]$Install,
    [switch]$Uninstall,
    [switch]$Status,
    [switch]$Plan,
    [string]$CsdBackupRoot,
    [string]$CsdPreservationRoot
)

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Script = Join-Path $RepoRoot 'scripts\csd_press.py'
$Names = @('COPREPAN_CSDCycle', 'COPREPAN_CSDCompact', 'COPREPAN_CSDBackup', 'COPREPAN_CSDPreserve', 'COPREPAN_CSDReconcile', 'COPREPAN_CSDLifecycle')
$CycleOffsetMinutes = 12          # :12 :27 :42 :57 -- 8 minutes after Session D's tick (:04 :19 :34 :49)

function Get-CsdPythonW {
    $pythonw = Join-Path (Split-Path -Parent $RepoRoot) 'envs\corapan_csd_v1\Scripts\pythonw.exe'
    if (-not (Test-Path -LiteralPath $pythonw)) { throw "the CSD environment is missing ($pythonw): build it first" }
    return $pythonw
}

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

function Get-Root([hashtable]$envValues, [string]$name) {
    $value = $envValues[$name]
    if (-not $value) { throw "$name is unset in ${RepoRoot}\.env: refused (an unset root is never a default)" }
    if (-not (Test-Path -LiteralPath $value -PathType Container)) { throw "$name ($value) is unreachable: refused" }
    return $value
}

function Get-TaskPlan {
    $envValues = Read-DotEnv
    $ws = Get-Root $envValues 'COPREPAN_WORKSPACE_ROOT'
    $backupRoot = Get-Root $envValues 'COPREPAN_BACKUP_ROOT'
    if (-not $CsdBackupRoot) { throw "-CsdBackupRoot is required: the directory of the daily CSD copies (a storage decision; never a default)" }
    if (-not (Test-Path -LiteralPath $CsdBackupRoot -PathType Container)) { throw "-CsdBackupRoot ($CsdBackupRoot) is unreachable: refused" }
    $toRoot = (Resolve-Path -LiteralPath $CsdBackupRoot).ProviderPath.TrimEnd('\')
    $preservationBackup = (Resolve-Path -LiteralPath $backupRoot).ProviderPath.TrimEnd('\')
    if ($toRoot -eq $preservationBackup -or $toRoot.StartsWith($preservationBackup + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "-CsdBackupRoot ($toRoot) lies inside COPREPAN_BACKUP_ROOT, the preservation backup in which nothing is deleted by a tool: refused"
    }
    if ([IO.Path]::GetPathRoot($toRoot) -eq [IO.Path]::GetPathRoot((Resolve-Path -LiteralPath $ws).ProviderPath)) {
        throw "-CsdBackupRoot ($toRoot) is on the workspace's volume: a copy there is no backup; refused"
    }
    $preservationRoot = Get-Root $envValues 'COPREPAN_PRESERVATION_ROOT'
    $preservationRootPath = $preservationRoot.TrimEnd('\')              # lexical: a DFS share path is never resolved (WinError 1326)
    if (-not $CsdPreservationRoot) { $CsdPreservationRoot = Join-Path $preservationRootPath 'csd' }
    $toPreserve = $CsdPreservationRoot.TrimEnd('\')
    if (-not $toPreserve.StartsWith($preservationRootPath + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "-CsdPreservationRoot ($toPreserve) does not lie under COPREPAN_PRESERVATION_ROOT ($preservationRootPath): refused"
    }
    if ($toPreserve.StartsWith($backupRoot.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "-CsdPreservationRoot ($toPreserve) lies inside COPREPAN_BACKUP_ROOT, which takes no CSD copies: refused"
    }
    if (-not (Test-Path -LiteralPath (Split-Path -Parent $toPreserve) -PathType Container)) {
        throw "the parent of -CsdPreservationRoot ($toPreserve) is unreachable: refused"
    }
    if ($toRoot.StartsWith($preservationRootPath + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "-CsdBackupRoot ($toRoot) lies under COPREPAN_PRESERVATION_ROOT: the BACKUP copy is local, not on the share: refused"
    }
    if ([IO.Path]::GetPathRoot($toRoot) -eq [IO.Path]::GetPathRoot($toPreserve)) {
        throw "-CsdPreservationRoot ($toPreserve) is on the volume of the CSD backup root: that is no second copy; refused"
    }
    $store = Join-Path $ws 'csd\store'
    $index = Join-Path $ws 'csd\index.sqlite'
    $statusDir = Join-Path $ws 'csd\status'
    $ledger = Join-Path $ws 'scientific\processing.jsonl'
    function Q([string]$p) { return '"' + $p + '"' }
    function Head([string]$task) { return (Q $Script) + ' --log ' + (Q (Join-Path $statusDir ($task + '.log'))) }
    $today = (Get-Date).Date
    return @(
        @{ Name = 'COPREPAN_CSDCycle'; Limit = (New-TimeSpan -Hours 2); CatchUp = $true
           Args = (Head 'COPREPAN_CSDCycle') + " cycle --runtime $(Q $ws) --ledger $(Q $ledger) --store $(Q $store) --index $(Q $index) --status-dir $(Q $statusDir) --state-after 21:00"
           Trigger = (New-ScheduledTaskTrigger -Once -At $today.AddMinutes($CycleOffsetMinutes) -RepetitionInterval (New-TimeSpan -Minutes 15))
           When = "every 15 min from 00:$CycleOffsetMinutes (:12 :27 :42 :57)" },
        @{ Name = 'COPREPAN_CSDCompact'; Limit = (New-TimeSpan -Hours 1 -Minutes 20); CatchUp = $false
           Args = (Head 'COPREPAN_CSDCompact') + " compact-due --store $(Q $store) --index $(Q $index)"
           Trigger = (New-ScheduledTaskTrigger -Daily -At $today.AddHours(20).AddMinutes(50)); When = 'daily 20:50' },
        @{ Name = 'COPREPAN_CSDBackup'; Limit = (New-TimeSpan -Hours 2 -Minutes 50); CatchUp = $false
           Args = (Head 'COPREPAN_CSDBackup') + " backup --store $(Q $store) --to-root $(Q $toRoot) --lasting"
           Trigger = (New-ScheduledTaskTrigger -Daily -At $today.AddHours(22).AddMinutes(20)); When = 'daily 22:20' },
        @{ Name = 'COPREPAN_CSDPreserve'; Limit = (New-TimeSpan); CatchUp = $true     # no time limit: a copy is finished, or carried on (CPD-0070)
           Args = (Head 'COPREPAN_CSDPreserve') + " preserve --backup-root $(Q $toRoot) --to-root $(Q $toPreserve) --lasting"
           Trigger = (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At $today.AddHours(12)); When = 'Mon-Fri 12:00' },
        @{ Name = 'COPREPAN_CSDReconcile'; Limit = (New-TimeSpan -Hours 1); CatchUp = $false
           Args = (Head 'COPREPAN_CSDReconcile') + " reconcile --ledger $(Q $ledger) --store $(Q $store) --index $(Q $index)"
           Trigger = (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Wednesday -At $today.AddHours(19).AddMinutes(50)); When = 'weekly Wednesday 19:50' },
        @{ Name = 'COPREPAN_CSDLifecycle'; Limit = (New-TimeSpan -Minutes 30); CatchUp = $false
           Args = (Head 'COPREPAN_CSDLifecycle') + " lifecycle --store $(Q $store) --index $(Q $index) --keep-last 8"
           Trigger = (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Thursday -At $today.AddHours(19).AddMinutes(50)); When = 'weekly Thursday 19:50' }
    )
}

if ($Plan -or $Install) {
    $pythonw = Get-CsdPythonW
    $tasks = Get-TaskPlan
    foreach ($t in $tasks) {
        if ($Plan) { Write-Host "$($t.Name) [$($t.When), limit $($t.Limit)]: $pythonw $($t.Args)"; continue }
        $action = New-ScheduledTaskAction -Execute $pythonw -Argument $t.Args -WorkingDirectory $RepoRoot
        $common = @{ MultipleInstances = 'IgnoreNew'; ExecutionTimeLimit = $t.Limit; AllowStartIfOnBatteries = $true; DontStopIfGoingOnBatteries = $true }
        if ($t.CatchUp) { $common.StartWhenAvailable = $true }
        $settings = New-ScheduledTaskSettingsSet @common
        $principal = New-ScheduledTaskPrincipal -UserId $env:UserName -LogonType Interactive -RunLevel Limited
        Register-ScheduledTask -TaskName $t.Name -Action $action -Trigger $t.Trigger -Settings $settings -Principal $principal `
            -Description "CO.PRE.PAN CSD press: $($t.When); see scripts/install_csd_tasks.ps1" -Force | Out-Null
        Write-Host "registered $($t.Name) ($($t.When))"
    }
}
if ($Uninstall) {
    foreach ($n in $Names) {
        Unregister-ScheduledTask -TaskName $n -Confirm:$false -ErrorAction SilentlyContinue
        Write-Host "removed $n"
    }
}
if ($Status -or -not ($Install -or $Uninstall -or $Plan)) {
    foreach ($n in $Names) {
        $task = Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue
        if (-not $task) { Write-Host "$n is not installed"; continue }
        $info = Get-ScheduledTaskInfo -TaskName $n
        Write-Host "$n state=$($task.State) last_run=$($info.LastRunTime) last_result=$($info.LastTaskResult) next_run=$($info.NextRunTime)"
    }
}
