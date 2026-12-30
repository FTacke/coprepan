# CPD-0090 — A release of the collection for one quarter; each window stays inside it

| Field | Value |
|---|---|
| Date | 2026-12-30 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged; it releases nothing until the operator's release record exists |
| Decided by | the operator's order of 30.12.2026, section 2 |
| Kind | new mechanism |
| Scope | `coprepan.quarter_release`, `scripts/intake_operator.py start` |
| Does not change | the check of a record that names no release; any request ceiling; the gates of a start; canaries, source qualification and backups |
| Evidence | `tests/test_quarter_release.py`, `tests/test_intake_operator.py` |

## Context

An intake authorisation covers one intake: one plan, one start. A collection that runs window after window would need the
operator's written release every few days. The operator asked for a release for the quarter, so that not every window has to be
released again.

## Decision

- A **quarter release** is a record of `coprepan-quarter-release/v1` under `config/intake/releases/`, written once. It states the
  quarter, the days it is valid, the outlets, the policy versions, the ceilings of one window, the number of windows and the
  ceiling of requests for the quarter, with the operator's order as its source.
- Each window keeps its **own write-once record** and plan. The record names the release by path and SHA-256 in
  `source.quarter_release`. Its issuer is the issuer of the release; who may write such records is stated in the release.
- `intake_operator.py start` refuses a window that leaves the release: another issuer, a day outside it, a window reaching past
  its end, another policy version, an outlet it does not name, a ceiling above its ceiling or left out, an intake named twice,
  more windows than released, or ceilings that together pass the quarter's ceiling.
- Counted against the quarter are the **ceilings** of the records that name the release, not the requests used. This needs no
  runtime state, and a crashed or repeated window cannot pass it. A record that was written and never started counts too.
- All other gates of a start stay: a clean tree at `origin/main`, the test suite on the arming commit, a fresh scientific stock
  of the running quarter, a clean workspace, the access holds.
- The release starts nothing and arms nothing.
- **Revocation:** a second commit touching the release file (a change or its removal) makes every later start under it fail. A
  window that already runs is ended with `intake_operator.py stop`.

## Alternatives considered

- **One authorisation that covers several starts:** it would have to name plans that do not exist yet, or bind no plan at all.
- **Counting the requests actually used:** depends on runtime state that the gate of a start does not hold, and a lost or damaged
  state would open the ceiling.
- **A scheduler that starts windows by itself:** not asked for. The sessions still plan, check and start each window.

## Consequences

The operator decides once per quarter on outlets and budgets. Unused budget of a window is not returned to the quarter; a plan
that needs more windows states lower ceilings per window. An outlet qualified after the release is not covered by it and needs a
new release or a record of its own.

## Not decided here

The content of any release: outlets, ceilings, number of windows and validity. Whether a later quarter gets one.
