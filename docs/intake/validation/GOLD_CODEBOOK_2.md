# Reference codebook `gold-body-codebook/2` (CPD-0045)

**Status: `ACCEPTED` and `FROZEN`** (operator decision Q1 of 2026-11-28, with the precisions of §4 made before the freeze; the
freeze record of CPD-0046 pins this file's SHA-256) — supersedes `gold-body-codebook/1` (CPD-0044) for new packages; v1 stays
valid for packages built under it. A codebook version is never edited after its first use on a holdout. It defines how a text view `docview/1` of a stored page is labelled — by an agent
annotator (agent reference) or by a person (human gold, the expert check, BAEA). The labels are the **text types** of the typed
editorial stock (`text-types/1`) plus the non-text labels.

## 1. What changed against v1

- **`subheading`** is new: headings inside the running text (intertitles, crossheads) are a text type of their own, no longer part
  of `body`. The default population (running text) holds no headings.
- **`subtitle`** replaces `standfirst` (same meaning: bajada, dek, standfirst, summary set apart above the text) so that the
  codebook and the extraction (`extraction/2` kind `subtitle`) use one word.
- Captions, titles and subtitles are kept as editorial text types — their absence is never an error.

## 2. Labels

| Key | Label | Text type? | What belongs here |
|---|---|---|---|
| B | `body` | yes | the article's running editorial text: paragraphs, lists, tables, quotations within the text, a recipe's ingredients and steps, live-ticker entries, an interview's questions and answers, an editorial correction or update note of the text |
| H | `subheading` | yes | headings inside the running text (between paragraphs), not the article title |
| T | `title` | yes | the article's headline |
| V | `subtitle` | yes | the subtitle / dek / standfirst / summary above the text that is not a paragraph of it |
| C | `caption` | yes | photo and video captions **of this article**, without their credits (§4) |
| E | `embed` | no | embedded social-media posts, external players, embedded third-party content |
| F | `foreign` | no | everything else: navigation, bylines, author, date and credit lines, labels, advertising, links and teasers of other articles ("Lea también", "Te puede interesar"), newsletter and channel promotions, comments, pull quotes (a repeat of text), agency and AI production notes, footers, cookie and paywall notices, captions of other articles' teasers |
| U | `unsure` | — | not decidable — a legitimate answer, never recoded |
| — | unlabelled | — | at closing: confirmed **not editorial text of this article** (`foreign_implicit`) |

Rules:

- **Spans** mark the deviating part of a mixed segment (a credit glued to a paragraph, "Foto: EFE" after a caption sentence).
- **Lead**: a lead that is the first paragraph of the text is `body`; a summary set apart above the text is `subtitle`.
- **Repeats**: the first occurrence in the running text is `body`; the repeat (pull quote, teaser copy) is `foreign`.
- **Quote boxes**: a highlighted quotation set apart from the running text, with or without the name and role of the person quoted
  ("«…»" / "Ana Pérez" / "Vecina del barrio"), is `foreign` as a whole — even when its wording is not repeated verbatim in the
  text. A short line that only names a person or a role between paragraphs belongs to such a box. *(Added 2026-11-28 before any
  use of this codebook on a holdout, after the agent-reference trial disagreed with the operator's verdicts on exactly this, case
  B03 of the BODY control.)*
- **Hidden segments** are usually `foreign`; if the article text itself is hidden by a script, label it and say so in the
  source state.
- **Conservatism for optional parts**: when it is unclear whether a caption, a subtitle or a heading belongs to *this* article,
  use `unsure` (an annotator) — the reference then leaves it out. Never use `unsure` to avoid deciding on running text.

## 3. Case questions

Source (`complete`, `truncated`, `not_visible`, `not_an_article_page`, `not_assessable`); text visible in the original but absent
from the view (beginning / middle / end, a note without the text); **CORE** (`yes` / `no` / `unsure` with reasons from the
closed list and a note; a reason or note is required for `no` and `unsure`): an editorial press text in connected prose with at
least about 150 words of running text (`body`, headings not counted); not a live ticker or updates page, not an index, list or
service page, not paid content, not a paywall teaser or truncated text, in Spanish; AI-made and agency texts qualify; duplicates
across pages are not judged here; structured articles are judged as they stand and their page type marked. Page types (optional,
several). A comment.

## 4. Precisions of 2026-11-28 (operator decisions, made before the freeze and before any holdout use)

1. **The typed stock** is title, subtitle, subheading, body and the photo and video captions reliably attributable to this
   article. **`body` without subheadings is the default population**; the other types are studied alone or in combinations,
   each with its own denominator.
2. **Credits are metadata and provenance, not caption text.** Photographer, agency and other pure credits ("Foto: EFE",
   "Crédito: AP", "(Archivo)") are `foreign`. A segment that mixes a caption with a credit is labelled `caption` and the credit
   is a `foreign` span (the extraction does the same: `text-types/2` splits the credit off and records it under `credits`).
3. **Absence is not an error.** An optional part the page does not have (no subtitle, no caption) is simply absent. An optional
   part that is there but not recognised is an omission error of its text type, counted in that type's population only.
4. **Conservative exclusion** of an optional part whose attribution is unclear is allowed (`unsure` → left out of the
   reference). A possible loss of running text is checked apart (counted per case as `possible_body_loss` and audited by the
   expert check); real article passages are never discarded systematically as minor errors.
5. Order, identity, text type and provenance of every unit are kept.
6. **CORE and access (decision Q2).** Keep apart: stored text, technical availability, real public accessibility,
   completeness, CORE eligibility. A really freely readable, complete and otherwise suitable article can be CORE. A
   subscription or registration notice without a real restriction does not exclude. Text behind a real paywall is not CORE,
   even when it sits in the stored HTML or JSON-LD; a public teaser or the beginning of a paid article is not CORE. A free
   article that needs JavaScript is not excluded for that alone, but its completeness and free access must be evident. When
   access is unclear: no positive CORE (`unsure`). This rule is applied directly; it is not a BAEA question. No paywall,
   technical restriction or publisher rule is circumvented to establish anything.
