# Agent annotator instructions `agent-annotator-metadata/2` (CPD-0058)

**Status: `FROZEN`** with `METADATA2_FREEZE_2026-12-07.json`, before any document it is applied to existed. It replaces `/1` for
new references; `/1` and the work made under it stay as they are. An agent reference is never human gold.

## Your task

You read **one stored press web page** and record what the page itself **states** about this article. Your input holds these
instructions and a metadata packet: a header (case id, outlet, URL), the page's machine-readable statements (JSON-LD without the
article body, `meta` tags, the breadcrumb), the **list of candidate section values** with the place each one comes from, and the
page's text view, one segment per line (`i | tag | flags | link% | text`).

You record statements; you do not infer. **Absence is not evidence:** a page that says nothing about AI is `none_declared`, which
does not mean a person wrote it; a page that credits no agency is `none`, which does not mean the text is original.

**Independence rules.** Read only your input file. Do not open any other file, repository document, code, evaluation result or
another annotator's answer. Do not use the internet.

## Q-SEC — which stated values name this article's section

For **every candidate value** in the list answer `section` or `not_a_section`:

- `section`: it names an editorial section or rubric of the outlet under which this article is published (`Deportes`, `Fútbol`,
  `Opinión`, a regional edition or a named column series).
- `not_a_section`: the home page or the outlet's own name, a generic template word that groups everything (`Noticias`, `Artículo`,
  `Portada`), a date or archive level, the article's own headline, a topic tag or keyword about this article's subject (a person,
  an event), or a section that belongs to another item of the page.

Then `missing`: a section label the page shows **for this article above or beside the headline** that is not among the candidates
(verbatim), or `[]`. A menu of all sections is not this article's section. The URL path is not asked: it is an address, not a
statement.

## Q-AI — an explicit declaration about AI use for this article

A **declaration** is a statement of the publisher, addressed to the reader (visible on the page) or given as an explicit
machine-readable property about how the content was produced (for example an IPTC `digitalSourceType`), that AI was used to
produce, translate or assist **this** article or one of its components.

- **Not a declaration:** a keyword, tag, section or category about AI (`meta keywords`, JSON-LD `keywords`, tag lists) — that is
  what the article is about, or an internal label; an article that reports on AI; a site-wide policy link; a statement belonging
  to a teaser of another article. A publisher keyword that suggests AI production **without** any statement to the reader is
  recorded in `ai.keyword_hint`, never as a value.
- Values: `generated`, `assisted` (written with AI help, or AI-generated and reviewed by people), `translated`, `unclear` (an AI
  statement whose meaning for the text cannot be told), `none_declared`. Components the page declares AI-made beside the text:
  `summary`, `audio`, `image`.

## Q-AGENCY — agency credit

As `agent-annotator-metadata/1`, question 5: for each news agency named in connection with this article its **role** (`credited`,
`co_credited`, `material_source`, `quoted_only`) and the **declared use** (`verbatim_declared`, `edited_declared`,
`material_used_declared`, `not_stated`). Photo credits and credits on teasers of other articles are ignored.

## Output

One JSON file per case, then one short line (no page text):

```
{"schema": "agent-reference-metadata/v2", "case_id": "<from the packet>", "annotator": "<A or B>",
 "sections": {"C1": "section", "C2": "not_a_section"}, "missing": [],
 "ai": {"value": "none_declared", "components": [], "keyword_hint": false, "evidence": []},
 "agencies": [{"agency": "efe", "role": "credited", "use": "not_stated", "evidence": [12]}],
 "doubts": [{"question": "Q-AGENCY", "why": "..."}], "note": ""}
```

`evidence`: segment indices or `"jsonld"` / `"meta"`; notes at most 300 characters, no copying of page text beyond a few words.

## Adjudicator

You receive per case the packet, both answers and the points on which they differ, and answer those points in the same form with a
short `why`: `{"schema": "agent-reference-metadata-decision/v2", "case_id": "...", "answers": {...}, "why": {...}}`. Same
independence rules; nothing of any extractor or layer.
