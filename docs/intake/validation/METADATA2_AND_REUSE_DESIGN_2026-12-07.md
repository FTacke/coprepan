# Second control of the page-level declared metadata, and the open text-reuse classes — design (CPD-0058)

**Status: FROZEN before intake `in3-20261208-24h`** (digests in
[`METADATA2_FREEZE_2026-12-07.json`](METADATA2_FREEZE_2026-12-07.json)). Authorised by the operator's brief of 2026-12-07 (§6, §7).
Until it passes, every page-level metadata value in processing stays `PROVISIONAL`; none of this blocks NLP.

## 1. Why the first control failed, and what is decided now

The M2 reference of CPD-0052 was never sealed (CPD-0055): first one section level that only the breadcrumb stated, then one AI value
that turned on a publisher keyword. No layer was compared. No layer is changed here: no layer error is proven.

| Open point | Rule from now on |
|---|---|
| which values are the article's section | the **candidates** are the values stated in JSON-LD `articleSection`, `meta` section properties and the breadcrumb levels; the reference says of each whether it names a section ([`agent-annotator-metadata/2`](AGENT_ANNOTATOR_METADATA_2.md)); the URL path is an address, evaluated apart as inferred |
| AI keywords | a keyword or tag is never an AI declaration; recorded apart as `keyword_hint` |
| missing AI disclosure | `none_declared` / `unknown`; never human authorship |
| `WebPage` among declared types | not an article type: only article-class schema.org types are compared |

## 2. Objective parts: checked deterministically, no agent reference

Declared types, declared genre and the section **candidates** are machine-readable statements. A second parser, written
independently of `publisher-metadata/1` (`scripts/m2_declared_check.py`, an HTML parser instead of pattern matching), reads the
same stored pages; every difference is examined and put down to the layer, the second parser or the page. Population: every
document of the sample of §3, and every extracted page of the wave that is not under a reservation (no agent reading needed).

## 3. Judged parts: Q-SEC relevance, Q-AI, Q-AGENCY

- **Set:** the reservation stratum `m2_metadata` of `RSV-2026-12-07-1` (an address-hash twentieth of the wave, reserved before it).
  Cases: preserved 2xx items that extract to an article; at most 3 per outlet; at most 120, chosen by the position
  `coprepan-m2-sample/2026-12-07`.
- **References:** two annotators in new contexts (Sonnet; Haiku), adjudication (Opus) on differences, control under
  `autonomous-reference-control/1` (0 material errors among 20 random agreed cases; one repair; a second failure leaves the
  reference unsealed). A material error: a changed section judgement, AI value or agency credit.
- **Layers compared** (frozen, unchanged): section labels of `publisher-metadata/1`, `ai-disclosure/1`, `agency-credit/3`.

## 4. Acceptance (unchanged from CPD-0052)

A component is usable as a selection basis when its reference is sealed, its known values show **no cause behind three or more
errors**, and its isolated errors and coverage are stated. Rare classes are described as the cases they are, never as a rate. The
mapped layers (`section-map/2`) become non-provisional only if the section candidates and their relevance pass.

## 5. Text reuse: the classes without evidence

`exact` is qualified for precision only (CPD-0055). On the wave (the rule `text-reuse/2` is unchanged and older than it, so every
wave pair is new to it), over documents under no open reservation: up to 10 detected pairs each of `near_identical` and
`contained`, up to 10 pairs below the threshold with the highest containment (agency templates and partial overlaps fall here).
Annotation and adjudication as M3 of CPD-0052 (`agent-annotator-reuse/1`). A detected class qualifies **for precision** when every
pair of it is the same text; fewer than 5 pairs of a class are reported as cases and qualify nothing. No recall is claimed.

## 6. Limits

Agent references, one model family, no human reference; 78 qualified outlets at most; one day of publication.
