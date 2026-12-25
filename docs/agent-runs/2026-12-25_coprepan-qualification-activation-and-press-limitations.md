# 2026-12-25 — CO.PRE.PAN: qualification and activation of the access and extraction rules, press limitations (Session D)

```text
Status:              PARTIAL
run_started_at:      2026-12-25T17:50:00+01:00 (order received, about)
run_ended_at:        2026-12-25T23:39:02+01:00
timezone:            Europe/Berlin
Kind:                qualification + rule adoption + targeted reprocessing + documentation
EXTERNAL_API_USAGE = NONE paid. One authorised live observation of five publishers (DACA-2026-12-25-1, 707 transport requests). Acquisition disabled again.
```

Order: the operator's brief of 2026-12-25, evening (seven points, quoted in [CPD-0073](../decisions/CPD-0073_content-quality-9-and-article-html-0-4-4-adopted.md)).

## 1. Qualification

[Result](../intake/validation/CQ9_RESULT_2026-12-25.md). Frozen design, 161 pages judged by two blind AI reviewers with
adjudication, 223 by one, 40 body comparisons, one round 2 for La Nación AR, one live observation (78 loads, 25.6 minutes).
Adopted: `content-quality/9` (of the access rule only Semana) and `article_html/0.4.4` for El Espectador. Not adopted: the
hidden-element rule of `/8` (9 of 30 judged advertorial or listing), Perfil and La Nación AR (a wall after 14 and 12 loads),
El Espectador's "Comercial" label. **No human judged anything.**

## 2. Activation and targeted reprocessing

`main` `ceacf59`, in force since 2026-12-25 about 21:06 (the working store restated and the scheduled tasks off from 21:05 to 21:49).
Order of the [runbook](../extraction/VERSION_ACTIVATION_RUNBOOK.md):

| step | result |
|---|---|
| backup of the ledger and the CSD index (outside the workspace, `activation_backups/2026-12-25_cpd0073`) | ledger copy byte-identical |
| `restate-versions` to `w-20261225T200620Z-versions` | 615,068 entries unchanged, 0 rebound; `verify` PASS |
| dry run of the named list on `main` | 2,621 due, adopted, 0 errors |
| targeted reprocessing | 2,621 rows in 2,027 s: 1,969 annotated, 652 not CORE; 0 errors, 0 skipped |
| one CSD increment to `w-20261225T204436Z-reprocess` | 1,967 added, 670 removed; `verify` PASS |
| first ticks after enabling the tasks | CSD cycle 21:57 `IDLE`, processing 22:04 `RAN`, rc 0 |

**Working corpus: 47,091 to 48,388 documents, 24,220,450 to 24,767,492 counted words.** Membership was compared document by
document: nothing unexpected entered or left. Three listed changes do not appear as such, each explained: two works have two
fetches and the newer one is the member (one work left entirely, one entered once), and one El Espectador document kept its
version id while its rule and extractor changed. Release `coprepan-csd-2026-12-22.001` is unchanged; no release was made.

## 3. Press studies (OD-20), limitations, gaps

- **OD-20:** the stipulations are in the Studies repository (`PHS-D032`, `docs/methodology/PRESS_STUDIES.md`), merged and pushed
  (`dd5a1e7`), with its run report. Its suite: 577 tests, 0 failed, 9 skipped; the one test first left unfinished for lack of
  memory passed later (12 tests, 130 expectations). The adapter, dictionary and portability tests: 18 tests, 105 expectations,
  0 failed, 1 warning (changed source pins; nothing was re-pinned). Scientific validation gaps are listed there and not closed
  by the approval. Its limitation dictionary also carries the two findings about release `coprepan-csd-2026-12-22.001`.
- **Counts behind the limitations:** [release screen](../intake/quality/release_screen_2026-12-25/README.md). Under today's
  rules, 651 of the release's 47,091 documents (410,045 counted words, 1.7 %) would be rejected (255 of them `ar_clarin`), and
  20 El Espectador documents have an incomplete text.

- [Limitations supplement](../crosscorpus/CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-22.001.md) of the unchanged release, with the
  ids of the 671 documents concerned; recorded in `CSD_PRESS_SUPPLEMENTS.json`, attached to a distribution offer only at the
  next offer change.
- [Coverage gaps and ways to reduce them](../intake/quality/coverage_gaps_and_mitigation_2026-12-25.md): a proposal; no
  publisher was asked for anything beyond the authorised observation.

## 4. Backup and fixity at the regular runs

Read from the logs of the scheduled runs. No full verification was started beside them.

| run | result |
|---|---|
| CSD compaction, 25.12. 20:50 | rc 0, nothing due |
| CSD preservation, 25.12. 12:00 | rc 0; share rotation `PASS` (64 objects, 3,574 s), local backup rotation `PASS` (41 objects); nothing needing attention |
| CSD backup, 25.12. 22:20 to 23:36 | rc 0; 9,971 files, 2,710,886,148 bytes; all 514 frozen states of the copy verified, none left unverified; both states of this run included (`…-versions`, `…-reprocess`); 5 copies kept, none removed |

The share copy of 2026-12-23 stays without a whole-copy verification (`verification_complete: false`): its 502 historical
working states are not re-read there, as before. Its rotation checks a part at each preservation run.

**Not observed:** the new fixity plan of the preservation backup (CPD-0072, task at 08:00 on weekdays). The last run, 25.12.
08:00, used the old plan. The first run under the new one is Monday 28.12.; to read then: `run.fixity.behind_plan`, `plan` and
`checked`.

## 5. Tests

Full suite with the activation applied: 3,229 passed, 29 skipped. CSD, restatement and reprocessing tests with `pyarrow`: 196
passed. Repository contract and supplements on the committed documents: passed. An earlier full run failed one test (a
`list.remove` in the new module, against a repository rule); the module was rewritten.

## 6. Incidents

- The dry run and the reprocessing each needed about 30 GB of committed memory for a moment at their start (measured peak
  29.7 GB, then 7.5 to 8 GB). At 21:07 two CO.RA.PAN supervisor ticks failed for lack of page file while this run's dry run and
  several test runs (this and a parallel session) were active; this run very likely contributed. No damage was reported by the
  CO.RA.PAN session. Cause: the acquisition context read a 2,997,792,353-byte event table whole. A parallel session repaired
  it and merged the repair to `main` the same night (`2343cae`, [its report](2026-12-25_scalability-coprepan.md)).
- While the Studies change was built, repeated attempts at one real-data recount test pushed free commit memory to
  13.6–16.6 GiB, under the 20 GiB kept free for the CO.RA.PAN production. The test was left unfinished then.
- The first decision pass over all pages stopped once with a memory error and was run again.
- The reviewers' case files cut the article text at 5,000 characters in round 1 (recorded as a deviation in the result).

## 7. Open, operator

- Monday 28.12.: read the first run of the new fixity plan (section 4).
- Perfil, La Nación AR and the other hosts whose declaration alone holds pages back: keep the gap, ask the publisher, or decide
  how a free reading quota counts (codebook §4.6).
- El Observador's undeclared advertorials; the 150-word threshold; archive reprints, reader letters, company releases and
  commerce sections (a population decision); opening paragraphs on other outlets.
- Which gap of the [coverage proposal](../intake/quality/coverage_gaps_and_mitigation_2026-12-25.md) to work on; any acquisition
  or live observation needs a new authorisation.
- Whether a new release is to be cut from the working corpus; none was authorised.
- From before: CSD contract text 4.2 (adopt on CO.PRE.PAN `main` or not), the retention of historical working states.
