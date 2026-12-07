# Independent check of `publication-date/1` on the wave — design (CPD-0057)

**Status: FIXED before intake `in3-20261208-24h`.** The rule is unchanged since the freeze of
[`CORE6_QUALIFICATION_FREEZE_2026-12-07.json`](CORE6_QUALIFICATION_FREEZE_2026-12-07.json) (`publication_date.py`, `quarter.py`),
which is older than every document of the wave. The development figures
([study](../quality/publication_date_study_2026-12-07.json)) describe behaviour, not correctness. This check is part of the real
processing proof and precedes activation.

## Sample

Preserved 2xx items of the wave that extract to an article, under no open reservation, drawn by the position
`coprepan-date-sample/2026-12-07` of the requested address: 60 verdicted `IN_QUARTER` (at most 2 per outlet), up to 25
`OUTSIDE_QUARTER`, up to 25 `UNKNOWN`, every `CONTRADICTORY` up to 15.

## Reference

One reader in a new context (Sonnet) per case, from a packet with the URL, the outlet's time zone, the page's `meta` and JSON-LD
statements (article body removed), the page's text view, and any date the outlet's feed or news sitemap stated for the address.
No verdict, no output of the rule. It answers: the **original publication date** of this article in the outlet's local time
(`YYYY-MM-DD`, or `cannot_tell`), and where it reads it. A date of modification, of another article or of the retrieval is not
the publication date. Where the reader and the rule differ, an adjudicator (Opus) decides on the same packet.

## Acceptance (fixed now)

- **V1:** no `IN_QUARTER` case whose reference publication date lies outside the quarter of acquisition (0 of 60).
- **V2:** the date of an `IN_QUARTER` case equals the reference date; at most 2 of 60 differ by one day where zone or midnight
  explains it, none across the quarter boundary.
- **V3 (reported, not a gate):** `OUTSIDE_QUARTER`, `UNKNOWN` and `CONTRADICTORY` cases the reference dates inside the quarter are
  losses, listed by cause and outlet. A cause behind three or more of them is a defect, repaired only as a new rule version with
  its own check.
- A failed V1 or V2 keeps regular processing inactive.

## Limits

One day of acquisition: the check meets no real quarter boundary (tested on synthetic cases only). One model family, no human
reference.
