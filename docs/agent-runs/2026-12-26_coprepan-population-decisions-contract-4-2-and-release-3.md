# 2026-12-26 — CO.PRE.PAN: population decisions, contract text 4.2, release 3 and the open points of 25 December (Session D)

```text
Status:              PARTIAL
run_started_at:      2026-12-25T23:50:00+01:00 (order received, about)
run_ended_at:        2026-12-26T01:21:35+01:00
timezone:            Europe/Berlin
Kind:                rule qualification + adoption + targeted reprocessing + contract adoption + release + documentation
EXTERNAL_API_USAGE = NONE. No acquisition, no publisher request.
```

Order: the operator's brief of 2026-12-25, late evening, closing the open points of the
[run report of 2026-12-25](2026-12-25_coprepan-qualification-activation-and-press-limitations.md) (points A to F).
`PARTIAL`: the fixity check of 28 December lies after this run, and a wave of acquisition is prepared but not decided.

## 1. Results per point of the order

| point | result |
|---|---|
| A. publishers and access | [CPD-0075](../decisions/CPD-0075_no-publisher-contact-accept-access-gaps-diversify.md), a rule in `AGENTS.md`; the two proposals that suggested asking publishers are annotated as overruled |
| B. population | [CPD-0076](../decisions/CPD-0076_population-decisions-and-content-quality-10.md), code book 4, `content-quality/11` in force; section 2 |
| C. coverage | [wave prepared, not armed](../intake/wave/next_wave_diversification_2026-12-26.md); section 6 |
| D. contract and release | [CPD-0074](../decisions/CPD-0074_csd-contract-text-4-2-holding-key.md); release 3 frozen and verified; section 3 |
| E. scaling | ledger parsed once per tick, merged ([measurement](../intake/performance/scientific_tick_ledger_2026-12-26.md)); the incremental intake closing check was agreed with the Cross-Corpus Audit session and is theirs (their CPD-0077, not merged in this run) |
| F. close | this report; the fixity check of 28 December is scheduled in this session only |

## 2. Population: qualification, activation, reprocessing

[Result](../intake/validation/CQ10_RESULT_2026-12-26.md). Design frozen before sampling, 240 cases, two blind AI reviewers
each (category agreement 230), then 16 more cases for one amendment. **No person judged anything.** Adopted: reader
contributions (7 publisher rules), company sections (4), shopping sections (3), Semana's support line, an archive mark
(El Nacional VE, marks only). Failed and off: 5 section rules and La Vanguardia's address mark `-brl`. The 150-word
threshold stays; 14 of 40 sampled short pages were editorial and complete, a candidate for a later change, not a rate.

**A criterion of the frozen design was wrong.** It switched a paid label off when two sampled pages were editorial. Applied, it
readmitted 55 mostly paid pages. It was noticed through one unexpected difference in the membership comparison. Correction
within the hour, before any release: `content-quality/11` turns both labels back on (a version of its own, because a targeted
reprocessing counts a row as done by rule set name and extractor), and the 55 pages were processed again. `/10` stays
registered for the 379 rows that name it. This deviates from the frozen design; the labels' false exclusions remain.

| step | result |
|---|---|
| backup of ledger and index (`activation_backups/2026-12-26_cpd0076`) | ledger copy byte-identical |
| reprocessing under `/10` (CPD-0076) | 379 rows: 324 not CORE, 55 annotated; 0 errors |
| increment `w-20261225T233757Z-reprocess` | 54 added, 324 removed; `verify` PASS |
| reprocessing of the 55 under `/11` | 55 not CORE; 0 errors |
| increment `w-20261225T234354Z-reprocess` | 54 removed; `verify` PASS |

Compared document by document with the state before (`w-20261225T204436Z-reprocess`): **48,388 to 48,064 documents,
24,767,492 to 24,539,136 counted words; 324 removed, 0 added, nothing unexpected.** The tasks
`CoPrepan-ScientificProcessing` and `COPREPAN_CSDCycle` were disabled from about 00:36 to 01:10. First CSD cycle after that: 01:12, `IDLE`, no failure; it still refuses
two documents of 12 and 21 December for an empty lemma (not caused by this run). The first processing tick (01:19) was
`BLOCKED` by the night window for the CO.RA.PAN backup reconcile: **the merged ledger change has had no productive tick
yet**; a read-only check is scheduled in this session for 08:07.

## 3. Contract text 4.2 and release 3

- **4.2** (CO.RA.PAN `bf6947468f98`): bundle copied byte-identical, pin and history updated, a new release states
  `holding: "PRESS"`. CO.RA.PAN had held the text back on its `main` until this adoption (`d33fbafaf5`); its joint drift test
  failed until it re-applied it (run read-only: 5 passed, 1 failed, that one). Its distribution session was told and
  answered that 4.2 is re-applied on its branch (its own run: 43 passed) and reaches `main` after its gate; not seen by this run.
- **Release `coprepan-csd-2026-12-26.001`:** frozen from `w-20261225T234354Z-reprocess`, decision
  `OPERATOR-ORDER-2026-12-25-D+CPD-0076`, 48,064 documents, 82 outlets, manifest
  `8215bae1a41db042ead5de961f100bf50c4b1231a1a139992477eee500672279`, membership `8dcb15b4…58fd`, `verify` PASS (not
  `--full`). Release 2 unchanged (`d02573c6…5eaee`).
- **Beside it:** [what changed and limitations](../crosscorpus/CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-26.001.md) with a
  list of 112 doubtful documents, and a [code book](../crosscorpus/CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-26.001.md).
- **Protection copies:** none made by this run; the regular CSD backup and preservation runs take the release. Not yet seen.
- **Studies** pins were not changed.

## 4. Scaling

One scientific tick parsed the processing ledger four or five times; now once (nothing due: 17 s and 2.8 GB to about 7.6 s
and 0.8 GB, on a copy of the production inputs). Outputs identical in the compared cases.

## 5. Tests

Full suite on the merged state (`339c3d9`): **3269 passed, 35 skipped, 1 warning** (19:46). The tests that need pyarrow (CSD,
targeted reprocessing, scientific processing 3), same state: **347 passed**.

## 6. Open, operator

1. **Before 31 December:** arm the prepared wave or not. After that the quarter is over and pages of October to December need
   a separate back-collection authorisation. The plan's gain is small (about 1 to 4 points of dominance, nothing for Mexico).
2. From the same plan: the El Diario de Hoy backlog, the preserved pages of before 8 December, a qualification block for new
   outlets, caps on dominant outlets in the next quarter.
3. **Human review** of the rules of 25 and 26 December (release limitations, section 6). It does not block the release.
4. **Findings of the storage session, not re-measured here:** the daily BACKUP verification used about 3,523 of 5,400 s on
   25 December and may run out after three or four acquisition days (copies then read `verification_complete: false` and
   retention cannot use them); about 20 GB of processing data exist only on the workstation's `C:`; a retention plan would
   list `base-1` as a candidate, so it should be pinned before the first real run.
5. **28 December:** the first run of the fixity plan (about 1,466 objects expected). The reminder lives only in this session.

## 7. What is not proven

No human validation of any rule. Company releases in ordinary news sections and undeclared advertorials are not detected.
The limitations of the release name more. No incident; no paid call; no publisher contact.
