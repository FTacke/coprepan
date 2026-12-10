# CPD-0060 — Processing closed runs during acquisition (`scientific-processing/3`), the scientific stock, `typed-projection/2` and the `/6` outcome

| Field | Value |
|---|---|
| Date | 2026-12-10 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | `scientific-processing/3` (`ACTIVE`, on the conditions in "Activation"); the stock producer `scientific-stock/1`; ticks every 15 minutes; `typed-projection/2` in the analysis export. `text-reuse/2` `near_identical` and `contained` qualified for precision; `RSV-2026-12-07-1` `CLOSED`. **Debt / not done:** `content-quality/6` is **not qualified** (no host met the frozen criteria) and not adopted; the section-label and agency-credit layers are **not usable** (systematic layer errors; not repaired here); the production proof under `/3` is the coming wave's |
| Decided by | the operator's brief of 2026-12-10 (Session_E, "Kontinuierliche wissenschaftliche Verarbeitung, Bestandsrückkopplung und Qualifikationsabschluss", §3–§6, §11) |
| Kind | architecture · change decision (scope version) · validation outcome |
| Execution | `coprepan.scientific_processing`, `coprepan.scientific_stock`, `coprepan.analysis_export`, `scripts/scientific_processing.py`, `config/scientific/processing_scope.json`, `scripts/core6_qualification.py`, `scripts/m2_reuse_qualification.py`, `config/validation/document_reservations.json` |
| Builds on / amends | CPD-0059 (Session_D: `exchange/v1` units and stock, `intake-controller/5`); supersedes the scope of CPD-0057 (`scientific-processing/2`, whose terminal rows stand); CPD-0058 (`/6` test) |
| Does not change | extraction, publication date, CORE (`content-quality/5`), text types (`text-types/2`), normalisation, NLP and its CO.RA.PAN equivalence, the holdout register, the reservation `RSV-2026-12-07-1`, the resource policy and CO.RA.PAN priority, the release contract |
| Run report | [`2026-12-10 continuous processing, stock and qualification close`](../agent-runs/2026-12-10_coprepan-continuous-processing-stock-and-qualification.md) |
| Evidence | [`/6` result](../intake/validation/CORE6_RESULT_2026-12-10.json); [M2/reuse result](../intake/validation/M2_REUSE_RESULT_2026-12-10.json) ([reference](../intake/validation/M2_REUSE_REFERENCE_2026-12-10.json), [control](../intake/validation/M2_REUSE_CONTROL_2026-12-10.json), [causes](../intake/validation/M2_ERROR_CAUSES_2026-12-10.json), [declared check](../intake/validation/M2_DECLARED_CHECK_2026-12-10.json)); tests `tests/test_scientific_processing_3.py`, `tests/test_crosscorpus_text_types.py`, `tests/test_exchange.py` |

## Context

Under `scientific-processing/2` a run of the holdout-protected period was processed only after its intake had ended, verified and
disarmed: during a 72-hour wave nothing was processed, and acquisition could not steer on what had become scientific stock. The
target is 2,000,000 qualified BODY words per country and calendar quarter. Session_D publishes, after each preservation cycle of
`intake-controller/5`, a write-once unit file per closed run (`exchange/v1`, CPD-0059) and reads a stock file that processing writes.

## Decision

1. **Admission per closed run.** A run of an intake that has a `units/` directory is admitted by its unit file alone when: the unit
   validates (`exchange.read_unit`: closed, never a holdout, verification `PASS` -- every 2xx item promoted to the preservation root
   and read back there; a spool copy is not preservation); it lies where it belongs; its intake is authorised in this repository
   under the authorisation the unit names; and every pack it names is sealed with exactly the bytes and SHA-256 the unit states
   (checked once per unit file, recorded in `<workspace>/scientific/units_checked.jsonl`). A refused unit stays refused and asks for
   a person. A run the holdout register lists is never admitted; reserved documents stay out. Backup state `NOT_YET` does not stop
   processing (agreed with Session_D: the bodies are read in full by processing and the packs are checked against the unit).
2. **What processing does not read for such an intake:** its `state.json`, the request log, the discovery tables, the preservation
   ledger and open packs. Legacy (pre-`exchange/v1`) packs are read sealed only and once (`legacy_packs.json`); the preservation
   ledger is read only while a legacy document is still due. Processing takes only `<workspace>/scientific/.writer.lock`, never the
   workspace writer lock. A running unit intake does not block processing; an intake without units still does.
3. **`scientific-processing/3`** = `/2` plus `admit_units` and `carry_over_from: ["scientific-processing/2"]`: a document with a
   terminal row under `/2` is done; nothing is processed again (AGENTS.md §11). Ledger rows gain `document_id`,
   `fetch_started_at`, `delivery` (intake, run, unit digest) and `body_canonical_sha256` (`text-reuse/2`); rows of `/2` receive the
   same identity once, in `identity.jsonl`, by reading their sealed packs again -- the extraction must give the payload the row
   names; no annotation is made.
4. **Cadence.** A tick every 15 minutes (was 60), each at most one batch of 500 documents with 6 threads, never two at once (task
   `MultipleInstances IgnoreNew` and the ledger lock); no minimum batch. Resource caps unchanged: measured 0.65–0.83 s per document
   gives a ceiling far above the up to 15,000 documents a day Session_D plans. Quiet windows and `PAUSE_IO` stop a run between
   documents; the documents not reached stay due.
5. **The stock** (`scientific-stock/1`, file schema `coprepan-scientific-stock/v1` of CPD-0059): written after a tick that ran,
   never in a quiet window or under `PAUSE_IO`, write-once and atomic, again only when changed or after 60 minutes. It counts with
   the shared rule (`crosscorpus-token-denominator/v2`, text type `body`) the documents whose last row is `DONE_ANNOTATED`, published
   in the quarter, covered by no hold now, once per `document_id` (newest fetch). Beside the stock, never in it: states, CORE
   decisions (REJECT, UNSURE), held, date-held, technical duplicates, exact reuse groups (shown, not subtracted), pending documents
   with an expected yield (outlet with ≥ 30 processed documents of the quarter, else its country, else the panel's lower quartile;
   flagged), completeness (backlog, refused or unchecked units, rows without identity) and the ledger digest. It is runtime data, not
   a change of plan.
6. **`typed-projection/2`.** A caption candidate that the BODY selection excluded as `module_caption` from a block of another kind
   (role `non_body`; e.g. a donation box "Tu aporte es seguro y confidencial.") is left out of the typed bundle alone, its
   annotation unused and counted; the BODY article stays. A BODY block of kind `caption` is still refused (contract §8.1.2 gives it
   no unit kind). `text-types/2` and the NLP are unchanged, so no fingerprint changes and nothing is annotated again. Found on 21 of
   3,895 annotated documents (four outlets) by a survey of the actual documents.
7. **`content-quality/6`: not qualified, not adopted.** The frozen design was applied unchanged. The content reference was sealed
   after the autonomous control (51 cases, 0 material errors). `co_semana` fails A3 on content alone (4 of 30 `no`: one horoscope,
   three lottery pages, against at most 1); `ar_perfil` has 21 frame documents, short of 30: incomplete. No host qualifies, so
   the authorised live access check would decide nothing and was not run: 0 publisher requests. Finding for a later CORE version
   (not authorised here): `/5` accepts free service pages (lottery results, horoscopes).

8. **Second metadata control (M2) and reuse classes**, as frozen in CPD-0058. References: Sonnet (A) and Haiku (B) over 120 cases
   and 30 pairs, Opus adjudication of 21 differing cases and 3 differing pairs, then `autonomous-reference-control/1`.
   - **M2 control.** The first random control (20 agreed cases) failed with 2 material errors: a declared AI-made audio component
     not recorded. One repair re-read the 7 cases with AI wording blind (0 corrections). The second, disjoint random control
     confirmed 20 of 20.
   - **Reuse control.** Every pair was controlled: 1 correction, no material error.
   - Both references are `SEALED_AFTER_AUTONOMOUS_CONTROL` and were committed before any comparison
     ([reference](../intake/validation/M2_REUSE_REFERENCE_2026-12-10.json),
     [control](../intake/validation/M2_REUSE_CONTROL_2026-12-10.json)). Error causes were given by Opus after scoring
     ([causes](../intake/validation/M2_ERROR_CAUSES_2026-12-10.json); names of one mechanism merged, which is the stricter
     reading). Result: [result](../intake/validation/M2_REUSE_RESULT_2026-12-10.json).

   | Component | Verdict | Known values | Systematic causes (≥ 3 errors) |
   |---|---|---|---|
   | section labels (`publisher-metadata/1`) | **not usable** | 88/110 | generic label as section (8), visible section label not read (7), joined tag value (3), two-level breadcrumb skipped (3) |
   | AI declaration (`ai-disclosure/1`) | usable as a selection basis | 6/6 (coverage 6/8) | none; 2 missed AI image credits |
   | agency credit (`agency-credit/3`) | **not usable** | 8/11 | agency credit line not read (4) |
   | URL path (inferred, not a component) | usable as an inferred value | 61/64 | none |
   | `text-reuse/2` `near_identical` / `contained` | **qualified for precision** | 10/10 / 10/10 same text | — |

   - **Below the threshold:** all 10 pairs drawn there are the same text by the reference. This is a recall gap of the rule,
     stated as cases; no recall is claimed.
   - **The declared check found no layer error:** every one of the 226 differences was put down to a cause; 2 come from the
     layer's documented 300-character cut.
   - **Q-AGENCY limit:** the frozen instructions define the agency roles by reference to `agent-annotator-metadata/1` question 5,
     which is not in the packet; every reader judged the roles from their names alone.
   - **No layer is repaired here.** Repairing a proven defect needs a new layer version and a test on documents that are not
     spent. Page-level metadata stay `PROVISIONAL` and never block NLP. `section-map/2` mappings stay provisional.
9. **`RSV-2026-12-07-1` is `CLOSED`**, since every qualification it held documents for is done or clearly decided. Its 402
   documents of `in4-20261208-24h` are processed like the rest of their intake (no historical backfill: they lie in the active
   scope and were only held back). The documents spent as test cases stay out of the development and any further qualification
   of the components they tested; the evidence is kept.

## Activation

`/3` is `ACTIVE` in the repository from its merge into `main` when: the tests of this decision and the full suite pass; Session_D
has run the full suite on the merged state of both branches; a dry run on the workspace plans the same eligible population as the
`/2` ledger with no backlog (done: 5,448 = 5,448, backlog 0). The scheduled task is registered again from the primary checkout with the
15-minute cadence. Acquisition starts only after the joint readiness of both sessions.

## Alternatives considered

- **Deleting the holdout block or admitting a running intake as a whole:** refused by the brief; admission stays per closed and
  checked run.
- **Reading the preservation ledger per item** instead of the unit: it would couple processing to the controller's files while they
  are written; the unit is the agreed interface.
- **Bumping `text-types` for the caption case:** would change NLP fingerprints and re-annotate broadly; the projection is the
  smallest correct fix.
- **Subtracting exact reuse from the stock:** only the qualified reuse rules may decide about multiple adoptions.

## Consequences

The scheduled task changes to 15 minutes. The stock directory grows by at most one file per 15 minutes while things change.
A refused unit, an escalated document or a failed stock write sets `needs_a_person` in `attention.json`.

## Not decided here

A CORE version that excludes service pages; the adoption of the release contract revision 3; anything about acquisition plans or
budgets (Session_D, CPD-0059).
