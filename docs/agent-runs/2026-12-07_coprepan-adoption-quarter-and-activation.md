# 2026-12-07 — CO.PRE.PAN: scientific adoption, quarter eligibility, CORE and metadata close, regular processing

**Status:** `PARTIAL` — `content-quality/5` is adopted, the date and quarter rule, the processing path and its schedule are
implemented and tested, the next intake's qualification documents are reserved and the test designs are fixed. **Regular
processing is `INACTIVE`:** the intake whose data prove it (`in4-20261208-24h`) had not started. Not claimed: no real processing
proof, no independent check of the date rule, no qualification or adoption of `content-quality/6`, no qualification of the
page-level metadata, no release, no human reference.

`EXTERNAL_API_USAGE = NONE` (no paid external model API; one reviewer agent inside the session). **Publisher requests: 0.**

```text
run_started_at:      2026-12-07T19:53:51+01:00
run_ended_at:        2026-12-07T20:41:56+01:00
timezone:            Europe/Berlin
wall_clock_seconds:  2885
```

`run_ended_at` is the last clock reading before the report was closed; publication and clean-up followed.

| Field | Value |
|---|---|
| Kind | scientific adoption + implementation + pre-registration. **No** activation, **no** backfill or reprocessing, **no** change in CO.RA.PAN or `panhispanic_studies` |
| Brief | "Session_E – CO.PRE.PAN_v3: Wissenschaftliche Adoption, Quartalszulässigkeit, CORE-/Metadatenabschluss und reguläre Verarbeitung" (2026-12-07) |
| Start | `main` = `origin/main` = `ff250a0`, clean; own worktree `worktrees/coprepan/adoption-activation`, branch `phase4/adoption-quarter-activation` |
| Decisions | [CPD-0057](../decisions/CPD-0057_adoption-of-content-quality-5-free-reading-quotas-publication-date-and-processing-2.md), [CPD-0058](../decisions/CPD-0058_reservation-content-quality-6-test-and-metadata-repairs.md) |
| Moved, deleted, overwritten | nothing; frozen records, candidates and earlier mapping tables unchanged |

## 1. Preflight and coordination

- Session_D (peer messages) prepares the 24-hour intake `in4-20261208-24h` and its quarter selection (`quarter-scope/1`, CPD-0056).
  Agreed: this run builds on D's `quarter.py` (cherry-picked as `7ff76bd`), the reservation rule is committed before the intake's
  start, `main` is pushed by 05:30 of 2026-12-08, and nothing is pushed between D's arming and D's disarming.
- No process or file of acquisition, storage or backup was changed. The primary checkout was not worked in.

## 2. `content-quality/5` adopted (§3.1)

The operator's adoption, with the evidence and its costs in CPD-0057 §1: false accepts 7.9 % → 3.3 % (outlet-weighted), no new
false reject, 2.5 % of suitable documents newly `UNSURE`, 3 correctly accepted documents now withheld, 96.9 % of the reference's
CORE words kept, eight outlets without positive CORE on the reserve, 4 false accepts left. Agent references, no human validation,
no claim of error-freeness. Production takes the rule from `coprepan.adoption`; the interim pair `/4`+`/5` is gone; earlier
records and rule modules are unchanged. The hold on `cr_la_nacion` stays for its BODY precision.

## 3. Free reading quotas (§3.2)

[`gold-body-codebook/3`](../intake/validation/GOLD_CODEBOOK_3.md), point 4.6: an article actually readable in full by an anonymous
reader within a free quota can be CORE; exhausted quota, hidden text, teaser or mandatory registration cannot; unclear is
`UNSURE`; nothing is reset or circumvented. It binds new references only; the `/5` qualification is not reread. No rule changed.

## 4. Publication date and quarter (§4)

- `publication-date/1` (`coprepan.publication_date`): publisher statements before feed and generic fields; the address only
  corroborates or contradicts; modification, discovery, retrieval and processing times never become the publication date. Each
  record keeps the raw and normalised statements, basis, precision, zone and reason.
- Verdicts `IN_QUARTER` / `OUTSIDE_QUARTER` / `UNKNOWN` / `CONTRADICTORY`, against the quarter in force at the acquisition. Only
  the first is annotated; the others are recorded as `HELD_PUBLICATION_DATE`, and nothing is deleted.
- Development pages (4,759): 4,321 / 221 / 215 / 2; basis of the dated ones mostly JSON-LD (4,342). 29 undated pages would pass
  CORE (27 of them on `cu_juventud_rebelde`, old articles). Seven outlets had no in-quarter page in that old sample.
  [Study](../intake/quality/publication_date_study_2026-12-07.json).
- A correction made on development evidence before the freeze: 61 pages stating a time hours after their retrieval were a
  publisher's zone error, not a contradiction.
- **Independent check: not run.** Its [design and criteria](../intake/validation/DATE_VALIDATION_DESIGN_2026-12-07.md) are fixed
  before the intake.

## 5. `content-quality/6` (§5)

**Incomplete: not qualified, not adopted.** Reserved before the intake: 35 % of `ar_perfil` and `co_semana` addresses, 10 % of
`es_abc` and `es_el_correo` (wall controls). [Design](../intake/validation/CORE6_QUALIFICATION_DESIGN_2026-12-07.md) and
[freeze](../intake/validation/CORE6_QUALIFICATION_FREEZE_2026-12-07.json) committed before any request of the intake.

**Missing authorisation** (needed for the live access observation; stored HTML cannot replace it): at most 30 article loads each
on `co_semana` and `ar_perfil`, 3 each on `es_abc` and `es_el_correo` (66), at most 700 transport requests, one block of at most
60 minutes, addresses from the reserved sample only, no login, no profile reset, no way around anything.

## 6. Metadata (§6)

| item | outcome |
|---|---|
| `section-map/2` | `nuestra palabra` → editorial, `infraestructura` → economy (broad). Criterion fixed first; one blind reviewer: correct / defensible, six unchanged distractors correct ([record](../intake/validation/SECTION_MAP_2_CHECK_2026-12-07.md)). Used by processing; **table correctness only** |
| page-level declared metadata | reference rules `/2`, a deterministic second parser for types, genre and section candidates, and the second control [fixed](../intake/validation/METADATA2_AND_REUSE_DESIGN_2026-12-07.md); 5 % of every other outlet reserved. **Not run; provisional.** No layer changed |
| text reuse | `exact` stays qualified for precision only; `near_identical`, `contained` and below-threshold pairs are planned on the intake. No recall claim |

## 7. Protected sets

`RSV-2026-12-07-1` (`config/validation/document_reservations.json`): by digest of the requested address, fetches of 2026-12-08 to
2026-12-11 UTC. Excluded by regular processing and by `scripts/scientific_pipeline.py`; a missing register refuses. The 2026-11-28
holdout register is unchanged. How many documents each stratum gets is known only after the intake.

## 8. Real processing evidence (§8) and activation (§9)

**None from the new intake: it had not started.** The production ledger holds the 3 rows of the earlier run under `/1`;
`status` under `/2` reads 0 eligible. What is ready:

- `scientific-processing/2`: extraction → date and quarter → CORE `/5` → metadata (provisional) → date and source holds → NLP;
  admission only of completed, verified, disarmed, authorised intakes; reserved and holdout documents excluded; 500 documents a run,
  6 threads, `PAUSE_IO` and quiet windows; **no run while an intake is not disarmed**; failed documents retried, then escalated.
- `tick` (one bounded batch, recorded; `attention.json` says whether a person is needed) and `schedule register` (hourly Windows task),
  refused while `INACTIVE` and from a linked worktree. **No task is registered.**

The conditions and their state are CPD-0057, section "Activation". Open: intake finished and disarmed; preservation and backup
proven; real processing proof; date check.

## 9. Resources

Unchanged limits. Measured earlier (2026-12-07, development documents): about 1.9 documents/s at 6 threads. A run of 500
documents is therefore a few minutes, and the hourly schedule can take up to 12,000 documents a day; the intake's authorisation
allows at most 8,000 requests. No new measurement in this run.

## 10. Release contract (§10)

CO.RA.PAN `main` (`f32abfdae`) still pins revision 2; revision 3 is on its unmerged branch (`7172e3270`). **Not jointly adopted**;
no release. [Handover](../crosscorpus/HANDOFF_CORAPAN_RELEASE_R3_ADOPTION_2026-12-07.md) written. Done on this side: the release
builder accepts the date bases of `publication-date/1`.

## 11. State per component

| component | implemented | technically validated | scientifically qualified | adopted | activated | real production proof |
|---|---|---|---|---|---|---|
| `content-quality/5` | yes | yes | measured against `/4` (agent reference) | **yes** | in an inactive scope | no |
| free-quota rule | codebook | n/a | n/a (a definition) | yes | n/a | n/a |
| `publication-date/1` | yes | yes (synthetic, development) | **no** | admission condition of the scope | no | no |
| `content-quality/6` | yes | unit tests | no (incomplete) | no | no | no |
| `section-map/2` | yes | yes | table correctness (agent) | yes, in that scope | in an inactive scope | no |
| other metadata | yes | yes | no | no | no | no |
| regular processing `/2` | yes | yes | n/a | scope defined | **no** | no |
| release contract rev 3 | local | yes | n/a | local only | no | no |

## 12. Tests and git

- Full suite on the merged commit `6abc202` (this branch with `origin/main` = `035c19b`, Session_D's final state): **2480 passed,
  15 skipped, 0 failed** (614 s). The skips are the uninstalled candidate extractors, a symbolic-link privilege, applied
  registration proposals and inventories that are rebuilt only from their own inputs. After that commit only this report changed.
- The suite on the branch before the merge had **2 failures**: the guard on file deletions (this run's escalation flag deleted a
  file; the flag is now rewritten, never removed, and the guard is unchanged) and the dependency-pin test (`tzdata`, brought in with
  Session_D's `quarter.py`; settled in Session_D's push).
- Found at the merge and fixed with a test: the admission of intakes failed on the bare `disarmed: true` that the operator script
  writes for a start without a request.
- New tests: `test_reservations.py`, `test_publication_date.py`, `test_scientific_processing_2.py`,
  `test_scientific_processing_schedule.py`, `test_section_map_2.py`, `test_m2_declared_check.py`, one in `test_release_export.py`.
- Not run: the legacy test suite (forbidden). No test reached the network.
- Outside git, new: the section-map review input and answer (`<runtime>/review/section_map_2_2026-12-07/`). The processing ledger,
  packs and layer store were read at most.
- Closing states, in the order they are carried out after this line was written: report committed on
  `phase4/adoption-quarter-activation`; `main` advanced to it by fast-forward and pushed, before Session_D's start of 2026-12-08;
  this report published on `main` with `publish_run_report.py` and pushed; the worktree closed with `worktree_closure.py remove`.
  The branch is kept. No push follows until Session_D reports the intake disarmed.

## 13. Open

1. **Authorise the access observation for `/6`** (§5), soon after the intake — or leave `/6` unqualified.
2. Nothing else needs the operator: the activation is authorised under its conditions.

**Recommended next run:** once Session_D reports the intake finalised, preserved, backed up and disarmed: the bounded real
processing proof with the date check (and the metadata control on the reserved set), then activation if every condition holds.
