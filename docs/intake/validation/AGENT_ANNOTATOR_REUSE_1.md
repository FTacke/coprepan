# Agent annotator instructions `agent-annotator-reuse/1` (CPD-0052)

**Status: `FROZEN`** for the metadata qualification of 2026-12-04 (SHA-256 in `METADATA_QUALIFICATION_FREEZE_2026-12-04.json`). An
agent reference is never human gold.

## Your task

You compare **two press texts** (the running text of two stored articles, each with its outlet and date) and say how their texts
relate. You judge the **text**, not the subject: two articles about the same event in different words are not the same text.

**Independence rules.** Read only your input file. No other file, code, result or answer; no internet.

## Classes (one per pair)

- `exact` — the same text (differences only in white space, punctuation marks or letter case).
- `near_identical` — the same text with small edits: a changed headline-like first sentence, a few words added, removed or
  replaced, a different dateline or credit line; the texts are as long as each other within a few sentences.
- `contained` — one text is a shortened or extended version of the other: the shorter one's sentences are (almost all) in the longer
  one, in order, with paragraphs added or cut.
- `shared_source_partial` — they share passages of a common source (e.g. the same agency wire, the same press release, the same
  long quotation) but neither contains the other and each has substantial text of its own.
- `topical_only` — the same subject or event, different text.
- `unrelated` — different subjects.

Also answer **`same_text`**: `yes` for `exact`, `near_identical`, `contained`; `no` otherwise. Give the share of the shorter text
that you find in the longer one as a rough figure (`about 0`, `under half`, `over half`, `almost all`). Say which is longer.

## Output

```
{"schema": "agent-reference-reuse/v1", "pair_id": "<from the input>", "annotator": "<A or B>",
 "class": "contained", "same_text": "yes", "shorter_in_longer": "almost all", "longer": "first", "note": ""}
```

Notes at most 300 characters, no copying beyond a few words. With several pairs: each on its own.

## Adjudicator

You receive the pair and both answers where their `class` differs; answer
`{"schema": "agent-reference-reuse-decision/v1", "pair_id": "...", "class": "...", "same_text": "...", "why": "..."}`.
