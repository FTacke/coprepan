# 2026-12-07 — CO.PRE.PAN: autonomous reference control, scientific qualification and the paywall diagnosis

**Status:** `PARTIAL` — the control is done, the CORE and metadata components are qualified or refused as the frozen rules say,
the authorised access check was run once, regular processing is ready and **INACTIVE**. Not claimed: no human control
(`NOT_PERFORMED`), no adoption of `content-quality/5` (the operator's), no qualification of the metadata components except the
precision of one reuse relation, no qualification of `content-quality/6`, no processing of Session_D's 24-hour wave (it had not
started), no joint adoption of the release contract.

`EXTERNAL_API_USAGE = NONE` (no paid external model API; agents ran inside the session). **Publisher requests: 274**, all in the one
authorised access check.

```text
run_started_at:      2026-12-07T14:57:01+01:00
run_ended_at:        2026-12-07T15:55:27+01:00
timezone:            Europe/Berlin
wall_clock_seconds:  3506
```

`run_ended_at` is the last clock reading before the report was closed; publication and clean-up followed.

| Field | Value |
|---|---|
| Kind | scientific validation (control, scoring) + development study (access check, candidate) + implementation (processing export). **No** activation of processing, **no** backfill, **no** change in CO.RA.PAN or `panhispanic_studies` |
| Brief | "Session_E – CO.PRE.PAN_v3: Autonome Referenzkontrolle, wissenschaftlicher Qualifikationsabschluss und Paywall-Diagnose" (2026-12-07) |
| Start | `main` = `origin/main` = `5c4fb3e`, clean; own worktree `worktrees/coprepan/qualification-close`, branch `phase4/qualification-close`; a second, detached worktree `qualification-armed` for the suite and the run on the arming commit |
| Decisions | [CPD-0054](../decisions/CPD-0054_live-access-check-and-content-quality-6-candidate.md), [CPD-0055](../decisions/CPD-0055_autonomous-reference-control-and-qualification-outcomes.md) |
| Moved, deleted, overwritten | nothing; frozen records and candidates unchanged; new evidence in new files |

## 1. Preflight and coordination

- Rules and records read: `AGENTS.md`, `docs/STATUS.md`, CPD-0045/0046/0050/0052/0053, the frozen designs of 2026-12-04.
- Session_D (peer messages): CPD-0054/0055 are this run's, 0056 and later Session_D's; Session_D pushed nothing between this
  run's arming and its disarming; its 24-hour wave starts 2026-12-08, so this run pushes `main` before 07:00 of that day. No
  process of acquisition, storage or backup was touched.

## 2. The revised control procedure (§3)

[`autonomous-reference-control/1`](../intake/validation/AUTONOMOUS_REFERENCE_CONTROL_1.md), frozen with the input digests in
commit `ea0cd03` before any reading:

1. a blind checker (Sonnet) judges each item from the annotators' own evidence, without reference or candidate output;
2. deterministic observations from the page;
3. where checker and reference differ, a blind adjudicator (Opus) decides between the two in random order;
4. gate per component (CORE, M1, M2, M3): **0 material errors** among the random items, with the material-error definitions of
   2026-12-04 unchanged;
5. a failed component gets one repair of the error class and one new, disjoint random control (seed 20261208); a second
   failure leaves the reference unsealed.

The expert check of CPD-0052 is recorded as **not performed**. The references are agent references, agent-controlled: neither
human gold nor human-validated. All agents are of one model family and the checker's model also annotated, so a shared
systematic error would not be seen.

## 3. Control results (§4)

87 items, 18 adjudicated; no item escalated to the operator.

| component | random items: confirmed / upheld / corrected | targeted: confirmed / upheld / corrected | gate |
|---|---|---|---|
| CORE | 20 / 0 / 0 | 15 / 2 / 2 (R140, R141: `no` → `unsure`) | passed |
| M1 section table | 8 / 1 / 1 | 1 / 1 / 0 | passed |
| M2 document metadata | 12 / 4 / 4 | 3 / 2 / 1 | **failed** (H001: a section level the breadcrumb states was missing) |
| M3 text pairs | 10 / 0 / 0 | — | passed |

**M2 repair** ([record](../intake/validation/qualification_2026-12-07/control_repair_M2.json)): 8 cases carry the error class, 7
re-read besides the one found; 1 corrected (H025), 6 upheld. **Second control** (20 new cases): 15 confirmed, 1 upheld, 4
corrected, of which one material (H122: `none_declared` → `unclear`, resting on a publisher keyword that names AI, which the
instructions do not settle). **M2 failed again and stays unsealed.** No M2 layer was compared with it, so the cases are not
consumed.

Independence audit of the transcripts: only reads and writes inside the control directory; one adjudicator listed its output
directory, one wrote its answers by script; no reader or adjudicator opened a reference or a candidate output.

Agent effort: 21 Sonnet readers, 6 Opus adjudicators.

## 4. CORE: `/4` against `/5` (§5)

The sealed reference was committed (`56922e9`) before the evaluation. 154 reserve documents, paired
([result](../intake/validation/qualification_2026-12-07/core_result.json)):

| class | documents |
|---|---|
| K2 false accept of `/4`, withheld by `/5` | 7 |
| K3 reference unsure, kept out | 7 |
| K4 new false reject | 0 |
| K5 correct accept of `/4`, withheld by `/5` | 3 |
| K6 accepted by both | 121 |
| K7 not accepted by `/4` | 16 |

- False accepts among accepted, outlet-weighted: **7.9 % → 3.3 %**, difference −4.6 points (95 % −6.1 to −3.2); unweighted
  8.0 % → 3.3 %.
- Reference-`yes` documents newly made `UNSURE`: 2.5 % (0.9 to 4.1); admitted share of reference-`yes` 98.3 % → 95.9 %; **96.9 % of
  the reference's CORE body words kept** (63,996 of 66,337).
- All 6 reference-`no` documents with a declared access restriction were accepted by `/4`, none by `/5`. `/5` still accepts four
  reference-`no` documents (R007, R071, R148, R152).
- **Eight outlets keep no positive CORE on the reserve**: co_semana, cr_la_nacion, es_abc, es_el_correo, es_el_mundo,
  es_eldiario_es, uy_el_observador, uy_ladiaria. No country loses all. For es_eldiario_es (2 documents) and es_el_mundo (1) the
  withheld documents are `yes` in the reference.

The precised rule recommends `/5`. Because the loss of whole outlets is not scientifically explained for all eight, **the
adoption is the operator's decision** and nothing was adopted. `/4` stays the adopted definition; under the interim rule of
CPD-0050 the positive CORE actually used is that of `/5`. A shift to `UNSURE` is counted as a cost or as neutral, never as a gain.
The reserve is consumed for `/4` and `/5`.

## 5. Metadata, component by component (§5)

| component | evidence | outcome |
|---|---|---|
| section-map/1 (M1) | 313 entries: 282 correct, 29 defensible, 2 incorrect (`nuestra palabra`, `infraestructura`) | **not qualified**; a corrected table is a new version |
| text reuse `exact` (M3) | 7 of 7 (95 % lower bound 0.65) | **qualified for precision only** |
| text reuse `near_identical`, `contained` | no pair existed in the frame | **not qualified** (no evidence) |
| text reuse recall | 2 of 3 pairs below the threshold are the same text; 6 of 6 unrelated pairs unrelated | **no recall claim** |
| section label, declared types, genre, AI disclosure, agency credit (M2) | reference unsealed | **not qualified**; provisional enrichment |

Reference errors found by the control are in §3. Candidate errors are the two of M1. In regular processing every metadata
status stays `PROVISIONAL`.

## 6. The access check (§6, CPD-0054)

Authorisation `DACA-2026-12-07-1` and plan committed (`670b406`) before the run; the switch was enabled by commit `86cb06b` after
the full suite on it (2406 passed, 15 skipped, 0 failed), and disabled by `f4f10e9`, both pushed. One block, 15:30–15:36 local,
334.5 s, **274 transport requests** (limit 300), 17 navigations, 16 of the 30 planned pages loaded (13 not requested for lack of
the per-outlet budget, 1 HTTP 404), robots.txt read for all five origins, no login, nothing circumvented.

| outlet | finding |
|---|---|
| co_semana | 6 of 6 complete, 5 of them declared not free: **the statement restricted nothing** |
| ar_perfil | 3 of 3 complete, all declared not free; the statement is site-wide: **restricted nothing** |
| cr_la_nacion | 1 complete, 1 hidden by a page script although delivered: **effective metered wall** |
| uy_ladiaria | 2 complete, 1 registration wall, 1 subscriber wall (rule verdict `unresolved`; read from the page it is walled): **effective, selective wall** |
| es_el_mundo | 1 complete: **unresolved** |

Full text: [findings](../intake/quality/access_check_2026-12-07.md). `/5` accepted none of the withheld pages.

**CORE follow-up.** The evidence justifies one narrow candidate, `content-quality/6`: on `www.semana.com` and `www.perfil.com`
the statement alone no longer holds a page back. New module; `content_quality.py` byte-identical to its freeze (tested). On the
development pages: 71 of 73 ar_perfil and 62 of 78 co_semana pages move from `UNSURE` to `ACCEPT`. **Not qualified, not adopted,
used nowhere**; it needs its own independent test. No development on holdout or reserve documents; the author did know the
reserve's outlet-level result when writing it, so the reserve cannot test it.

## 7. Regular scientific processing (§7)

Implemented since CPD-0053, scope **INACTIVE**; the regular run refuses. Added in this run (`946572b`): a run holds an exclusive
lock on its ledger; only a named non-regular run may use a ledger of its own; `export` builds the typed analysis bundle from the
production ledger (annotated rows only, holds checked again, extraction digests verified, annotations read from the write-once
store, the bundle marked as a fixture while the contract is not jointly adopted).

**Evidence on real intake documents.** Only 3 new eligible documents exist (the one-hour intake of 2026-12-04, declared not a
holdout by Session_D). The export from the production ledger is **valid**: 2 documents, 631 tokens counted, default population
equal to BODY, 1 document left out as a scientific hold; manifest
`8a603ab4c8b07e655ed450867d24c9028b8f97d4fe7a3876e50c5f20d5cbf0b9`.

**Load, interruption, resumption** (measured): the same code path on 455 development documents (5 per outlet at most, 91 outlets,
seed 20261207) with a test scope version, its own ledger and layer store; the production ledger stayed at 3 rows. The first run
was killed from outside after 100 s with 89 rows written; the resumed run processed the other 366 in 194.7 s (about 1.9
documents/s, 6 threads), and a third run processed **0**. 455 rows, 455 documents, none twice. 339 annotated (216,833 tokens,
246.3 s of annotation over both runs), 106 not CORE, 10 held. The export of this ledger is valid: 339 documents, 179,756 tokens
counted, manifest `2013384fb93348d994b1258c383df060393f20a1eee4739fd610b28ea8620a74`. Eligibility (new, safely stored, never a
holdout), the holds at export, the refusal of a second run and of a run while `PAUSE_IO` stands are covered by
`tests/test_scientific_processing.py`.

Not shown: the processing of Session_D's 24-hour wave (not yet acquired), a run beside a running intake, and CO.RA.PAN priority
under real contention (the pause and resource checks are tested offline).

## 8. Release contract (§8)

CO.RA.PAN `main` (`0e33a3b9e`, 2026-12-07) still carries the contract as "DRAFT, second revision"; revision 3 sits on
`contract/crosscorpus-text-types-r3-2026-11-28` (`7172e3270`), not merged. **Not jointly adopted.** The fail-closed rules stay: no
release under revision 3. Nothing was changed in CO.RA.PAN or `panhispanic_studies`.

## 9. State per component

| component | implemented | technically validated | scientifically qualified | adopted | activated | real production proof |
|---|---|---|---|---|---|---|
| autonomous reference control | yes | yes | n/a (agent control, no human) | yes (CPD-0055) | n/a | n/a |
| `content-quality/4` | yes | yes | yes, within CPD-0048 | yes | no | no |
| `content-quality/5` | yes | yes | measured against `/4` | **no — operator** | no (interim rule only) | no |
| `content-quality/6` | yes | unit tests, development counts | no | no | no | no |
| section-map/1 | yes | yes | no | no | no | no |
| text reuse `exact` | yes | yes | precision only | within that scope | no | no |
| other metadata | yes | yes | no | no | no | no |
| regular processing | yes | yes | n/a | n/a | **no** | a few intake documents only |
| release contract rev 3 | local | yes | n/a | local only | no | no |

## 10. Tests and git

- Full suite on the merged commit `a239415` (this branch with Session_D's wave plan, `origin/main` = `f23b28b`): **2419 passed, 15
  skipped, 0 failed** (639 s). The skips are the uninstalled candidate extractors, a symbolic-link privilege and applied
  registration proposals. Before that, on the arming commit: 2406 passed, 15 skipped, 0 failed.
- New tests: `test_autonomous_control.py`, `test_access_check.py`, `test_content_quality_6.py`, three in
  `test_scientific_processing.py`.
- Not run: the legacy test suite (forbidden); no test reached the network.
- Outside git, kept: the control inputs, answers and keys (`<runtime>/review/control_2026-12-07/`), the access check's page
  copies, screenshots, URLs and request log (`<runtime>/work/session_e_access_check_2026-12-07/`), the processing test
  (`<runtime>/work/session_e_processing_2026-12-07/`).
- Closing states, in the order they are carried out after this line was written: changes committed on
  `phase4/qualification-close`; `main` advanced to it by fast-forward and pushed; this report published on `main` with
  `publish_run_report.py` and pushed; both worktrees closed with `worktree_closure.py remove` as the last act. The branch is
  kept. Where a later line records a step differently, the later line is the fact.

## 11. Open for the operator

1. **Adopt `content-quality/5`?** Recommendation: yes — it is what the interim rule already does, and its corrections are
   measured. The price is that es_eldiario_es and es_el_mundo lose documents the reference counts as CORE, and six further
   outlets keep none.
2. **Does an article readable within a meter's free quota count as freely readable?**
3. **Activate regular scientific processing** (when wanted): the scope's activation field, after Session_D's wave is finalised.

**Recommended next run:** after Session_D's wave is preserved and disarmed, process its non-holdout documents with the regular
path in a bounded, authorised run and reserve unexposed co_semana and ar_perfil documents for the independent test of `/6`.
