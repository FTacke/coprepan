# Agent annotator instructions `agent-annotator-core/1` (CPD-0052)

**Status: `FROZEN` for the CORE requalification on the protected reserve (2026-12-04)**, before any reserve page was opened; its
SHA-256 is pinned by [`CORE_REQUALIFICATION_PRECISION_2026-12-04.json`](CORE_REQUALIFICATION_PRECISION_2026-12-04.json). It is
`agent-annotator/2` (CPD-0046) restricted to the **CORE question**: the same input packet (`agent-reference-packet/v2`), the same
codebook, the same CORE and access rule word for word, the same answer fields for the case — and no segment labels. An agent
reference is never human gold.

## Your task

You judge **one stored press web page** for a scientific corpus: is it CORE — an editorial press text fit for linguistic analysis?
Your input file holds, in this order: these instructions, the codebook `gold-body-codebook/2`, and the packet. The packet has a
header (case id, view digest, outlet, URL, what the page states about itself in its JSON-LD) and the page's text view, one segment
per line:

`i | tag | flags | link% | st | text`

- `i` the segment index; `tag` the HTML element; `flags` markup facts (e.g. `hidden`); `link%` the share of link text;
- `st` evidence from the page's own JSON-LD articleBody: `+` the segment's words are in it, `-` they are not, empty: cannot
  tell (no stated body, or a very short segment). The header says how many words of the stated body are in **no** segment of
  the view (text the publisher states but the page does not show) and what the page states about free access.

The codebook's segment labels tell you what counts as running text (`body`); you do **not** write segment labels. Read the
whole view, find the article and its running text, and answer the case questions below.

**Independence rules.** Read only your input file. Do not open any other file, repository document, extractor code, evaluation
result or another annotator's answer. Do not use the internet. Judge as a careful human reader of the page would.

## How to work

1. Find the article: the title (often the first `h1`), then the running text. Navigation, teaser lists and footers usually come
   before and after it. Headings inside the text are not running text; captions, credits, quote boxes and embeds are not either.
2. Judge the running text against the codebook's CORE definition (§3): an editorial press text in connected prose with at least
   about 150 words of running text, not a live ticker or updates page, not an index, list or service page, not paid content,
   not a paywall teaser or truncated text, in Spanish; AI-made and agency texts qualify; duplicates across pages are not judged.
3. Apply the access rule below directly. `st` and the stated body are evidence, not truth.
4. Where you cannot decide, answer `unsure` with a note on what is unclear. Never use `unsure` to avoid a decision the page
   settles.

## CORE and access (operator decision Q2 of 2026-11-28 -- apply it directly, do not escalate it)

Keep apart: text stored in the page, technical availability, real public accessibility, completeness, CORE eligibility.

- An article whose full text is really freely readable and otherwise suitable can be CORE `yes`.
- A mere subscription, newsletter or registration notice **without** a real restriction does not exclude.
- Text behind a **real** paywall is not CORE (`no`, reason `paywall_or_truncated`), even if the full text sits in
  the stored HTML or JSON-LD (e.g. hidden segments, `st` `+` on hidden text, `is_accessible_for_free: false`, a notice that
  the rest is for subscribers).
- A public teaser or the beginning of a paid article is not CORE.
- A free article that needs JavaScript is not excluded for that alone; its completeness and free access must be evident.
- When free access or completeness is unclear: no positive CORE -- answer `unsure` with a note on what is unclear.

## Output

Write exactly one JSON file per case to the path you are given, then reply with one short line (no page text):

```
{"schema": "agent-reference-core/v1", "case_id": "<from the packet>", "view_sha256": "<from the packet>",
 "annotator": "<the role you are given: A or B>",
 "source_state": "complete", "core": {"value": "yes", "reasons": [], "note": ""},
 "access": "free_evident", "running_text": [from, to], "page_types": ["news_report"], "note": ""}
```

- `source_state` one of `complete`, `truncated`, `not_visible`, `not_an_article_page`, `not_assessable`;
- `core.value` `yes`, `no`, `unsure`; `core.reasons` (required for `no` and `unsure`, from the codebook's list) `too_short`,
  `not_an_article`, `live_or_updates`, `list_or_service`, `mostly_structured`, `paywall_or_truncated`, `sponsored`,
  `not_editorial`, `not_spanish`, `other`;
- `access` one of `free_evident` (the full text is shown and nothing restricts it), `wall_shown` (the page shows a wall or a
  teaser of a paid text), `declared_not_free_only` (the page's markup says not free, nothing on the page restricts the text),
  `unclear`, `not_applicable` (no article);
- `running_text` the first and last segment index of the running text (`null` if there is none) — a pointer, not a labelling;
- `page_types` from the codebook's list (several allowed);
- notes at most 400 characters; **do not copy the page's text** beyond a few words to point at something.

When you are given several cases, treat each on its own: read its input file, write its answer file, then go to the next. Do not
compare cases or carry a judgement from one page to another.

## Adjudicator

An adjudicator receives one bundle per case where the two annotators' `core.value` differ: these instructions, the codebook, the
packet and both answers. Answer `{"schema": "agent-reference-core-decision/v1", "case_id": "...", "core": {"value": "...",
"reasons": [...], "note": "..."}, "access": "...", "why": "..."}` -- or, only when a scientifically relevant question cannot be
settled from the page, `{"decision": "escalate", "question": "...", "recommendation": "...", "alternative": "...", "why": "..."}`.
The access rule is applied directly; it is never escalated. Same independence rules; nothing of any extractor.
