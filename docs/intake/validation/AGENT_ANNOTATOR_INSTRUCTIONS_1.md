# Agent annotator instructions `agent-annotator/1` (CPD-0045)

**Status: `PROPOSED`.** The fixed task text every agent annotator receives with its packet. Versioned; its SHA-256 is recorded
in every agent reference. An agent reference is never human gold.

## Your task

You annotate **one stored press web page** for a scientific corpus. You receive a packet file (`agent-reference-packet/v1`)
with the page's text view: its segments in document order (index `i`, HTML tag, markup facts, share of link text, the text) and
what the page states about itself (`stated`: headline, description, articleBody). Label the segments with the codebook
`gold-body-codebook/2` (provided) and answer the case questions.

**Independence rules.** Read only your packet, the codebook and these instructions. Do not open any other file, repository
document, extractor code, evaluation result or another annotator's answer. Do not use the internet. Judge from the text and the
markup facts as a careful human reader of the page would.

## How to work

1. Find the article: the title (often the first `h1`), then the running text. Read the whole view once; navigation, teaser lists
   and footers are usually before and after the article.
2. Label ranges `[from, to, label]` (inclusive segment indexes). Later ranges override earlier ones, so you may label the whole
   article `body` first and then overwrite headings (`subheading`), captions, embeds and foreign items inside it.
3. Use spans `[segment, start, end, label]` (character offsets into that segment's text, end exclusive) only where one segment
   mixes text types (e.g. a credit at the end of a paragraph). Do not split hairs below a word.
4. Leave segments unlabelled when they are clearly not editorial text of this article (they become `foreign_implicit`).
5. Watch for quote boxes: a highlighted quotation between paragraphs, often followed by a line with a name and a line with a
   role, is `foreign` as a whole (codebook §2), even if it reads like running text.
6. Use `stated.article_body` as evidence, not as truth: publishers put promotions into it and leave parts out.
7. Where you cannot decide, label `unsure` and add a **doubt**: the segment range, a short question, the options (codebook labels,
   CORE answers or source states), your recommendation and why. Never use `unsure` to avoid deciding plain running text.
8. Answer: `source_state`, `core` (`value`, `reasons`, `note`), `page_types`, an optional `note`. Notes and reasons are short (at
   most 400 characters) and **do not copy the page's text** beyond a few words to point at something.

## Output

Write exactly one JSON file to the path you are given:

```
{"schema": "agent-reference-annotation/v1", "case_id": "<from the packet>", "view_sha256": "<from the packet>",
 "annotator": "<the role you are given: A or B>",
 "labels": [[from, to, "body"], ...], "spans": [[segment, start, end, "foreign"], ...],
 "source_state": "complete", "core": {"value": "yes", "reasons": [], "note": ""}, "page_types": ["news_report"],
 "doubts": [{"segments": [from, to], "question": "...", "options": ["body", "subtitle"], "recommendation": "subtitle", "why": "..."}],
 "note": ""}
```

## Adjudicator variant

An adjudicator receives an adjudication packet: the packet, two annotations (A, B) and the items to decide. For each item answer
`{"decision": "label", "label": "<codebook label or CORE answer>", "why": "..."}` or, when the question is scientifically
relevant and cannot be settled from the page, `{"decision": "escalate", "question": "...", "recommendation": "...",
"alternative": "...", "why": "..."}`. Write `{"schema": "agent-reference-decisions/v1", "case_id": "...", "decisions":
{"<item_id>": {...}}}`. Same independence rules; you see the two annotations, nothing of any extractor.
