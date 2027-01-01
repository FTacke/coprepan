# 2027-01-01 — CO.PRE.PAN: closing the preparation of the Q1 intake (Session D)

```text
Status:              COMPLETE
run_started_at:      2027-01-01T19:27:00+01:00 (order received, about)
timezone:            Europe/Berlin
Kind:                defect repair, verification, qualification from preserved pages, coordination
EXTERNAL_API_USAGE = NONE  (no publisher request, no paid provider)
```

Order: the operator's written order of 01.01.2027 (evening): repair the two `analysis_contract_violation` cases from empty lemmata
and check for a systematic cause, without scientifically unfounded substitute lemmas; verify readiness for 04.01. 08:00 and prepare
unattended operation from 08.01.; check whether the three held Uruguayan outlets can be qualified with reasonable effort; confirm
the incremental backups without new full copies; coordinate the later activation of the shared NLP version.

## 1. Result

`COMPLETE`: the five points of the order are done, and the two checks left for the night passed (sections 2 and 5). Window 1
(04.01.) and the registration of the scheduled task (after it) are follow-ups, not part of this run's result.

## 2. Empty lemmata

- **Cause, systematic:** spaCy's Spanish rule lemmatiser counts the empty string as a candidate when a suffix rule deletes the
  whole word. Both documents held a lone `s` (a typing error for *se*; the symbol of the second). Other words equal to a deleted
  ending (`es`, `as`, `os`, `é`, `á`, …) can be emptied the same way.
- **Repair (CPD-0096):** the exported lemma of such a token is the lower-cased form, which is what the same lemmatiser returns for a
  word no rule reduces. No other lemma changes; stored annotations, fingerprints, sealed states and releases are untouched. The CSD
  intake reads the refused documents again.
- **Continuation:** a refusal is per document; the cycle goes on with the others (it did, with the two refused, since December).
  No refusal of another kind exists in the work index.
- The Morphology session advised against using the form; recorded in CPD-0096.
- **Read on 01.01. 23:41:** working state `w-20270101T201201` built at 21:12 (outcome `OK`), no refused document left, both
  documents in the work index.

## 3. Readiness for 04.01. 08:00

Rehearsed from the primary checkout, outputs in the session scratchpad, nothing written or armed: holds derived; plan of window 1
with 141 outlets and 203 channels, none left out; window record under `QR-2027-Q1-1` accepted by the checks of a start; workstation
environment and all storage roles resolve; scientific stock of 2027-Q1 fresh; no other intake; switch `disabled`; preservation debt
within bounds (10 packs single copy, 7 unmanaged pending packs of the canaries without receipt). Computer: no standby on mains,
Windows updates paused until 31.01.2027, C: 221 GB free, D: 1.5 TB free, 32 GB commit free (at 19:49).

**Unattended from 08.01.:** `intake_scheduler.py check` ready for the slot of 08.01.; the task command builds; not registered.
The runbook now says when window 1 counts as successful and that the start is not before 08:00. Window 1 ends on 07.01. at 08:00.

**Limit:** start and registration are done by a session; the reminders exist only in this session.

## 4. Three Uruguayan outlets

Checked on the 15 preserved pages (AI reading, not human; date patterns tried in a prototype only). **All three stay held**; no
code or configuration changed.

| Outlet | Date rule | Why it stays held |
|---|---|---|
| `uy_agesor` | possible (dateline with an English month, 5/5) | 1 news report, 3 releases, 1 greeting; the adopted extractor loses the lead on 2 pages and takes dateline and comment notice into BODY on 3: needs an extractor version too; all five pages from one section |
| `uy_florida_noticias` | easy (5/5) | 4 of 5 are programme blurbs or releases of the departmental government |
| `uy_inforocha` | easy (5/5) | 4 releases or announcements of the departmental government, 1 self-promotion |

Agesor may qualify on another section; that needs a new authorised fetch. All 15 pages are dated 30./31.12. and would not count
for 2027-Q1.

## 5. Backups

- CSD backup of 31.12. 22:20: incremental, supplemented (43.6 MB), verification complete.
- CSD backup of 01.01. 22:20 (task result 0): incremental, supplemented by 51 files (23.8 MB), one new state; verification
  complete (incremental, 490 results carried), nothing failed or damaged; no new copy beside `lasting` and the fallback.
- CSD preservation of 01.01. 12:00: `PRESERVED`; the lasting copy on the share holds all 13,962 files (3.94 GB), file fixity
  `PASS`. 560 older states are not yet verified on the share (bounded rotation).
- Primary preservation backup 01.01. 08:00, state backup 13:30, workspace integrity 10:00: result 0.
- No new full copy: besides `lasting` each medium keeps one dated fallback copy (D: 30.12., share 27.12.), as recorded when the
  others were removed (`2026-12-30_csd-lasting-copy.md`).

## 6. Shared NLP version (coordination only)

Asked Studies_NLP_Dev and Studies_NLP-Morphology on 01.01.:

- Not yet to be activated: `1.4.0` is a candidate; its final digest comes with the seal in CO.RA.PAN, which waits for the decision
  on `punct/2`, an integration base, a full test run and the project lead's approval. No candidate value is to be pinned here.
- Expected order (a proposal, not a decision): seal → copy and pin here, merged inactive → activation and backfill as one decision
  of the project lead → release. The rehearsal and clearances for `1.3.0` do not carry over to the new digest.
- The overall decision on activation and backfill (`CONSOLIDATED_PLAN.md` §5, panhispanic_studies) is open. The plan asks nothing of
  the press before 08.01.; the Q1 intake is independent.

## 7. Checks

- New test `test_a_document_refused_for_an_empty_lemma_is_read_again_and_carries_the_form`; CSD tests 267 passed; contract, text
  types, scientific pipeline and release export 109 passed.
- One heredoc attempt of this session was refused by the repository hook; nothing ran.

## 8. Open

- 04.01. window 1; 07.01. accounting, own-material verdicts, closing stock, registration of the task; 08.01. first unattended start.
