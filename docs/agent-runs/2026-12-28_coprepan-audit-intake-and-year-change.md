# CO.PRE.PAN in the cross-corpus audit of 28.12.2026: intake, year change, tests

Status: PARTIAL

Run report of the session "Cross-Corpus Audit" (main report in CO.RA.PAN:
`docs/agent-runs/2026-12-28_cross-corpus-consistency-reliability-architecture-audit.md`). The repairs CP28-01 to CP28-05 are integrated by
the CO.PRE.PAN operating session after wave in10. Since the review below was written, that session has taken over CP28-03 (merge),
CP28-06, CP28-07, CP28-08, CP28-10 and CP28-12, and reports (28.12.) that the operator accepts the gap named in CP28-09.
Scripts and logs named below lay in the session's scratch folder and are not kept.

Base: CO.PRE.PAN `main` `3ac8001`; Q1 branch `sci/source-qualification-2027q1` `b3c63cd`. Status: repairs are
**implemented and tested only, branch only**. Nothing merged or pushed. No network request to any outlet.

## Where the repairs are

`C:\dev\panhispanic_media_corpora\worktrees\coprepan\audit28` is an **ordinary local clone**, not a linked worktree:
the CO.RA.PAN hook refuses `git worktree add`, and the tool it prescribes serves CO.RA.PAN only (same situation and same
solution as the CO.PRE.PAN run report of 2026-12-25). Push URL of the clone is disabled. To bring the branches over:

    git -C C:/dev/panhispanic_media_corpora/coprepan fetch C:/dev/panhispanic_media_corpora/worktrees/coprepan/audit28 audit/cross-corpus-2026-12-28:audit/cross-corpus-2026-12-28 audit/cross-corpus-2026-12-28-q1:audit/cross-corpus-2026-12-28-q1

- `audit/cross-corpus-2026-12-28` (on `main`): `4efcad7`, `4910336`, `69bb442`
- `audit/cross-corpus-2026-12-28-q1` (on the Q1 branch): `cf4d181`, `0909aa8`

`main` may change only under `docs/` until in10 is finalized (about 30.12.): integrate afterwards.

## Findings

| ID | Sev. | Status | Finding and evidence | Consequence | Repair / proposal, proof |
|---|---|---|---|---|---|
| CP28-01 | medium | branch only, tested | A cycle begun before an outlet's local midnight of a quarter change asks for articles of the new quarter. The run's `quarter_scope.at` is the cycle start (`src/coprepan/intake.py:1121`), `publication-date/1` judges against it, the queue classifies with "now" (`intake_adaptive.py:117`, `intake.py:1497`). Test before the repair: both new-year articles `CONTRADICTORY`, `quarter_in_force 2026-Q4` (controller /4). | Articles of about the first cycle of a quarter are preserved, never counted, never asked again. Occurs only for an intake running over the turn. | `quarter_intake.outlet_queue(scope_at=…)`: after the turn nothing more is asked of that outlet in that run; it stays due. `tests/test_quarter_turn.py` (controllers /4 and /5, Mexico City, Montevideo, Madrid). No rule change. |
| CP28-02 | medium-low | branch only, tested | `code_unchanged` (`scripts/intake_operator.py:198`) read `git diff --name-only` line by line: with `core.quotePath` (default) a docs file with a non-ASCII name is quoted and reads as code; with rename detection a file moved from `src/` into `docs/` reads as docs only. Both reproduced. | A docs-only commit with an accent in a name would set a running intake to `BLOCKED` for good. No tracked non-ASCII name today. | `--no-renames -z`. Two tests in `tests/test_intake_operator.py`. |
| CP28-03 | low | branch only, tested | `scientific_stock.compute` counts pending documents of every quarter as expected words of the current one (`scientific_stock.py:205`). | On 1 January, unprocessed December fetches fill the Q1 country balance and steer the adaptive controller until processed. | Pending leaves out what was fetched before the quarter began anywhere (UTC+14); runs stay accounted. Test in `tests/test_scientific_processing_3.py`. |
| CP28-04 | medium | branch only (Q1), tested | Profile side table: the first record that set a field won (`outlet_profile.py`, `_assigned`), so a corrected registry value "no record assigns" and the export refuses as a whole. `assign_outlet_profiles.py` also refuses to change a set value, so a correction needs a hand-written record in any case. | The first correction of any outlet's metadata blocks the table. | Latest value holds, a restatement keeps its first date (also `outlet_type`). Tracked table byte-identical (sha256 `890d2e9b…`). |
| CP28-05 | low | branch only (Q1), tested | `tests/test_own_material.py::test_the_register_is_required…` fails when the module runs alone (`ModuleNotFoundError: record_own_material_verdict`). | Order-dependent test. | `monkeypatch.syspath_prepend`. |
| CP28-06 | medium | NEW, needs a decision (before the Q1 merge) | Routine records are written under `config/`: `record_own_material_verdict.py` (`config/validation/own_material_verdicts.json`), `export_outlet_profiles.py` (`config/outlet_profiles/`). `code_unchanged` treats every change under `config/` as code (`scripts/intake_operator.py:193-201`). Inferred from the code, not run. | Recording one Chiapas Paralelo verdict during an intake blocks the intake at its next controller start. | Smallest: exempt these two paths, which the controller reads nowhere (a change of the start gate, hence a decision). Not: serialise reviews with intakes. |
| CP28-07 | medium | NEW, needs a decision | Registry channels name fixed periods: `ni_la_prensa` has only two day pages (`/2026/10/13`, `/2026/11/11`), `ni_articulo66` `/2026/`, `cu_cibercuba` `/archivo/2026/…`, `uy_el_telegrafo` `/2026/10/` and `/2026/11/` (in the in10 plan). Script `year_channels.py`; `config/outlet_registry.json` about lines 5168-5190, 11556, 11956-11967, 18154-18176. Observed: the URLs. Inferred: what they will yield. | In 2027-Q1 these are requests for old pages; La Prensa (Nicaragua, a priority country) yields nothing; readiness still counts such channels as working. | Registry update before the Q1 waves; possibly leave a channel whose URL states an ended period out of plan derivation. |
| CP28-08 | low-medium | NEW, needs a decision | The stock is only computed for the quarter of "now" (`compute`; the `stock` command has no past quarter). Documents processed after New Year never enter a 2026-Q4 snapshot; the observatory marks the last pre-midnight snapshot `final` (`src/coprepan/observatory_export.py:304-310`). Observed from the code, not run. They are in the CSD with their own cohort. | Q4 attainment figures are understated by the backlog at midnight. | Write closing snapshots of the previous quarter while its backlog drains. |
| CP28-09 | medium | NEW, needs a decision (by design) | in10 ends 30.12. 11:44. Under quarter-scope/1 an article of Q4 is not requested after the quarter, and no intake is authorised after in10. | Articles of 30.12. noon to 31.12. (and unrequested Q4 candidates) are never collected. | Operator: a further short Q4 wave on 31.12., or accept, or a later backfill authorisation. |
| CP28-10 | low | documented not repaired (Q1) | `record_own_material_verdict.record` rewrites the register with `write_bytes`, not atomically (`scripts/record_own_material_verdict.py:49`); a broken register raises in `own_material.state`, which every processing run calls while any outlet carries the condition. | One torn write stops all processing until restored from git. | `canonical.write_bytes_atomic`. |
| CP28-11 | low | documented not repaired (Q1) | The table's name and `registry_sha256` bind the registry, not the records that basis and dates come from; `--require` (completeness per release, `src/coprepan/outlet_profile.py:98-122`) is optional and no tracked evidence shows it was run against release 3. | A consumer cannot see from the file that a release was checked. | State the required-ids digest in the table (a schema change: not mine). |
| CP28-12 | medium | NEW (test architecture) | The documented gate command runs in the shared interpreter, which lacks pyarrow: `test_csd_store` (`:13`), `test_csd_preserve` (`:15`) and six tests of `test_scalability_reads` (`:312`, `:349`) are skipped and the run is green. Past run reports ran CSD modules separately with the CSD interpreter. | CSD invariants are listed as gated and are not gated by the command. | Make the gate fail on these skips, or name the second command in AGENTS.md section 15. |

## Areas checked without a defect

Authorisation binding (plan digest, record and plan committed once, ceilings, excluded outlets; `valid_until` is checked at
start only: in10's record ends 28.12., the wave 30.12., which reads as intended); permission re-read from disk between
requests; disarm path; scientific holds and access holds from evidence; modification date never used as publication date;
`Quarter.end` for Q4; quarter labels sort correctly across the year; no ISO week or `%G/%V` use in `src`/`scripts`; no
hard-coded year in quarter logic (`scripts/date_check_packets.py:203` falls back to `2026-Q4` in a past review tool);
own-material gate applied in processing, reprocessing, export, CSD increment and stock (Q1); content-quality/12 rules fail
closed (read, tests passed); outlet keys unique and the tracked profile table equals a rebuild (128 rows).

## Not checked

Live state of in10 and of the workspace (not opened); CSD backup code, primary-backup fixity and a restore drill (only the
gate tests and a grep for date handling; `state_backup.py` read without finding); incremental closing check (gate tests
only); Q1 portfolio and discovery data; extractors; the Studies side.

## Test architecture (measured 28.12., this workstation, while production ran)

- Gate today: `python -m pytest --suite release_gate tests`, shared Python 3.12.10; 18 modules in `tests/suites/release_gate.txt`.
- Collection: 998 of 3,401 tests selected, 5.9 s (pytest), 6.7 s wall.
- In two parallel processes: 264 s and 186 s wall; 992 passed, 8 skipped. Earlier single-process runs: 339 to 425 s.
- Every intake start runs the **whole** suite on the arming commit (`intake_operator.py`, `-m pytest -q`): 3,401 tests;
  reports state about 17 to 20 minutes.
- Slowest modules (sum of the 60 longest durations per half, so a lower bound): crash_recovery 64 s, preservation_worker
  41 s, discovery_tables_streaming 40 s, intake 32 s, evidence_integrity 25 s, intake_async_preservation 24 s,
  integrity_check 20 s, integrity_invariants 15 s, incremental_check 9 s, release_contract 5 s.
- Longest single tests: evidence_integrity multi-process appends 11 s; preservation_worker tests 5 to 6 s each.

## Verification after the repairs

On `audit/cross-corpus-2026-12-28` at `69bb442` (script `verify.py`, logs `verify_*.log` in this folder), all exit 0:

- release gate in two processes: 591 passed, 2 skipped (239 s) and 401 passed, 6 skipped (173 s);
- other modules of the changed areas: 285 passed (79 s);
- CSD modules of the gate under the CSD interpreter: 151 passed (82 s).

The full suite (3,401 tests) was not run. The Q1 branch got its affected modules only (registry_profile + repository
contract 227 passed; content_quality_12, scientific_processing_2/3, discovery_portfolio, own_material passed), not the
release gate. Each repair was first shown failing, then passing.

`EXTERNAL_API_USAGE = NONE`. Main checkout unchanged and clean at `3ac8001`; `coprepan_workspace` not touched.
