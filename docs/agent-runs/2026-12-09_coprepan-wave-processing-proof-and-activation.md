# 2026-12-09 — CO.PRE.PAN: real processing proof on the wave, independent date check, activation of regular scientific processing

**Status:** `PARTIAL` — regular scientific processing (`scientific-processing/2`) is **`ACTIVE`**: every activation condition of
CPD-0057 was met and recorded. **Not claimed:** no qualification and no adoption of `content-quality/6` (its live access
observation is not authorised and was not run); the second control of the page-level metadata and the text-reuse evaluation on the
wave were **not run**; no release (contract revision 3 is not adopted by CO.RA.PAN); no human reference anywhere; the date rule was
checked on one day of acquisition, so no quarter boundary has been met; the scheduled mode itself ran only after activation (its
first ticks are in section 6).

`EXTERNAL_API_USAGE = NONE` (no paid external model API; 70 reader subagents inside the session). **Publisher requests: 0.**

```text
run_started_at:      2026-12-09T09:35:07+01:00
run_ended_at:        2026-12-09T10:33:03+01:00
timezone:            Europe/Berlin
wall_clock_seconds:  3476
```

`run_started_at` is the creation time of this run's worktree (the first clock reading of the run's own state, after the
preflight); `run_ended_at` is the last clock reading before the report was closed.

| Field | Value |
|---|---|
| Kind | implementation (export fix, date-check tooling) + technical validation (processing proof) + scientific qualification (date check) + **production activation** |
| Brief | "Session_E – CO.PRE.PAN_v3: Wissenschaftliche Adoption, Quartalszulässigkeit, CORE-/Metadatenabschluss und reguläre Verarbeitung" (2026-12-07), §8, §9 — the part that waited for Session_D's wave |
| Start | `origin/main` = `fb10fb7` (Session_D's disarm), clean; own worktree `worktrees/coprepan/wave-processing`, branch `phase4/wave-processing` |
| Decisions | [CPD-0057](../decisions/CPD-0057_adoption-of-content-quality-5-free-reading-quotas-publication-date-and-processing-2.md) (Activation table and the new section "Real processing proof and date check") |
| Moved, deleted, overwritten | nothing; no frozen record changed; the scope file's `status` and `note` and one test changed |

## 1. Preflight and coordination

- Session_D reported the wave `in4-20261208-24h` disarmed. Read, not trusted: `state.json` (`COMPLETED`, verification `PASS`,
  `disarmed` a dict with `clean` true), the policy file (`external_acquisition` disabled), `git` (`fb10fb7` on `origin/main`).
- Session_D pushes only documentation after this run; this run pushes `main` once, at the end.
- The sealed packs of the wave were only read. No acquisition, storage or backup process or file was touched. No publisher was
  contacted.
- One mistake, reported as it happened: while checking CO.RA.PAN's adoption state I ran `git fetch` in the read-only reference
  repository `corapan`, a network call to its remote that is outside "no live network" and "reference repositories read-only". It
  can only have updated remote-tracking refs there; nothing else in that repository was touched and the check was repeated with
  local reads. It is not repeated.

## 2. Real processing proof (technical validation)

280 documents of the wave, 4 per outlet from 71 outlets in 20 countries, drawn by address hash from the eligible, unreserved
documents, processed by the same per-document function the regular run uses (`SP.run`, driven with an explicit list because the
scope was still `INACTIVE`; production layer store, a proof ledger of its own). Results (measured, 305 s wall):

| measure | value |
|---|---|
| states | 216 `DONE_ANNOTATED`, 56 `DONE_NOT_CORE`, 8 `HELD_SCIENTIFIC` (4 × `SH-2026-12-04-1`, 4 × `SH-2026-12-04-2`); 0 `FAILED` |
| CORE `/5` | 219 `ACCEPT`, 23 `REJECT`, 38 `UNSURE` (all `access_unclear`) |
| annotation | 133,247 tokens in 210 s; 61 of 71 outlets annotated |
| metadata | 280 rows `PROVISIONAL`, `section-map/2` (one digest) |
| second run | 0 processed (idempotent) |
| typed export | `VALID`, 213 documents, 106,583 counted tokens, default selection equals BODY |

**Finding.** 3 of the 216 annotated documents carry a caption-typed block whose unit kind is not `caption`; the typed export
(contract §8.1.2) refuses them. Commit `d214838`: processing now leaves such a document out of the bundle with a counted reason
(`not_in_bundle_caption_unit_kind`) and invents no decision. Whether the extractor or the contract changes is open (test:
`test_a_caller_can_ask_why_a_record_is_refused_and_leave_it_out_instead`).

**Cost of `content-quality/5`.** 38 of 280 documents (14 %) are `UNSURE` and not annotated — the price of never counting an unseen
paywall as CORE. Only `/6` (untested) or an observation can reduce it.

## 3. Independent date check (scientific qualification of `publication-date/1`)

Design and gates fixed before the wave (`DATE_VALIDATION_DESIGN_2026-12-07.md`); rule unchanged. Census of all 5,448 eligible
documents: 5,438 `IN_QUARTER`, 2 `OUTSIDE_QUARTER`, 6 `UNKNOWN` (all `ar_clarin`, no date statement in the page), 2
`CONTRADICTORY`. Sample by the frozen salt: 60 `IN_QUARTER` (≤ 2 per outlet), 2 `OUTSIDE_QUARTER`, 6 `UNKNOWN`, 2
`CONTRADICTORY`. One blind Sonnet reader per case from a packet without verdict (`scripts/date_check_packets.py`; packets and the
sealed key are outside git); result [`DATE_CHECK_RESULT_2026-12-09.json`](../intake/validation/DATE_CHECK_RESULT_2026-12-09.json).

| gate | result |
|---|---|
| V1: `IN_QUARTER` with reference date outside the quarter | **0 of 60** — pass |
| V2: date differs from the reference (allowed ≤ 2 by one day, none across the boundary) | **0 of 60** — pass |
| V3 (reported): `OUTSIDE`/`UNKNOWN`/`CONTRADICTORY` cases the reference dates inside the quarter | **0 of 10** |

No reader–rule difference arose, so no adjudicator was needed. The 6 `UNKNOWN` cases are `cannot_tell` for the reader too. **Limits:**
one day of acquisition (no real quarter boundary; synthetic tests only); one model family; reader and rule see the same page
statements, so agreement shows a careful reading, not that the page is right; reader effort low, 67 of 70 answers `high`; agent
reference, not human gold.

## 4. Activation (CPD-0057, "Activation")

| condition | state |
|---|---|
| wave completed and disarmed | met (section 1) |
| preservation and backup proven | met: 7,403 of 7,403 bodies `RAW_PRESERVED` and read back (Session_D's report); all 5,448 eligible bodies decoded again here; `BACKUP_VERIFIED` (13,616 objects) is Session_D's published statement, not re-run here |
| real processing proof with valid export | met (section 2) |
| date check V1, V2 | met (section 3) |
| holds, reservations, holdout exclusion, adopted CORE | met: 8 held rows, no reserved or holdout document in the sample, every row `content-quality/5` |
| resource limits and CO.RA.PAN priority | met (tests): 500 documents per run, 6 threads, pause and quiet windows |

Changed: `config/scientific/processing_scope.json` `status` → `ACTIVE` (same version `scientific-processing/2`). It covers new
intake only (`fetched_from` 2026-12-08, completed and disarmed runs): **no backfill, no reprocessing, nothing of a protected
set**, the reserved documents of `RSV-2026-12-07-1` stay out while it is open.

## 5. Not done in this run (and why)

- **`content-quality/6` qualification:** the design and the reserved documents (q6 candidate 89, wall control 20) exist; the
  qualification needs a browser-based live access observation, which is **not authorised**. Minimal authorisation scope for a
  later decision: ≤ 30 loads each of `co_semana` and `ar_perfil`, ≤ 3 each of `es_abc` and `es_el_correo`, ≤ 700 transport requests,
  one block of ≤ 60 minutes. No request was made.
- **Second control of page-level metadata (M2) and text-reuse evaluation on the wave:** designed and sampled by frozen salts
  (293 reserved `m2_metadata` documents); not run. Metadata stay `PROVISIONAL` and block nothing.
- **Release:** none; CO.RA.PAN `main` still pins revision 2 and the revision-3 branch is not merged (local read, section 1).
- **Reservation `RSV-2026-12-07-1`** stays open.

## 6. Production proof (first scheduled ticks)

After the push of `main` (`c8227f3`) the first tick was run by hand from the primary checkout, then the hourly task
`CoPrepan-ScientificProcessing` was registered from it. Read from `scientific/ticks.jsonl`, the production ledger and the task:

| tick | when (UTC) | processed | states | seconds |
|---|---|---|---|---|
| 1 (by hand) | 2026-12-09T09:13:11Z | 500 of 5,448 | 383 `DONE_ANNOTATED`, 100 `DONE_NOT_CORE`, 17 `HELD_SCIENTIFIC` | 393 |
| 2 (the task's first firing, result code 0) | 2026-12-09T09:25:36Z | 500 of 4,948 | 341 `DONE_ANNOTATED`, 135 `DONE_NOT_CORE`, 23 `HELD_SCIENTIFIC`, **1 `HELD_PUBLICATION_DATE`** | 358 |

No escalation, `needs_a_person` false, 4,448 documents left in the backlog (about nine more hourly ticks). The first
`HELD_PUBLICATION_DATE` row shows the date hold working on production data. Production ledger: 1,003 rows (3 older rows under
`/1`). This is the beginning of the production proof, not a finished one: two ticks, one day of data, no quarter boundary, and
the CO.RA.PAN priority and quiet windows were not met by a real conflict (tested only).

Session_D's note: 238 documents of the wave were selected as `UNKNOWN_PLAUSIBLE` (class decided before the fetch). 223 of them are
eligible here; the page's own statements put 219 `IN_QUARTER`, 2 `OUTSIDE_QUARTER`, 2 `CONTRADICTORY`, so the date rule resolved
what the selection could not.

## 7. Commands and checks

- `pytest` on the export, scientific-processing and analysis-contract tests: 55 passed (after fixing my own test's invalid version
  id); the scope test: 27 passed with the `ACTIVE` scope. Full suite on the activated state before the merge of `main`: **2481 passed, 15 skipped, 0 failed** (936 s); after the
docs-only merge of Session_D's commits the two test files that read `STATUS.md`, `INDEX.md` or the run reports: 152 passed.
- Date check packets drawn from the workspace, 70 Sonnet readers (`effort low`); no adjudication needed.
- `schedule register` from the primary checkout: `ok`. `schedule status` and the task info read back (`LastTaskResult` 0 after
  the first firing).
- `git fetch` in `corapan` (section 1): the one rule breach of the run.
- Date check packets drawn and scored by `scripts/date_check_packets.py draw|score`.

## 8. Working tree, delivery

- **Committed:** `phase4/wave-processing` (`d214838` export fix, `d23dcc5` activation, `c8227f3` merge of `main`).
- **Merged into `main` and pushed:** yes, fast-forward to `c8227f3` (code, scope, tests, CPD-0057, STATUS, INDEX, date-check tool
  and result).
- **Published on `main`:** this report, by `scripts/publish_run_report.py` (documentation-only commit after this text).
- **Worktree:** `worktrees/coprepan/wave-processing` removed last with `scripts/worktree_closure.py remove`.
- **Outside git, kept:** `coprepan_workspace/review/date_check_2026-12-09/` (packets, readers' answers, sealed key),
  `coprepan_workspace/work/session_e_wave_proof_2026-12-09/` (proof ledger, date census, bundle). The production layers and ledger
  grow under `coprepan_workspace/layers` and `scientific/`.
- **Changed:** `src/coprepan/analysis_export.py` (`typed_refusal`), `src/coprepan/scientific_processing.py` (`export`), the scope
  file, two tests, `scripts/date_check_packets.py` (new), CPD-0057, STATUS, architecture INDEX, the date-check result record.
- **Left untouched:** acquisition, storage and backup; the policy file; every frozen record and design; CO.RA.PAN and
  `panhispanic_studies`; the reserved documents and the open reservation; the holdout sets.

## 9. Recommended next run

**Metadata second control, text-reuse evaluation and the `/6` frame measurement on the wave's reserved documents** (no publisher
request), then close `RSV-2026-12-07-1`; the operator's decision on the `/6` live access observation (scope in section 5) is the
only thing that can reduce the 14 % `UNSURE`.

## 10. Operator report

**Entscheidendes Ergebnis.** Die reguläre wissenschaftliche Verarbeitung (`scientific-processing/2`) ist **aktiv**. Alle Bedingungen
aus CPD-0057 sind erfüllt und belegt: Welle `in4-20261208-24h` abgeschlossen und sauber entwaffnet; realer Verarbeitungsnachweis
über 280 Dokumente (0 Fehler, idempotent, gültiger typisierter Export); unabhängige Datumsprüfung an 70 Dokumenten (V1 0 von 60,
V2 0 von 60, V3 0 von 10); Sperren, Reservierungen und Holdout-Ausschluss wirksam; adoptiertes CORE `/5`; Grenzen 500
Dokumente/Lauf und 6 Threads. Der stündliche Task ist registriert und hat zweimal je 500 Dokumente verarbeitet (Rückstand
4.448), ohne Eskalation; die erste Datumssperre auf Produktionsdaten hat gegriffen.

**Status und was er nicht behauptet.** `PARTIAL`. Nicht behauptet: keine Qualifikation und keine Adoption von `content-quality/6`
(die Live-Zugriffsbeobachtung ist nicht autorisiert, es wurde keine Anfrage an Verlage gestellt); die zweite Kontrolle der
Seitenmetadaten und die Textwiederverwendungs-Auswertung auf der Welle sind nicht gelaufen (Metadaten bleiben `PROVISIONAL`
und blockieren nichts); kein Release (CO.RA.PAN hat Vertragsrevision 3 nicht übernommen); keine menschliche Referenz; die
Datumsregel wurde an einem Erwerbstag geprüft, ohne Quartalsgrenze, mit einer Modellfamilie. Kosten von `/5`: etwa jedes
siebte Dokument (14 %) ist `UNSURE` und wird nicht annotiert. Ein Befund: 3 von 216 annotierten Dokumenten werden vom
typisierten Export abgelehnt (Bildunterschrift ohne Einheitentyp `caption`); sie bleiben mit gezähltem Grund aus dem Bündel,
ob Extraktor oder Vertrag sich ändern, ist offen. Ein Regelverstoß von mir: ein `git fetch` im Referenzrepository `corapan`
(Netzaufruf, nur Remote-Refs betroffen), nicht wiederholt.

**Folge.** Die 4.448 verbleibenden Dokumente der Welle laufen in etwa neun Stunden ab; neue Erhebungen werden erst nach
Abschluss und sauberer Entwaffnung aufgenommen; kein Backfill, keine Neuverarbeitung, nichts aus geschützten Mengen. Zu prüfen
bleibt, ob die Taktung mit den CO.RA.PAN-Ruhezeiten im realen Konflikt hält.

**Genau ein empfohlener nächster Lauf.** Zweite Metadatenkontrolle (M2), Textwiederverwendungs-Auswertung und Vermessung des
`/6`-Rahmens an den reservierten Dokumenten der Welle (keine Verlagsanfrage), danach Schließung der Reservierung
`RSV-2026-12-07-1`; die Entscheidung des Operators über die `/6`-Live-Beobachtung (Umfang in Abschnitt 5) ist das Einzige, was
die 14 % `UNSURE` verringern kann.

**Geändert / verschoben / gelöscht.** Geändert: Export und Verarbeitung (`typed_refusal`), Scope-Datei (`ACTIVE`), zwei Tests,
`scripts/date_check_packets.py` (neu), CPD-0057, STATUS, Architektur-INDEX, Ergebnisdatei der Datumsprüfung, dieser Bericht.
Verschoben und gelöscht: nichts. **Unangetastet:** Erwerbung, Speicherung, Backup, Policy-Datei, alle eingefrorenen Dokumente,
CO.RA.PAN, `panhispanic_studies`, reservierte Dokumente, Holdouts.
