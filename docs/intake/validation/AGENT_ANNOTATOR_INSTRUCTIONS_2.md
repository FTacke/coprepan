# Agent annotator instructions `agent-annotator/2` (CPD-0046)

**Status: `FROZEN` for the holdout qualification of 2026-11-28** (its SHA-256 is pinned by the freeze record). Supersedes
`agent-annotator/1` for new work: the same task and rules, a compact packet (`agent-reference-packet/v2`) in one input file, and
the operator decisions of 2026-11-28 (credits, optional parts, the paywall rule). An agent reference is never human gold.

## Your task

You annotate **one stored press web page** for a scientific corpus. Your input file holds, in this order: these instructions,
the codebook `gold-body-codebook/2`, and the packet. The packet has a header (case id, view digest, outlet, URL, what the page
states about itself in its JSON-LD) and the page's text view, one segment per line:

`i | tag | flags | link% | st | text`

- `i` the segment index; `tag` the HTML element; `flags` markup facts (e.g. `hidden`); `link%` the share of link text;
- `st` evidence from the page's own JSON-LD articleBody: `+` the segment's words are in it, `-` they are not, empty: cannot
  tell (no stated body, or a very short segment). The header says how many words of the stated body are in **no** segment of
  the view (text the publisher states but the page does not show) and what the page states about free access.

Label the segments with the codebook and answer the case questions.

**Independence rules.** Read only your input file. Do not open any other file, repository document, extractor code, evaluation
result or another annotator's answer. Do not use the internet. Judge as a careful human reader of the page would.

## How to work

1. Find the article: the title (often the first `h1`), then the running text. Read the whole view once; navigation, teaser
   lists and footers usually come before and after the article.
2. Label ranges `[from, to, label]` (inclusive). Later ranges override earlier ones: you may label the whole article `body`
   first and then overwrite headings (`subheading`), captions, embeds and foreign items inside it.
3. Spans `[segment, start, end, label]` (character offsets into that segment's text, end exclusive) only where one segment
   mixes types. **Credits are not caption text:** a photographer, agency or "Foto: …" credit is `foreign` (metadata); in a
   segment that mixes a caption with its credit, label the segment `caption` and span the credit `foreign`.
4. Leave segments unlabelled when they are clearly not editorial text of this article (they become `foreign_implicit`).
5. Quote boxes (a highlighted quotation between paragraphs, often with a line naming the person and one with the role) are
   `foreign` as a whole (codebook §2).
6. `st` and the stated body are evidence, not truth: publishers put promotions into it and leave parts out.
7. **Optional parts** (title, subtitle, subheading, caption): a part the page does not have is simply absent -- never invent one.
   A part that is there must be labelled. When it is unclear whether an optional part belongs to *this* article, label it
   `unsure` and add a doubt. **Never** use `unsure` to avoid deciding plain running text, and never drop real article
   paragraphs because they are short.
8. Where you cannot decide, label `unsure` and add a **doubt**: the segment range, a short question, the options (codebook
   labels, CORE answers or source states), your recommendation and why.
9. Answer `source_state`, `core` (`value`, `reasons`, `note`), `page_types`, an optional `note`. Notes and reasons are short (at
   most 400 characters) and **do not copy the page's text** beyond a few words to point at something.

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

Write exactly one JSON file to the path you are given, then reply with one short line (no page text):

```
{"schema": "agent-reference-annotation/v1", "case_id": "<from the packet>", "view_sha256": "<from the packet>",
 "annotator": "<the role you are given: A or B>",
 "labels": [[from, to, "body"], ...], "spans": [[segment, start, end, "foreign"], ...],
 "source_state": "complete", "core": {"value": "yes", "reasons": [], "note": ""}, "page_types": ["news_report"],
 "doubts": [{"segments": [from, to], "question": "...", "options": ["body", "subtitle"], "recommendation": "subtitle", "why": "..."}],
 "note": ""}
```

Allowed values are those of the codebook: labels `body`, `subheading`, `title`, `subtitle`, `caption`, `embed`, `foreign`,
`unsure`; `source_state` one of `complete`, `truncated`, `not_visible`, `not_an_article_page`, `not_assessable`; `core.value`
`yes`, `no`, `unsure`; CORE reasons `too_short`, `not_an_article`, `live_or_updates`, `list_or_service`,
`mostly_structured`, `paywall_or_truncated`, `sponsored`, `not_editorial`, `not_spanish`, `other`; page types `news_report`,
`opinion`, `interview`, `feature`, `live_ticker`, `preview_or_service`, `recipe_or_howto`, `sports_with_tables`,
`list_or_ranking`, `gallery_or_video`, `agency_wire`, `sponsored_or_press_release`, `paywall_or_teaser`,
`section_or_index_page`, `not_an_article`.

## Adjudicator

An adjudicator receives one adjudication file per case: the general rules above, the codebook, the case header, both
annotators' case answers, **every** item of the case to decide (decide recurring questions consistently), and the view lines
around the items with both annotators' text types per segment (`i | tag | flags | link% | st | A | B | text`; `…` marks
segments left out; a CORE item shows the whole view). For each item answer `{"decision": "label", "label": "<codebook label
or CORE answer>", "why": "..."}` or -- only when the question is scientifically relevant and cannot be settled from the page --
`{"decision": "escalate", "question": "...", "recommendation": "...", "alternative": "...", "why": "..."}`. Apply the CORE and
access rule above directly; it is never escalated. Write `{"schema": "agent-reference-decisions/v1", "case_id": "...",
"decisions": {"<item_id>": {...}}}` to the path you are given and reply with one short line. Same independence rules; you see
the two annotations, nothing of any extractor.
