# Qualification of the current metadata layers — design (CPD-0052)

**Status: FROZEN with the commit that adds it, before any reference was built.** Digests in
[`METADATA_QUALIFICATION_FREEZE_2026-12-04.json`](METADATA_QUALIFICATION_FREEZE_2026-12-04.json). Authorised by the operator's brief
of 2026-12-04 (§5): an agent-based qualification of the current metadata layers; the 156 primary holdout cases of 2026-11-28 may be
used where their independence from the layers' development is shown. The old 70-case blind control (CPD-0040) is **not** reused:
it asks about superseded versions.

## 1. What is qualified (the current stack, unchanged)

| Component | Version | What it is | Kind |
|---|---|---|---|
| section harvest | `publisher-metadata/1` | the published section label(s) the page states (JSON-LD `articleSection`, `article:section`, parsely, breadcrumb, URL path — in that order) | **declared** (read) |
| IPTC topic | `section-iptc/1` via `section-map/1` | the IPTC Media Topic the *placement* corresponds to (closeMatch / broadMatch), never the article's subject | **mapped** (a table decision) |
| scope | `editorial-scope/1` via `section-map/1` | the reach a section names (local … international) | **mapped** |
| genre placement | `genre-placement/1` via `section-map/1` | the kind of text a section names (opinion, editorial, letters, …) — a placement, not a property of the text | **mapped** |
| declared genre | `genre-declared/1` | an IPTC genre the page itself states | **declared** |
| declared page / article types | `publisher-metadata/1` `article_types` | the schema.org types the page states | **declared** |
| AI disclosure | `ai-disclosure/1` | what the page declares about AI use for the text (`generated`, `assisted`, `translated`, `unclear`) and AI components | **declared**; the absence of a declaration is `unknown`, **never** human authorship |
| agency credit | `agency-credit/3` (in `editorial-metadata/3`) | which agencies the page credits and in which role (`credited`, `co_credited`, `material_source`), and the declared use | **declared** (credits) + **inferred** (role from the credit's form) |
| text reuse | `text-reuse/2` | `exact`, `near_identical`, `contained` between two documents' BODY texts (8-word shingle containment ≥ 0.9; order of appearance, not origin) | **inferred** (a measurement) |

Out of scope: any topic inferred from the text, any genre inferred from the text (no such layer exists), human authorship.

## 2. Independence (checked, 2026-12-04)

- Every metadata module and table last changed on **2026-11-15** (`editorial_metadata.py`, `publisher_metadata.py`, `iptc.py`,
  `config/taxonomy/*` at `31bf09c`; `provenance.py`, `enrichment.py` at `fde3e2f`; `text_reuse.py` at `7640bcf`), before the
  holdout acquisition of 2026-11-28; `section-map/1` was written from the section labels of the development pages only.
- The holdout runs of 2026-11-28 built BODY/CORE references; their packets showed the page's stated headline, description, body
  and access statements, and **no** metadata layer; no metadata question was asked or answered on a holdout page, and no
  metadata code or table changed afterwards. → The 156 primary cases are **independent** for these layers.
- Text-reuse pairs: a pair is eligible when at least one document is a holdout primary case; its partner may be any stored page.
  The rule was developed on development pairs only; a pair with a holdout document is new to it.

## 3. Components, reference units, evidence rules, classes

**M1 — the mapping table `section-map/1` (table level, no pages).** Unit: one table entry (a topic entry, a scope label, a country
label, an outlet scope, a genre placement, a not-mapped label). Evidence: the table's own stated semantics (`what_a_mapping_says`,
notes) and the IPTC Media Topics vocabulary pinned in `config/taxonomy/`. Classes per entry: `correct`, `defensible`
(another reading is equally sound), `incorrect` (with the corrected value), `unsure`. Reviewers: two independent agents (A
`claude-opus-5-5`, B `claude-sonnet-5-5`), adjudication by `claude-opus-5-5` where their classes differ between
`correct/defensible` and `incorrect/unsure`. Instructions: [`agent-reviewer-section-map/1`](AGENT_REVIEWER_SECTION_MAP_1.md).

**M2 — the page-level declared metadata (156 primary holdout cases, every case).** Unit: one document. Evidence: a metadata packet
of the stored page — the text view (as `agent-reference-packet/v2`, without the stated body), the page's JSON-LD with every
`articleBody` removed, its `meta` statements, its breadcrumb, its URL; **no machine output**. Questions (classes in
[`agent-annotator-metadata/1`](AGENT_ANNOTATOR_METADATA_1.md)):

| Question | Reference value | Compared with |
|---|---|---|
| Q-SEC | the published section label(s) of this article as the page states them, verbatim, or `none` | `publisher-metadata/1` sections (the label the layer uses) |
| Q-TYPE | the schema.org types the page states for this article, or `none` | `article_types` |
| Q-GENRE | the genre the page states (a stated genre property or IPTC genre), or `none` | `genre-declared/1` |
| Q-AI | `generated` · `assisted` · `translated` · `unclear` · `none_declared`; components `summary` · `audio` · `image` | `ai-disclosure/1` (`unknown` ↔ `none_declared`) |
| Q-AGENCY | each credited agency with role `credited` · `co_credited` · `material_source` · `quoted_only`, and declared use `verbatim_declared` · `edited_declared` · `material_used_declared` · `not_stated`; or `none` | `agency-credit/3` |

The mapped layers (IPTC, scope, genre placement) are evaluated as **chains**: the reference label (Q-SEC) through the reviewed
table (M1) against the layer's value — a disagreement is then either a harvesting error (Q-SEC) or a table error (M1), never
re-judged case by case. Annotators: A `claude-sonnet-5-5`, B `claude-haiku-5-5` (two different models; the questions read
declared statements), adjudication `claude-opus-5-5` per case on any differing answer.

**M3 — text reuse (pairs).** Unit: one document pair. Strata (holdout primary case × any stored page): S1 `exact`, S2
`near_identical`, S3 `contained` as `text-reuse/2` finds them (up to 10 pairs each, seeded), S4 **high-overlap non-relations**
(the pairs with the highest 8-word containment below the threshold, ≥ 0.3; up to 10), S5 **same outlet, same day, no overlap**
(topical neighbours; up to 6). Evidence: the two BODY texts (`article_html/0.4.2`), their outlets and dates; no machine class.
Classes: `exact` (the same text), `near_identical` (the same text with small edits), `contained` (one is a shortened or extended
version of the other), `shared_source_partial` (they share passages of a common source, e.g. an agency wire, but neither contains
the other), `topical_only` (same subject, different text), `unrelated`. Annotators A `claude-sonnet-5-5`, B `claude-haiku-5-5`,
adjudication `claude-opus-5-5`. Instructions: [`agent-annotator-reuse/1`](AGENT_ANNOTATOR_REUSE_1.md).

## 4. Evaluation and acceptance (fixed now)

- Agreement and error rates per question with 95 % Wilson intervals; for the layers, the **known values** (precision-type: is a
  value the layer gives correct?) and the **coverage** (share of the reference's values the layer gives) apart; `none` / `unknown`
  counted as answers. Each disagreement is classified by its cause (layer, reference, ambiguous page) in the adjudication.
- **A component is qualified for use as a selection basis within its scope** when (a) the expert check of §5 passes, (b) its known
  values show **no systematic error class** — no cause behind three or more errors — and (c) its isolated errors and its coverage
  are stated. A component that fails (b) stays **provisional enrichment** (usable as data, not as a selection basis) until a
  corrected version passes the same test on independent data. No generic numeric floor is set (transformation principles §3).
- M1: entries judged `incorrect` are listed; the table is qualified as a whole only if no entry is `incorrect`; corrected entries
  make a new table version (`section-map/2`), not an edit of /1.
- M3: precision of each detected class (S1–S3) and the share of S4/S5 pairs that are real reuse (what the rule misses near its
  threshold). **No population recall is claimed.**
- **Limits stated now:** rare classes (AI disclosures, agency material sources) may occur only a few times among 156 random
  documents — their figures then describe those cases, not a rate; V1 claim (the 78 qualified outlets); agent references are not
  human gold.

## 5. Expert check (the operator; part of the joint review package, gates kept apart)

- M2: 20 random cases (seed `20261204`) among those whose two annotators agreed on every question; gate 0 material errors (a
  material error: a corrected answer to Q-SEC, Q-AI or Q-AGENCY). Targeted: every adjudicated case with an AI or agency answer.
- M1: every entry judged `incorrect` or `unsure`, and 10 random `correct` entries; gate: none of the 10 random entries corrected.
- M3: 10 random pairs; gate 0 corrected classes between "the same text" (`exact`/`near_identical`/`contained`) and "not the same
  text".
- Each gate decides only its own component. The references are sealed after the check and before any comparison with the layers.
