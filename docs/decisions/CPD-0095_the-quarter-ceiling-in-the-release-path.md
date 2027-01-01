# CPD-0095 — The ceiling of a quarter in the release path

| Field | Value |
|---|---|
| Date | 2026-12-31 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged; for CO.PRE.PAN releases with members of 2027-Q1 or later |
| Decided by | the binding ceiling is the operator's order of 30./31.12.2026 (CPD-0092). How it enters a release is the implementing session's, within that order |
| Kind | new mechanism · limit of a release |
| Scope | `coprepan.csd.quarter_ceiling`, `csd.release.freeze` and `freeze_release`, `csd.verify`, `release_export` |
| Builds on / amends | amends CPD-0092 (*how `quarter-selection/1` enters a release* was left open) |
| Does not change | collection, processing, the stock, any plan or authorisation; raw data; working states; releases whose members all lie before 2027-Q1 (CSD); CO.RA.PAN; the joint contracts and their pinned bundles |
| Evidence | `tests/test_csd_quarter_ceiling.py`, `tests/test_release_export.py` (synthetic data); a read-only count on release `coprepan-csd-2026-12-26.001` |

## Context

CPD-0092: at most 3,000,000 qualified BODY words per country and quarter from 2027-Q1. Collection only brakes on an estimate, and
`quarter-selection/1` was a pure function no release called.

## Decision

1. **Counted as the stock counts.** Quarter: the publication date (`quarter-scope/1`, `publication-date/1`), read from the member's
   `documents.document.date`. Words: `documents.nlp.nlp_parser_words_by_text_type.body`, the figure of the annotation the ledger
   row carries. Later exact copies count against the ceiling. One article is one `editorial_id`.
2. **The cut.** `freeze_release` cuts the members named to it (all, or an explicit list) with `quarter-selection/1`, per quarter
   and country, ordered by `editorial_id`. Members of quarters without a ceiling pass untouched.
3. **The record.** `readings.quarter_selection`: the version, the counting rule, the state the release was asked from and its
   manifest digest, the count and digest of the candidates and of those left out, and per quarter and country the ceiling and the
   documents and words selected and excluded (`excluded_reason`: `quarter_ceiling`). The ids left out are not listed in the
   manifest (a package of a release says nothing about non-members); they follow from the named state and the candidates.
4. **Reuse rows.** A release holds no row that names a non-member (contract §15.3) and adds no part (§6.5). Where a kept document
   names one left out, a `working_state` `<state>.cut-<12 hex>` of the kept members is frozen first, in which only those rows are
   left out, and the release is frozen from it. The source state is unchanged and the chain's head does not move.
5. **Undated members** are in no quarter (`quarter-scope/1`). An article cannot have been published after it was fetched: fetched
   (`documents.provenance.fetch_started_at`, as a day in the outlet's zone `publication_date.pd_time_zone`) before the first
   quarter with a ceiling, the member stays as before this decision. Without a zone, only where UTC-12 and UTC+14 agree on the
   quarter. Fetched later, or with no fetch time bound (which counts as later), it is left out, and
   `readings.quarter_selection.undated_left_out` states the reason `undated_no_provable_quarter`, documents, BODY words, how many
   had no word count or no fetch time, and their membership digest. Point 4 applies to them too.
6. **Independent check.** `freeze` refuses a press release above the ceiling, whoever calls it (packages included), one that
   holds an undated member point 5 leaves out, and one with a member it cannot read (an unreadable date; in a quarter with a
   ceiling no country or word count). `verify` reports such a release as `FAIL` and writes no seal. `ceiling_words` can only
   tighten the ceiling.
7. **Native exports** (`crosscorpus-release/v1`) carry no word count: `build_release` and `freeze_release` of `release_export`
   refuse a release of kind `release` that holds a document of a quarter with a ceiling. For an undated document the export holds
   no fetch instant; the fetch day is the UTC day in the source's pack id, plus one day for any zone. Before the first ceiling
   quarter it stays; otherwise the release is refused, because a release of whole exports cannot leave one document out. Fixtures
   are not judged.

**Measured** (read only, 2026-12-31) on `coprepan-csd-2026-12-26.001`: 48,064 members, 24,539,136 BODY words; **0 undated
members (0 words)**, no member without a word count, no member in a quarter with a ceiling, no finding of the check.

## Alternatives considered

- **Refuse any release with an undated member.** Rejected: it would refuse releases of the 2026 stock for a document that
  cannot belong to a quarter with a ceiling.
- **Cut the working state instead of the release.** Rejected: the working state is the stock; the ceiling is a limit of the
  quarter corpus, and nothing is deleted or withheld from later steps.
- **Refuse a release above the ceiling and leave the cut to whoever names the members.** Rejected: the selection would depend on
  the caller and could not be reproduced from the release.
- **Cut inside `freeze` itself.** Rejected: `freeze` binds what a state holds; reuse rows that name an excluded document have to
  be stated in a state of their own, which only `freeze_release` does.

## Coverage

| Way to a release | Covered |
|---|---|
| `csd.release.freeze_release` (`csd_press freeze`) | cut and check |
| `csd.release.freeze(kind="release")` called directly | check |
| `csd.archive.package` (`csd_press package`, also from a backup copy) | check (it freezes the package's state); it does not cut |
| `release_export.build_release` / `freeze_release` | refused for quarters with a ceiling |
| a release directory written by other code | reported by `csd.verify`; readers that do not ask for a verification seal do not see it |
| `analysis_export.export_bundle` | **not covered**: it writes an analysis layer for the documents handed to it and freezes no release; every caller in the repository writes a `fixture` |

## Not decided here

- **Membership across releases of one quarter.** The order is fixed and the cut takes a prefix of it, so when the stock grows,
  documents that were in an earlier release can drop out of a later one, and one left out does not return while the stock only
  grows. Keeping the members of an earlier release (and filling up) would be another selection version.
- **Which release of a quarter is the quarter's corpus**, and whether releases of a running quarter are wanted at all.
- **Exact copies** use up ceiling words (as in the stock). Removing copies before the cut would be a new rule.

## Consequences

- A release with a quarter above the ceiling has fewer documents than its working state; frequencies per outlet stay comparable
  only with the sampling weights of CPD-0092 and the cut's share per country (both recorded).
- The cut thins documents, not articles by outlet quota: each outlet and day is thinned by the same chance.
- A v1 native export release of 2027 material needs a word count in the export first.
