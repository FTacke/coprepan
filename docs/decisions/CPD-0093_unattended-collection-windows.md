# CPD-0093 — Unattended operation: a scheduled task writes and starts the windows of a quarter

| Field | Value |
|---|---|
| Date | 2026-12-30 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged and the task is registered; it writes and starts nothing before the operator's quarter release exists and carries the sentence of section 1 |
| Decided by | the operator's order of 30.12.2026 ("a sustainable automated collection architecture") |
| Kind | new mechanism |
| Scope | `coprepan.intake_schedule`, `scripts/intake_scheduler.py`, `scripts/derive_intake_plan.py --collection-set`, `config/intake/schedules/`, `config/intake/collection/` |
| Builds on / amends / supersedes | amends CPD-0090: a scheduler, set aside there as "not asked for", now exists and is who writes window records where the release says so |
| Does not change | `scripts/intake_operator.py` (no line of it); every gate of a start; the check of a window against its release; request ceilings; canaries, qualification, backups, releases |
| Evidence | `tests/test_intake_scheduler.py` (offline; nothing registered, started or requested) |

## Context

Under CPD-0090 a session had to plan, check and start each window. A quarter has about 25 windows.

## Decision

### 1. What the release has to say

The scheduler writes a window only under a quarter release that is committed once, named by the schedule with its SHA-256,
valid on the day, for the schedule's quarter, and that carries among its `conditions`, word for word:

> window records may be written and their windows started unattended by the scheduled task coprepan-intake-scheduler (CPD-0093)

Its `outlets` bound the plan, its `limits.per_window` bound each window, its `windows_max` and `total_requests_quarter` the
quarter (ceilings count, CPD-0090). The record states as ceilings what its own plan states, not the release's maxima.

### 2. Schedule and collection set

- `config/intake/schedules/<quarter>.json` (`coprepan-intake-schedule/v1`): time zone, the release `{record, sha256}` (`null`
  until issued: no window), the collection set, a weekly pattern, dated exceptions, `minimum_hours` 12,
  `maximum_overrun_hours` 4, and the window's budget. A slot's intake id is its local start (`q1-20270108T0800`); its end is
  the start plus the hours in elapsed time, so a change of the clocks does not move it.
- `config/intake/collection/<quarter>.json` (`coprepan-collection-set/v1`): base plan, dropped outlets with reasons, added
  outlets with their evaluations, admission date and basis, budget, poll intervals, item allowances, and optionally a
  `quota` object that replaces the derived quota block (CPD-0092). **An outlet enters the next window when it is in this file and in the
  release.** Held or disabled outlets and channels, and outlets the release does not name, are left out and listed in the
  plan; nothing is added for that reason.

### 3. A tick

Every 15 minutes and at logon. For the running slot: preconditions (release; on `main`; clean tree; `HEAD` = `origin/main`;
switch `disabled`; no unfinished intake that blocks; a fresh stock; the workspace above its disk floor; not two failed
starts in a row), then plan and record derived and checked in memory by the start's own functions, written, committed with
exactly those two paths and the trailer `Scheduler: coprepan-intake-scheduler`, pushed, and
`intake_operator.py start --authorization <record>` run as a child process with its output in the runtime workspace. A late
start shortens the window; the slot's end stays. Between slots it checks the next slot and publishes whether it is ready.

### 4. Safety rules

- It disarms only an arming that is proven to be its own: the last commit of the policy is "Arm the intake <one of its
  slots>", it sits on the `HEAD` the scheduler's own launch recorded, that process is gone, the file is as committed, no
  intake state exists and no other intake runs. It touches no other switch.
- It commits only the two files of a window, whose bytes it records before writing them (an interrupted write is finished
  with exactly those bytes), and pushes only while every unpushed commit is such a commit. It never pulls, merges, resets,
  stashes or forces.
- A slot is started once. After an arming there is **no second attempt**, whatever failed; a start refused before arming is
  repeated with the same record. Two failed starts in a row stop everything until `resume --reason`.
- No second window for a slot: plan, record, baseline and state directory are written once.

### 5. Slot states

`UPCOMING`, `OPEN`, `WAITING` (with the reason), `WRITTEN`, `STARTING`, `RUNNING`, `CLOSING`, `DONE`, `FAILED_START`,
`ENDED_EARLY`, `MISSED` (under 12 hours left with nothing armed, or a written window that would end more than 4 hours late),
`UNREADABLE`. They are derived from git, the intake states and the record of the scheduler's own launches.

### 6. The status file

`<RUNTIME>/scheduler/status.json` (`coprepan-scheduler-status/v1`), rewritten by every tick; a view for people and for a later
Observatory block, never the authority.

| Field | Content |
|---|---|
| `schema`, `written_at`, `quarter` | |
| `schedule` | `{path, sha256}` |
| `scheduler` | `{last_tick_at, stale_after_minutes: 45, needs_a_person, reason}` |
| `release` | `{release_id, valid_until}` or `null` |
| `current_slot` | the slot row of the running slot or `null` |
| `next_slot` | `{intake_id, start, end, ready: true\|false\|null, reason}` or `null` |
| `slots` | `[{intake_id, start, end, state, reason}]`, local times with offset |
| `windows` | `{used, released}`: records naming the release, `windows_max` |
| `requests` | `{authorised, released}`: their `total_requests` ceilings, `total_requests_quarter` |

A consumer treats `last_tick_at` older than 45 minutes as "the scheduler is not running". There is no alarm: somebody has to
look. Beside it: `journal.jsonl`, `scheduler.log`, `start_<intake_id>.json` and `.log`, `pending_write.json`, `resume.json`.
Nothing there is removed (the state backup reports a vanished file).

### 7. Commands, from the primary checkout

`python scripts/intake_scheduler.py check | status | tick | resume --reason "…" | register-task | remove-task`
(`--schedule` defaults to `config/intake/schedules/2027-Q1.json`). `register-task` takes the interpreter it is run with.

### 8. Rule for sessions while the task is registered

Code and configuration are merged into `main` **between** windows, after `status`; the last state is pushed before a slot
begins. A change of registry, policy, identity, schedule policy or candidate rules ends a running window at its next
request; other code blocks it when its controller next restarts. Uncommitted or unpushed work in the primary checkout makes
a slot wait.

## Alternatives considered

- **One long intake per quarter:** one authorisation, one deadline, no release boundary and no daily code base to pin.
- **A second start path inside the scheduler:** the gates would exist twice.
- **A separate clone for unattended runs:** decouples windows from merges, but the one switch, the disarming on
  `origin/main` and the other tasks assume one checkout. Reconsider later.
- **Disarming whenever the switch is found enabled with nothing running:** a canary and a session's own start look like that.

## Consequences

The operator releases once. A slot can be lost: computer off or logged off (the task is interactive), a dirty or unpushed
checkout, a failed test suite. Each is visible in the status file only. Without a second attempt one flaky test costs a
window of up to 72 hours of listings; a granted number of second attempts would be the operator's decision.

## Not decided here

The content of the release; the quota steering and its plan block; the exact cut of a quarter at selection; the Observatory
block; replacement windows; a second attempt after a failed start.

## Unproven

A real registration; a start from a scheduled task, including the full test suite there; a real power cut; behaviour across
a logoff. The first unattended start is planned for 08.01.2027 with window 1 started by a session before it.
