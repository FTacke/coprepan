# Night audit of 30.12.2026: what it means for CO.PRE.PAN, and the gate tool

```text
run_started_at:      2026-12-30T09:15:29+01:00
run_ended_at:        2026-12-30T09:23:50+01:00
timezone:            Europe/Berlin
wall_clock_seconds:  501
```

Both instants are the first and the last clock reading of the run, not its true boundaries.

**Status: `PARTIAL`** — kind: implementation. The gate tool is taken over and was exercised on a synthetic repository. It does **not**
claim a gate run of this repository, and the tool's own test modules were **not run here** (see "Not proven").

`EXTERNAL_API_USAGE = NONE`. Closing states: report **not** published on `main`; changes committed on
`audit/gate-tool-2026-12-30`, on `534d5f5` (`int/year-end-2026-12`); **not** merged; added as a branch to the local repository only,
nothing pushed to a remote host; no worktree was opened (a temporary clone, left in place).

## The night audit's findings for CO.PRE.PAN

The audit is CO.RA.PAN's `docs/agent-runs/2026-12-30_cross-corpus-night-audit.md`. State on this branch:

| Finding | What | State |
|---|---|---|
| C-2 (P1) | CSD backup did not notice a missing state; retention could then drop the last copy | repaired by Session D, `4f4f846` |
| C-3 (P1) | state backup recorded vanished registers as normal removals | repaired, `4f4f846` |
| C-4 (P2) | state backup `verify` checked the present segments against themselves | repaired, `4f4f846` |
| C-5 (P2) | a FULL pack-backup run turned a loss on the primary into a clean baseline | repaired, `4f4f846` |
| d-2 (P2) | UTC-stamped publication times (the finding is about CO.RA.PAN); here two written forms of UTC were not read as such | `2fc3c57`, [CPD-0088](../decisions/CPD-0088_utc-marked-publication-times.md) |
| d-3 (P3) | an impossible date in a channel path stopped plan derivation | repaired, `02dd734` |
| d-4 (P3) | the pin-skip guard of CPD-0084 acted only under `--suite release_gate`; the gate tool starts pytest without it | repaired in this run |
| d-5 (P3) | the stock is asked for by the UTC quarter | described below, not changed |
| gate tool | CO.PRE.PAN had none on `main` or in the year-end branch | taken over in this run |

**d-4.** `tests/conftest.py` now also fails a release-gate module that skips for a missing pin when the gate tool runs it, at every
level. A module skipped **as a whole** ends its own process with "no tests collected" (exit 5), which the old condition
(`exitstatus == 0`) let pass; both cases fail now.

**d-5.** `intake_adaptive.read_stock` and `scripts/intake_operator.require_fresh_stock` ask for the stock of
`quarter.current_quarter(now, None)`, the UTC quarter, while each outlet judges its own local quarter. From 00:00 UTC on 1 January
until midnight in the Americas, a running intake would find no valid stock of the new quarter (backlog paced at 25 %, an escalation on
record, coverage computed without the stock) although its outlets are still in Q4, and a start would be refused. Not changed: any
repair changes which stock an intake reads. The audit found no intake planned across that hour.

## Gate tool

[CPD-0086](../decisions/CPD-0086_test-scope-by-recorded-inputs.md). Tool files are CO.RA.PAN's of 30.12. (D231, report
`2026-12-29_gate-performance-engineering-d231.md`); the adaptation is the policy file, suite names, the variables kept from the tests
and comments. New against the adaptation of 28.12.: the rebuilt selection, evidence reuse for `full`, `structure`, a temporary folder
beside the checkouts, `*.egg-info` no part of a folder listing, removal of read-only files, results stored during a long run.

**Checked (measured, synthetic repository with a toy package, the CSD interpreter, this `conftest.py`):** `plan` runs nothing;
`merge`/`dev` on an unchanged state reuse the evidence; a changed function runs only the module that uses it; a failing test is RED and
stays RED; a new test module with its suite line runs alone; a pin skip in a release-gate module is RED in `merge`, `full` and
`weekly` (with the former `conftest.py`: GREEN); `full` takes over a `weekly` result; `structure` reports; a killed run keeps what had
finished. Static, on this tree: no absolute path, every test module in one suite, decision registry, relative links, the tool's import
check — no problem.

## Not proven

- **No gate run of this repository.** How long it takes, which modules cannot run one process each, which are tied to the whole
  checkout and whether any test fails only there is unknown.
- **`tests/test_gate_v1.py`, `tests/test_gate_structure_v1.py` and the new cases of `tests/test_release_gate_rule.py` were not run
  here:** the permission check of the agent session refused pytest in a clone of this repository.
- In a temporary clone below `worktrees/` (CO.RA.PAN's weekly run) the temporary folder becomes `worktrees/gt`, inside the folder
  family the tracer watches; such results may not be reusable. Read in the code, not run.

## Next

One run, by the session that merges: the three test modules above, then `python scripts/gate_v1.py weekly` as the first real run,
before `merge` is relied on.
