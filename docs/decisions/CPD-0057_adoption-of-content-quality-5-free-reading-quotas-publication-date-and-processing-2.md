# CPD-0057 — `content-quality/5` adopted, free reading quotas, publication date and quarter, `scientific-processing/2`

| Field | Value |
|---|---|
| Date | 2026-12-07 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | `content-quality/5` as the adopted CORE definition; `gold-body-codebook/3` for new references; `publication-date/1` with the quarter verdict as an admission condition of scientific processing; `scientific-processing/2` implemented. **Debt / not done:** the processing scope is **`INACTIVE`** (see "Activation"); `publication-date/1` has no independent check yet; no human reference anywhere |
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
recorded in `ticks.jsonl`; `ESCALATION.json` exists while a person is needed (a failed run, a document at the attempt limit, or
an intake neither disarmed nor changed for 12 hours) and the task ends with code 3. Registration is refused while the scope is `INACTIVE`.

## Activation

The operator authorised activation without further approval **when all of these hold**; a new, unforeseen conflict returns to the
operator. Until then the scope stays `INACTIVE`.

| condition | state on 2026-12-07 |
|---|---|
| intake `in4-20261208-24h` completed and disarmed (`finalized.verification` PASS, `disarmed.clean`) | not started |
| its preservation and backup proven | open |
| real processing proof on a bounded, representative sample of it, by the regular path, with a valid export | open |
| independent date check passed (V1, V2) | open |
| holds, reservations and holdout exclusion effective; adopted CORE used | implemented and tested; to be confirmed in the proof |
| resource limits and CO.RA.PAN priority effective | implemented and tested |

Activating: set `status` to `ACTIVE` with the evidence in a commit on `main`, then register the task from the primary checkout.
It covers new intake only: no backfill, no reprocessing, nothing of a protected set.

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
