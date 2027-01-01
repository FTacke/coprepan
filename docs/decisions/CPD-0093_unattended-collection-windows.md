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
A second sentence permits one repetition of a failed start (amendment of 2027-01-01, below).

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
- A slot is started once. After an arming there is **no second attempt**, whatever failed -- except the one repetition of
  the amendment of 2027-01-01, where the release permits it; a start refused before arming is repeated with the same record.
  Two failed starts in a row stop everything until `resume --reason`.
- No second window for a slot: plan, record, baseline and state directory are written once.

### 5. Slot states

`UPCOMING`, `OPEN`, `WAITING` (with the reason), `WRITTEN`, `STARTING`, `RUNNING`, `CLOSING`, `DONE`, `FAILED_START`,
`ENDED_EARLY`, `MISSED` (under 12 hours left with nothing armed, or a written window that would end more than 4 hours late),
`UNREADABLE`, and since 2027-01-01 `REPEATABLE`. They are derived from git, the intake states and the record of the
scheduler's own launches.

| After a first start that armed | State of the slot |
|---|---|
| its process is alive | `STARTING` |
| the repetition is permitted and proven (amendment below), and the slot has the time for it | `REPEATABLE`: due at a tick |
| the same, but the repetition cannot be launched now (a precondition, a refusal before arming) | `WAITING`, with the reason |
| otherwise: not permitted, not proven, no time left, or the repetition failed too | `FAILED_START` (never `MISSED`) |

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
| `slots` | `[{intake_id, start, end, state, reason, attempts, repetition}]`, local times with offset; `attempts` counts the starts that armed; `repetition` says that one is due or was used and why the first start stopped, or why there is none (`null`: nothing to say) |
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
window of up to 72 hours of listings; a granted number of second attempts would be the operator's decision. *(Decided on
2027-01-01: one, see the amendment. A suite that fails twice still costs the window.)*

## Not decided here

The content of the release; the quota steering and its plan block; the exact cut of a quarter at selection; the Observatory
block; replacement windows; ~~a second attempt after a failed start~~ (decided, amendment of 2027-01-01).

## Amendment 2027-01-01: one repetition of a start that made no publisher request

**Decided by** the project lead's order of 2027-01-01 releasing 2027-Q1 („Technisch sinnvolle automatische Wiederholungen
ermöglichen."), written into `config/intake/releases/2027-Q1.json` as one of its conditions. **Permission**, word for word
(`intake_schedule.REPEAT_CONDITION`):

> a start of the scheduled task that stopped before any publisher request may be repeated once for the same slot

Without that sentence in the release **and** in the window record written under it, nothing changes. With it, the record's
first condition names the one exception.

**What proves that no publisher was asked.** Only the controller of an intake asks a publisher; its tick reads the intake's
state, and `intake_operator.command_start` writes that state after the arming, the test suite, the baseline and the
preflight. A slot is repeated only when all of this holds:

| Proof | From |
|---|---|
| no state directory of the intake, and no scheduled task of it | runtime workspace, task scheduler |
| no baseline frozen for it, in the tree or in the history (stricter than needed; the start would refuse a second one of the same day) | checkout, git |
| exactly one arming commit of the intake, and it is the one of the scheduler's own launch; one arming recorded by it | git, `start_<intake_id>.json` |
| that launch returned with a failure other than "not disarmed cleanly"; or it did not return, the scheduler disarmed it (section 4) and the process is gone | `start_<intake_id>.json` |
| at the launch: the tree clean, `HEAD` = `origin/main`, the switch `disabled` in the file, in `HEAD` and on `origin/main`; with every other precondition of section 3 | git |

What cannot be read or proven means no repetition. Consequently a start that failed **after** its baseline was frozen (push,
preflight, task registration) is not repeated; nor is a repetition that ended without returning.

**Rules.** The repetition uses the same write-once plan and record; `intake_operator.py` is unchanged, and none of its
gates refuses them after a stop before the baseline. It is launched at a later tick, not in the tick that saw the failure
(after a power cut: in the tick that disarmed). It keeps to the slot: at least `minimum_hours` left and the written window
ending at most `maximum_overrun_hours` after the slot's end. A refusal before arming does not use it up, as before. A slot
is armed at most twice.

**Two failed slots.** A slot counts **once**, whether it failed once or twice, and from its **first** failure: also while
its repetition is due or waiting. So the stop rule is as strict as before -- after a failed slot, the first failure of the
next one stops everything, its repetition included, until `resume`; a repetition that runs ends the run of failures. A
`resume` given after a slot's first failure does not answer its second one (`<intake_id>#2`).

**Unproven:** a real repetition; a real start from a scheduled task (below); a real power cut. The proof rests on the order
of `command_start` and on the test suite making no publisher request (the socket guard of `tests/conftest.py`); a change of
that order has to revisit this list.

## Unproven

A real registration; a start from a scheduled task, including the full test suite there; a real power cut; behaviour across
a logoff. The first unattended start is planned for 08.01.2027 with window 1 started by a session before it.
