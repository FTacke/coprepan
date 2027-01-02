# COPREPAN 3.0 — Current Status

**This is the one place that says what actually exists.** Every other document describes a target,
a rule or a plan. If a document sounds as if something were built, and this file says it is not,
this file is right and the other document has a defect.

**2027-Q1 is released, 2027-01-01 (QR-2027-Q1-1, [record](../config/intake/releases/2027-Q1.json); this block overrides older
statements that nothing is released).** Collection 04.01.–31.03.2027, target 2.5 M and ceiling 3 M qualified BODY words per country
and quarter. Nothing is collected yet: window 1 is written and started by a session on 04.01.
([runbook](intake/wave/Q1_2027_WINDOW1_RUNBOOK_2027-01-04.md)). The scheduled task is **not** registered; it is to be registered only
after window 1 has ended successfully. The shared linguistic layers stay off
([start report](agent-runs/2027-01-01_coprepan-q1-release-and-start-readiness.md)), and so does `words_by_form`, the second, named
word count, built 02.01.2027 ([section 11](nlp/MORPH_POST_LAYER.md)).

**CSD full copies retired, 2027-01-01 (in `main`).** No command makes or thins a dated full copy any more; `backup` and `preserve` are the
lasting ones. The share is restore-proven (all 567 states of 01.01.) and its first incremental run passed. The redundant dated copies are removed
(D: nine, share three; 33.26 GB net by file size); one fallback per medium stays (D: 30.12., share 27.12.), and the records of each removed copy
are in `lasting/retired_copies/` ([run report](agent-runs/2026-12-30_csd-lasting-copy.md),
[CPD-0089](decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md), addenda).

**CSD copies and working states, 2026-12-30 ([CPD-0089](decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md);
[run report](agent-runs/2026-12-30_csd-lasting-copy.md)): one lasting copy per medium and one working state a day are SWITCHED ON.**
Cycle and backup since 30.12., 23:56; the share task since 31.12., 17:55, without parallel operation. The lasting copy on D: is verified. The first transfer to
the share is complete and restore-proven (01.01.). The redundant dated copies were removed on 01.01. (block above).

**CSD backup retention, 2026-12-30: 14 daily and 8 weekly copies SUSPENDED the same day, never active; nothing is removed.** The
backup is to become incremental ([CPD-0087](decisions/CPD-0087_csd-backup-retention-daily-and-weekly.md), section "Suspended"). Before the suspension: The operator
adopted 14 daily and 8 weekly copies. **Implemented and tested on synthetic stores; not active:** no production run of this code,
the registered task still runs `--keep 100000` (CPD-0083), nothing has been removed. A read-only check of 30.12. on the real
backup root: nine verified copies, the rule would remove none today. The copies on the share are not thinned.

**Newest state, 2026-12-30, night (this block overrides the ones below where they differ;
[year-end report](agent-runs/2026-12-28_coprepan-year-end-integration.md),
[Q1 preparation](agent-runs/2026-12-30_coprepan-q1-intake-preparation.md)).**
- **`in10` is closed** (30.12. 11:43, `COMPLETED`, verification `PASS`); no follow-up wave. No collection is running.
- **Merged in the day** (`14966a2`): the audit repairs, CPD-0084 to 0086 and 0088, content-quality/12; El Observador reprocessed.
- **Qualification wave 1** (Mexico, Nicaragua): 22 outlets registered, steps a and b done, 14 technically qualified. **No outlet
  is admitted to an intake**; that is the operator's judgement (CPD-0019).
- **2027-Q1 was not released** (released on 01.01., block at the top). Target 2.5 M and ceiling 3.0 M BODY words per country and quarter (operator order of 30.12.).
- **Prepared for Q1, offline tested, never run productively:** quarter release check (CPD-0090), quota steering (CPD-0092),
  the quarter ceiling in the release path (CPD-0095, branch `sci/quarter-cut-release`),
  unattended windows (CPD-0093; no scheduled task is registered), qualification waves `q1-p1` and 2 (nothing registered, armed or
  requested).
- **Candidate, not adopted:** `article_html/0.4.5` (CPD-0091); an independent AI review found article content removed by its first
  table.

**State of 2026-12-27, noon (this block overrides the ones below where they differ;
[run report](agent-runs/2026-12-27_coprepan-wave-in10-and-closure-evidence.md)).**
- **Acquisition is running:** the diversification wave `in10-20261227-72h` (DIA-2026-12-27-1: seven outlets of BO, CL, NI,
  SV, UY; 72 h; at most 3,000 requests) from 2026-12-27 11:44 to 2026-12-30 11:44. **While it runs, `main` changes under
  `docs/` only**; anything else blocks the intake. No result is measured yet.
- **Writer-lock tests** repaired (a test defect under a virtual environment, not a concurrency problem); the retention proof
  refuses a carried verification older than its limit (CPD-0079, amendment). The operator accepted the 30 days and `carried`.
- **Human check of the changed rules** prepared on branch `sci/rules-validation-sample-2026-12-27` (not merged until the wave
  has ended); **nobody has reviewed anything**.

**State of 2026-12-27, night ([run report](agent-runs/2026-12-27_coprepan-operational-closure.md)).**
- **Workstation-only state backed up** ([CPD-0078](decisions/CPD-0078_backup-of-the-workstation-only-state.md)): 571,628
  files, 26.5 GB, 3.0 GB stored on `D:`, restored in full once (0 differences); task `COPREPAN_StateBackup` (daily 13:30).
  **The share copy has not been made yet** (27.12. is a Sunday); the first is due 2026-12-28.
- **Weekly complete check installed** (task `COPREPAN_WorkspaceIntegrity`, CPD-0077). The check of 26.12. counts for that
  day's slot; the next run is due Saturday 2027-01-02.
- **CSD backup verification** ([CPD-0079](decisions/CPD-0079_csd-backup-incremental-verification-and-state-plan-dependencies.md)):
  incremental and resumable, merged. **No production run yet**; the first is 2026-12-27 22:20. The 30-day re-verification age
  and counting carried states as complete are this run's choices.
- **CSD working states:** the plan keeps chain starts and every release dependency (read-only on the real store: 517 states,
  504 candidates, 969 MB). **Nothing moved or deleted; no retention decision exists.**
- **Release 3** is offered for internal research; Studies imported it from the offer (PASS, their report). Its share copy
  follows with the CSD preservation run of 2026-12-28.
- **Next wave:** [prepared then, armed at noon](intake/wave/next_wave_diversification_2026-12-26.md) (block above).
- **Not yet seen:** the fixity plan's first run (28.12.), an incremental closing check of a real intake (no intake has run).

**State of 2026-12-26 ([run report](agent-runs/2026-12-26_coprepan-population-decisions-contract-4-2-and-release-3.md)).**
- **Release 3** `coprepan-csd-2026-12-26.001`: 48,064 documents, 82 outlets, 24,539,136 counted words, manifest `8215bae1…2279`,
  `verify` PASS, `holding: PRESS`. [What changed and what it cannot do](crosscorpus/CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-26.001.md),
  [code book](crosscorpus/CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-26.001.md). Release 2 is unchanged. Studies pins were not changed.
- **Rules in force** ([CPD-0076](decisions/CPD-0076_population-decisions-and-content-quality-10.md)): CORE `content-quality/11`;
  extractors as before. Reader contributions, company sections, shopping sections and Semana's support line are out; archive
  reprints are marked. 324 documents left the working corpus (48,388 to 48,064). Five candidate rules failed and are off.
- **Contract:** CSD text 4.2 adopted ([CPD-0074](decisions/CPD-0074_csd-contract-text-4-2-holding-key.md)).
- **Publishers are never contacted**; access gaps are accepted and balanced with other outlets
  ([CPD-0075](decisions/CPD-0075_no-publisher-contact-accept-access-gaps-diversify.md)).
- **Next wave:** [prepared, not armed](intake/wave/next_wave_diversification_2026-12-26.md). The quarter ends on 2026-12-31.
- **Open:** human review of the rules of 25 and 26 December (release limitations, section 6); arming of a wave; Perfil and La Nación AR
  stay held back.

**Also 2026-12-26, merged to `main` the same night ([run report](agent-runs/2026-12-26_incremental-closing-check.md); the
task and the complete check have followed, see above).**
- **Closing check of an intake** ([CPD-0077](decisions/CPD-0077_incremental-closing-check-and-weekly-complete-integrity-check.md)): the record tables in full; packs, layer answers and
  masters only where new or affected. A recent complete check also counts for the controller's weekly full audit.
  **No production finalizer has run it.**
- **Weekly complete check** (`scripts/integrity_check.py complete`): first complete check of the real workspace on 26.12.
  (`OK`, 2,927 s); the task is installed since 27.12.

**State of 2026-12-25, evening (this block overrides the ones below where they differ;
[run report](agent-runs/2026-12-25_coprepan-qualification-activation-and-press-limitations.md)).**
- **Rules then in force** ([CPD-0073](decisions/CPD-0073_content-quality-9-and-article-html-0-4-4-adopted.md)): CORE `content-quality/9`; extractor `article_html/0.4.2`, for
  `co_el_espectador` `article_html/0.4.4`. Documents processed earlier keep their rule unless the targeted reprocessing named them.
  Qualified by AI reviewers and one day of live observation, **not by a person** ([result](intake/validation/CQ9_RESULT_2026-12-25.md)).
- **Targeted reprocessing done** (2,621 documents): working corpus 47,091 to **48,388 documents**, 24,767,492 counted words. The release is
  unchanged; its [limitations](crosscorpus/CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-22.001.md) list what the new rules would reject.
- **Press studies (OD-20)** approved in principle and in force in the Studies repository (`PHS-D032`). Coverage gaps: a
  [proposal](intake/quality/coverage_gaps_and_mitigation_2026-12-25.md).
- **Still held back:** Perfil and La Nación AR (a registration or subscription wall after some loads); El Observador's
  hidden-element cases (undeclared advertorials).

**Newest state, 2026-12-25 (this block overrides the ones below where they differ;
[run report](agent-runs/2026-12-25_coprepan-audit-merge-fixity-access-losses.md)).**
- **Audit merge:** the cross-corpus audit's changes are on main (`aed3b83`): golden stores of both dataset writers, verify refuses a
  differing `doc_column`, another corpus's store is never written, a null column a segment carries becomes `json` or `str` only.
- **Fixity rotation of the preservation backup** ([CPD-0072](decisions/CPD-0072_fixity-rotation-by-due-date.md), policy 2026-12-25.1):
  a run re-reads what the 90-day due dates require. 42,493 of 49,393 objects fall due together on 2027-02-11; computed, about 1,466
  objects a weekday run until then, 838 afterwards. **No production run with the plan has been seen**; the first is 2026-12-28.
- **Fixity rotation of the dataset copies:** proven on the share (preserve run 2026-12-25, PRESERVATION `PASS`, 64 objects re-read). The run
  took about an hour, almost all of it loading the state, which the 300 s budget does not cover.
- **Access losses:** [study and candidates](intake/quality/access_losses_2026-12-25.md). `content-quality/8` and `article_html/0.4.4` are
  **candidates, not adopted**; the rule in force stays `content-quality/5` on `article_html/0.4.2`, the release is unchanged.
- **Targeted reprocessing under a new extractor or CORE version:** implemented, **nothing activated** (in force stay
  `article_html/0.4.2` and `content-quality/5`). Named documents can be processed once more, replay follows the version each ledger
  row names, and a store can be restated to a per-document version without writing a part. Rehearsed on copies only; the order of an
  activation is in the [runbook](extraction/VERSION_ACTIVATION_RUNBOOK.md). Open: the decision and the qualification of a version.
- **Press studies (Studies OD-20):** [measured facts](crosscorpus/CSD_PRESS_OD20_FACTS_coprepan-csd-2026-12-22.001.md). The BODY figures measure
  agreement with an AI-made reference, not with people.
- **Code book supplements:** recorded in [`CSD_PRESS_SUPPLEMENTS.json`](crosscorpus/CSD_PRESS_SUPPLEMENTS.json); attached to a distribution
  offer only at the next offer change.
- **Open, operator:** the questions Q1 to Q5 of the access study (live observation per publisher class, restricted pages, population,
  publisher permission, adoption and reprocessing); Studies OD-20; the retention of historical working states.

**Newest state, 2026-12-24 (this block overrides the one below where they differ;
run reports [of 22 to 24 December](agent-runs/2026-12-22_coprepan-consolidation-release2-observatory.md) and
[on research readiness](agent-runs/2026-12-24_coprepan-research-readiness-dictionary-and-content-audit.md)).**
- **Contract and documents:** CSD contract text 4.1 is adopted (CPD-0071, revision 4). Release 2 has a
  [code book](crosscorpus/CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-22.001.md), a technical
  [check of the ten press dictionary entries](crosscorpus/CSD_PRESS_DICTIONARY_CHECK_2026-12-24.md) and a
  [content and storage audit](crosscorpus/CSD_PRESS_CONTENT_AND_STORAGE_AUDIT_2026-12-24.md) (recommendation: keep the
  release structure). No release or definition changed.
- **Releases:** two binding internal CSD releases: `coprepan-csd-2026-12-17.001` (29,633 documents) and
  **`coprepan-csd-2026-12-22.001`** (47,091 documents, manifest `d02573c6…5eaee`, `verify --full` PASS, BACKUP copy verified
  2026-12-23). The copies of a release stand in `csd_backup/*/BACKUP_VERIFIED.json` and `csd_backup/preserve_state.json`.
- **Intakes:** `in9b-20261220-48h` is finalised and disarmed (2026-12-22); external acquisition is disabled; no further intake is authorised.
- **Operation:** the audit repairs are merged (`699871c`). CPD-0068 (local-first operation) is merged (`1469224`) and active,
  task `coprepan-preservation-watch`. The CSD backup finishes again: the first complete verified backup since 2026-12-17 was
  written on 2026-12-22 (23:32 Berlin, 510 of 510 states), another one on 2026-12-23 (`csd_backup/2026-12-22`, `2026-12-23`,
  each with `BACKUP_VERIFIED.json`, `ok: true`). A cycle without new data ends `IDLE` and writes no state (cycle status 2026-12-23
  09:12 Berlin; working head `w-20261222T165702`).
- **Backup directories:** the four unfinished backups of 18 to 21 December (13.8 GB) were **deleted on 2026-12-23 at 07:06**
  after proof that the verified backup of 22 December covers them, on the operator's decision. Only `2026-12-17`, `2026-12-22`
  and `2026-12-23` remain in `csd_backup`.
- **Protection copies:** both releases have a verified BACKUP copy (`D:`) and a PRESERVATION copy (share). The PRESERVATION copy
  dated 2026-12-23 was accepted on 2026-12-24 at 12:27 Berlin under
  [CPD-0070](decisions/CPD-0070_csd-preservation-what-a-preserved-copy-is.md); record `PRESERVE_VERIFIED.json`
  (`…/coprepan/csd/2026-12-23`, copy `copy-c0fdc72c…`). It states three levels, and none stands in for another:
  - *Copy:* file fixity PASS, 9,896 files, 2,630,488,184 bytes, no difference from the BACKUP copy (7,791 files compared by SHA-256,
    2,105 content-addressed objects hashed against their names).
  - *Required states:* 6 of 6 verified on this copy: the two releases, `base-1`, `base-2`, and the working states
    `w-20261222T165702` and `w-20261222T164202`.
  - *Historical working states:* 505, of which 3 are verified and **502 are not individually verified on the share**. Their files are
    byte-equal to the BACKUP copy; the record therefore says `verification_complete: false`. They are not called verified anywhere.
- **Fixity rotation:** passes on BACKUP. Its first run on the PRESERVATION copy (2026-12-24) ended `INCOMPLETE` with 0 objects read
  again; the budget was changed in `1a89c97`, and no run with that change has been seen yet (the run of 2026-12-24 12:00
  started before the change; the next regular one is 2026-12-25 12:00). This does not touch the acceptance above.
- **Scientific processing:** the one escalated document (`pe_elperuano`, placeholder publication date of year 1) was
  acknowledged by the operator as excluded for good (`scientific/escalation_decisions.jsonl`, 2026-12-23 07:02 Berlin); it stays
  `ESCALATED`, `needs_a_person` is `false` since 07:49. Result 3 of `CoPrepan-ScientificProcessing` ("a person is needed") is
  therefore out of date. The two documents the CSD refused for an empty lemma are taken in from the next working state
  (CPD-0096, 2027-01-01).
  `publication-date/1` is in force since CPD-0057.
- **Observatory:** the task `coprepan-observatory-export` writes the read-only export every 15 minutes
  ([contract](architecture/OBSERVATORY_EXPORT_CONTRACT.md)); CO.RA.PAN's Observatory shows the current generation from it.
- **Reconciliation:** `COPREPAN_CSDReconcile` ran for the first time on 2026-12-23 at 19:50 (return code 0); next run 2026-12-30.
- **Still open then:** a fixity rotation on the PRESERVATION copy that reads objects (done 2026-12-25, block above); the retention
  decision for historical working states (operator).

**Operating state as of 2026-12-22 about 00:15 (Europe/Berlin; written by the cross-corpus audit repair, branch
`audit/cross-corpus-2026-12-21`; dated history: where it differs from the block above — backup "running since 2026-12-21", "not yet
merged", the escalated document, `in9b` running, four unfinished backups — the block above is the present). It overrides every older
"not activated / nothing runs" sentence below; those are the dated states they name.**
- **The CSD is in productive use since 2026-12-17.** Contract text 4.0 is activated at CO.PRE.PAN (operator addenda of 2026-12-17
  and 2026-12-18; recorded retrospectively in [CPD-0069](decisions/CPD-0069_csd-contract-activation-recorded-retrospectively.md);
  pin `activated: true`). Release `coprepan-csd-2026-12-17.001` is frozen (2026-12-17 10:13, from `base-2`, 29,633 documents,
  386,884 parts, manifest `f9be5012…e6e51`). The workspace store holds 440 states under `csd/store/releases`; the working head
  `w-20261221T231201` (last cycle `OK` 2026-12-21 23:12 UTC, 45,350 documents, intake 118 s) comes from the cycle log
  `csd/status`, 436 cycle lines since 2026-12-17 09:42 UTC. The stock counts 44,758 documents and the CSD 44,756 members plus
  **2 documents it refuses** (`analysis_contract_violation`, empty lemma; audit figures of 2026-12-21; shown in the cycle status
  and the stock report since this repair).
- **Scheduled tasks on this workstation:** `COPREPAN_CSDCycle` every 15 min (last result 0), `CSDCompact` daily 20:50 (0),
  `CSDLifecycle` weekly (0), `CSDPreserve` daily 12:00 (0), `CSDReconcile` weekly (**never ran**), `CSDBackup` daily 22:20
  (**running since 2026-12-21 22:20**, see below), `PreservationBackup` daily 08:00 (0), `CoPrepan-ScientificProcessing`
  every 15 min (last result 3 = a person is needed: one document is ESCALATED, a year-1 placeholder publication date), and the
  intake wave `in9b-20261220-48h` (running until 2026-12-22 11:09). The preservation worker and its supervisor are started by
  hand, they are not scheduled tasks.
- **Protection.** PRESERVATION primary is the institutional share, BACKUP is on `D:`, LEGACY is held (see
  [`storage/INDEX.md`](storage/INDEX.md) header and §22). The release has two protection copies (BACKUP verified 2026-12-17,
  PRESERVATION verified under its own copy id); **the daily CSD backup has not completed since 2026-12-17**: the directories
  `csd_backup/2026-12-18` … `2026-12-21` exist and carry no verification record (the old procedure re-read every object per
  state and exceeded the task's 2 h 50 min limit). `COPREPAN_CSDPreserve` reported `ALREADY_PRESERVED` while the newest verified
  copy was days old. **Repair, on this branch and not yet merged:** one read per distinct object, release-pinned/base/head states
  first, a STARTED marker per copy, the age of the newest verified copy in the preserve status (older than 36 h is an
  attention item, exit 3), and a bounded fixity rotation of both protection copies of the release (`protection_status.json`
  in the backup root; the share is read only when the preserve run has just reached it). Until it is merged and has run once, the statement "the CSD is backed up daily" is **not true**.
- **Not changed by any of this:** the contract bundle, scientific rules, annotations, the one ESCALATED document, the
  two refused documents. Validation debts: see CPD-0069.

**As of 2026-10-08 (after the first real canary): the acquisition pipeline is built, has run once
against five real outlets in a bounded canary, and is not activated.** That run — armed and started
by the operator, 27 requests, 2026-10-08 — preserved 24 answers and **13 article pages, all of one
outlet**; its evidence verifies, and it exposed three defects of our own code and a bot challenge our
classifier did not recognise (§5a). It was `PARTIAL`, not a pass. Five outlets are registered for the canary; 77 are
proposed. Three storage roots are configured on the workstation (runtime, spool and an interim primary
preservation root). The thirteen pages are canary evidence, not corpus material: no extractor is
adopted, nothing is validated, nothing is activated.

**Since 2026-10-09 the defects that canary exposed are repaired and tested offline** (CPD-0019): on synthetic fixtures, a
loopback server and the preserved answers of 2026-10-08 read again — not on any real server. A second canary of the same five
outlets is prepared and waits for the operator's arming; an extended canary of twelve outlets exists as a registration
**proposal** and waits for the operator's review (§5b). A source-discovery inventory joins, for all 82 outlets, the legacy
system's own records with passive research of 2026-10-09: 1 outlet is `ACQUISITION_VERIFIED`, 2 are `QUALIFIED`, none is
operationally stable. **No request was made to any publisher on 2026-10-09.**

**Scientific dataset (CSD), 2026-12-15, branch `arch/crosscorpus-dataset` only.**
- **Status (as of 2026-12-15; SUPERSEDED 2026-12-22: merged, activated 2026-12-17 and running, see the block at the top and CPD-0069):** `IMPLEMENTED` on that branch, `NOT_VALIDATED` as a gate, `INACTIVE`.
- **What exists:** CO.PRE.PAN's own implementation of the joint draft contract `crosscorpus-scientific-dataset/v1` (text
  3.3). Since 2026-12-15, text 3.3 and the CSD stack are taken over locally (CPD-0061) and **adopted jointly, not
  activated**: CO.RA.PAN's operator record is D209. The pin status is `ADOPTED`. Text 4.0 (R4.1–R4.10 except the deferred
  R4.3) is adopted jointly the same way (CPD-0062, D211, digest `7150c214…`) and integrated in every reader, verification and
  qualification path; R4.5 point 1 stays open. Clean baseline: development releases incl. `full-1` are temporary, the
  release history starts without a predecessor, nothing is migrated or deleted yet. Validation debt stays open (nothing frozen
  in production, no gate validation, S8 open).
- **Phase III (2026-12-15):** an incremental intake (`csd/press_incremental.py`, work index `csd/work_index.py`). It reads
  only the ledger bytes after a verified cursor, the packs of the new fetches, and the relation subjects and groups that
  changed. Its equivalence with the Phase II reference and its costs are in
  `docs/agent-runs/2026-12-15_coprepan-csd-phase3-scalable-operation.md`.
- **Phase III closure (2026-12-15):** the following are implemented and qualified in scratch:
  - an incremental freeze validation that carries unchanged bindings only from a proven predecessor; its binding files are
    byte-equal with the full path in 14 of 14 steps;
  - a recovery of orphaned writer locks that needs a provably dead owner;
  - a regular compaction run;
  - a lifecycle plan with N = 8;
  - a controlled copy;
  - one hash per object in the archive package;
  - a cycle runner.

  Nothing is activated; the activation guide is `docs/crosscorpus/CSD_PRESS_ACTIVATION_GUIDE_2026-12-15.md`. Report:
  `docs/agent-runs/2026-12-15_coprepan-csd-phase3-closure.md`.
- **Layer statuses (2026-12-17, CPD-0063):** the operator raised `metadata` and `reuse` from `PROVISIONAL` to
  `ACCEPTED_WITH_LIMITATION`. In the workspace store this was applied by `csd_press restate-status` as the working state
  `base-2` (from `base-1`; rows byte-identical, `verify --full` PASS). The ledger's `PROVISIONAL` metadata label is unchanged.
- **What was measured:** it was qualified on a pinned real data state, in scratch stores outside the workspace. A full build
  of 29,633 documents was byte-equal with the 2026-12-10 analysis export. An 8-state incremental chain ended identical to
  the full build. Compaction, retirement, withdrawal and packaging were tested on isolated copies. Its evidence:
  `docs/crosscorpus/CSD_PRESS_QUALIFICATION_2026-12-14.md`.
- **What does not exist (2026-12-15 state; SUPERSEDED 2026-12-22 — a release exists, the cycle runs, the workspace holds a
  store of 440 states, the branch is on `main`; see the top block):** no release exists, nothing runs in production, and no store exists in the workspace. No decision
  activates anything (CPD-0061 is a local take-over only). It is not on `main`.

**Local-first operation against share outages, 2026-12-20 (CPD-0068; branch `ops/local-resilience-2026-12-20`).**
- **Status:** `IMPLEMENTED` and qualified offline by tests; `NOT_VALIDATED` in a real outage; **active since 2026-12-22**
  (merged as 1469224, resource policy `2026-12-20.1`, task `coprepan-preservation-watch` registered). No intake has run under it yet.
- **What exists:** dual-copy bounds, a start without the share (`DEFERRED_LOCAL`), disarm at acquisition end, one
  ledger-writer lock, the worker's spool release and `ensure`, local units (`LOCAL_VERIFIED`) and their processing with the basis
  recorded and export excluded. Detail: [`docs/storage/INDEX.md`](storage/INDEX.md) §23.

**Asynchronous preservation, 2026-12-19 (CPD-0065; offline work only).**
- **Status:** `IMPLEMENTED` offline, qualified offline by tests and a calibrated model, `NOT_VALIDATED` on the real share, `INACTIVE`.
  **No request was made to any publisher; the PRESERVATION share was neither read nor written; no worker process was started on the workspace store and no scheduled task exists (state of 2026-12-19; since then the worker is started by hand and the CSD tasks are registered, see the top block).**
- **What exists:** a preservation worker (`src/coprepan/preservation_worker.py`, CLI `scripts/preservation_worker.py`) that preserves packs
  the controller hands over and writes receipts, never the ledger; `intake-controller/6` applies the receipts (the controller stays the
  ledger's only writer), derives, and does no share transfer when handing over; the finalizer reads scoped records, replays the ledger
  once, resolves the manifest cache once and records per-stage seconds. Design, ownership table, failure matrix, comparison and activation
  prerequisites: [`docs/intake/preservation_async_design_2026-12-19.md`](intake/preservation_async_design_2026-12-19.md).
- **What was measured:** only small-scale mechanics in tests (a first request waits at least 6 × 30 s in `/5` and at most 45 s with the worker;
  the controller made 0 promotions with a worker). The 24-hour comparison is a **model** calibrated to `in7-20261218-24h` (its `/5` wait of
  6,000 s against 5,083 to 5,874 s measured), not a measurement. The 3 h of the finalizer in `in7` are **not explained**; the next intake's receipt will
  carry `stage_seconds`.
- **What does not exist:** no plan names `/6`; no `in8`; no production proof; the finalizer's local audit is unchanged (D-F1 open); the
  structural flag for regional general dailies and the exile-Cuban/weekly profile separation of CPD-0064 are decided but not implemented;
  the 70 qualification fetches are still `PRESERVATION_PENDING` (weekday, `preserve-deferred`, then Session E's unit builder).

**Acquisition readiness, 2026-12-19 (Session D; offline work only; finding NOT READY).**
- **Status:** `IMPLEMENTED` and tested offline, `INACTIVE`. Nothing was started, armed or registered; no publisher request; no hold, plan, authorisation or policy changed.
- **What exists:** the preservation worker's supervised start and stop, a readiness check and a task installer (written, never run) and `scripts/measure_async_gain.py` (design §8.1); a worker fix (the hourly budget is
  written after every pack); selection repairs (`url_path_month` and evidence ranking in `quarter*.py`, an allow rule for `mx_noroeste`); the outlet field `editorial_profile` of CPD-0064 (closed vocabulary; not in the pinned exchange or CSD tables);
  `scripts/preserve_qualification_backlog.py` (a weekday step, not yet run). Full suite 2,824 passed, 20 skipped.
- **Not done:** the plan `in8` is a draft ([`docs/intake/next_acquisition_plan_2026-12-19.md`](intake/next_acquisition_plan_2026-12-19.md)); no production proof of the worker; the selection effect is unmeasured;
  the 70 qualification fetches are still pending. Run report: [`docs/agent-runs/2026-12-19_coprepan-acquisition-readiness-async-preservation.md`](agent-runs/2026-12-19_coprepan-acquisition-readiness-async-preservation.md).

**Access-detection consolidation, 2026-12-19 (CPD-0067; second Session E run; nothing adopted).**
- **Status:** diagnosis and development signals `IMPLEMENTED` offline (`src/coprepan/page_signals.py`, in no ruleset), `NOT_VALIDATED`, `INACTIVE`. **No request was made to any publisher** (the brief's 18 transport requests per outlet buy about one rendered page;
  the offline scope was completed); no hold, adoption, unit, ledger or stock row changed.
- **Result:** for `uy_ladiaria`, `es_el_mundo` and `mx_noroeste` the stored pages decide nothing beyond what `/5` already does (the expected additional CORE yield of a defensible offline rule is 0 documents); `/6` stays unqualified, `/7` a candidate.
  The 17 false `paid_teaser` rejections of `es_el_mundo` have a narrow repair signal (REJECT → UNSURE only). The qualification import is approved in principle; its authorisation record waits for a form decision.
  [`ACCESS_CONSOLIDATION_RESULT.md`](intake/quality/access_consolidation_2026-12-19/ACCESS_CONSOLIDATION_RESULT.md), [amendment 1](intake/qualification_import_design_amendment_1_2026-12-19.md).

**Source requalification, 2026-12-19 (CPD-0066; development candidates only, nothing adopted).**
- **Status:** candidates `IMPLEMENTED` and tested offline, `NOT_VALIDATED` as adoptions, `INACTIVE`. **No request was made to any publisher; no unit, ledger row or stock row was written.**
- **What exists:** `article_html/0.4.3` (a candidate beside the adopted `0.4.2`: the repeated Drupal paragraph components of one article read whole; `body-templates/2`),
  `content-quality/7` (a candidate beside `/5`: the page's own platform access class on `www.nacion.com`, a brand-content address rule, the free-quota switch off), and an
  independent test on 52 fresh documents against a sealed **agent** reference (not human gold). Result: BODY met for both outlets (`co_el_nuevo_siglo` recall 0.679 → 1.000), regression met
  (4,716 of 4,759 development pages identical, the 43 that differ are all of the two outlets), **CORE criterion not met for either outlet, so both deferrals of CPD-0048 stay**. None of 12 metered pages was judged CORE.
  [`docs/intake/validation/source_requalification_2026-12-19/REQUALIFICATION_RESULT.md`](intake/validation/source_requalification_2026-12-19/REQUALIFICATION_RESULT.md); open decisions:
  [`OPERATOR_DECISIONS.md`](intake/validation/source_requalification_2026-12-19/OPERATOR_DECISIONS.md).
- **Qualification articles into the working state:** a builder and design exist (`docs/intake/qualification_import_design_2026-12-19.md`), a **proposal**: no unit is written and any unit is refused until
  an authorisation record names the runs. Measured 2026-12-19: 18 items deliverable (`qa-1`, `qa-2`), 30 waiting for `qr-1`, 18 pending.
- **Yield causes** of `uy_ladiaria`, `es_el_mundo` and the low-yield new outlets: [`docs/intake/quality/source_yield_causes_2026-12-19.md`](intake/quality/source_yield_causes_2026-12-19.md).
- **What does not exist:** no per-outlet extractor switch in production (the extractor is fixed in `adoption`, `scientific_processing`, `scientific_stock` and the CSD press), so a lift of either hold has no path yet.

**Outlet feature table v2, 2026-12-30 (branch `sci/yearend-outlet-table-2026-12-30`, not on `main`).** `IMPLEMENTED` offline, not consumed: `coprepan-outlet-profile/v2` states value, status, evidence and validity per outlet and feature for one registry state ([interface §7](corpus_supply/OUTLET_PROFILE_INTERFACE.md)). No registry, plan, contract or collection change.

**Quota steering, 2026-12-30 (branch `sci/q1-steering`, not on `main`; CPD-0092).** `IMPLEMENTED` offline and tested on loopback fixtures, `NOT_VALIDATED` live, `INACTIVE`: it acts only for a plan with a `quota` block, and no plan has one. `coprepan.quota` (sampling before fetching at a recorded rate per outlet and day, ceiling brake), the gate in `intake-controller/5` and `/6`, the stock's target by quarter (2.0 M to 2026-Q4, 2.5 M from 2027-Q1 with a 3.0 M ceiling) and `exact_copy_words`. `coprepan.quarter_selection` (the exact cut) is not wired into a release. *(Superseded 2026-12-31 by the next paragraph.)* The plan derivation does not write the block yet. No request, plan, authorisation or switch changed.

**The quarter ceiling in the release path, 2026-12-31 (branch `sci/quarter-cut-release`, not on `main`; CPD-0095).** `IMPLEMENTED` offline and tested on synthetic stores, `NOT_VALIDATED` on real data, `INACTIVE`: it acts when a CO.PRE.PAN release is frozen, and none exists. `csd.release.freeze_release` cuts the named members with `quarter-selection/1` per quarter and country, leaves out undated members whose fetch does not prove a quarter without a ceiling, and records both in the release (read-only count on `coprepan-csd-2026-12-26.001`: 0 undated members); `freeze` refuses and `verify` reports a release above the ceiling; a native export release refuses quarters with a ceiling. Open: whether a later release of a quarter keeps the members of an earlier one (today it may not). Collection, processing and every working state are unchanged.

**Source discovery portfolio, 2026-12-17 (merged into `main` the same day from branch `discovery/2026-12-17-source-portfolio`).**
- **Status:** `IMPLEMENTED` offline (diagnosis and preparation), `NOT_VALIDATED` live, `INACTIVE`. **No request was made to any publisher; no registry, hold, policy or plan was changed.**
- **What exists:** the passive research inventory of 2026-12-17 (145 known hypotheses, 102 research records, 203 routes) transferred unchanged and hash-pinned; a derived, deduplicated and prioritised candidate inventory with a finding class, state, decision, next step and approvals per entry (`config/source_discovery/portfolio/`); an ordered qualification program with stage ladder, gates and a request cap taken from a precedent; a builder (`scripts/build_discovery_portfolio.py`) that reconciles the research against the repository in four groups (frozen-baseline claims, pinned to the evidence as it was, report DRIFT instead of failing when the repository legitimately changes; each research file against its own summary; invariants; today's observed state) and continues incrementally: a later research file is appended to `inputs.json`, joined by entry key, and a record no review layer assigns yet waits in tranche `U_NEW_RESEARCH_UNASSIGNED`. Regional newspapers are ordinary candidates: regional orientation is a filterable attribute (`REGIONAL`/`NATIONAL`/`NOT_ESTABLISHED` plus a geographic base), not a special profile, stratum or priority factor. Current outputs: version `2026-12-19.1` (rebuilt from the repository of 2026-12-19, entries unchanged, note `docs/intake/qualification/portfolio_rebuild_2026-12-19.md`); `2026-12-17.2` is superseded and kept, `.1` stays as history. Report: `docs/agent-runs/2026-12-17_coprepan-discovery-source-portfolio.md`.
- **What it does not claim:** that any route works, that any new source is eligible or independent, any expected yield (words are `NOT_YET_MEASURABLE`), or any authorization. Every live step needs the gates the program names.

**Delivery of 2026-12-27 in the portfolio (branch `sci/source-qualification-2027q1`, not on `main`).** `IMPLEMENTED` offline, `NOT_VALIDATED` live, `INACTIVE`; no request, no registration, no switch changed. An external research delivery (160 candidates of seven countries, third-party authored) is kept unchanged in `docs/corpus_supply/research/external_2026-12-27/`, converted by `scripts/convert_deep_discovery_2026_12_27.py` into a second research file, and reconciled: one portfolio status per candidate, a review layer (`reviews_2026-12-27.json`) with tranches and a qualification shortlist, outputs `2026-12-27.1` (older versions stay). Superseded the same evening by CPD-0080 (population decisions): revision `2026-12-27.2` (rules/3) holds 104 qualification candidates (82 in four proposed waves, 22 waiting), 34 held, 1 news agency not collected; outlet metadata extended and a side table added ([interface](corpus_supply/OUTLET_PROFILE_INTERFACE.md)). None newly registered, qualified or collection-ready. Same branch: `content-quality/12` (El Observador) passed its blind AI review and is adopted there ([result](intake/validation/CQ12_RESULT_2026-12-27.md); in force only after the merge, reprocessing not run); the own-editorial-material gate holds every Chiapas Paralelo document until a verdict is recorded (CPD-0081). Reading aid: `docs/corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.2.md`.

**State of scientific processing (2026-12-10, Session_E; CPD-0060, building on Session_D's CPD-0059). Dated history, as of
2026-12-10 ("no release" below is superseded: two CSD releases exist, see the top block). For the present state read the top block.** `scientific-processing/3` processes the closed runs of a running acquisition: each run
is admitted by its `exchange/v1` unit file (verification `PASS`, authorised intake, every named pack sealed with the stated bytes
and digest), never from an open pack or the controller's files; the terminal rows of `/2` stand (nothing is processed again). Ticks
every 15 minutes, 500 documents and 6 threads per batch, never two at once, CO.RA.PAN first. After each tick that ran, a write-once
**scientific stock** (`<workspace>/scientific/stock/history/`) gives acquisition the qualified BODY words per country, outlet and
publication month of the quarter (shared counting rule, once per document; target 2,000,000 per country and quarter), with
unqualified, held, duplicate, reused and pending documents beside it. Before the wave of 2026-12-11: 3,895 documents and 1,906,874
BODY words in 2026-Q4 (2,023,473 at the wave's start). **After the 72-hour wave (final stock `20261214T140430Z`, closed 2026-12-14):
29,634 documents and 15,397,848 BODY words = 38.5 % of the 40,000,000 target, no country at target (ar 97.1 %, uy 8.9 %, Costa Rica 0
under two source holds); December holds 60 % of the words. The processing followed the acquisition for 77.6 hours (64 units, none
refused, 0.845 s per document, one escalated document with a year-1 date, no resource telemetry); the processing chain is
conditionally fit for permanent operation, the corpus is not fit for a release. Storage census of the artefact classes (about 20 GB
workspace): nothing changed.** `typed-projection/2` keeps 21 BODY articles in the typed export that a mistyped module caption excluded.
`content-quality/6` is **not qualified** (0 publisher requests). Second metadata control: section labels and agency credit **not
usable** (systematic layer errors), the AI declaration usable as a selection basis; `text-reuse/2` `near_identical` and
`contained` qualified for precision. `RSV-2026-12-07-1` is closed. Metadata stay provisional; no release (contract revision 3 not
jointly adopted). Report: [`2026-12-10 continuous processing`](agent-runs/2026-12-10_coprepan-continuous-processing-stock-and-qualification.md).

**State of scientific processing (2026-12-09, Session_E; CPD-0057, CPD-0058).** The operator **adopted `content-quality/5`** as the CORE definition (BODY stays `article_html/0.4.2`).
Processing admits only articles whose original publication date lies in the quarter of their acquisition (`publication-date/1`;
independently checked on 70 documents of the wave: 0 of 60 `IN_QUARTER` outside the quarter, 0 date differences; one day of
acquisition, no quarter boundary met). `scientific-processing/2` is **`ACTIVE` since 2026-12-09** and runs hourly for new, completed
and disarmed intake only (500 documents per run, 6 threads, CO.RA.PAN first; backlog 5,448 documents of `in4-20261208-24h`, no
backfill). It rests on a real processing proof of 280 documents (0 failures, idempotent, valid typed export). `content-quality/5`
leaves about one document in seven `UNSURE` (not annotated). Documents of the wave are still **reserved** (`RSV-2026-12-07-1`, open)
for the test of `content-quality/6` (not qualified, not adopted; its live access observation is not authorised) and for a second
metadata control. `section-map/2` is checked; page-level metadata stay provisional. No release (state of 2026-12-09; superseded: CSD releases
exist since 2026-12-17 under text 4.0, see the top block): contract revision 3 is not jointly adopted. Reports: [`2026-12-07 adoption`](agent-runs/2026-12-07_coprepan-adoption-quarter-and-activation.md),
[`2026-12-09 proof and activation`](agent-runs/2026-12-09_coprepan-wave-processing-proof-and-activation.md).

**State of the scientific processing path (as of 2026-12-04, Session_E; CPD-0048 to CPD-0050).** The BODY extraction is
**scientifically adopted** in its qualified scope (`article_html/0.4.2` + `body-templates/1`, `body-quality/2`, `text-types/2`,
`content-quality/4`; recall 97.2 %, precision 97.0 % on the independent qualification; title and subtitle usable as populations with
stated quality, subheading and caption not), with live tickers, `co_el_nuevo_siglo` and `cr_la_nacion` deferred as scientific holds
(source-hold register; not acquisition holds) — CPD-0048. **Normalisation and NLP are implemented** (`text-normalization/1`; CO.RA.PAN's
instrument `es_dep_news_trf` 3.8.0 on spaCy 3.8.15 with the `es_core_news_lg` NER sub-layer, reused read-only, nothing installed;
`press-unit-free-segmentation/v1`) and technically shown on 182 development documents of 91 outlets: 0 failures, a valid typed
bundle, deterministic, and 0 differences against CO.RA.PAN's own annotator on 35,407 tokens — CPD-0049. `content-quality/5` (the CORE
access repair) is a **candidate** with an interim rule (no positive CORE where free access is not evident) and a frozen
requalification design on the protected reserve, which stays closed — CPD-0050. **Nothing is activated**: the stage states below are
implementation states; regular automated processing, a release under the joint contract (not jointly adopted: CO.RA.PAN has not
merged revision 3) and the reserve's opening are the operator's. Extraction stays `PARTIAL` in the table (no date parser on 2026-12-04; since CPD-0057, 2026-12-07, `publication-date/1` in `src/coprepan/publication_date.py` is in force) although
its BODY is adopted. Report: [`2026-12-04`](agent-runs/2026-12-04_coprepan-scientific-pipeline-nlp.md).
**Since Session_E's second run of 2026-12-04 (CPD-0052, CPD-0053):** the reserve (154 documents) was opened on the operator's
authorization after a pushed precision freeze, **only** for the CORE requalification: the CORE agent reference is built (yes 119, no
28, unsure 7) and the metadata agent references (section-map table 313 entries, 156 holdout cases, 16 reuse pairs); the **expert
check is prepared, not performed** (one review page, 87 items), so nothing is sealed or scored — `/5` stays a candidate under the
interim rule and all metadata stays provisional enrichment. Paywall diagnosis on development pages: no new candidate; a 30-page real
access check is proposed for authorization. Regular scientific processing is implemented with a versioned scope that is **INACTIVE**
(the regular run refuses). Report: [`2026-12-04 requalification`](agent-runs/2026-12-04_coprepan-core-requalification-metadata.md).
**Since Session_E's run of 2026-12-07 (CPD-0054, CPD-0055):** the expert check was replaced by an autonomous reference control
(the human gate is `NOT_PERFORMED`; the references are agent references, never human gold). The CORE reference is sealed and scored:
`content-quality/5` lowers false accepts among accepted pages from 7.9 % to 3.3 % but leaves eight outlets without positive CORE on
the reserve, so **its adoption is the operator's and `/4` stays the adopted definition** under the interim rule. Metadata:
section-map/1 is not qualified, the `exact` text-reuse relation is qualified for precision only, the other components are not
qualified. **Publisher requests:** one bounded access check of five outlets (274 requests) was authorised, run and consumed; the
switch is `disabled` again. `content-quality/6` is an untested candidate. Regular scientific processing now exports from its own
ledger and stays **INACTIVE**. Report: [`2026-12-07`](agent-runs/2026-12-07_coprepan-autonomous-control-and-access-check.md).
**Collection scope since 2026-12-07 (CPD-0056):** only articles of the current calendar quarter, by their original publication date
(`quarter-scope/1`). The one authorised 24-hour wave is `in4-20261208-24h` under `intake-controller/4` (`DIA-2026-12-07-2`),
**ran 2026-12-08/09**: 8,000 requests, 5,850 article pages (all of the current quarter, mostly new), all preserved, backed up and
verified, disarmed cleanly; the total budget ended the collection about 8 hours early and no backlog was reached (defects and
recommendation in the report). **No intake is armed and no permanent acquisition is active.**
Report: [`2026-12-07 24-hour wave`](agent-runs/2026-12-07_coprepan-24h-intake-wave.md).
**Since 2026-12-10 (CPD-0059), prepared and not yet run:** `intake-controller/5` steers collection by the qualified BODY words of
the quarter (target 2,000,000 per country), with limits over any 24 hours, and delivers each cycle as a closed unit that
processing reads while the intake goes on. One 72-hour wave is authorised (`in5-20261214-72h`); until it is armed, no intake is
armed. Tested offline and in an offline comparison only.

**Current state (as of the readiness run of 2026-11-14; this paragraph is the current one, the dated paragraphs below are history;
it only restates what §3, §5 and storage index §21 record):** nothing has been requested from any publisher since the 24-hour intake
of 2026-10-10/11 (§5g); the switch is `disabled`; no stage is validated or activated; every gate of §5 is as it was. Since CPD-0033
CO.PRE.PAN's shared I/O is bounded and yields to CO.RA.PAN: a tracked resource policy, a persisted back-off in front of the share,
CO.RA.PAN's observation of the share as caution-only advice, quiet windows, `PAUSE_IO`, free-space floors; the regular backup is
incremental (one listing of each root, stated evidence reuse, a fixity slice on both roots) instead of re-hashing the whole primary
every day; a promotion lists its area once instead of reading every manifest; the intake controller is `intake-controller/2` (bounded
pending, pause, a finalizer scoped to its own packs, a tick that does not contact the share). **All of it is qualified offline only:**
the PRESERVATION share refused this workstation's logons for most of the run (CO.RA.PAN observed `AUTH_REFUSED` from
2026-11-14T06:57Z to 08:03Z; afterwards it caught up on the share and CO.PRE.PAN left it alone), so nothing of it has run against the share, and the coexistence with CO.RA.PAN's load is constructed and simulated,
not measured. **The joint release contract is no longer split:** this repository pins draft revision 2 (`429f55eb…442255`) like CO.RA.PAN, its own checks reproduce all 93 cases and 30 pattern vectors (CPD-0034); the bundle stays `DRAFT` and not jointly adopted. Report:
[`2026-11-14`](agent-runs/2026-11-14_coprepan-architecture-storage-contract-and-acquisition-readiness.md).
**Since the follow-up of the same day (CPD-0035):** automatic maintenance on shared storage runs Monday–Friday only, from 08:00
Europe/Berlin (after CO.RA.PAN's night window), enforced in code; the scheduled task `COPREPAN_PreservationBackup` is re-timed to
weekdays 08:00; the backup's health counts missed weekday slots and separates a planned pause, a deferral and a failure; a scheduled
run never turns itself into a FULL run (`NEEDS_FULL_AUTHORIZATION`); new preservation transfers wait while CO.RA.PAN is degraded,
slow or recovering, local acquisition goes on within the pending bounds, and the backlog is caught up at most 200 packs an hour; the
manifest cache is never warmed by a burst. A first bounded intake (`in2-20261114-canary`, seven outlets, three hours) is
**prepared, not authorized** ([preparation](intake/canary/in2-20261114-canary_PREPARATION.md)). Still offline-qualified only; the
first real evidence is the scheduled backup of 2026-11-16 08:00. Report:
[`2026-11-14 follow-up`](agent-runs/2026-11-14_coprepan-backup-calendar-acquisition-readiness-closure.md).
**Since the source-health run of the same day:** the canary `in2-20261114-canary` is **authorized by the operator's brief of
2026-11-14** (one intake, seven outlets, 3 h, 300 requests) and **not yet run** — its preconditions (a weekday, the first verified
incremental backup, the cache seed) cannot hold before Monday 2026-11-16; the record is prepared. A
[source-health matrix](intake/source_health/source_health_2026-11-14.md) of all 145 documented outlets from stored evidence: of the
87 qualified, 59 `READY`, 8 `READY_WITH_LIMITATIONS`, 4 `REPAIR_REQUIRED` (extraction), 15 `REQUALIFICATION_REQUIRED` (no new article
in 24 h: archive or section channels), 1 `HELD`; none `OPERATIONALLY_STABLE`. The October intake left 1,792 of 4,412 new articles
unfetched (the per-outlet cycle allowance, and outlets served one after another). A 24-hour wave is
[prepared, not authorized](intake/wave/in2-24h-wave_PREPARATION.md). Report:
[`2026-11-14 source health`](agent-runs/2026-11-14_coprepan-source-health-and-24h-wave-preparation.md).
**Since the weekend qualification of 2026-11-14/15** (delegated records `DOA-2026-11-14-2` and `DOA-2026-11-15-1`; CPD-0036,
CPD-0037, CPD-0038): eight qualification waves asked 99 registered outlets **for real** -- 1,100 transport requests of at most
1,600, 601 item requests, robots, Crawl-delay and every hold kept; the switch is `disabled` again after each. Their 1,018 answered
fetches (112 packs, 51 MB) are **`PRESERVATION_PENDING` in the runtime workspace on `C:`, none `RAW_PRESERVED`**; the promotion
(`canary_driver preserve-deferred`) waits for a weekday and every shared-storage gate. A
[six-dimension source matrix](intake/qualification/weekend_qualification_2026-11-15.md): 72 outlets `QUALIFIED`, 9
`QUALIFIED_WITH_LIMITS`, 18 `NOT_QUALIFIED`, each with its reason. Built and tested offline, **not run for real yet**:
`canary-driver/8` and `intake-controller/3` with incremental workspace checks instead of the whole-workspace diagnose at every
stage, outlets interleaved, allowances per outlet (CPD-0037); a candidate extractor `article_html/0.1.0` and a candidate
content-quality gate `content-quality/2` (CPD-0038, **candidates, not binding**: 97 of 100 accepted pages good in a blind control, the scientific
activation is the operator's); a [validated draft plan](intake/wave/in2-24h-wave_REVISION_2026-11-15.md) of the 24-hour wave under
/3, not authorized. Report: [`2026-11-15 weekend`](agent-runs/2026-11-15_coprepan-weekend-source-qualification.md).
**Since the Phase-3 integration of 2026-11-15** (CPD-0039; offline, no publisher request): the operator's decisions are in force --
CORE is text quality, not origin or metadata; AI and agency texts are wanted; unknown is not negative; IPTC Media Topics / Genre
are the reference taxonomies. Built as **candidates, nothing validated or activated**: `extraction/2` with the unit kind `subtitle`
and the `ai_summary` module, extractor `article_html/0.2.0` (BODY unchanged on 4,734 of 4,759 stored pages; the 25 others lost a
machine summary); `section-map/1` on a pinned IPTC extract; layers for scope, genre placement, declared genre, AI disclosure,
agency credit and text reuse (`enrichment`, `editorial-metadata/1`); `content-quality/3` (`machine_text` withdrawn: 4,066 accepted
against 4,017, exactly the 49 AI-declared pages more). The native export stays on `extraction/1` until the joint contract names
`subtitle` (a [change request](crosscorpus/SUBTITLE_UNIT_KIND_CHANGE_REQUEST_2026-11-15.md)). A
[human review sample](intake/quality/phase3_review_2026-11-15.md) waits for the operator. Report:
[`2026-11-15 phase 3`](agent-runs/2026-11-15_coprepan-phase3-text-surfaces-iptc-provenance.md).
**Since the Phase-3 repair of 2026-11-15** (CPD-0040; offline, no publisher request), after the operator's reading of that sample:
the preferred candidates are `article_html/0.3.0` (the title is the stated headline's `h1`, never a logo, site name or section
label -- otherwise unknown; no event fields, newsletter boxes, repeats, captions or far marked blocks as subtitle; **BODY identical
on all 4,759 pages**), `agency-credit/2` in `editorial-metadata/2` (the agency's role and the declared use of its material apart)
and `text-reuse/2` (`exact` · `near_identical` · `contained`: of 192 cross-outlet pairs 9 exact, 102 near-identical, 81
contained). CORE decisions under `content-quality/3` and every other layer record measured identical on every page. Still
**candidates, nothing validated or activated**; the review sample is now a collection of known errors, and the acceptance is a
[blind control](intake/quality/phase3_blind_control_2026-11-15/README.md) of 70 cases, frozen, waiting for the operator. Report:
[`2026-11-15 phase-3 repair`](agent-runs/2026-11-15_coprepan-phase3-repair-blind-control.md).
**Since the BODY quality run of 2026-11-15** (CPD-0041; offline, no publisher request, no model call): the preferred extractor is
`article_html/0.4.0` on `extraction/3` -- 0.3.0's title surface and container, the BODY selected block by block with every decision on
the block (form controls never the article; page modules by markup, production notes, long repeats, outlet templates from a
pinned digest table, label headings and repeated labels out; the lead and stated-body paragraphs in). BODY changed on 2,286
of 4,759 pages; CORE under `content-quality/3` 4,066 -> 4,067 accepted (26 out, 27 in); every other layer the same value;
within-outlet text-reuse relations of page furniture gone (547 -> 293). `body-quality/1` reports what is left (332 pages
`residual_suspect`). No LLM stage. Still **candidates, nothing validated or activated**; the acceptance is a
[BODY control](intake/quality/body_quality_control_2026-11-15/README.md) of 45 cases, frozen. Report:
[`2026-11-15 BODY quality`](agent-runs/2026-11-15_coprepan-body-quality.md).

**Since the BODY control review of 2026-11-16** (CPD-0042; offline, no publisher request, no model call): the operator's verdicts
are in the control's filled form, held apart by basis (83 confirmed by the operator, 46 verified from the stored pages, 6 the
agent's, none open) and committed before the key was opened. `article_html/0.4.0` deleted **no article text** in the control (0
false deletions, random and targeted); residue 2.2 % of the random BODY words. Three bounded repairs, as new versions beside the
old: `article_html/0.4.1` (no cut-off copy of a BODY block's beginning included; a teaser card inside the article no longer costs
the lead -- 45 pages), `content-quality/4` on `content-features/2` (completeness against the stated articleBody as text; a declared
live blog is live coverage) and `body-quality/2`. CORE 4,067 -> 4,074 (19 in, 12 out, each read). The preferred candidates now;
**nothing validated or activated** -- the scientific acceptance and three questions on structured text, the word definition and
script-rendered pages are the operator's. Report:
[`2026-11-16 BODY control review`](agent-runs/2026-11-16_coprepan-body-control-review.md).

**Since the final BODY/CORE pass of 2026-11-16** (CPD-0043; offline, no publisher request, no model call): development of the
BODY extractor and the CORE gate is closed. The preferred extractor is `article_html/0.4.2` (the stated articleBody read as text;
an interview outside `<p>`; a linked paragraph built as prose; the lead behind the opening caption): 53 pages, 107 blocks added,
none removed, each read; CORE under `content-quality/4` 4,074 -> 4,075; no metadata layer or text-reuse relation changed.
`content-quality/4` and `body-quality/2` unchanged. The open questions are measured, not decided (prose-only counting would flip 27
CORE decisions; white-space words 10; no stated-body fallback). A **local reviewer** exists (`scripts/body_review.py`: frozen
package outside the repository, blind cases, event log, machine labels after closing, export, scoring) with a **prepared,
unreviewed** validation package of 120 cases (package `a24462c3c84a7691b2ab12d7`). **Nothing validated or activated.** Report:
[`2026-11-16 BODY final and reviewer`](agent-runs/2026-11-16_coprepan-body-final-and-reviewer.md).

**Since the validation design run of 2026-11-16** (CPD-0044; offline, no publisher request, no model call): the 120-case package is
`DEVELOPMENT_DIAGNOSTIC / NOT_INDEPENDENT_HOLDOUT` -- every stored page (4,759, 91 outlets) was read by development. An independent
validation is **planned, not run** ([guide](intake/validation/README.md)): new documents of the 81 qualified outlets after the
development cutoff (document- and time-disjoint; no outlet outside development is reachable), 2 per outlet in two replicates,
against the baseline `article_html/0.3.0` + `content-quality/3`. Built and tested: a model-independent text view (`docview/1`), a
gold reviewer without any machine output (`scripts/gold_review.py`, checked in a real browser), gold frozen without publisher text
and committed before any prediction, word alignment and design-based estimators; holdout runs are invisible to development. The
plan and the codebook are proposed; the **acquisition is `BLOCKED`** -- it needs the operator's commission with limits (CPD-0023).
A practice package (5 cases) is in the runtime workspace. Report:
[`2026-11-16 independent validation`](agent-runs/2026-11-16_coprepan-independent-validation-design.md).

**Since the qualification close of 2026-11-28 (evening)** (CPD-0046, CPD-0047): the reference gate passed and was accepted by
the operator; the final reference (two expert corrections) was sealed before any prediction. **Independent extraction
qualification (156 holdout cases, 78 outlets, outlet-equal):** candidate `article_html/0.4.2` + `content-quality/4` — BODY
recall 97.2 % [94.7, 99.8], precision 97.0 % [95.8, 98.2]; baseline 94.8 % / 95.4 %; contamination share −1.6 points
[−2.2, −1.0]; paired 60 better, 1 worse. Title/subtitle recall ~85 %; **subheading 32 %, caption 50 % (not qualified as
populations)**; CORE false rejects 0 of 119, false accepts 8 of 127 (6.3 %, mostly paid teasers). **Qualified for BODY; nothing
activated** (adoption is the operator's decision). Contract `crosscorpus-release/v1` draft **revision 3 taken over locally**
(127 cases, 23 typed vectors, 30 patterns; pin `DRAFT`, joint adoption pending, CPD-0047). Backup of the primary **deferred
since 16 November** (CO.RA.PAN advisory `SHARE_SLOW`); 190 packs `PRESERVATION_PENDING`, single copy. Report:
[`2026-11-28 qualification close`](agent-runs/2026-11-28_coprepan-qualification-close-and-production-readiness.md).

**Since the holdout-qualification run of 2026-11-28** (CPD-0046): plan v2 and codebook v2 are **accepted** (with the operator's
precisions: credits are metadata, `text-types/2`; the paywall rule Q2) and **frozen** before any holdout request
([freeze record](intake/validation/HOLDOUT_FREEZE_2026-11-28.json)). The commissioned holdout acquisition ran (DOA-2026-11-28-2,
six waves, 841 of at most 1,500 transport requests, 462 item pages of 81 qualified outlets; local `PRESERVATION_PENDING`, single
copy until promotion; the switch `disabled`). The holdout package holds **156 primary cases** (78 outlets × replicates 1–2; 3
commissioned outlets without a suitable document; replicates 3–4 a protected reserve of 154 documents, ids only). The **agent
reference** of all 156 cases is built and sealed (two annotators each, A–B agreement 99.7 % of the words, CORE 155/156; 50 cases
adjudicated, 0 escalations). The operator's **initial expert check passed its gate** (44 items answered: 0 material errors among
20 random clear cases, 0 in 14 targeted cases, 1 small BODY loss of 2 words in 10 exclusion audits). Next, the operator's decision:
the candidate and baseline evaluation against the sealed reference. No candidate or baseline has been evaluated; nothing is
qualified or activated. Report:
[`2026-11-28 holdout qualification`](agent-runs/2026-11-28_coprepan-holdout-qualification-and-expert-check.md).

**Since the autonomous-qualification run of 2026-11-28** (CPD-0045; offline, no publisher request, no paid API): the editorial
stock is typed (`text-types/1`: title, subtitle, subheading, body, caption; the running text without headings is the default
population) -- implemented in CO.PRE.PAN, not yet in the joint export (a change request). The operator's full annotation is
replaced by **agent references** (two independent Claude annotators, evidence-led triggers, adjudication, conservative
exclusion, BAEA for the few scientific questions) and a compact **initial expert check**; plan v2 and codebook v2 are proposed.
A development trial on six BODY-control cases: annotators agreed on 100 % of the words, 86 of 89 operator-judged blocks matched,
CORE 6 of 6. Source profiles and drift detection exist (first run: 4 anomalies, the strongest a change of page composition, not
of extraction). **Nothing qualified or activated;** the holdout acquisition stays `BLOCKED`. Report:
[`2026-11-28 autonomous qualification`](agent-runs/2026-11-28_coprepan-autonomous-qualification-architecture.md).

**State as of the consistency audit of 2026-10-22 (history since 2026-11-14; it only restates what §3, §5g and the dated updates below
record):** the 24-hour intake `in1-20261010-24h` ran
2026-10-10/11 (`COMPLETED`, verification `PASS`, §5g) and nothing has been requested from any publisher since; the PRESERVATION
primary is the institutional share since 2026-10-18 with a verified BACKUP on `D:` since 2026-10-19 (CPD-0030); the joint storage
contract is in revision 2 (CPD-0031) and byte-identical in both repositories; the LEGACY holding is PRESENT since 2026-10-20
(CPD-0032). **The joint release contract is split:** CO.RA.PAN pins draft revision 2 (`429f55eb…442255`, 2026-10-08), this
repository still pins revision 1 (`4fb72acf…6dbbe0`; §6). No stage is validated or activated; the switch is `disabled`. Audit
report: [`2026-10-22`](agent-runs/2026-10-22_full-repository-pipeline-documentation-scientific-crosscorpus-audit.md).

*Dated note 2026-11-14 (supersedes the release-contract sentence of the paragraph above; everything else in it stands):* **the
joint release contract is no longer split.** This repository took draft revision 2 over verbatim and pins it
(`429f55eb…2255`, CO.RA.PAN commit `374d2e44e`); its own checks reproduce every digest, all 93 cases and all 30 pattern vectors;
the local adoption is renewed (CPD-0034; CPD-0012 superseded in part). The contract stays `DRAFT` and is **not jointly adopted**
(contract §14.3 step 3 is a separate joint act; CO.RA.PAN has recorded no adoption). No stage state changes.

**State after the governance closure of 2026-10-10 (§5g; history since 2026-10-14):** the three points CPD-0025 to CPD-0027 left to the operator are confirmed forward-only (CPD-0028), and a controller for a bounded, timed intake exists (CPD-0029): plan, budgets enforced at the transport, a deadline fixed at the start, restart, finalizer, report, disarming — **qualified offline only; §5g says what has run for real.** The outlet numbers are those of §5f. Acquisition is not activated: the switch is `disabled` except between the arming and the disarming of a bounded, separately authorised run.

**State after the access-policy run of 2026-10-10 (§5f; history):** an observed access control now holds what was asked — an origin, or one URL of a channel — and a plain 401/403 for a robots address is a robots file that is not available (CPD-0027, policy `canary/2026-10-10.1`). 114 outlets are registered; **86 have verified acquisition, 85 of them usable, in all 20 countries; none is operationally stable**; ten origins and nine single URLs are held. An intake-readiness file of 87 outlets exists and starts nothing. Nothing is activated and the switch is `disabled`.

**State after the qualification run of 2026-10-09 (§5e; history):** the whole known stock of 145 outlet hypotheses is registered and tested or deferred with its reason: 114 outlets are registered, **83 have verified acquisition, in all 20 countries; none is operationally stable**; 18 origins are held behind an access control. An intake-readiness configuration exists and starts nothing. Nothing is activated and the switch is `disabled`.

**State at the end of the acquisition run of 2026-10-09 (§5d; history):** four canaries ran with
real requests — the operator's second canary and three waves armed and frozen by a commissioned agent under versioned
authorisation records (CPD-0023). 22 outlets are registered; **14 have verified acquisition, in 11 countries; none is
operationally stable**; four origins are held behind browser challenges. Nothing is activated and the switch is `disabled`.

**Later on 2026-10-09** (CPD-0020): the operator's external research (19 entries) was consolidated with every earlier file into one
qualification overview; discovery now reads paginated and dated HTML listings and gives a pass's candidate budget to the newest entries;
a third wave of nine outlets that were never in the legacy system exists as a proposal; the canary procedure is one operator command.
All of it offline, on synthetic documents and one preserved listing. **Still one outlet with verified acquisition; still no request since
2026-10-08; no canary has run.**

**External acquisition is impossible again as committed**, by one tested refusal: the acquisition
policy — decided for the first canary on 2026-10-08 (CPD-0013, CPD-0017), like the schedule policy and the
registration of five outlets — has `external_acquisition: disabled`. It was `enabled` between the
operator's arming commit and the disarming commit of the same evening, for the canary only. The
crawler identity is configured and its public page is live (O-2, CPD-0014); an interim primary
preservation root is configured and qualified (O-3 interim, CPD-0014). A next canary needs a new
arming, the tests on that commit and a newly frozen baseline.

**One thing was done on real data: the legacy freeze manifest** (O-10, on operator go-ahead):
32,235 files, 18,782,593,808 bytes of the legacy tree, hashed read-only and re-verified (measured).
It is a manifest, not a preserved copy.

**The persistence layer has been attacked with real process kills and real concurrent
processes** (CPD-0009): six defect groups were found and repaired, one writer per workspace is
enforced, and an interrupted workspace has a named state and a deterministic way on —
`PRE_CANARY_ROBUSTNESS = PASS` for the failure, recovery and concurrency tests defined in that run
(§3), on temporary directories of one workstation. It closes no gate.

**Evidence tables are protected and derived tables rebuildable** (CPD-0010): the request log, the
discovery inputs and events, the candidate qualifications and the admission labels are chained like
the ledger and anchored when a run closes; the discovery candidates are checked against the
evidence; the identity tables are rebuilt from preserved packs and compared
(`PRE_CANARY_EVIDENCE_INTEGRITY = PASS`, §3). It closes no gate.

**The cross-corpus analysis contract exists as a technical proposal with a validator**
(`crosscorpus-analysis/v1`, CPD-0008). Two synthetic fixtures conform to it. It is not adopted by
CO.RA.PAN, no corpus material has passed through it, and it validates nothing scientific.

**The joint release contract `crosscorpus-release/v1` is implemented a second time, independently,
and adopted by CO.PRE.PAN** (CPD-0012; bundle digest `4fb72acf…dbbe0`, a verbatim pinned copy of
CO.RA.PAN's draft): this repository's own checks reproduce every digest and all 52 cases of the
shared vectors. A native export object exists (`coprepan-export/v1`, CPD-0011) and has carried
synthetic pages into a fixture release, a package and a study population. **The joint contract is
not frozen** (CO.RA.PAN has recorded no adoption), **no release of the corpus exists, and none can
be built**: no extractor is adopted. It closes no gate. *Note 2026-11-14:* the pinned copy is now draft revision 2
(`429f55eb…2255`), and the own checks reproduce all 93 cases and 30 pattern vectors of it; local adoption CPD-0034. Still not
jointly adopted; everything else in this paragraph stands.

**The joint storage-management contract `crosscorpus-storage/v1` is in force in both repositories**
(CPD-0015; bundle digest `8d17fc21…18fb3`, a verbatim pinned copy of the bundle whose home is CO.RA.PAN): roles,
holdings, configuration states, separation, what a preservation step may claim, pending objects,
protection from cleanup, backup status and the procedure of a root migration. **The outage spool is
now in the acquisition path** (`preserve_pack`): an unavailable preservation target leaves a
verified, resumable pending copy and never a success. Tested on temporary directories with synthetic
packs; the canary driver calls the path, and the real canary took the direct route for all five packs
(the spool was not needed). **No backup exists; the interim primary on `D:` is a sole copy** and holds
its target marker and the five packs of the canary with their indexes and manifests (984,326 bytes,
measured). It closes no gate.

*Update 2026-10-14 (CPD-0030):* the interim primary holds 8,816 objects / 395,018,230 B (after the intake of 2026-10-10); it is
still the primary and still a sole copy. A verified **pre-copy** of it exists on the institutional share
(`…\projects\panhispanic_media_corpora\coprepan`, identity `coprepan-preservation-newfs`, `PRE_COPY_NOT_PRIMARY`; readiness `READY`);
it becomes the primary only at the cutover (Phase C), and the BACKUP on `D:` follows it (Phase D). The PRESERVATION root's identity is
checked at every resolution (T2). Storage index §20.5.

*Update 2026-10-18 (CPD-0030, Phase C): **the institutional share is the PRESERVATION primary**
(`COPREPAN_PRESERVATION_ROOT` = `…\projects\panhispanic_media_corpora\coprepan`, `COPREPAN_PRESERVATION_TARGET_ID=coprepan-preservation-newfs`,
since 2026-10-18 15:29:20 +02:00). Closing reconciliation: a fresh plan of the interim primary (every object re-hashed) has the pre-copy's
tree (8,816 objects / 395,018,230 B), the copy pass skipped all 8,816, an unbuffered re-read of every object on the new root found 0
problems, 0 extra; the writer lock was free and unchanged tree confirmed under it; readiness `READY` on the new root. The interim primary
on `D:` is retained unchanged as a protected fallback -- **not a backup** (never renamed into one); no BACKUP exists yet (Phase D).
No production write has happened on the new root (acquisition `disabled`): technically qualified, production proof pending.
Storage index §20.6.*

*Update 2026-10-19 (CPD-0030, Phase D): **a BACKUP of the PRESERVATION primary exists** on `D:`
(`COPREPAN_BACKUP_ROOT` = `D:\projects\panhispanic_media_corpora\coprepan\backup`), produced from and verified against the primary:
8,816 objects / 395,018,230 B (tree = Phase C), unbuffered verification 0 problems, restore test 25/25, receipt 2026-10-19T01:14:57Z;
`storage_contract.py status` reports it. Daily task `COPREPAN_PreservationBackup` (05:45). Independence beyond another volume is not
determined (B3).*

*Update 2026-10-19 (CPD-0031): the joint storage contract is in **revision 2** (bundle `49a3ca88…afb036`, the same in both
repositories): a third, optional holding `LEGACY` for archived originals of superseded systems (contract §2.3). This repository
implements its decision functions and reproduces every case; it has **no LEGACY holding** (not planned).*

*Update 2026-10-20 (CPD-0032): the LEGACY holding is **PRESENT** — primary `…\legacy\coprepan` on NEW_FS (identity
`coprepan-archive-newfs-legacy`) with the one tree `coprepan` (the frozen legacy repository, PRESERVED) and its B1 backup on D:
(`storage/INDEX.md` §20.7). The legacy press corpus stays `legacy_frozen`: not production, never a pipeline input. The contract and
the PRODUCTION roots are unchanged.*

What exists beyond documents: the complete path channel → discovery → candidate → policy gate →
HTTP fetch → fetch record → sealed pack → preservation → document identity → extraction →
document version → admission label → replay, and a second and later visit of the same candidates
(schedule, conditional request, moved URL), exercised end to end against an HTTP server on a
loopback address serving synthetic documents, on temporary directories (§3) — **and once, for the first
visit only, against five real outlets over TLS on the real storage roots** (§5a). The second and later
visit, the outage path and a crash have never happened on real material.

---

## 1. Three separate axes

| Axis | Values | Meaning |
|---|---|---|
| implementation | `NOT_STARTED` · `PARTIAL` · `IMPLEMENTED` | code and tests exist |
| validation | `NOT_VALIDATED` · `VALIDATED` | measured against its gate on real or gold material, with a run report |
| activation | `INACTIVE` · `ACTIVE` | switched on for corpus material by an explicit decision |

`ACTIVE` requires `IMPLEMENTED` and `VALIDATED`. A stage that is planned and nothing else is
`NOT_STARTED` / `NOT_VALIDATED` / `INACTIVE`. The self-check enforces these rules.

## 2. Pipeline stages

| # | Stage | Implementation | Validation | Activation |
|---|---|---|---|---|
| 1 | outlet registry | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 2 | discovery | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 3 | fetch | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 4 | raw preservation | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 5 | document identity | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 6 | extraction | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 7 | admission labels | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 8 | normalisation | `IMPLEMENTED` | `NOT_VALIDATED` | `INACTIVE` |
| 9 | NLP | `IMPLEMENTED` | `NOT_VALIDATED` | `INACTIVE` |
| 10 | validated enrichment | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 11 | release | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |
| 12 | cross-corpus contract | `PARTIAL` | `NOT_VALIDATED` | `INACTIVE` |

What `PARTIAL` means for the nine stages (ten since enrichment, 2026-11-15), exactly:

| Stage | Exists | Does not exist |
|---|---|---|
| outlet registry | schema `coprepan-outlet-registry/v1`, validator, lookup; the legacy import, executed on a copy of the legacy database: **82 proposed outlets, 352 proposed channels**; a generated review package with a uniform id convention | **any registered outlet**; any attribute beyond what the legacy database held (type, group, time zone, URL rules); the human review |
| discovery | parsers for RSS, Atom, sitemap `urlset`, sitemap index, HTML listing; discovery events and candidates as append-only evidence; bounded expansion with cycle handling — candidate qualification with versioned rules; robots sitemaps as an optional source; channel health as a derived report — on synthetic channel documents | anything read from a real outlet; any outlet rule; decided health thresholds |
| fetch | HTTP transport (`http.client`): redirects, limits, explicit retries, `Retry-After`, pacing; policy gate in front of every request; robots evidence; crawler identity; request log; candidate lifecycle and fetch plan; conditional requests; permanent-redirect handling — against a loopback server | **any external request**; a decided schedule; TLS exercised; concurrency; behaviour against real servers and bot protection |
| raw preservation | fetch record; WARC pack writer, seal, derived and bound index, fixity check, torn-tail quarantine; state machine and ledger; fail-closed root resolution; promotion; outage spool; a preservation-target readiness check; packs read by an independent WARC reader (warcio 1.7.5, written subset) — on temporary directories | scheduled fixity, reconciliation, backup; a chosen, configured target; a run against one |
| document identity | id serialisation and canonical URL key (CPD-0003); document and version assignment, append-only identity tables, collision refusal, `duplicate_of` and `moved_to` relations (CPD-0005 §4) — on recorded exchanges | syndication clusters; URL-key aliases after a rule change; a durable home for the tables; any id minted for corpus material |
| extraction | the extraction record and its digests; storage by fingerprint; replay from the preservation root; a **baseline** extractor (`baseline_html/0.1.0`, lifecycle `EXPERIMENTAL`); an evaluation harness and review-package generator; a gold-sample design | an adopted extractor; a gold sample; any quality measurement; per-outlet rules; date parsing |
| admission labels | the technical label (`coprepan-admission-label/v2`, chained; rule set `admission-technical/1`): usable / unusable with reasons and evidence, append-only | every content-level label: article / not article, access class, language from content, length, type; any label on corpus material |
| enrichment (*2026-11-15*) | candidate layers from publisher statements (CPD-0039): `publisher-metadata/1`, `section-iptc/1` on `section-map/1` and a pinned IPTC extract, `editorial-scope/1`, `genre-placement/1`, `genre-declared/1`, `ai-disclosure/1`, `agency-credit/1`, `text-reuse/1`; one write-once artifact per fingerprint (`enrichment.py`); measured offline on 4,759 stored pages. *Later the same day (CPD-0040):* `agency-credit/2` in `editorial-metadata/2` and `text-reuse/2`, the preferred candidates; a frozen blind control of 70 cases. *Evening (CPD-0041):* `agency-credit/3` in `editorial-metadata/3` for `extraction/3` records, and `body-quality/1` (the BODY's contamination status, apart from CORE) | any validated layer; any review by a person; any layer stored for corpus material; language identification, article type, opinion |
| release | the native export object `coprepan-export/v1` (builder, verifier); release manifest builder and explicit freeze; package and study-population builders; CO.PRE.PAN's own checks of `crosscorpus-release/v1` — on synthetic pages, on temporary directories | **any corpus export** (refused while no extractor is `ACTIVE`); a selection policy; an annotation layer and token counts; a date parser; an exports root on a real target; any release, distribution copy or deposit |
| cross-corpus contract | `crosscorpus-analysis/v1` as a proposal: vocabularies, table schemas, a fail-closed validator, manifest sealing, the token denominator, a compatibility view; COPREPAN's adapter from extraction records and a *supplied* annotation; a press and a radio fixture, both synthetic | **adoption by CO.RA.PAN** (O-6 is a joint decision); any export of corpus material; any annotation by an instrument; the selection-policy content; columnar storage; **the joint freeze of `crosscorpus-release/v1`** (adopted here by CPD-0012, not by CO.RA.PAN; *2026-11-14: revision 2 adopted here by CPD-0034, still not by CO.RA.PAN*) |

`PARTIAL` for stages 2, 3, 7, 10, 11 and 12 means "code and tests exist, offline". It is not a step towards
`ACTIVE`: activation needs validation on real material and the operator decisions of §5.

**Since the canary of 2026-10-08 the "does not exist" column above is out of date in four cells, and stays as
written for the record of what the stages are:** discovery has read real channel documents of three outlets
(one feed and one sitemap parsed, one feed refused by the parser, one sitemap index read); fetch has made 27
external requests over TLS; raw preservation has run once against the configured interim target; the baseline
has extracted thirteen real pages. None of this validates a stage: one bounded run, one outlet with items, open
defects (§5a).

*Note 2026-10-22 (consistency audit): since then more cells of the "does not exist" column are out of date and stay as written
for the same reason.* Outlet registry: 114 outlets are registered by record (§3). Raw preservation: a chosen and configured
target (the institutional share, primary since 2026-10-18), a backup (2026-10-19) and real runs against both targets exist
(CPD-0030). Document identity: identity tables for the real material of the canaries and the intakes exist in the runtime
workspace and are in force as the canonical identity state (CPD-0028 §2). Admission labels: technical labels were written for
the real pages of the intakes (§5g); still no content-level label. Extraction: the baseline has run on the about 3,700 real
pages of the intakes (§6, D1); still no gold, no quality measurement, no adopted extractor. Not one of these changes a stage
state of the table.

## 3. Foundation

| Item | State | Where |
|---|---|---|
| Agent instructions | in place | `AGENTS.md`, `CLAUDE.md` |
| Document hierarchy and authority index | in place | `docs/architecture/INDEX.md` |
| Decisions | CPD-0001 to CPD-0004, CPD-0028 and CPD-0030 to CPD-0032 `ACTIVE`; CPD-0005 to CPD-0021, CPD-0023 to CPD-0027 and CPD-0029 `ACTIVE_WITH_VALIDATION_DEBT`; CPD-0022 `SUPERSEDED` by CPD-0023; CPD-0031 decision 3 superseded by CPD-0032 (§6; see the registry for each) | `docs/decisions/` |
| **Foundation Core I** (master plan §12 item 3) | **complete** as infrastructure: all six items implemented and tested; the legacy import executed and repeatable; CPD-0003 reviewed. Reproducibility / infrastructure integrity only | run report of 2026-10-07 (core pipeline) §2 |
| Naming contract — lexical rules for corpus, generation, provenance class, `country_id`, `outlet_id`, `release_id`, schema ids | implemented and unit-tested | `src/coprepan/naming.py`, `tests/test_naming.py` |
| Naming contract — serialisation of fetch, channel, document, version, unit, sentence, token ids; canonical URL key | implemented and unit-tested (CPD-0003); **no id minted** | `src/coprepan/identity.py`, `tests/test_identity.py`, [`docs/identity/INDEX.md`](identity/INDEX.md) |
| Outlet registry | schema, validator, lookup implemented and unit-tested; holds **126 outlets: 114 registered (each by a registration record; 92 of them on 2026-10-09 by rule for a bounded qualification, CPD-0025; six amended by amendment records), 12 proposed** | `config/outlet_registry.json`, `src/coprepan/registry.py`, `tests/test_registry.py` |
| Legacy outlet import | executed 2026-10-07 on a copy of the legacy database; deterministic on repetition; real schema equal to the assumed one; legacy-name → `outlet_id` table produced as `hypothesis`. **Not reviewed by a human** | `src/coprepan/legacy_registry_import.py`, `config/registry_review/`, corpus supply §16 |
| Legacy archaeology and component dispositions | recorded | [`docs/legacy/ARCHAEOLOGY.md`](legacy/ARCHAEOLOGY.md), CPD-0004 |
| Acquisition run and fetch record | implemented and unit-tested; run kinds `recorded_replay` and `http_fetch` | `src/coprepan/acquisition.py`, [`docs/acquisition/INDEX.md`](acquisition/INDEX.md) |
| Sealed WARC pack | implemented and unit-tested (own writer, standard library); read by warcio 1.7.5 for the record subset it writes — **not a general conformance claim** | `src/coprepan/pack.py`, `tests/test_warc_interoperability.py`, storage §14 |
| Discovery | implemented; tested on synthetic channel documents | `src/coprepan/discovery.py`, `tests/test_discovery.py` |
| Policy gate | implemented and tested; policy schema `coprepan-acquisition-policy/v3` (`Crawl-delay` binding). **The tracked policy is the decided policy `canary/2026-10-10.1` (CPD-0013 / CPD-0017, amended by CPD-0019 §6 and CPD-0027; `robots-decision/3`) with `external_acquisition: disabled`: it denies everything until a canary or an intake is armed** (corrected 2026-10-22: this row named `canary/2026-10-09.1` and schema `v2`) | `src/coprepan/policy.py`, `config/acquisition_policy.json` |
| Robots evidence | parser after RFC 9309 implemented and tested (`robots-parser/3`: a byte-order mark, a file that is no robots file, a content-coded file decoded for reading and preserved as received). What the evidence means is the policy's: three layers, CPD-0017 — the project does **not** claim RFC 9309 conformance | `src/coprepan/robots.py`, `src/coprepan/policy.py` |
| Access controls as observed evidence | implemented (`access-control/4`, `access-hold-scope/1`; CPD-0026, CPD-0027); tested against the loopback server: 401, 403, 429, 451, CAPTCHA, challenge and block pages — the Sucuri challenge of 2026-10-08 among them, whatever its status —, login and paywall redirects are classified, recorded, not retried, and hold what was asked (an item page its origin, a channel document its URL, a robots address its origin only for a challenge, CAPTCHA, block page or legal block); holds are re-derived from stored answers in both directions (corrected 2026-10-22: this row named `access-control/2` and an origin hold for every control) | `src/coprepan/access_control.py`, `tests/test_research_tdm_policy.py` |
| Crawler identity | contract implemented and tested; **the tracked identity is the decided one** (`PanhispanicMediaResearchBot`, Marburg University; CPD-0014). Its public page is live at `https://coprepan.hispanistica.com/crawler/` (verified 2026-10-08) | `src/coprepan/crawler_identity.py`, `config/crawler_identity.json`, `web/coprepan/`, `web/DEPLOY_RECEIPT_2026-10-08b.json` (the page as redeployed for CPD-0017) |
| Storage roles and roots | roles shared with CO.RA.PAN 3.0; separation enforced (no shared or nested roots, a backup never on the primary's volume); runtime and spool roots configured; **PRESERVATION primary on the institutional share since 2026-10-18** (identity `coprepan-preservation-newfs`, checked at every resolution, CPD-0030); **BACKUP on `D:` since 2026-10-19** (Phase D); the former interim primary on `D:` kept unchanged as a protected fallback, not a backup; distribution and exchange `NOT_CONFIGURED`; **LEGACY holding PRESENT since 2026-10-20** (CPD-0032; its roots set per process). **Governed by the joint contract `crosscorpus-storage/v1` revision 2** (CPD-0015, CPD-0031): pinned copy, own implementation, shared reference cases, joint check with the sister checkout (row brought up to date 2026-10-22; it named the interim primary and `BACKUP` `NOT_CONFIGURED`) | `src/coprepan/storage_roots.py`, `src/coprepan/storage_contract.py`, `scripts/storage_contract.py`, `config/storage_targets.yml`, `tests/test_storage_architecture.py`, `tests/test_storage_contract.py`, [`docs/storage/INDEX.md`](storage/INDEX.md) §19, CPD-0014 |
| HTTP fetcher | implemented; tested against a real HTTP server on a loopback address; **used over TLS against real outlets** in the bounded canaries, waves and intakes of 2026-10-08 to 2026-10-11 (§5a, §5d–§5g); not validated, not activated (corrected 2026-10-22: this row said "no TLS, no external request") | `src/coprepan/fetcher.py`, `tests/test_fetcher.py` |
| HTTP acquisition run, request log | implemented; tested in the offline canary | `src/coprepan/http_acquisition.py` |
| Candidate qualification | implemented and tested (`candidate-filter-generic/3`); generic rules, and **outlet rules for two outlets** (`hn_criterio`, `pr_noticel`, written from preserved listing pages; §5d) (corrected 2026-10-22: this row said the outlet rules were empty) | `src/coprepan/candidate_filter.py`, `config/candidate_rules.json`, `tests/test_schedule.py` |
| Candidate lifecycle and fetch plan | implemented and tested; **the tracked schedule policy is the decided canary policy `canary/2026-10-08.1`** (slow on purpose; not a policy for scheduled crawling) | `src/coprepan/schedule.py`, `config/schedule_policy.json`, `tests/test_schedule.py` |
| Conditional requests, permanent redirects, robots sitemaps, crawl-delay evidence | implemented; tested against the loopback server | `src/coprepan/fetcher.py`, `tests/test_refetch_e2e.py` |
| Channel health | implemented and tested as a derived report; thresholds undecided; switches nothing | `src/coprepan/channel_health.py` |
| Admission labels (technical) | implemented and tested on synthetic material | `src/coprepan/admission.py`, `tests/test_admission_eval.py` |
| Extraction evaluation harness, review package | implemented and tested on synthetic pages; **no gold, no real page, no result** | `src/coprepan/extraction_eval.py`, [`GOLD_SAMPLE_DESIGN.md`](extraction/GOLD_SAMPLE_DESIGN.md) |
| Cross-corpus analysis contract `crosscorpus-analysis/v1` | **technical proposal**; validator, sealing, denominator rule, compatibility view implemented and tested on two synthetic fixtures; **not adopted by CO.RA.PAN** | `src/coprepan/analysis_contract.py`, `tests/test_analysis_contract.py`, [`docs/crosscorpus/INDEX.md`](crosscorpus/INDEX.md) |
| COPREPAN contract adapter | implemented and tested; takes its annotation as an argument — **COPREPAN has no annotator** | `src/coprepan/analysis_export.py` |
| Joint release contract `crosscorpus-release/v1` — pinned bundle | verbatim copy of CO.RA.PAN's draft (49 files), pinned by bundle digest; a drifted copy is refused by the loader and fails the suite. Status `DRAFT`; **adopted by CO.PRE.PAN only** (CPD-0012). *2026-11-14: the copy and the pin are draft revision 2 (`429f55eb…2255`, CO.RA.PAN `374d2e44e`; revision 1 recorded under `previous_revisions`); local adoption renewed by CPD-0034; still `DRAFT`, not jointly adopted*. *2026-11-28: draft revision 3 (typed written text; `683f08f2…e667`, 80 files, CO.RA.PAN `ac46e2ff` on its integration branch; revision 2 under `previous_revisions`), taken locally by CPD-0047; `DRAFT`, not jointly adopted; no release may be built under it before the joint adoption* | `contracts/crosscorpus-release-v1/`, `config/crosscorpus/contract_pins.json` |
| Joint release contract — CO.PRE.PAN's own checks | implemented independently; every digest and all 52 cases of the bundle's vectors reproduced (measured 2026-10-08). Synthetic fixtures only. *2026-11-14: changed to the rules of revision 2; every digest, all 93 cases and all 30 pattern vectors reproduced (measured 2026-11-14, one workstation). Synthetic fixtures only*. *2026-11-28: changed to the rules of revision 3 (text types, denominator v1/v2 matrix, text populations, `typed_document`); every digest, all 127 cases, all 23 typed-document vectors and all 30 pattern vectors reproduced (measured 2026-11-28, one workstation; CPD-0047). Synthetic fixtures only* | `src/coprepan/release_contract.py`, `tests/test_release_contract.py`, [`docs/release/INDEX.md`](release/INDEX.md) |
| Native export object `coprepan-export/v1`; release, freeze, package, study-population builders | implemented and tested on the synthetic canary through the real pipeline code; **no corpus export can be built** (extractor `EXPERIMENTAL`) | `src/coprepan/release_export.py`, `tests/test_release_export.py`, CPD-0011 |
| Phase-3 layer architecture | written; decides order and boundaries of the text layers, no tool and no threshold | [`docs/architecture/PHASE3_SCIENTIFIC_ARCHITECTURE.md`](architecture/PHASE3_SCIENTIFIC_ARCHITECTURE.md) |
| **Canary driver** (stages A–E, real-request budgets, receipt) and the end-of-canary `verify` / `measure` | implemented; qualified against a scripted loopback outlet (38 tests); **run for real on 2026-10-08** (27 requests, `COMPLETE`; `verify` `PASS`; result `PARTIAL`, §5a) **and in the canaries and waves of 2026-10-09/10** (§5d–§5f); the acquisition switch is off again | `src/coprepan/canary_driver.py`, `src/coprepan/canary_evidence.py`, [`docs/canary/RUNBOOK.md`](canary/RUNBOOK.md), [`docs/canary/evidence/`](canary/evidence/), CPD-0016 |
| Canary planner and preflight | implemented and tested; on the repository as committed: preflight `NOT_READY` (the switch is off). It was `READY` on each armed commit of a canary: once on 2026-10-08 (`15ec1fd`, baseline `96c271e3…`) and for the four canaries of 2026-10-09 (§5d) | `src/coprepan/canary.py`, `tests/test_canary.py` |
| Wrappers of three classical extractor candidates (trafilatura 2.3.1, readability-lxml 0.9, jusText 3.0.2) | implemented and tested; tools in the extra `phase3`, **not** runtime dependencies; all `EXPERIMENTAL`, nothing adopted; a **pilot** review package on the thirteen real pages exists outside the repository, no decision filled | `src/coprepan/extractor_candidates.py`, `scripts/phase3_review_package.py`, `tests/test_extractor_candidates.py`, [`docs/extraction/INDEX.md`](extraction/INDEX.md) §9, CPD-0018 |
| Offline end-to-end canary with failure injection | passes: two independent passes are byte-identical; a later run adds and never rewrites | `tests/test_offline_e2e.py` |
| Preservation-target readiness check | implemented and tested on temporary directories; `READY` on the interim primary (2026-10-08) and on the institutional share (2026-10-14, and after the cutover of 2026-10-18; CPD-0030) (corrected 2026-10-22: this row said "no target chosen") | `src/coprepan/preservation_target.py`, storage §15 |
| Capacity model | calculator implemented; **bytes per real page measured once, on thirteen pages of one outlet** (received body mean 53,895 B as served; measured 2026-10-08) — not enough to size anything but a next canary (§5, O-4) | `src/coprepan/capacity.py`, storage §16 |
| Acquisition baseline manifest | implemented; a frozen manifest now verifies the digest it was frozen with (a defect of the check, repaired 2026-10-08). The repository as committed is `PRE_FREEZE` (the switch is off). **Two frozen canary baselines are kept as evidence**: the first (`f7ae73c3…`, superseded: its commit preceded the repair) and the one the canary ran under (`96c271e3…` on `15ec1fd`); the baselines of the later canaries, waves and intakes are under `docs/canary/` and `docs/intake/` (note 2026-10-22) | `src/coprepan/freeze.py`, `docs/canary/BASELINE_FROZEN_2026-10-08.json`, `docs/canary/BASELINE_FROZEN_2026-10-08b.json` |
| Registry review package | generated, checked against the registry by a test; **a recommendation, nothing registered** | corpus supply §17 |
| Document identity tables | implemented and tested on recorded exchanges | `src/coprepan/document_identity.py`, [`docs/identity/INDEX.md`](identity/INDEX.md) §7 |
| Extraction contract and baseline extractor | implemented; behaviour of the contract tested; **quality unknown, extractor not adopted** | `src/coprepan/extraction.py`, [`docs/extraction/INDEX.md`](extraction/INDEX.md) |
| Vertical canary (fixture → fetch record → pack → preservation → identity → extraction → version → replay) | passes on four synthetic pages, on temporary directories | `src/coprepan/core_pipeline.py`, `tests/test_core_pipeline.py` |
| State machine and ledger primitives | implemented and unit-tested; record format `v2` with a hash chain since 2026-10-08 | `src/coprepan/ledger.py`, `tests/test_ledger.py` |
| Evidence classes; chained primary-evidence tables (`previous_row_sha256`); heads recorded when a run closes | implemented; manipulation of earlier rows detected in every chained table and refused; torn tail told apart from a manipulation; newest row anchored from a clean close on | `src/coprepan/jsonl.py`, `src/coprepan/evidence.py`, `tests/test_evidence_integrity.py`, CPD-0010 §1–§3 |
| Candidates as derived state | implemented; checked against events and request log; missing rows completed, never judged | `src/coprepan/http_acquisition.py`, `src/coprepan/discovery.py` |
| Identity tables as rebuildable derived state | implemented; rebuilt from preserved evidence in a temporary directory and compared (`CORRECT` · `REBUILDABLE` · `CONFLICTING` · `SOURCE_EVIDENCE_DAMAGED`); adoption moves the old directory aside, never deletes | `src/coprepan/identity_rebuild.py`, `tests/test_evidence_integrity.py` |
| **`PRE_CANARY_EVIDENCE_INTEGRITY`** | **`PASS`** (2026-10-08) — the last local evidence-integrity point found before the real canary is closed, for the tests defined in that run. **Not** a gate; says nothing about a real target, a power failure or a real server | [run report](agent-runs/2026-10-08_evidence-table-integrity-closure.md) |
| Writer lock (one writer per workspace) | implemented; tested with real processes, including release when the holder is killed | `src/coprepan/exclusive.py`, `tests/test_crash_recovery.py` |
| Recovery: diagnosis and repair of an interrupted workspace | implemented; 24 pipeline and 4 HTTP crashpoints killed for real, each recovered by an independent process to the state of an uninterrupted run | `src/coprepan/recovery.py`, `tests/test_crash_recovery.py` |
| Concurrency semantics of ledger, tables, layer store, promotion, workspace | measured before and after repair; asserted with real concurrent processes | `tests/test_concurrency.py`, CPD-0009 §3 |
| **`PRE_CANARY_ROBUSTNESS`** | **`PASS`** (2026-10-08) — the local pipeline passed the adversarial failure, recovery and concurrency tests defined by the audit. **Not** a gate; not a statement about a real target, a network share, a power failure or a real server | [run report](agent-runs/2026-10-08_adversarial-persistence-crash-recovery-concurrency.md) |
| Stage-status self-check | implemented | `tests/test_repository_contract.py` |
| Test guards (no network, no storage root, suite membership) | implemented | `tests/conftest.py` |
| Storage-target configuration and root resolution | fail-closed resolver implemented and unit-tested; roots configured on the workstation (`.env`; see the row "Storage roles and roots"); the PRESERVATION root's identity checked at every resolution since 2026-10-14 (T2, CPD-0030) (corrected 2026-10-22: this row said "no root configured") | `config/storage_targets.yml`, `src/coprepan/storage_roots.py`, `tests/test_storage_roots.py` |
| Promotion semantics and outage spool | implemented; **the spool is in the acquisition path** (`core_pipeline.preserve_pack`, `drain_spooled_packs`; CPD-0015): outage → verified pending copy (spool, or workspace when no spool is usable) → drain verifies on the target before release; nothing deleted. Tested **on temporary directories only**, also on the interim primary's file system; the canary driver and the intake call it (the first real canary took the direct route, see above). Since 2026-10-22 the bytes on the target are re-read past the client cache before `RAW_PRESERVED` (contract P2; audit finding STO-2) | `src/coprepan/preservation.py`, `src/coprepan/outage_spool.py`, `src/coprepan/core_pipeline.py`, `tests/test_preservation.py`, `tests/test_storage_contract.py` |
| **Bounded shared I/O; CO.RA.PAN has priority** (CPD-0033) | implemented and tested offline (`tests/test_resource_isolation.py`): resource policy (`config/resource_policy.json` `2026-11-14.1`), share gate with persisted back-off, sibling advisory (caution only), quiet windows, `PAUSE_IO`, free-space floors; a manifest index for the content check of a promotion (one listing, not every manifest); the verified local read right after preservation; `intake-controller/2` (bounded pending, pause, finalizer scoped to its own packs, a tick without a share contact); the backup `INCREMENTAL` (one listing, evidence reuse as storage index §21.3 states, a fixity slice on both roots, rotating restore), `FULL` on order; health in `storage_contract.py status`; whole-root audit `scripts/preservation_audit.py`. **Nothing of it has run against the share** (unreachable for this account for most of the run, 2026-11-14); coexistence under real CO.RA.PAN load not measured | `src/coprepan/resource_policy.py`, `src/coprepan/preserved_index.py`, `src/coprepan/primary_backup.py`, `src/coprepan/intake.py`, `scripts/preservation_backup.py`, storage index §21 |
| Write-once layer store | implemented and unit-tested; its durable location (role) is undecided | `src/coprepan/layer_store.py`, `tests/test_layer_store.py` |
| Release gate suite | **implemented 2026-12-22 (cross-corpus audit LTD-4)**: 16 modules guarding the invariants production stands on: ledger, crash and integrity behaviour of every write path, evidence tables, preservation and storage, the pinned contracts, the CSD, the intake controller and its incremental check; never empty (`test_repository_contract.py` checks). The rest of the repository's tests stay in `foundation_contract` | `tests/suites/release_gate.txt` |
| Git | initialised 2026-10-07 on operator brief: branch `main`, remote `origin` = `https://github.com/FTacke/coprepan.git`; no history taken over from the legacy repository | [closure run report](agent-runs/2026-10-07_coprepan-repository-migration-closure.md) |
| Legacy freeze `coprepan-legacy-2026-06` | **manifest built and verified 2026-10-07** (`MANIFEST_ONLY`): 32,235 files, 18,782,593,808 bytes; release scope 3,256 files, 17,370,148,925 bytes (measured). **2026-10-20 (CPD-0032): preserved copy and restore check done** — the frozen legacy repository is the LEGACY tree `legacy/coprepan/coprepan` (PRESERVED, 3,583 files, 17,635,313,888 B; all 3,256 release-scope files identical to the listing) with a verified B1 backup (read-back 45/45, restore 40/40); a study loader reading the copy is still open | `docs/legacy/freeze/coprepan-legacy-2026-06/`, `src/coprepan/legacy_freeze.py`, `docs/legacy/INDEX.md` §5, `docs/storage/INDEX.md` §20.7 |

## 4. Production stack

None. No model, provider, crawler, extractor or annotator is active. *2026-12-04 (CPD-0049):* the NLP pins in
`pyproject.toml` `[tool.coprepan.nlp]` are `IMPLEMENTED_NOT_ACTIVE`: the instrument (spaCy 3.8.15, `es_dep_news_trf` 3.8.0,
`es_core_news_lg` 3.8.0 as NER sub-layer, the transformer runtime pins) is installed in the workstation's shared interpreter — by the
CO.RA.PAN environment, not by this repository — and used read-only by `nlp_annotation.py`, which refuses any drift; the library
pins are the package's runtime dependencies (`[project] dependencies`, exact). *(Until 2026-12-04: marked `PLANNED`, not installed
and not used; the package had no runtime dependency.)*
Its only runtime dependencies are the NLP instrument pins (since 2026-12-04). `baseline_html/0.1.0`, `pack-writer/1`, `http-fetcher/1`,
`channel-parser/6`, `robots-parser/3`, `robots-decision/3`, `access-control/4`, `access-hold-scope/1`, `canary-driver/8` (2026-11-15, CPD-0037; the weekend waves ran under `/7`), `intake-controller/3` (2026-11-15, CPD-0037; a `/2` plan runs `/2`'s code; `/1` until 2026-11-14, CPD-0033), `incremental-check/1`, `article_html/0.1.0` (CANDIDATE) and `content-quality/2` (CANDIDATE, CPD-0038), `article_html/0.2.0`, `content-quality/3`, `section-map/1`, `editorial-metadata/1` and its six layers, `text-reuse/1` (CANDIDATE, CPD-0039), `article_html/0.3.0`, `editorial-metadata/2` with `agency-credit/2`, `text-reuse/2` (CANDIDATE, CPD-0040), `article_html/0.4.0` on `extraction/3` with `body-templates/1`, `body-quality/1`, `editorial-metadata/3` with `agency-credit/3` (CANDIDATE, CPD-0041), `expansion-order/2`, `candidate-budget-order/1`, `numbered-pagination/1`, `fetch-planner/1`, `candidate-filter-generic/3`,
`admission-technical/1`, `channel-health/1`, `extraction-eval/1` and `legacy-freeze/1` are component versions recorded in artefacts; none is an
adopted production component. (List brought to the versions in the code on 2026-10-22; it named `channel-parser/3`, `access-control/2`,
`canary-driver/4` and `candidate-filter-generic/2`.) `warcio==1.7.5` is a test-only dependency (the independent WARC
reader); no runtime code imports it.

No external API is used by any code in this repository.

## 5. Open gates blocking production crawling

Two columns, because "the code is ready" and "the gate is passed" are different statements.
Technical state: `TECHNICALLY_READY` (built and tested offline) · `NOT_BUILT`. Gate state:
`OPEN` · `READY_FOR_HUMAN_REVIEW` (everything an agent can prepare is delivered) · `PASS`.
**One gate is `PASS`: O-10, which is a go-ahead and a manifest, not a production gate.**

| Gate | Technical state | Gate state | What closes it | Owner |
|---|---|---|---|---|
| O-1 acquisition policy | `TECHNICALLY_READY` — decided **for the first canary** (CPD-0013, amended by CPD-0017): robots always read and recorded, a `Disallow` overridden only as a recorded research override (`SCIENTIFIC_TDM_POLICY_V1`), access controls never worked around, `Crawl-delay` binding, 10 s per origin, a slow schedule; `external_acquisition` still `disabled` | **`PASS` for the canary scope** (`O-1_CANARY`); the switch is turned at arming. **`OPEN`** for scheduled crawling | the normative decision: robots mode, absent / unreachable robots, whether `Crawl-delay` binds, pace per origin, **the schedule policy (how often a page is asked again, when a failing or absent URL is left alone, whether conditional requests are used)**, opt-out handling, retention of raw copies; recorded as a decision and committed as `DECIDED` policy files | operator / institution |
| O-2 crawler identity | `TECHNICALLY_READY` — configured with the operator's values (CPD-0014) | **`PASS`** (2026-10-08): the contact page is public over HTTPS, the User-Agent is built by the existing contract | four values in `config/crawler_identity.json`: crawler name, organisation, contact URL, contact e-mail — and the public page the URL names | operator / institution |
| O-3 preservation target | `TECHNICALLY_READY` — readiness check built; **interim primary on `D:` qualified** | **`PASS` for the interim scope** (`O-3_INTERIM`, 2026-10-08): temporary primary for the small canary only — not the long-term institutional target, not a backup, no capacity statement. **`OPEN`** for the long-term target (the new university file system). Inventory: ([run report](agent-runs/2026-10-08_registry-policy-storage-real-acquisition-canary.md) §6). *2026-10-14 (CPD-0030): the target is chosen and provided (HRZ project share); `initialise_target` done (`coprepan-preservation-newfs`); readiness `READY`; verified pre-copy on it; not yet the primary*. *2026-10-18 (CPD-0030 Phase C): the share is the PRESERVATION primary; 2026-10-19 (Phase D): a BACKUP on `D:` verified against it. Not yet shown: a production write on it and the Phase-1 core gate with only PRESERVATION on the share (storage §20.6). Whether O-3 is `PASS` for the long-term target is the operator's decision (note of the audit of 2026-10-22; the gate state above is unchanged)* | the second half of the Phase-1 gate on it (see below); the cutover (Phase C) | operator / institution |
| O-4 storage capacity | `TECHNICALLY_READY` — model built; **first real measurement 2026-10-08** (24 fetch records, 13 pages of one outlet): 128,012 B per fetch over all layers (CENTRAL; 89,941–144,882), i.e. 8.4–13.5 GiB per 100,000 fetches (projected) | **`OPEN`** — not a constraint for a second canary on the interim target; no basis for sizing the institutional file system | item sizes from several outlets and a measured number of fetches per outlet-day ([run report](agent-runs/2026-10-08_real-canary-evaluation-o4-phase3-pilot.md) §8) | measured, then operator |
| O-10 legacy freeze manifest | built, run on the legacy tree, verified twice (module and an independent script) | **`PASS`** (2026-10-07) | — closed. It closes the go-ahead and the manifest only: the frozen release still needs a preserved copy and a restore check (O-3). *Done 2026-10-20 (CPD-0032): LEGACY tree `coprepan` PRESERVED with a verified B1 backup; the study loader (step 4) is open* | operator |
| O-11 registry review | `TECHNICALLY_READY` — review package delivered; five routine outlets registered by record | **`PASS` for the canary subset** (`O-11_CANARY_SUBSET`); full review `PARTIAL`: 77 outlets, the id convention as a whole and one attribution case are **`READY_FOR_HUMAN_REVIEW`** | the human decisions of corpus supply §17; registration by reviewed commit. *Note 2026-10-22: since 2026-10-09 114 outlets are registered by record (92 of them by rule for a bounded qualification, CPD-0025) and 12 are proposed; a registration by rule is not the human review this gate asks for, so the gate state is unchanged* | operator, scientific |
| O-12 acquisition baseline freeze | `TECHNICALLY_READY` — manifest builder with a **canary scope** (CPD-0016: does not wait for O-4); state `PRE_FREEZE` while the switch is off | **`PASS` for the first canary** (`O-12_CANARY`, 2026-10-08): frozen `96c271e373dc…7863f` on `15ec1fd`, and the canary ran under it. **`OPEN`** for every later run: a baseline is frozen per armed commit | for a next canary: a new arming commit, then the baseline built on it and frozen by stating its digest — [`docs/canary/RUNBOOK.md`](canary/RUNBOOK.md) §1–§3 | operator |
| Phase-1 core gate (promotion, idempotence, conflict, crash recovery) | passes on temporary directories **and, 2026-10-08, with the temporary files on the interim `D:` file system** (real process kills, real concurrent processes) | **`PASS` for the interim target** (`PHASE1_INTERIM_TARGET`); **`OPEN`** on the long-term target. *2026-10-14: run with every root on the share (RUNTIME included) -- not green: child timeouts tuned for a local disk, a reset SMB session, and directory renames of the RUNTIME layer store (the share refuses a directory rename for ~1 s after writing); the preservation-path suites (storage contract, preservation, migration, roots, readiness) run there in isolation: 241 passed, 1 failed -- the one failure is again the RUNTIME layer store's directory rename, the test having put its workspace on the share too (storage index §20.5)* | the same tests with only PRESERVATION on the share (RUNTIME stays local) | engineering, then operator |
| Phase-2 canary gate | the offline canary passes; **it is not this gate**. The first real canary ran on 2026-10-08: every fetch traceable, read-back and fixity of all 24 bodies, replay of 13 extractions without network, bytes measured — and **items from one outlet of five** | **`OPEN`** — first run `PARTIAL` (§5a) | **the defects of §5a are repaired with regression tests (2026-10-09, §5b)**; what is left: a second bounded canary in which the registered outlets are actually acquired; `python -m coprepan.canary preflight` says whether it may start (`NOT_READY` today: the switch and a new frozen baseline). *Note 2026-10-22: that second canary and three waves ran on 2026-10-09 (§5d), the qualification waves and the 24-hour intake followed (§5e–§5g); whether they close this gate is the operator's decision — none is recorded, so the gate stays `OPEN`* | engineering, then the operator's arming |

### 5a. What the first real canary showed (2026-10-08) — the findings as they stood that evening

*The "State" column is the state of 2026-10-08 and is kept as written. What each finding is now: §5b.*

Run `acq1-20261008T203414628095Z-ed630d8e8a14`, 27 real requests, five outlets, `COMPLETE`; verification `PASS`
(read-back and fixity of 24 bodies, `RAW_PRESERVED` = verified bytes, 13 extractions replayed without network, the
receipt re-derived from evidence, nothing pending, budgets respected). Result within its scope: **`PARTIAL`**.
Evidence: [`docs/canary/evidence/`](canary/evidence/); report:
[`2026-10-08_real-canary-evaluation-o4-phase3-pilot.md`](agent-runs/2026-10-08_real-canary-evaluation-o4-phase3-pilot.md).
**Reproducibility and robustness of one run; nothing generalisable; not an activation.**

| | Finding | State |
|---|---|---|
| F1 | a `robots.txt` served gzip-compressed is parsed without being decompressed: two outlets (`bo_el_deber`, `py_la_nacion`) were held with nothing read | **open defect** |
| F2 | the access-control classifier does not recognise the Sucuri JavaScript challenge (`proceso.hn`, status 307 without `Location`): the origin was not held and **one more request was sent to it**. Nothing was worked around | **open defect of a policy guarantee** |
| F3 | item planning takes the candidates of the whole workspace: 64 requests for another outlet's pages were planned and all refused by the policy gate (`off_origin`); none was sent | **open defect** |
| F4 | the robots / channel budget (8 per outlet, a whole fetch of 4 must fit) does not reach the second level of a sitemap index: 92 child sitemaps of `ve_efecto_cocuyo` not read | open, a budget decision |
| F5 | the channel parser refuses a feed containing `<!DOCTYPE` inside CDATA (`ve_efecto_cocuyo` RSS) | **open defect** |
| F6 | the registered news sitemap of `hn_proceso_digital` answers 404 | open, registry |
| — | no robots `Disallow` applied to any request; **the research override (CPD-0017) was not used and is untested on a real server**; no opt-out, no legal hold, no TDM reservation header observed | observation |

Phase 3 on this material: `PHASE3_SAMPLE = INSUFFICIENT_FROM_CANARY` (thirteen pages, one outlet, one cell of the
design's strata). A **pilot** review package is ready for a human reviewer outside the repository
([extraction](extraction/INDEX.md) §9); no gold exists.

### 5b. After the repair run of 2026-10-09 (CPD-0019)

Offline evidence only: `tests/test_canary_findings.py`, `tests/test_source_discovery.py`, and the preserved answers of the
first canary read again by the repaired code (`config/source_discovery/canary_replay_2026-10-09.json`). Report:
[`2026-10-09`](agent-runs/2026-10-09_discovery-source-recovery-and-acquisition-qualification.md).

| | Now | Shown on the preserved answers of 2026-10-08 |
|---|---|---|
| F1 | repaired: a robots file is decoded for reading, preserved as received | both gzip-coded files parse; neither disallows a channel of the canary |
| F2 | repaired: the challenge is `bot_challenge`; holds are re-derived from stored answers | the 307 of `proceso.hn` is classified; that origin is **held for every later canary on this workspace** |
| F3 | repaired: a run sees its own candidates | — (64 candidates carry a `DENIED` row from that evening; due again under the new policy version) |
| F4 | repaired: hop-wise budgets, 3 of 8 non-item requests reserved for index expansion, a stated read order | the index of `ve_efecto_cocuyo` (92 children) would be read to its three newest post sitemaps |
| F5 | repaired: the declaration guard reads markup only | the refused feed parses: 10 items |
| F6 | the 404 channel is disabled; nothing replaces it | — |
| F7 | measured, limit unchanged: 303 of 534 entries of one news sitemap turned away, 44 of them newer than the oldest kept | — |

| Canary | State | Gate |
|---|---|---|
| second (the five registered outlets) | **prepared**; preflight `NOT_READY` only for the switch and a new frozen baseline | the operator's arming, [runbook](canary/RUNBOOK.md) §8 |
| extended (twelve outlets, ten countries) | **proposal** — nothing registered | O-11: the operator's review and `scripts/apply_registration_proposal.py --write`; then the arming |

**Superseded as a state on 2026-10-09 by §5d**: the second canary ran, and eight of the twelve outlets were registered and asked.

### 5c. After the source-expansion run of 2026-10-09 (CPD-0020)

Offline evidence only (`tests/test_source_structures.py`, `tests/test_source_expansion.py`; one preserved listing replayed). Report:
[`2026-10-09`](agent-runs/2026-10-09_integrated-source-expansion-and-acquisition-qualification.md).

- **F7 corrected.** The first canary's budget lost no newer entry: 0 of the 303 entries turned away are newer than anything that pass kept
  (the "44" of §5b counted candidates a feed had made). The budget now goes to the newest dated entries all the same; the limit is unchanged.
- **Listings.** `rel=next` on anchors, numbered pagination, dates from `<time>`; what a listing lists waits for a reviewed allow rule, so a
  listing can be read and preserved before any rule exists. No real listing has been read.
- **Three waves, none run:**

| Wave | Outlets | State | Gate |
|---|---|---|---|
| second canary | the five registered | prepared | the operator: `python scripts/canary_operator.py --operator "…" --label second --outlet …` ([runbook](canary/RUNBOOK.md) §9) |
| first extended wave | 8 of the 12 proposed (review of 2026-10-09) | proposal, reviewed, nothing registered | O-11 (`apply_registration_proposal.py --only … --write`), then the same command |
| wave C | 9 outlets that were never in the legacy system, 7 countries | proposal, nothing registered | O-11, then the same command |

- **Overview** `config/source_discovery/source_qualification_overview_2026-10-09.2.json`: 82 registry outlets (79 `CANDIDATE`, 2
  `TECHNICALLY_QUALIFIED`, 5 `REGISTERED`, 1 `ACQUISITION_VERIFIED`, 0 stable) and 63 outlet candidates outside the registry.

Not a production gate, but open and recorded here because a stage depends on it: **O-6
(cross-corpus naming and semantics)** — `TECHNICAL_PROPOSAL_READY` · `JOINT_DECISION_OPEN`.
COPREPAN's side is decided (CPD-0008); the contract is in force between the corpora only when
CO.RA.PAN adopts it. Its release and freeze semantics now have a joint draft,
`crosscorpus-release/v1`, implemented on both sides and adopted here (CPD-0012); the joint freeze
needs CO.RA.PAN's adoption record. One joint point has a recommendation from this side and no
decision: whether a release may be frozen with token counts `not_available` (contract §16 Q1).

Full list: [master plan](plans/COPREPAN3_FOUNDATION_MASTER_PLAN.md) §13.


### 5d. After the acquisition run of 2026-10-09 (CPD-0023, CPD-0024)

Real requests, four completed canaries. Report: [`2026-10-09`](agent-runs/2026-10-09_autonomous-acquisition-recovery-and-three-wave-execution.md). **The three waves of §5c ran**; the table there is history.

| Canary | Armed and frozen by | Outlets | Item pages (200), preserved, verified, replayed | Verification |
|---|---|---|---|---|
| second (A) | the operator in person | 5 | 31 from 2 outlets | `PASS` |
| wave B | the delegate under `DOA-2026-10-09-1` | 8 | 72 from 6 outlets (5 of them section pages, F9) | `PASS` |
| wave C1 | the delegate under `DOA-2026-10-09-1` | 9 | 40 from 6 outlets | `PASS` |
| wave C2 (repeat) | the delegate under `DOA-2026-10-09-3` | 2 | 20 from 2 outlets, all first listed by an HTML listing | `FAIL` on one check when it ran (an earlier interrupted run had no result); `PASS` after that run was closed as `FAILED` |

- **Outlets with verified acquisition (five or more item pages in one bounded run): 14**, in 11 countries — `do_diario_libre`, `bo_el_deber`,
  `ec_primicias` (by a route since closed), `es_el_mundo`, `ni_confidencial`, `pe_diariocorreo`, `pe_la_republica`, `sv_el_diario_de_hoy`,
  `ar_el_tribuno`, `bo_opinion`, `cu_14ymedio`, `hn_criterio`, `ni_nicaragua_investiga`, `pr_noticel`. **None is operationally stable**: one
  outlet has two runs on two days, the others one.
- **Held** (a browser challenge; nothing further asked, nothing worked around): `hn_proceso_digital`, `ve_efecto_cocuyo`, `cu_cubanet`,
  `ni_articulo66`.
- **Registered and without acquisition:** `py_la_nacion` (F8, repaired, not asked again), `gt_lahora` (F10, repaired, not asked again),
  `ec_el_universo` (F11: its feed names the apex host, the registry holds `www`; open), `uy_montevideo_portal` (F12: article links are a nameless
  query, 60 entries are one candidate; open).
- **Delegated operator mode** (CPD-0023): in force and used for real; the interactive mode is unchanged. A wave's limits cap the budget (CPD-0024).
- **Repaired in this run, each with a regression test:** F8 `http` entries of an `https` origin; F9 an HTML answer of a feed channel is a
  listing; F10 white space before the XML declaration; F14 a second run on a day whose pack is sealed. **Not yet seen on a real server after
  the repair:** F8, F9, F10. F14's repair ran for real in the C2 repeat.
- **An evidence gap, recorded:** the first C2 start made two requests to `criterio.hn` whose answers were not recorded (F14). Its run record
  says `FAILED` and says so.
- **Candidate rules:** two outlets (`hn_criterio`, `pr_noticel`), written from preserved listing pages. Every other outlet has generic rules only.
- **Nothing is activated.** The switch is `disabled`; every production gate that was open is open.


### 5e. After the qualification run of 2026-10-09 (CPD-0025, CPD-0026)

Real requests, five qualification waves under `DOA-2026-10-09-4`. Report: [`2026-10-09`](agent-runs/2026-10-09_comprehensive-source-qualification-and-intake-readiness.md). §5d is history.

- **The stock:** 145 distinct outlet hypotheses, one disposition each (`config/source_discovery/qualification_dispositions_2026-10-09.json`):
  114 registered, 31 deferred (no evidenced channel 22, closed 2, moved 2, open identity 2, no origin 2, legal hold 1).
- **The waves:** 97 outlets, four item requests each, 584 requests of 1 800 allowed; 72 outlets answered with item pages (284 pages). Every
  wave ended disarmed. Each wave's first verification failed one check for an identity row relabelled by a URL-rule amendment; after the identity
  rebuild (a change decision, CPD-0026 — **taken by the commissioned agent, to be confirmed by the operator**) each verifies `PASS` in a second file.
- **Stages** (`config/source_discovery/source_inventory_2026-10-09.1.json`; page:
  [`SOURCE_QUALIFICATION_2026-10-09.1`](corpus_supply/SOURCE_QUALIFICATION_2026-10-09.1.md)): `ACQUISITION_VERIFIED` **83** (at this run's
  budget: at least three item pages), `TECHNICALLY_QUALIFIED` 6, `REGISTERED` and nothing more 25, not registered 31. `OPERATIONALLY_STABLE` **0**.
  Verified outlets per country: pa 8, ar 7, pe 6, ve 6, cl 5, co 5, ec 5, es 5, gt 5, hn 5, cu 4, do 4, py 4, ni 3, pr 3, bo 2, sv 2, uy 2, cr 1, mx 1.
- **Held (18):** `cr_diario_extra`, `cu_cubanet`, `do_el_caribe`, `es_el_pais`, `gt_nuestrodiario`, `hn_diariotiempo`, `hn_proceso_digital`,
  `mx_el_siglo_de_torreon`, `mx_la_jornada`, `mx_milenio`, `ni_articulo66`, `ni_el_19_digital`, `pe_expreso`, `pe_peru21`, `py_adn_digital`,
  `uy_el_pais`, `ve_efecto_cocuyo`, `ve_el_impulso`. Compared with the legacy record in `config/source_discovery/access_restriction_review_2026-10-09.json`:
  one is this project's false positive (`mx_la_jornada`; repaired, `access-control/3`, not yet confirmed live), four depend on an open decision,
  thirteen are not accessible now. No hold was lifted and none worked around.
- **Confirmed on real servers in this run:** F8, F9, F10, F11, F12, F14. **Repaired and not yet confirmed live:** F13 (`utm_` not requested),
  F15 (the classifier), F16 (four origins amended from the redirect of their robots address).
- **Intake readiness:** `config/intake/intake_readiness_2026-10-09.1.json` — 85 outlets (83 tier A, 2 tier B), 119 channels, 20 countries.
  **It starts nothing**; a 12- or 24-hour intake is a separate, separately authorised run and needs a driver of its own.
- **Not shown:** stability (one run per outlet, one day), that each preserved item page is an article (not read one by one), extraction quality.


### 5f. After the access-policy run of 2026-10-10 (CPD-0027)

Report: [`2026-10-10`](agent-runs/2026-10-10_access-policy-liberalisation-and-source-recovery.md). §5e is history where this section says otherwise.

- **The rule** (`access-hold-scope/1`, `robots-decision/3`, `access-control/4`): a control on an item page holds the origin; on a channel
  document that URL; on a robots address the origin only for a challenge, CAPTCHA, block page or legal block. A plain 401/403 for a robots
  address is "robots unavailable" (RFC 9309 §2.3.1.3); a 429 or 5xx there is "unreachable". Preserved answers are re-read under the classifier
  in force in both directions. An explicit `Disallow`, the research-TDM layer and "no control is worked around" are unchanged.
- **Holds** (`config/source_discovery/access_holds_2026-10-10.json`): 17 origins before the change; **10 origins and 9 URLs** now. 17 outlets
  have nothing usable because of a control.
- **Recovery wave** (`DOA-2026-10-10-1`, eight outlets, 53 requests of 150 allowed, verification `PASS`, disarmed): `ve_efecto_cocuyo` 10
  articles and `hn_radio_progreso` 10 — verified and usable; **`es_el_pais` 5 full articles, then a CAPTCHA on the sixth request: verified and
  held**; `mx_la_jornada` a challenge on its first article: held, now for a real control; `gt_nuestrodiario` refused (403) on its only route;
  `mx_animal_politico`, `cu_5_de_septiembre`, `cu_periodico26` not reached.
- **Stages** (`config/source_discovery/source_inventory_2026-10-10.1.json`): `ACQUISITION_VERIFIED` **86** (85 usable), `TECHNICALLY_QUALIFIED`
  6, `REGISTERED` and nothing more 22, not registered 31; `OPERATIONALLY_STABLE` 0. Usable verified outlets per country as in §5e, with hn 6 and ve 7.
- **Intake readiness:** `config/intake/intake_readiness_2026-10-10.1.json` — 87 outlets (85 tier A, 2 tier B), 121 channels, 20 countries; it
  names held origins and URLs and lists no held route. It starts nothing.
- **Open, not technical:** El País (the publisher's CAPTCHA; a page that declares itself not free was served in full; the publisher's stance on
  automated collection) — the operator's and the institution's.


### 5g. Governance closure and the bounded intake (2026-10-10, CPD-0028, CPD-0029)

Report: [`2026-10-10`](agent-runs/2026-10-10_governance-closure-and-autonomous-24-hour-intake.md).

- **Confirmed (CPD-0028):** three verified item pages are a minimal technical proof of acquisition and nothing more; the adoption of the
  rebuilt identity tables stands, its eight conditions checked read-only (`docs/identity/identity_adoption_review_2026-10-10.json`); the
  scoped access policy applies to an intake, with `es_el_pais` excluded, `ve_efecto_cocuyo` by its feed only and every hold kept. No typed
  confirmation exists for any of the three and none is claimed.
- **Built (CPD-0029):** `src/coprepan/intake.py`, `src/coprepan/intake_report.py`, `scripts/intake_operator.py` — an intake plan, an
  authorisation record of its own, ceilings enforced at the transport and counted from the fetch records, a deadline that a restart does not
  move, what is new asked first and no page fetched twice, a state file, a scheduled task that resumes and finalizes without a session,
  verification, measurement, anomaly flags, a review package, a disarming that commits one file and forces nothing.
- **Validated:** offline, against a loopback outlet, a clock that does not wait and a temporary git repository
  (`tests/test_intake.py`, `tests/test_intake_operator.py`). What has run against real servers is stated below, and only there.
- **Run for real — the short canary of the controller** (`in1-20261010-pilot`, `DIA-2026-10-10-1`): six outlets, 30 minutes, 46 requests of 150,
  18 item pages (none of them new by the intake's own measure), verification `PASS`, finalized and disarmed by the scheduled task
  without the session. A killed controller was not tested for real. Report: `docs/intake/reports/in1-20261010-pilot/`.
- **The 24-hour intake** (`in1-20261010-24h`, `DIA-2026-10-10-2`): **ran 2026-10-10T08:59:45Z to 2026-10-11T08:59:45Z** and was finalized and
  disarmed by its scheduled task (`COMPLETED`, verification `PASS`; `48446d3`). 7 173 requests, 3 681 item pages 2xx from 85 of 87 outlets
  in 20 countries, 2 572 of them first listed during the intake and dated inside its window, all preserved and read back. One URL held
  (`ve_efecto_cocuyo` feed). **No outlet is thereby operationally stable; nothing is reviewed or labelled; nothing is activated.** The switch
  is `disabled`. Report: `docs/intake/reports/in1-20261010-24h/`; run report §9.

### 5h. Unattended operation (2026-12-30, CPD-0093)

- **Built:** `src/coprepan/intake_schedule.py`, `scripts/intake_scheduler.py`, the schedule and the collection set of 2027-Q1, the
  derivation of a window from a collection set that leaves out held outlets and channels. `intake_operator.py` is unchanged.
- **Validated:** offline only, against a temporary git repository and stand-ins for the start and the task
  (`tests/test_intake_scheduler.py`).
- **Not activated:** no task is registered, no quarter release exists (the schedule names none, so nothing would be written), no
  window was started by it. A start from a scheduled task is unproven.
- **2027-01-01, CPD-0093 amendment (built, validated offline only):** one repetition of a failed start that is proven to have
  made no publisher request, where the quarter release carries the sentence (`QR-2027-Q1-1` does). No real repetition has run.
  The line above on the release describes 2026-12-30.

## 6. Validation debt

**Named after the 24-hour intake of 2026-10-10/11** ([run report §10](agent-runs/2026-10-10_governance-closure-and-autonomous-24-hour-intake.md)): (D1) the extractors must improve, Mexico first and everywhere; (D2) more newspapers must be discovered, Mexico first; (D3) a criterion for the age of an article in regular intakes is to be discussed. None is started; offline findings on all three are in the run report §11.

Everything scientific. No extraction, annotation, enrichment or release has been validated. The
first validations are defined by the gates of Phases 1–4 (master plan §11).

What the tests of 2026-10-07 establish is **reproducibility** (same inputs, same ids and bytes;
two independent acquisition passes byte-identical; replay from preserved bytes; the same history
gives the same fetch plan; the same sample and arms give the same evaluation) and
**robustness** against injected failures (parse failure, policy denial, transport failure, retry
exhaustion, truncated bodies, interrupted runs, failed promotion, damaged pack, index and layer;
stale validators, a 304 nobody asked for, a revalidation with no known target, conflicting
candidate rules, a non-deterministic extractor arm, a changed, added or removed legacy file)
— on synthetic documents and a loopback server. The legacy freeze manifest is the one exception:
it is reproducibility evidence on real files (built once, re-verified by the module and by an
independent script). They establish nothing about replicability or
generalisability, and nothing about any real outlet. Reading the packs with warcio is
*interoperability with one independent reader*; it is not replication of any result.

Named debts of CPD-0005, CPD-0006 and CPD-0007 (`ACTIVE_WITH_VALIDATION_DEBT`):

| Debt | Closed by |
|---|---|
| `pack-writer/1` output read by an independent WARC reader | **paid 2026-10-07** for the written record subset with warcio 1.7.5 (storage §14). Other tools: not tried |
| Discovery against real feeds, sitemaps and listing pages | Phase-2 canary |
| The fetcher against real servers: TLS, real redirect and error behaviour, bot protection, real `Retry-After` | Phase-2 canary |
| The policy gate under a decided policy; robots files of real sites; the canary policy itself (binding `Crawl-delay`, the pace, the schedule) on real servers | Phase-2 canary |
| The five registered outlets: whether their channels are alive; whether the generic URL rules `v1` fit their URLs | Phase-2 canary (collision diagnostic); a new rule version where they do not |
| The identity policy on real URLs: per-outlet rules, the canonical-collapse diagnostic on real templates | Phase-2 canary |
| Promotion, idempotence, conflict and crash recovery on a real preservation target | second half of the Phase-1 gate; needs O-3 |
| The legacy importer's proposal reviewed | the registry-review gate (§5) |
| Baseline extractor against real pages; an adopted extractor | Phase 3: gold sample, preregistered comparison |
| Identity policy on real URLs (per-outlet rules; collision behaviour at scale) | Phase-2 canary |
| Process-kill crash tests | **done 2026-10-08 on temporary directories and on the interim `D:` file system** (28 crashpoints, real kills; CPD-0009). Still owed: the same on the long-term target (the new university file system); power failure is not simulated |
| Re-fetching against real servers: real validators, real 304 behaviour, real permanent redirects, real `Retry-After` | Phase-2 canary and the runs after it; needs a decided schedule (O-1) |
| The generic candidate rules on real listings (what they reject, what they miss); any outlet rule | Phase-2 canary |
| Channel-health states on real channels; thresholds | after the canary |
| Technical admission labels on real pages; every content-level label | Phase 3 |
| The evaluation harness on real pages with a human reference; the metrics as diagnostics checked against reviewers | Phase 3, gold sample |
| Legacy freeze: a study loader reading the archived copy (preserved copy and restore check done 2026-10-20, CPD-0032) | Phase 0 closure |
| The analysis contract on real material: a COPREPAN export of annotated corpus text; a CO.RA.PAN adapter and export; adoption | after the canary and Phase 3 / 4 here; a separate run in CO.RA.PAN |
| Annotation equivalence of the two instrument paths on shared written text | Phase 4 (design: contract §11) |
| `tense-v3` (press) against `tense-v4` (radio) on the same text; legacy labels against the verbal-complex layer | bridge sample (design: contract §12) |
| Every "comparable with caveat" of the comparability matrix | the measurements the matrix names; none exists |
| The release contract on real material: a release of real CO.PRE.PAN exports verified with exports present (handoff gate PG4); the export object with an adopted extractor, an annotation layer, parsed dates | after Phase 3 / 4; needs O-3 for a durable exports root |
| The points where the two implementations of `crosscorpus-release/v1` read the text differently beyond the vectors (four found by reading) | a change of the bundle in its canonical home, with new vector cases; then both pins move. *Note 2026-10-22: the canonical home made that change on 2026-10-08 (draft revision 2, bundle `429f55eb1992be7adf230b501e9ecf80ba944478b3a91a31943f3cfef9442255`, CO.RA.PAN commit `374d2e44e`: 93 cases and 30 pattern vectors) and pins it; this repository still pins revision 1 and CPD-0012 quotes it. Owed: taking revision 2 over (copy, pin, the new cases in this repository's checks, a renewed local adoption) — a decision, not done by the audit*. *Note 2026-11-14: **paid on this side** — revision 2 copied verbatim, the own checks changed to its rules and conformant with all 93 cases and 30 pattern vectors, the pin moved, the local adoption renewed (CPD-0034). Still owed jointly: CO.RA.PAN's adoption record and the joint adoption (contract §14.3 step 3)*. *Note 2026-11-28: revision 3 (typed written text) taken here (CPD-0047) before CO.RA.PAN's `main` and its adoption; owed: CO.RA.PAN observing this pin, merging its integration branch, its adoption record, then the joint adoption (handoff §6 steps 3–4)* |
| The analysis contract after CO.RA.PAN retired speech mode (its D116, 2026-10-16: the communicative situation type over professional-speaker core turns; a stored `prerecorded` read as `unknown`, its D101) | a joint decision on the comparison populations and a new version of `crosscorpus-analysis` (found by the audit of 2026-10-22; not decided) |
| Writer lock and append locks on the file system the runtime workspace will really use; exclusive publication on the real preservation target (a share) | Phase-1 gate on the chosen target (O-3) |
| Integrity of the *descriptive* fields of pack manifests, preservation manifests and run results (a single changed bit was not noticed in about a third of cases: storage §17), and of rows written after the last closed run (until the next close) | not decided (CPD-0010, "Not decided here"); none is evidence that cannot be recomputed or has no other copy |
| Recovery after a power failure (un-synced data, directory entries) | not testable here; an operational assumption to state with O-3 |

## 7. Machine-readable assertions

Consumed by `tests/test_repository_contract.py`. The test compares this block with
`src/coprepan/stages.py` and enforces the axis rules of §1. **Update this block, the tables above
and the code in the same run** as any change of state; a state is never raised here without the
run report that carries the evidence.

<!-- status_assertions:begin -->
```json
{
  "schema": "coprepan-status-assertions/v1",
  "as_of": "2026-12-04",
  "production_pipeline_exists": false,
  "external_api_in_production_path": false,
  "git_initialised_by_bootstrap": false,
  "stages": {
    "outlet_registry":       {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "discovery":             {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "fetch":                 {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "raw_preservation":      {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "document_identity":     {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "extraction":            {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "admission_labels":      {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "normalisation":         {"implementation": "IMPLEMENTED", "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "nlp":                   {"implementation": "IMPLEMENTED", "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "enrichment":            {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "release":               {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"},
    "cross_corpus_contract": {"implementation": "PARTIAL",     "validation": "NOT_VALIDATED", "activation": "INACTIVE"}
  },
  "open_production_gates": ["O-1", "O-3", "O-4", "O-11", "O-12", "PHASE_1_CORE", "PHASE_2_CANARY"]
}
```
<!-- status_assertions:end -->

## 8. History

- 2026-10-06 — repository bootstrap: foundation documents, naming module, tests. No pipeline.
  Run report: [`docs/agent-runs/2026-10-06_coprepan3-repository-foundation-bootstrap.md`](agent-runs/2026-10-06_coprepan3-repository-foundation-bootstrap.md).
- 2026-10-07 — repository and path migration (infrastructure only; no stage state changed). The
  legacy repository and the studies repository were archived unchanged; the rename of this
  repository to its new place is handed to the operator. Git is still not initialised.
  Run report: [`docs/agent-runs/2026-10-07_repository-and-path-migration.md`](agent-runs/2026-10-07_repository-and-path-migration.md).
- 2026-10-07 — migration closure (infrastructure only; no stage state changed). The operator
  renamed this repository to `C:\dev\panhispanic_media_corpora\coprepan`; the suite was confirmed
  from the new place; git was initialised (`main`) with the foundation as its first commit and
  `origin` set to `https://github.com/FTacke/coprepan.git`. This entry supersedes the two
  "handed to the operator" / "not initialised" statements of the entry above.
  Run report: [`docs/agent-runs/2026-10-07_coprepan-repository-migration-closure.md`](agent-runs/2026-10-07_coprepan-repository-migration-closure.md).
- 2026-10-07 — Foundation Core I (implementation; reproducibility / infrastructure integrity
  only). Id serialisation and canonical URL key frozen (CPD-0003); outlet registry schema;
  ledger and state machine; fail-closed root resolution, promotion and outage spool; write-once
  layer store. Stages 1, 4 and 5 move to `PARTIAL`. **Not done: the legacy import was built but not
  run on the legacy database**, so the registry is empty and no legacy-name mapping exists. No
  validation, no activation, no gate closed.
  Run report: [`docs/agent-runs/2026-10-07_foundation-core-i.md`](agent-runs/2026-10-07_foundation-core-i.md).
- 2026-10-07 — foundation, architecture and core-pipeline run (implementation; reproducibility and
  robustness only). Foundation Core I closed: the legacy import ran on a copy of the legacy
  database (82 proposed outlets, 352 proposed channels, nothing registered) and CPD-0003 was
  reviewed (kept). This supersedes the "not run" statement of the entry above. Legacy archaeology
  recorded; CPD-0004 (legacy dispositions) and CPD-0005 (core pipeline contracts) decided.
  Implemented on recorded exchanges: acquisition run, fetch record, sealed pack, raw preservation
  wiring, document identity, extraction contract with a baseline extractor, replay; vertical
  canary on synthetic fixtures. Stage 6 moves to `PARTIAL`. No network code, no registered outlet,
  no validation, no activation, no gate closed; one gate added (registry review).
  Run report: [`docs/agent-runs/2026-10-07_foundation-architecture-and-core-pipeline.md`](agent-runs/2026-10-07_foundation-architecture-and-core-pipeline.md).
- 2026-10-07 — discovery and acquisition-readiness run (implementation; reproducibility and
  robustness only). CPD-0004 and CPD-0005 audited; CPD-0005 amended forward-only by CPD-0006
  (fetch kind, the stored body, observation keys). Built and tested offline: discovery, HTTP
  fetcher, policy gate, robots evidence, crawler identity, HTTP acquisition run with request log,
  preservation-target readiness check, capacity model, acquisition baseline manifest, registry
  review package; the complete offline canary with failure injection against a loopback server;
  packs read by warcio 1.7.5. Stages 2 and 3 move to `PARTIAL`. **No external request was made and
  none can be made as committed.** No outlet registered, no policy decided, no target chosen, no
  validation, no activation, no gate passed. Gate O-12 (acquisition baseline freeze) added; the
  gate named `REGISTRY_REVIEW` in the previous entry is O-11.
  Run report: [`docs/agent-runs/2026-10-07_discovery-acquisition-readiness-offline-e2e.md`](agent-runs/2026-10-07_discovery-acquisition-readiness-offline-e2e.md).
- 2026-10-07 — pre-canary completion run (implementation; reproducibility and robustness only).
  **O-10 `PASS`**: on operator go-ahead the legacy freeze manifest `coprepan-legacy-2026-06` was
  built read-only and re-verified (32,235 files, 18,782,593,808 bytes; legacy tree unchanged); the
  frozen release itself stays open on O-3. Decided (CPD-0007) and built offline: candidate
  qualification, candidate lifecycle and fetch plan, conditional requests, permanent-redirect
  handling, robots sitemaps and crawl-delay evidence, channel health, technical admission labels,
  extractor lifecycle, the extraction evaluation harness with review package, a gold-sample design,
  an extractor-candidate list, the canary planner and preflight. Stage 7 moves to `PARTIAL`. A
  fourth refusal exists: the schedule policy is `NOT_DECIDED` (part of O-1). **No external request
  was made and none can be made as committed.** No outlet registered, no policy decided, no target
  chosen, no gold created, no extractor adopted, no validation, no activation.
  Run report: [`docs/agent-runs/2026-10-07_pre-canary-completion-legacy-freeze-phase3-readiness.md`](agent-runs/2026-10-07_pre-canary-completion-legacy-freeze-phase3-readiness.md).
- 2026-10-07 — Phase-3 and cross-corpus analysis contract run (decision + implementation of a
  prototype; reproducibility and robustness only). CO.RA.PAN 3.0 and the studies repository read
  read-only. Decided for COPREPAN's side (CPD-0008): the analysis contract
  `crosscorpus-analysis/v1`, the shared field `production_mode`, five value states, the token
  denominator, release and manifest semantics, the compatibility view, and the order and
  boundaries of COPREPAN's text layers. Built: validator, adapter, two synthetic fixtures. Stage 12
  moves to `PARTIAL`. **O-6 is not closed**: `TECHNICAL_PROPOSAL_READY` · `JOINT_DECISION_OPEN`.
  Nothing changed in CO.RA.PAN. No corpus material, no annotation by an instrument, no gold, no
  validation, no activation. Finding on record: the finished studies compared `tense-v3` press
  labels with `tense-v4` radio labels; their equivalence was never tested.
  Run report: [`docs/agent-runs/2026-10-07_phase3-crosscorpus-analysis-contract.md`](agent-runs/2026-10-07_phase3-crosscorpus-analysis-contract.md).
- 2026-10-08 — adversarial persistence, crash-recovery and concurrency audit (diagnosis + repair;
  robustness and reproducibility only). Measured with real processes on the code of the previous
  run: two writers silently lost ledger and table records (389 of 600; 597 of 900 on disk);
  different contents were both "promoted" under one identity; conflicting layer answers left every
  slot unreadable; four interruption states had no way on; one lost a relation for good. Repaired
  (CPD-0009): an enforced writer lock per workspace, serialised and read-back appends, a chained
  ledger record (`v2`), exclusive binding on the preservation root, a layer store that keeps one
  answer, atomic run records, re-derived relations, reconciliation of the ledger from a verified
  pack, `recovery.diagnose` / `repair`, a 304 believed only for a preserved body. 90 tests added,
  40 of them with real process kills or real concurrent processes. `PRE_CANARY_ROBUSTNESS = PASS`
  for that scope. **No gate closed**; no external request; nothing validated scientifically.
  Run report: [`docs/agent-runs/2026-10-08_adversarial-persistence-crash-recovery-concurrency.md`](agent-runs/2026-10-08_adversarial-persistence-crash-recovery-concurrency.md).
- 2026-10-08 — evidence-table integrity closure (implementation; robustness and reproducibility
  only). Decided (CPD-0010): primary evidence is chained, derived state is rebuildable. Measured
  before: of 40 single-bit changes per file, 39–40 were not noticed in the request log, discovery
  inputs, events and candidates, qualifications and labels, and 4–22 in the identity tables. Now:
  chained request log, discovery inputs and events, qualifications and labels (row schemas `v2`);
  heads of all chained tables and the ledger recorded when a run closes (run result `v2`); the
  candidate table checked against its evidence and completable; the identity tables rebuilt from
  preserved packs and compared, with the four statuses of CPD-0010 §5. After: 0 of 40 not noticed
  in every table except the labels (7 of 40, all in the last row, written after the run closed).
  A run now refuses to start on a request log or discovery table that does not authenticate.
  `PRE_CANARY_EVIDENCE_INTEGRITY = PASS`. **No gate closed**; no external request; nothing
  validated scientifically.
  Run report: [`docs/agent-runs/2026-10-08_evidence-table-integrity-closure.md`](agent-runs/2026-10-08_evidence-table-integrity-closure.md).
- 2026-10-08 — second, independent implementation of the joint release contract
  `crosscorpus-release/v1` (implementation + decision; reproducibility, robustness and independent
  technical conformance only). CO.RA.PAN read read-only; its bundle taken verbatim and pinned
  (digest `4fb72acf…dbbe0`, unchanged since its commit `0a5f41dec`). CO.PRE.PAN's own checks
  reproduce every digest and all 52 vector cases; no contradiction found in the bundle; four
  readings that differ beyond the vectors recorded as proposals. Decided: the native export object
  `coprepan-export/v1` (CPD-0011); local adoption, study pin semantics amending CPD-0008 §7, and a
  recommendation on Q1 that is not a joint decision (CPD-0012). Stage 11 moves to `PARTIAL`.
  **The joint contract is not frozen; no release was built; nothing changed in CO.RA.PAN.** No gate
  closed; no external request; nothing validated scientifically.
  Run report: [`docs/agent-runs/2026-10-08_crosscorpus-release-v1-coprepan-second-implementation.md`](agent-runs/2026-10-08_crosscorpus-release-v1-coprepan-second-implementation.md).
- 2026-10-08 — gate closure towards the real canary, as far as it does not need the operator
  (decision + implementation; technical gate evidence only). The release-contract run was pushed.
  **O-11, canary subset `PASS`**: five routine outlets registered, each by a registration record
  with its evidence (CPD-0013); 77 stay proposed. **O-1 `PASS` for the canary scope**: the
  acquisition policy and the schedule policy of the first canary are decided; `Crawl-delay` can
  now bind as a minimum pause (policy schema `v2`); `external_acquisition` stays `disabled` until
  the canary is armed. **O-2 `BLOCKED` on the operator**: no crawler contact exists in the
  repository and none was invented. **O-3 `OPEN`**: no root is configured; three reachable volumes
  of different institutional kind were inventoried, none chosen. **No external request was made**
  (public web search for registry facts only; no page of an outlet was fetched). No canary, no
  capacity measurement, no Phase-3 work.
  Run report: [`docs/agent-runs/2026-10-08_registry-policy-storage-real-acquisition-canary.md`](agent-runs/2026-10-08_registry-policy-storage-real-acquisition-canary.md).
- 2026-10-08 — crawler identity, public site, storage architecture and the interim preservation
  target (decision + implementation + one deployment; reproducibility and robustness only).
  **O-2 `PASS`**: the identity of the operator's decision is configured after its contact page
  went live at `coprepan.hispanistica.com/crawler/` (static files on the existing nginx virtual
  host; the vhost, the certificate and every other site unchanged; receipt versioned). Storage
  roles aligned with CO.RA.PAN 3.0 under this repository's names, separation enforced, runtime
  and spool roots configured, **interim primary preservation root on `D:` qualified** (readiness
  `READY`; persistence, crash and concurrency suites with their temporary files on that file
  system; spool failover on the real roots). `D:` is not a backup and not the long-term target;
  the move to the new university file system is a verified copy and a switch of one variable.
  Decided: CPD-0014. **No external request to any outlet was made; no canary; the enabling switch
  of the acquisition policy is still off.**
  Run report: [`docs/agent-runs/2026-10-08_crawler-site-storage-o2-o3-interim.md`](agent-runs/2026-10-08_crawler-site-storage-o2-o3-interim.md).
- 2026-10-08 — joint storage-management contract (run from the CO.RA.PAN repository with write scope here; no stage state changed).
  `crosscorpus-storage/v1` in force in both repositories (bundle `8d17fc214076b21e47774d228e016dfe36484b29ce0ecad693456c07f9018fb3`, pinned copy here,
  CO.RA.PAN D95). Role separation is decided by the contract's function; **the outage spool is wired into the
  acquisition path** (`preserve_pack`, `drain_spooled_packs`), spool records are named per area; read-only
  status, joint-check and migration-inventory tools. The storage roots of this workstation are unchanged:
  no backup, the interim primary a sole copy holding its marker only, the institutional file system not
  configured. Decided: CPD-0015. **No external request to any outlet was made; no canary; the enabling switch
  of the acquisition policy is still off.**
  Run report: [`docs/agent-runs/2026-10-08_joint-storage-contract-and-spool-wiring.md`](agent-runs/2026-10-08_joint-storage-contract-and-spool-wiring.md).
- 2026-10-08 — canary driver, verification and measurement tools, runbook (implementation + decision;
  reproducibility and robustness only). The staged driver is built and qualified offline against a
  scripted outlet (CPD-0016); the baseline manifest has a canary scope; the end-of-canary `verify`
  (read-back, fixity, replay without network, receipt re-derived from evidence) and the O-4 `measure`
  exist; a review codebook for the Phase-3 gold is drafted. **The arming step was refused by the
  permission layer of the session and is left to a person; no baseline is frozen, no request was made,
  the switch is off, no O-4 measurement exists.** Run report: [`docs/agent-runs/2026-10-08_canary-driver-and-arming-prepared.md`](agent-runs/2026-10-08_canary-driver-and-arming-prepared.md).
- 2026-10-08 — research-TDM acquisition policy (decision + implementation; reproducibility and robustness
  only). Robots evidence, research-TDM eligibility and the acquisition decision are three layers
  (CPD-0017): a `Disallow` is recorded and overridden only as `ALLOW_RESEARCH_OVERRIDE` with its
  provenance; technical access controls are classified, never worked around, and hold the origin; opt-out
  and legal hold stop a source for a person. The primary sources read and the limits of that reading are in
  the decision. The public crawler page says so and was redeployed. **Not legal advice, not reviewed by a
  legal office, no claim of RFC 9309 conformance.** Run report: [`docs/agent-runs/2026-10-08_research-tdm-acquisition-policy.md`](agent-runs/2026-10-08_research-tdm-acquisition-policy.md).
  In the same run the arming was attempted under the operator's explicit authorisation: the edit of the
  switch was accepted, the test run on the armed tree was **refused by the permission layer**; the edit
  was taken back. **No baseline is frozen, no request was made to any publisher, no O-4 measurement and
  no Phase-3 package exist.** Reports:
  [`docs/agent-runs/2026-10-08_real-acquisition-canary-o4.md`](agent-runs/2026-10-08_real-acquisition-canary-o4.md),
  [`docs/agent-runs/2026-10-08_phase3-real-extraction-review-package.md`](agent-runs/2026-10-08_phase3-real-extraction-review-package.md).
- 2026-10-08 — authorised canary, third attempt (no state changed). On the operator's explicit authorisation
  the arming edit was attempted again and **refused by the permission layer at the edit itself**; not worked
  around. The switch is `disabled`, no baseline is frozen, no request was made to any publisher, no O-4
  measurement and no Phase-3 package exist. Run report:
  [`docs/agent-runs/2026-10-08_canary-arming-refused-third-attempt.md`](agent-runs/2026-10-08_canary-arming-refused-third-attempt.md).
- 2026-10-08 — the operator armed (`1f59e01`) and froze a first baseline; the preflight refused it ("does not match
  its own digest"). Diagnosis: the digest covered `state`, which a freeze changes — no frozen manifest could ever
  verify; the artefact was correct. Repaired with regression tests (`15ec1fd`, the new pinned commit), a second
  baseline frozen on it (`96c271e3…`), preflight `READY`. The driver's `run` command was refused to the agent by the
  permission layer; no request was made in that run. Run report:
  [`docs/agent-runs/2026-10-08_baseline-digest-repair-real-canary-o4-phase3.md`](agent-runs/2026-10-08_baseline-digest-repair-real-canary-o4-phase3.md).
  That entry and the two before it are superseded in one point by the next: the canary has since run.
- 2026-10-08 — **the first real canary** (started by the operator) evaluated: 27 requests, 24 answers preserved
  and verified, 13 article pages — all of one outlet; `PARTIAL`. Findings F1–F6 (§5a) reported, not repaired. O-4
  measured for the first time, still `OPEN`. **`external_acquisition` set back to `disabled`** (`4cb4ea1`). Three
  classical extractor candidates selected, pinned and wrapped (CPD-0018); a pilot review package built on the thirteen
  preserved pages; `PHASE3_SAMPLE = INSUFFICIENT_FROM_CANARY`; no gold. No stage state changed. Run report:
  [`docs/agent-runs/2026-10-08_real-canary-evaluation-o4-phase3-pilot.md`](agent-runs/2026-10-08_real-canary-evaluation-o4-phase3-pilot.md).

- 2026-10-09 — integrated discovery, source-recovery and acquisition-qualification run (diagnosis + implementation; reproducibility
  and robustness only; **no request to any publisher**). The legacy import was audited against a copy of the legacy database: complete,
  no discrepancy; legacy classes per channel and outlet with their rules. Passive prediscovery for all 82 outlets; a versioned
  source-discovery inventory with six analytic flags (1 `ACQUISITION_VERIFIED`, 2 `QUALIFIED`, 5 `REGISTERED`, 0 stable). The findings
  F1–F7 of the first canary repaired with regression tests and replayed on the preserved answers (CPD-0019): `robots-parser/3`,
  `access-control/2`, `channel-parser/2`, `canary-driver/3`. Policy `canary/2026-10-09.1` (one more disabled channel; the switch
  `disabled`). A second canary prepared; an extended canary of twelve outlets as a registration proposal. The permission refusals of
  2026-10-08 were diagnosed: all were the arming chain, none a file or configuration fault. No stage state changed; no gate closed.
  Run report: [`docs/agent-runs/2026-10-09_discovery-source-recovery-and-acquisition-qualification.md`](agent-runs/2026-10-09_discovery-source-recovery-and-acquisition-qualification.md).

- 2026-10-09 (later) — second canary: **not run; stopped at the operator's gate** (arming, §1 of the runbook, and the freeze of the
  baseline are a person's acts). No request to any publisher; the switch stays `disabled`. In the same run the proposal of the
  extended canary was reviewed: 8 of 12 outlets `READY_FOR_REGISTRATION_REVIEW` (recommended first wave of six countries), 3
  `NEEDS_VERIFICATION`, 1 `DEFER` (`config/registry_review/extended_canary_review_2026-10-09.json`; a recommendation, nothing
  registered). No stage state changed. Run report: [`docs/agent-runs/2026-10-09_second-real-canary-and-extended-readiness.md`](agent-runs/2026-10-09_second-real-canary-and-extended-readiness.md).

- 2026-10-09 (third run of the day) — integrated source expansion (consolidation + implementation; reproducibility and robustness only;
  **no request to any publisher, no canary**: the arming is the operator's). The operator's research supplement of 19 entries classified against
  the registry, the 301 channel hypotheses and the 60 proposals (1 identical, 4 additional evidence, 1 new channel, 10 already proposed, 3 new
  outlets). CPD-0020: candidate budget newest-first (and the F7 reading of CPD-0019 corrected), paginated and dated HTML listings whose
  candidates wait for a rule, incremental index reading, outlets new to the registry, the operator's one-command workflow. A third wave of nine
  new outlets proposed. `channel-parser/3`, `candidate-filter-generic/2`, `canary-driver/4`. No stage state changed; no gate closed.
  Run report: [`docs/agent-runs/2026-10-09_integrated-source-expansion-and-acquisition-qualification.md`](agent-runs/2026-10-09_integrated-source-expansion-and-acquisition-qualification.md).

- 2026-10-09 (fourth run of the day) — three-wave qualification: **prepared and stopped at the operator's gate; no request, no canary, nothing
  registered**. The operator's wrapper was reviewed on its error paths and ten defects repaired (CPD-0021); the three waves are laid out as
  one decision sheet. Still one outlet with verified acquisition. Run report: [`docs/agent-runs/2026-10-09_three-wave-qualification-prepared.md`](agent-runs/2026-10-09_three-wave-qualification-prepared.md).

- 2026-10-09 (fifth run of the day) — **the operator started the second canary by hand; it stopped after the tests on the arming commit and
  disarmed itself** (`17cde55` armed, `fb912a1` disarmed, six minutes; no baseline, no request). Cause, reproduced: 22 tests written on
  2026-10-09 copied the tracked policy and assumed its switch was `disabled`; on the arming commit it is not. Repaired; the suite passes in
  both states of the switch again. The disarming of the tool worked on its first real use (file, `HEAD`, remote read back). A hook now refuses
  heredocs mechanically (AGENTS §5). **Delegated operator authorisation was decided by the operator as a direction (CPD-0022) and not built**:
  the permission layer of the agent's session refused it, and it was not worked around. Still one outlet with verified acquisition; no
  request since 2026-10-08. Run report: [`docs/agent-runs/2026-10-09_delegation-blocked-and-manual-canary-diagnosed.md`](agent-runs/2026-10-09_delegation-blocked-and-manual-canary-diagnosed.md).

- 2026-10-09 (sixth run of the day) — **real acquisition in four canaries; the delegated operator mode built and used** (CPD-0023, CPD-0024).
  The operator's interactive second canary completed; waves B, C1 and C2 were armed and frozen by the commissioned agent under versioned
  authorisation records, with no typed confirmation. 163 item pages preserved, verified and replayed; outlets with verified acquisition
  1 → 14, countries 1 → 11; 17 outlets registered (22 in all). Four defects of this project found on real servers and repaired (F8, F9, F10,
  F14), two recorded and open (F11, F12); four origins held. One interrupted start left two unrecorded requests. The switch is `disabled`.
  Run report: [`docs/agent-runs/2026-10-09_autonomous-acquisition-recovery-and-three-wave-execution.md`](agent-runs/2026-10-09_autonomous-acquisition-recovery-and-three-wave-execution.md).

- 2026-10-09 (seventh run of the day) — **the whole known source stock qualified** (CPD-0025, CPD-0026). 145 outlet hypotheses counted and
  given one disposition each; 92 registered by rule (114 in all); five delegated waves over 97 outlets, 584 requests. Outlets with verified
  acquisition 14 → 83, countries 11 → 20; 18 origins held, compared one by one with the legacy record (one our own false positive, repaired).
  F8–F12 and F14 confirmed on real servers. An identity rebuild after a URL-rule amendment was adopted by the agent as a change decision and
  awaits the operator's confirmation. An intake-readiness configuration of 85 outlets exists and starts nothing. The switch is `disabled`.
  Run report: [`docs/agent-runs/2026-10-09_comprehensive-source-qualification-and-intake-readiness.md`](agent-runs/2026-10-09_comprehensive-source-qualification-and-intake-readiness.md).

- 2026-10-10 — **access policy: holds with a scope; a refused robots address is not a refused origin** (CPD-0027). Of eighteen holds, four
  rested on the project's own rule and are gone; fourteen were real. One bounded recovery wave (eight outlets, 53 requests): Efecto Cocuyo and
  Radio Progreso yield articles; El País yields five full articles and then answers with a CAPTCHA and is held; La Jornada's articles are behind
  a challenge. Verified outlets 83 → 86 (85 usable); intake-readiness file of 87 outlets. The switch is `disabled`.
  Run report: [`docs/agent-runs/2026-10-10_access-policy-liberalisation-and-source-recovery.md`](agent-runs/2026-10-10_access-policy-liberalisation-and-source-recovery.md).
- 2026-10-10 — **governance closure; the bounded, timed intake built** (CPD-0028, CPD-0029). The open points of CPD-0025 to CPD-0027
  confirmed forward-only; an intake controller with its own authorisation record, budgets, binding deadline, restart, finalizer and
  disarming, qualified offline. Run report: [`docs/agent-runs/2026-10-10_governance-closure-and-autonomous-24-hour-intake.md`](agent-runs/2026-10-10_governance-closure-and-autonomous-24-hour-intake.md).
  *Added 2026-10-22:* the same report (§9–§11) records that the 24-hour intake `in1-20261010-24h` ran
  2026-10-10T08:59:45Z–2026-10-11T08:59:45Z and was finalized and disarmed by its scheduled task (`COMPLETED`, verification
  `PASS`, `48446d3`): 7 173 requests, 3 681 item pages 2xx from 85 of 87 outlets in 20 countries; the debts D1–D3 were named on
  2026-10-11 (§6).

*The entries from 2026-10-14 to 2026-10-20 were added by the audit of 2026-10-22; the runs had updated the dated paragraphs at the
top and §5, not this list.*

- 2026-10-14 — NEW_FS Phase B (CPD-0030): the PRESERVATION root's identity is checked at every resolution (T2); the pre-copy
  tool; a verified pre-copy of the interim primary (8,816 objects / 395,018,230 B) on the institutional share
  (`PRE_COPY_NOT_PRIMARY`, readiness `READY`); no cutover. Run report:
  [`2026-10-14_newfs-phase-b-implementation-qualification-precopy.md`](agent-runs/2026-10-14_newfs-phase-b-implementation-qualification-precopy.md).
- 2026-10-18 — NEW_FS Phase C: the institutional share is the PRESERVATION primary since 15:29:20 +02:00; closing
  reconciliation without a problem; the interim primary on `D:` kept as a protected fallback, not a backup; no production write.
  Run report: [`2026-10-18_newfs-phase-c-cutover.md`](agent-runs/2026-10-18_newfs-phase-c-cutover.md).
- 2026-10-19 — NEW_FS Phase D: a BACKUP on `D:` produced from and verified against the primary (8,816 objects, restore test
  25/25); daily task `COPREPAN_PreservationBackup`. Run report:
  [`2026-10-19_newfs-phase-d-backup.md`](agent-runs/2026-10-19_newfs-phase-d-backup.md).
- 2026-10-19 — CPD-0031: `crosscorpus-storage/v1` revision 2 taken over (bundle `49a3ca88…afb036`; the archive holding
  LEGACY). The run was a joint one from CO.RA.PAN; its report is in that repository (no report here).
- 2026-10-20 — CPD-0032: the LEGACY holding is PRESENT; the frozen legacy repository archived as tree `coprepan` (3,583 files,
  PRESERVED) with a verified B1 backup; legacy freeze steps 2–3 done, step 4 open. Run report:
  [`2026-10-20_legacy-holding-activation-and-archive.md`](agent-runs/2026-10-20_legacy-holding-activation-and-archive.md).
- 2026-10-22 — full repository, pipeline, documentation, scientific and cross-corpus consistency audit (diagnosis with bounded
  repairs; no stage state changed, no gate closed, no request to any publisher). Run report:
  [`2026-10-22_full-repository-pipeline-documentation-scientific-crosscorpus-audit.md`](agent-runs/2026-10-22_full-repository-pipeline-documentation-scientific-crosscorpus-audit.md).
- 2026-10-22 — audit closure (implementation; no stage state changed, no gate closed): run reports are published on `main`
  docs-only (`scripts/publish_run_report.py`, generated `docs/agent-runs/INDEX.md`); a run's worktree is removed only when
  nothing can be lost (`scripts/worktree_closure.py`); CPD-0032 got its formal "Alternatives considered" section on the
  operator's authorisation; `scripts/qualify_storage_roots.py spool-failover` writes only inside this corpus's own
  directory and refuses on the current primary, whose parent is the shared umbrella. Run report:
  [`2026-10-22_audit-closure-run-reporting-merge-and-worktree-lifecycle.md`](agent-runs/2026-10-22_audit-closure-run-reporting-merge-and-worktree-lifecycle.md).
- 2026-11-14 — architecture, storage, contract and acquisition-readiness run (diagnosis + implementation; no stage state changed, no gate
  closed, no request to any publisher): CO.PRE.PAN's shared I/O bounded and yielding to CO.RA.PAN, the daily full re-hash of the primary
  replaced by an incremental backup with stated evidence reuse and fixity rotation, the per-promotion manifest scan replaced by a local
  index, `intake-controller/2` (CPD-0033); `crosscorpus-release/v1` draft revision 2 taken over (CPD-0034); qualified offline only (the share refused the account's logons). Run report:
  [`2026-11-14_coprepan-architecture-storage-contract-and-acquisition-readiness.md`](agent-runs/2026-11-14_coprepan-architecture-storage-contract-and-acquisition-readiness.md).
- 2026-11-14 — CPD-0034: `crosscorpus-release/v1` draft revision 2 taken over verbatim (bundle `429f55eb…2255`, CO.RA.PAN
  `374d2e44e`) and pinned after this repository's own checks, changed to the revision's rules, reproduced all 93 cases and 30
  pattern vectors; local adoption renewed, CPD-0012 superseded in part. Still `DRAFT`, not jointly adopted; no stage state
  changed, no gate closed, no request to any publisher.
- 2026-11-14 — backup calendar and acquisition-readiness closure (CPD-0035; no stage state changed, no gate closed, no request to any
  publisher): maintenance Monday–Friday from 08:00 Europe/Berlin, enforced in code, the task re-timed (before: daily 04:45); health
  by missed weekday slots; `NEEDS_FULL_AUTHORIZATION` instead of an automatic FULL run; new transfers held while CO.RA.PAN is slow or
  recovering; pending packs from the ledger; bounded catch-up, drain and cache warm-up; `seed-cache` from the verified backup;
  an operations block in `storage_contract.py status`; the first `intake-controller/2` intake prepared (not authorized). Run report:
  [`2026-11-14_coprepan-backup-calendar-acquisition-readiness-closure.md`](agent-runs/2026-11-14_coprepan-backup-calendar-acquisition-readiness-closure.md).
- 2026-11-14 — source health and 24-hour-wave preparation (no stage state changed, no gate closed, no request to any publisher; the
  live part — first real backup, cache seed, the authorized canary — `BLOCKED` until a weekday): the source-health matrix of 145
  outlets from stored evidence (`scripts/build_source_health.py`); the calendar's `effective_from` (policy `2026-11-14.3`); an
  end-to-end request timeout (`FetchLimits.total_seconds`, 120 s); the canary's authorization record prepared from the brief; the
  24-hour wave prepared (draft plan of 71 outlets, budgets, requalification request). Run report:
  [`2026-11-14_coprepan-source-health-and-24h-wave-preparation.md`](agent-runs/2026-11-14_coprepan-source-health-and-24h-wave-preparation.md).
- 2026-11-28 — CPD-0047: `crosscorpus-release/v1` draft revision 3 (typed written text, §8.1; bundle `683f08f2…e667`, 80 files,
  CO.RA.PAN `ac46e2ff`, its integration branch) taken over verbatim and pinned after this repository's own checks reproduced all
  127 cases, 23 `typed_documents` vectors and 30 pattern vectors; the analysis-contract amendments A1–A6 applied; the typed export
  implemented (analysis bundle end to end; release and study builders fail-closed: no typed release but a fixture before the joint
  adoption). Taken **locally**; `DRAFT`, not jointly adopted; no stage state changed, no gate closed, no request to any publisher.
