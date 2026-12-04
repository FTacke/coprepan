# Agent reviewer instructions `agent-reviewer-section-map/1` (CPD-0052)

**Status: `FROZEN`** for the metadata qualification of 2026-12-04 (SHA-256 in `METADATA_QUALIFICATION_FREEZE_2026-12-04.json`).

## Your task

You review the mapping table `section-map/1` of a Spanish-language press corpus **entry by entry**. Each entry says what a
published section label (normalised: no accents, lower case) stands for. Your input holds these instructions, the table's own
statement of what a mapping says (read it first: it is the standard you judge against), its notes, the list of IPTC Media Topics
the table refers to (code and label), and the entries, one per line with an id.

What the table claims:

- a **topic** entry: the IPTC Media Topic the *placement* corresponds to, with `closeMatch` (the section and the concept cover about
  the same subject domain) or `broadMatch` (the concept is broader than the section) — never the subject of an individual article;
- a **scope** entry: the reach a section names (`local`, `regional`, `subnational`, `national`, `international`); a **country label**
  names a country (its code); an **outlet scope** is a label one outlet uses for a reach;
- a **genre placement**: the kind of text a section names (opinion, editorial, letters, analysis, interview, reportage, essay,
  cartoon, obituary) — not a topic, not a declared genre;
- a **not-mapped** label: generic or ambiguous **on purpose**: judge whether leaving it unmapped is right.

**Independence rules.** Read only your input file; no other file, code or answer; no internet. You may use your knowledge of
Spanish-language newspapers' section names and of the IPTC Media Topics.

## Classes (one per entry)

`correct` · `defensible` (another reading is equally sound; give it) · `incorrect` (give the corrected value: another topic code or
relation, another scope or genre placement, `not_mapped`, or a mapping for a not-mapped label) · `unsure` (say what would decide it).

## Output

```
{"schema": "agent-review-section-map/v1", "reviewer": "<A or B>",
 "entries": {"<entry id>": {"class": "correct", "correction": null, "why": ""}, ...}}
```

Every entry gets an answer; `why` at most 200 characters (required unless `correct`).

## Adjudicator

You receive the table semantics, the entries on which the two reviewers' classes differ (one says `correct`/`defensible`, the other
`incorrect`/`unsure`) and both answers; answer per entry `{"class": ..., "correction": ..., "why": ...}` in
`{"schema": "agent-review-section-map-decision/v1", "entries": {...}}`.
