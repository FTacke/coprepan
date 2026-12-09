# CPD-0057 — `content-quality/5` adopted, free reading quotas, publication date and quarter, `scientific-processing/2`

| Field | Value |
|---|---|
| Date | 2026-12-07 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | `content-quality/5` as the adopted CORE definition; `gold-body-codebook/3` for new references; `publication-date/1` with the quarter verdict as an admission condition of scientific processing; `scientific-processing/2`, **`ACTIVE` since 2026-12-09** (every activation condition below met; see "Activation" and "Real processing proof and date check"). **Debt / not done:** `publication-date/1` was checked on one day of acquisition and by one model family, no quarter boundary met; no human reference anywhere; `content-quality/5` leaves about 14 % of a representative sample `UNSURE` (not annotated) |
| Decided by | the operator's brief of 2026-12-07 (Session_E, "Wissenschaftliche Adoption, Quartalszulässigkeit, CORE-/Metadatenabschluss und reguläre Verarbeitung", §3, §4, §8, §9) |
| Kind | scientific adoption · operating method |
| Execution | `coprepan.adoption`, `coprepan.publication_date`, `coprepan.scientific_processing`, `scripts/scientific_processing.py`, `config/scientific/processing_scope.json` |
| Builds on / amends | CPD-0048, CPD-0050 (its interim rule ends), CPD-0053 (scope `/1` superseded by `/2`), CPD-0055, CPD-0056 (`quarter-scope/1`) |
| Run report | [`2026-12-07 adoption, quarter eligibility and activation`](../agent-runs/2026-12-07_coprepan-adoption-quarter-and-activation.md) |
| Evidence | [CORE result](../intake/validation/qualification_2026-12-07/core_result.json); [codebook/3](../intake/validation/GOLD_CODEBOOK_3.md); [date study](../intake/quality/publication_date_study_2026-12-07.json), [date check design](../intake/validation/DATE_VALIDATION_DESIGN_2026-12-07.md) |

## Context

CPD-0055 left the adoption of `content-quality/5` to the operator, because eight outlets keep no positive CORE on the reserve.
Until then an interim rule held (positive CORE only where `/4` and `/5` accept). The operator also decided how metered free
reading counts, and that only articles of the current calendar quarter are collected.

## Decision

### 1. `content-quality/5` is the adopted CORE definition

Evidence, on 154 documents of the protected reserve (agent reference, autonomously controlled; consumed for `/4` and `/5`):

| measure | `/4` → `/5` |
|---|---|
| false accepts among accepted, outlet-weighted | 7.9 % → 3.3 % (difference −4.6 points, 95 % −6.1 to −3.2); unweighted 8.0 % → 3.3 % |
| new false rejects in the narrow sense | 0 |
| reference-`yes` documents newly made `UNSURE` | 2.5 % (0.9 to 4.1); admitted share of reference-`yes` 98.3 % → 95.9 % |
| correctly accepted by `/4`, withheld by `/5` | 3 documents |
| reference CORE body words kept | 96.9 % (63,996 of 66,337) |
| false accepts remaining under `/5` | 4 documents (R007, R071, R148, R152) |

**Outlets.** Eight keep no positive CORE on the reserve: `co_semana`, `cr_la_nacion`, `es_abc`, `es_el_correo`, `es_el_mundo`,
`es_eldiario_es`, `uy_el_observador`, `uy_ladiaria`. No country loses all. For `es_eldiario_es` (2 documents) and `es_el_mundo`
(1) the withheld documents are `yes` in the reference: a known cost, not explained by an access restriction.

**What this is not:** no claim of error-freeness; the reference is agent-made and agent-controlled, one model family, with **no
human validation**; the populations are those of the reserve (78 qualified outlets at most).

The interim construction of CPD-0050 is replaced: production takes CORE from `coprepan.adoption.CORE` (`content-quality/5`). The
rule modules, their `PREFERRED` pointers, earlier decisions and negative results are unchanged.

The hold `SH-2026-12-04-2` (`cr_la_nacion`) **stays**: `/5` withholds both teaser pages it names, but its second reason, BODY
precision of 84.2 %, is not touched by a CORE rule.

### 2. Free reading quotas

Operator decision: an article that an anonymous reader can actually read in full within a free quota can be CORE; an exhausted
quota, hidden text, a teaser or mandatory registration cannot; unclear is `UNSURE`; nothing is reset, exploited or circumvented.
Written as point 4.6 of [`gold-body-codebook/3`](../intake/validation/GOLD_CODEBOOK_3.md). It governs references made from now
on. The qualification of `/4` and `/5` was judged under `/2` and is **not** reread. No rule of `content-quality/5` is changed by
it; a technical change that follows from it is a new version with its own validation (the candidate `/6`,
[CPD-0058](CPD-0058_reservation-content-quality-6-test-and-metadata-repairs.md)).

### 3. Publication date and quarter (`publication-date/1`)

- Quarters and local dates are `quarter-scope/1` (CPD-0056): the calendar date in the outlet's time zone; the quarter **in force at
  the acquisition** (the run's `quarter_scope.at`, else the retrieval instant), never the quarter at processing time.
- Order of evidence: the publisher's statements about this article (`datePublished`, `article:published_time` and equivalents)
  before declared statements (feed or news sitemap, generic date fields, agreeing `<time>`); the address path only corroborates or
  contradicts; modification, discovery, retrieval and processing times are never the publication date.
- Verdicts `IN_QUARTER`, `OUTSIDE_QUARTER`, `UNKNOWN`, `CONTRADICTORY`. Only `IN_QUARTER` admits a document to annotation; every
  other is recorded `HELD_PUBLICATION_DATE` with its raw and normalised statements. Nothing is deleted. A historical collection
  needs its own authorised scope.
- A statement up to 26 hours after the retrieval is a publisher's time-zone error and keeps its day, unless the day is at a
  quarter boundary (then `CONTRADICTORY`).
- On 4,759 development pages: 4,321 in the quarter, 221 outside, 215 unknown, 2 contradictory; 29 of the unknown ones would pass
  CORE. These are behaviour, not accuracy: the independent check is [fixed](../intake/validation/DATE_VALIDATION_DESIGN_2026-12-07.md)
  for the wave and precedes activation.

### 4. `scientific-processing/2` and its schedule

Order per document: extraction → date and quarter → CORE `/5` → metadata (provisional) → date hold → source hold → NLP. Eligible:
safely stored 2xx items fetched from 2026-12-08, no listed holdout run, no [reserved](../../config/validation/document_reservations.json)
document, and runs of completed, verified, cleanly disarmed and authorised intakes. Limits unchanged: 500 documents a run, 6
threads, `PAUSE_IO` and quiet windows of CO.RA.PAN respected, 3 attempts then `ESCALATED`. New: **no run while an intake of the
workspace is not disarmed.** The section table is `section-map/2` (CPD-0058). Documents processed under `/1` are not reprocessed.

Schedule: `scripts/scientific_processing.py tick`, hourly by the Windows task `CoPrepan-ScientificProcessing`; every turn is
recorded in `ticks.jsonl`; `attention.json` says whether a person is needed (a failed run, a document at the attempt limit, or
an intake neither disarmed nor changed for 12 hours) and the task ends with code 3. Registration is refused while the scope is `INACTIVE`.

## Activation

The operator authorised activation without further approval **when all of these hold**; a new, unforeseen conflict returns to the
operator. Until then the scope stays `INACTIVE`.

| condition | state on 2026-12-07 | state on 2026-12-09 |
|---|---|---|
| intake `in4-20261208-24h` completed and disarmed (`finalized.verification` PASS, `disarmed.clean`) | not started | **met** — `COMPLETED`, verification `PASS`, `disarmed` clean, disarm commit `fb10fb7` on `origin/main`, read from `state.json` and the policy file, not taken from the message |
| its preservation and backup proven | open | **met** — 7,403 of 7,403 bodies `RAW_PRESERVED` and read back (Session_D's report); every one of the 5,448 eligible bodies was read back and decoded again by the date census and 280 by the proof; incremental backup `BACKUP_VERIFIED` (13,616 objects) is Session_D's published statement, not re-run here |
| real processing proof on a bounded, representative sample of it, by the regular path, with a valid export | open | **met** — see below |
| independent date check passed (V1, V2) | open | **met** — see below |
| holds, reservations and holdout exclusion effective; adopted CORE used | implemented and tested; to be confirmed in the proof | **met** — the proof ledger holds 8 `HELD_SCIENTIFIC` (4 × `SH-2026-12-04-1`, 4 × `SH-2026-12-04-2`), no reserved or holdout document, every row `core.ruleset` = `content-quality/5` |
| resource limits and CO.RA.PAN priority effective | implemented and tested | **met** — 500 documents per run, 6 threads, pause and quiet windows read per run; tested |

Activating: set `status` to `ACTIVE` with the evidence in a commit on `main`, then register the task from the primary checkout.
It covers new intake only: no backfill, no reprocessing, nothing of a protected set.

## Real processing proof and date check (2026-12-09)

**Proof.** 280 documents of the wave (4 per outlet, 71 outlets, 20 countries, drawn by address hash, none reserved), processed by
the same per-document function the regular run uses (`SP.run`, driven with an explicit document list because the scope was still
`INACTIVE`, so the scheduled mode itself was not exercised before activation; the production layer store, a proof ledger of its own so the
production ledger stays untouched; the layers are content-addressed, so the production run reuses them): 0 failures, 216 `DONE_ANNOTATED` (133,247 tokens, 210 s of
annotation), 56 `DONE_NOT_CORE`, 8 `HELD_SCIENTIFIC`; a second run processed 0 (idempotent); every `metadata` row `PROVISIONAL`
under `section-map/2`; the typed export validated (213 documents, 106,583 counted tokens, default selection equals BODY).
CORE `/5` on the sample: 219 `ACCEPT`, 23 `REJECT`, 38 `UNSURE` — all 39 `UNSURE` reasons are `access_unclear`. **Cost of `/5`:**
about one document in seven is neither accepted nor rejected and is not annotated until a rule that can tell (`/6`, untested) or an
observation exists. That is the price of never counting an unseen paywall as CORE.

**Finding (export).** 3 of the 216 annotated documents carry a block the extractor types as a caption but whose unit kind the
contract (§8.1.2: the caption text type requires the unit kind `caption`) does not call a caption. The typed export refuses them.
Processing now leaves such a document out of the bundle with a counted reason (`not_in_bundle_caption_unit_kind`); no scientific
decision was invented. Whether the extractor or the contract changes is open and is not decided here.

**Date check** ([result](../intake/validation/DATE_CHECK_RESULT_2026-12-09.json); packets and sealed key outside git).
Census of all 5,448 eligible documents: 5,438 `IN_QUARTER`, 2 `OUTSIDE_QUARTER`, 6 `UNKNOWN` (all `ar_clarin`, no statement),
2 `CONTRADICTORY`. Sample by the frozen design and salt: 60 `IN_QUARTER` (at most 2 per outlet), 2, 6, 2 of the others — 70
blind Sonnet readers, one per packet, no verdict in the packet. **V1: 0 of 60** with a reference date outside the quarter.
**V2: 0 of 60** differ from the reader's date (the gate allowed 2). **V3: 0 losses** — the readers also found no date inside the
quarter for the 10 other cases (the 6 `UNKNOWN` are `cannot_tell` for the reader too). No difference arose, so no adjudication
was needed. **Limits:** one day of acquisition (no quarter boundary met; synthetic cases only); one model family; the reader sees
the same page statements the rule sees, so the check proves the rule reads them as a careful reader does, not that the page is
right; no human reference. 67 of 70 answers `high` confidence.

**Activation.** All conditions hold. `processing_scope.json` is `ACTIVE` (same version `scientific-processing/2`; the status is
not a scope change); the hourly task is registered from the primary checkout.

## Alternatives considered

- **Keep `/4` adopted with the interim rule until `/6` is tested** — not chosen by the operator; the pair of rules says in two
  places what one version says.
- **Take the feed date before the page's own statement** — rejected: a feed states an address's entry, often rewritten on update.
- **Admit `UNKNOWN` by the retrieval date** — rejected: the retrieval date is never a publication date.
- **Activate now on development evidence** — rejected: no real run on a representative new sample exists.

## Not decided here

- Releases: blocked while release contract revision 3 is not adopted by CO.RA.PAN
  ([handover](../crosscorpus/HANDOFF_CORAPAN_RELEASE_R3_ADOPTION_2026-12-07.md)). The release builder accepts the date bases of
  `publication-date/1` and names the used ones in the release's own vocabulary.
- Whether `SH-2026-12-04-2` is lifted once the outlet's BODY precision is shown.
