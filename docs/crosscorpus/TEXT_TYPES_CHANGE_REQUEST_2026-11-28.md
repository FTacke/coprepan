# Change request: typed editorial text in `crosscorpus-analysis/v1` and `crosscorpus-release/v1` (2026-11-28)

**Status: PROPOSED BY CO.PRE.PAN — NOT APPLIED, NOT ADOPTED.** To be coordinated with CO.RA.PAN, the canonical home of the joint
contracts. Nothing in CO.RA.PAN or the pinned bundles is changed. Decision on CO.PRE.PAN's side:
[CPD-0045](../decisions/CPD-0045_typed-text-stock-agent-references-baea-and-source-maintenance.md). Supersedes nothing; it
includes the open [subtitle request](SUBTITLE_UNIT_KIND_CHANGE_REQUEST_2026-11-15.md).

## The gaps

1. **Subheadings are counted as running text.** Heading blocks inside the BODY are `primary` units; their words enter the default
   denominator. CO.PRE.PAN's default population is the running text without headings (`text-types/1`, CPD-0045).
2. **Captions cannot be studied.** A caption is an `auxiliary` unit, `out_of_scope`, and the export refuses annotation of any
   auxiliary unit ("a non-body block is not annotated in this contract version"). `auxiliary` mixes editorial captions with
   navigation and foreign material.
3. **`subtitle`** is not yet a release unit kind (request of 2026-11-15, still open).

## What is asked

| # | Change | Contract |
|---|---|---|
| 1 | a surface **`secondary`**: editorial text of the document set apart from the running text — subheadings inside the text, captions; annotated, never in the default denominator | analysis §5.4 (`SURFACES`) |
| 2 | subheadings: `unit_kind` `heading` on surface `secondary` (not `primary`); the default denominator (§6.3, `token-denominator/1` → `/2`) is the running text only | analysis §5.4, §6.3 |
| 3 | captions: `unit_kind` `caption` on `secondary`, `scope_status` `in_scope`; `auxiliary` keeps only non-editorial material, never annotated | analysis §5.4, export rule |
| 4 | `subtitle` as written unit kind (title surface; the request of 2026-11-15) | release §8, §13 |
| 5 | a unit-level layer convention `text-type` (values `title`, `subtitle`, `subheading`, `body`, `caption`) so that studies select populations by id; population denominators are sums of `tokens_counted`-style word counts over the selected unit kinds and are named in the study | analysis §7 (layers) |

Sentence neighbours stay within one surface (§6.2): a subheading is no longer the "previous sentence" of a paragraph.

## What does not change

Spoken vocabularies and denominators; `primary` for running text; the counting rule for words; id and digest rules; existing
releases (a release under the old version stays valid for it). Until the revision is adopted, CO.PRE.PAN's native export stays as
it is (fail-closed): typed units exist in CO.PRE.PAN's derived layer (`text-types/1`) and its analysis interfaces, not in a joint
release.

## Conformance vectors to add

A written release with a `secondary` caption unit annotated and `tokens_counted` 0 passes; one counting a `secondary` token in the
default denominator is refused; a spoken release declaring `secondary` is refused; a heading on `primary` under `token-denominator/2`
is refused.
