# 2026-12-04 — CO.PRE.PAN scientific pipeline: BODY adoption, CORE access repair, normalisation and NLP with CO.RA.PAN's instrument

**Status:** `PARTIAL` — the scientific processing path is built end to end and technically shown on real development text; the
CORE repair awaits its independent requalification (reserve closed), the metadata validation is assessed but not run, the canary of
Session_D was not yet available, and nothing is activated · `EXTERNAL_API_USAGE = NONE`

| Field | Value |
|---|---|
| Kind | scientific adoption (decided by the operator's brief) + implementation + technical qualification + development study + qualification design. **No** activation, **no** publisher request, **no** reserve access, **no** change in CO.RA.PAN or `panhispanic_studies` |
| Start | `main` = `origin/main` = `423c242`, clean; own worktree `worktrees/coprepan/scientific-pipeline`, branch `phase4/scientific-pipeline-nlp`; Session_D in `worktrees/coprepan/storage-decoupling` (branch `ops/storage-decoupling`, no commits at start) |
| Brief | "Session_E – CO.PRE.PAN_v3: Wissenschaftliche Pipeline, NLP und Produktionsqualifikation" (2026-12-04) |
| Decisions | [CPD-0048](../decisions/CPD-0048_scientific-adoption-of-the-body-extraction-and-deferrals.md), [CPD-0049](../decisions/CPD-0049_text-normalisation-and-nlp-with-the-corapan-instrument.md), [CPD-0050](../decisions/CPD-0050_core-access-repair-content-quality-5-and-requalification-design.md) |
| Evidence | [`docs/nlp/evidence_2026-12-04/`](../nlp/evidence_2026-12-04/nlp_development_run.json), [CORE study](../intake/quality/core_repair_study_2026-12-04.json), [requalification design](../intake/validation/CORE_REQUALIFICATION_DESIGN_2026-12-04.md) + [freeze](../intake/validation/CORE_REQUALIFICATION_FREEZE_2026-12-04.json) |

## 1. Preflight

- Rules read: `AGENTS.md`, `docs/STATUS.md`, CPD-0039…0047, the qualification report of 2026-11-28 (`423c242`), the transformation
  principles, the NLP index, the analysis export and the release contract code.
- Cross-corpus adoption state: CPD-0047 took revision 3 locally (`683f08f2…e667`, pin `DRAFT`). **CO.RA.PAN has not merged its
  integration branch** (`contract/crosscorpus-text-types-r3-2026-11-28` is only on that branch; CO.RA.PAN `origin/main` `245a40c39`
  has no adoption decision): joint adoption not done, the fail-closed rules stay.
- NLP environment: every pin of CO.RA.PAN's instrument and both models are installed at exactly their versions in the workstation's
  shared interpreter (spaCy 3.8.15, `es_dep_news_trf` 3.8.0, `es_core_news_lg` 3.8.0, `spacy-curated-transformers` 0.3.1,
  `curated-transformers` 0.1.1, `curated-tokenizers` 0.0.9, `torch` 2.13.0; no CUDA). **Nothing was installed**; the CO.RA.PAN
  environment was not changed.
- Coordination with Session_D (two messages each way): decision numbers (this run CPD-0048…0050, Session_D CPD-0051 onward), files
  (no overlap; shared: STATUS, the registry rows, the run-report index), merge order (the first to finish fast-forwards `main`,
  the other rebases), hold semantics (agreed: scientific deferrals are not acquisition holds), canary handover (§9).

## 2. Scientific adoption (CPD-0048)

Adopted for the BODY default population of the 78 qualified outlets: `article_html/0.4.2` + `body-templates/1`, `body-quality/2`,
`text-types/2`, `content-quality/4`. The measurements and limits are restated in CPD-0048 as binding: recall 97.2 % [94.7, 99.8],
precision 97.0 % [95.8, 98.2]; +2.4 points recall against the baseline (not significant), −1.6 points contamination (significant);
3,425 reference-`unsure` words included and counted neither way; weak page types (live tickers, sports tables, galleries, paid
teasers); the expert check passed its gate but took 7.3 minutes; V1 only. Title and subtitle usable as populations with their stated
quality; subheading and caption typed, annotated units, not populations. The qualification itself is unchanged.

**Deferrals:** live tickers by CORE `live_coverage` (unchanged rule); `co_el_nuevo_siglo` and `cr_la_nacion` as `scientific_deferral`
entries of the existing source-hold register (`config/monitoring/source_holds.json`) — not a second register. A finer limit is not
possible: each outlet has two qualified cases, both failing; nothing independent locates the failure. **Scientific hold ≠ acquisition
hold:** confirmed with Session_D; the outlets stay acquirable.

## 3. CORE repair (CPD-0050)

`content-quality/5` = `/4` + `access-features/1` + the codebook's access rule Q2 + galleries and index pages, with a third outcome
`UNSURE` (no positive CORE). Written on the development population (4,759 pages) only; the holdout's cases were not opened.

| | Pages | Note |
|---|---:|---|
| `/4` ACCEPT | 4,075 | |
| → `/5` ACCEPT | 3,428 | 84.1 % keep positive CORE |
| → `/5` REJECT | 48 | 47 `paid_teaser` (a not-free declaration and a visible wall; 40 of them `uy_el_observador`), 1 `index_page` |
| → `/5` UNSURE | 599 | a not-free declaration without a visible wall: 7 outlets mark every page so (`es_el_mundo` 80, `cr_la_nacion` 78, `es_el_correo` 74, `ar_perfil` 71, `es_abc` 67, `uy_ladiaria` 65, `co_semana` 62) |

**How it got there (negative evidence kept):** the first draft counted `hasPart` paywall markup as a shown wall and used a wider prompt
pattern. On the development pages it changed 852 decisions (527 REJECT): the prompts were mostly site chrome ("Contenido Premium"
menu items, "Suscríbete para leer los comentarios", donation and newsletter appeals), and the markup sits on every page of whole
outlets. The rule was revised on that evidence before commit; both states are in the study record.

**Remaining risks:** the UNSURE cost (14.7 % of development accepts; `ar_perfil`, `es_el_mundo` and `uy_el_observador` keep no positive
CORE); paid articles without markup and without a visible wall still pass; press releases and service lists not addressed (a genre
question, not redefined); whether `/5` corrects the holdout's error classes is unknown until the requalification.

**Interim rule (in force for scientific use):** no positive CORE where `/5` finds free access not evident. **Requalification:** frozen
design on the protected reserve (154 documents), the qualified agent workflow, corrections vs harms with the UNSURE cost apart; the
reserve stays closed until the operator approves the design.

## 4. Normalisation `text-normalization/1` (CPD-0049)

Only what extraction leaves: residual well-formed character references (decoded once), soft hyphen / zero-width space / word joiner /
BOM, control characters, non-ASCII white space to one space, collapsed runs and trimmed ends, Unicode NFC. Never NFKC, spelling, case,
accents, punctuation, quotes, dashes, numbers or wording; U+FFFD kept and counted. Every change recorded with its span; every
normalised offset maps back to the extracted text (tested). On the 182 development documents: 170 spaces mapped, 54 collapsed, 6
invisible characters removed, 0 entity residues, 0 replacement characters. No LLM.

## 5. NLP — identity with CO.RA.PAN (CPD-0049)

| Item | CO.PRE.PAN | CO.RA.PAN (read at `origin/main` `245a40c39`) |
|---|---|---|
| parser | `es_dep_news_trf` 3.8.0, whole pipeline | the same (D35 layer 3) |
| library | spaCy 3.8.15 | the same |
| NER | `es_core_news_lg` 3.8.0, `ent_type`/`ent_iob` only, by character offset | the same (`NER_SUBLAYER_ONLY`) |
| runtime | `spacy-curated-transformers` 0.3.1, `curated-transformers` 0.1.1, `curated-tokenizers` 0.0.9, `torch` 2.13.0, CPU | the same pins |
| sentence policy | `press-unit-free-segmentation/v1` (free segmentation within each typed unit) | `layer2-terminals-forced/v1` (ASR terminals forced) — a declared modality difference |
| input | normalised published unit text | repaired ASR projection, orality masks, numeric join |
| annotator id | `coprepan-spacy-annotator/v1` | `corapan-spacy-annotator/v2` |

Annotated: every typed unit (title, subtitle, subheading, body, caption without credit), whether or not its population is qualified;
auxiliary never. Pins verified at load, drift refused (tested). Store: one write-once artifact per extraction record and instrument
(stage `nlp_annotation`), resumable.

## 6. Linguistic annotation — measured (development population; technical)

Sample: 182 documents, 2 per outlet, 91 outlets, 20 countries (seed 20261204, development population only).

| Check | Result |
|---|---|
| technical integration | 182 of 182 extracted, typed, normalised, annotated; 0 failures; 30,659 units, 5,040 sentences, 124,160 tokens |
| identities and export | typed, normalised `crosscorpus-analysis/v1` bundle `VALID` (manifest `f831d86f…`); `tokens_counted` = `text_type_tokens.body` in every document |
| reproducibility | 12 of 12 documents byte-identical, re-annotated in another process with 2 instead of 6 threads |
| **equivalence with CO.RA.PAN** | 40 documents, 716 unit texts, 35,407 tokens through CO.RA.PAN's own `SpacyAnnotator` code (its checkout at `217918713`, imported read-only): **0 differences** in form, offsets, lemma, UPOS, tag, morphology, head, relation, sentence boundary, entity |
| throughput (shared CPU, 6 threads, beside the CORE study) | annotation 727 tokens/s, 0.94 s per document; model load 11.5 s; extraction 0.022 s per page (median 0.016, max 0.27); 189 s wall for the 182 documents |
| plausibility per text type | body 23.5 words per sentence, 8 % verbless sentences; titles 17 %, subheadings 57 %, captions 54 % verbless; no `X` tokens; longest body sentence 123 words; 2 caption roots are punctuation |
| parser vs letter words | body 102,058 parser words vs 99,394 letter words (numerals, symbols): kept apart |

**What this does not claim:** the accuracy of each annotation property on press text (no press gold; CO.RA.PAN's SPACY-GOLD
evidence is on speech). No targeted agent review was prepared: the plausibility figures show the expected nominal styles of titles,
subheadings and captions and nothing systematic; the 123-word sentence and the two punctuation roots are noted, not investigated.

## 7. Metadata, genre, IPTC, provenance — assessed, not validated

- **The 70-case blind control (CPD-0040)** asks about `article_html/0.3.0`, `agency-credit/2` and `text-reuse/2`, superseded as
  candidates since CPD-0041; CPD-0041 made it development material; its key stays sealed. Answering it now (by agents or the
  operator) would qualify superseded versions on non-independent data. **Not run.**
- **Deterministic and reliable (publisher statements read as stated):** published section label, declared page and article types,
  declared AI-use statements, the outlet's IPTC mapping as a table (its correctness is a review of the table, not of pages).
- **Scientific uncertainty remains:** agency role and use (`agency-credit/3`), AI-use classes, text-reuse classes (`text-reuse/2`),
  IPTC where a label is ambiguous.
- **What a proper validation needs:** freeze the current layer versions (`editorial-metadata/3`, `text-reuse/2`, `section-map/1`) and
  component-specific reference rules, then an agent reference (two annotators, adjudication, a short expert check) on pages no
  metadata development has read — the 156 primary holdout cases are suitable for metadata (they were spent for BODY/CORE only). Not
  started in this run; the operator decides whether that qualification is commissioned (§11).

## 8. Cross-corpus contract and export

- Adoption state unchanged: revision 3 taken locally (CPD-0047), **not jointly adopted** (CO.RA.PAN has not merged). The release
  export stays fail-closed (no typed release of real material); this run built no release.
- New: `analysis_export` takes `normalized` documents — offsets into the normalised unit text, recomputed rather than trusted; no
  bundle mixes normalised and unnormalised documents; the anchors name the normalisation. Every text type on its surface, the
  default denominator body only, parser word counts per type, population denominators by `text_type_tokens` (release §8.1.5), letter
  words never delivered. End to end on 182 real development documents: valid (§6).
- **For CO.RA.PAN (handoff, nothing changed there):** merge `contract/crosscorpus-text-types-r3-2026-11-28` and record its adoption
  of `683f08f2…e667` (its handoff §6 steps 3–4); CO.PRE.PAN's side is complete since CPD-0047.

## 9. Canary of Session_D

Not available during this run (Session_D's branch had no commit; no intake run after 2026-11-28). Agreed handover: Session_D sends
the run ids, the RAW_PRESERVED admissible item fetch ids and a declaration that no part is a holdout. Because the holdout register
protects **every** run started after 2026-11-28T11:00Z (CPD-0046), `scientific_pipeline.py run` reads such a run only through an
explicit `allow_runs` list with a `not_a_holdout_declaration`; a run the register lists by id is never read (tested). Invocation once
the handover arrives:

```
python scripts/scientific_pipeline.py run --runtime <workspace> --sample <canary_sample.json> --store <work dir>/layers --bundle <work dir>/bundle --out <report.json>
```

with `canary_sample.json` = `{"items": [{"fetch_id": …}, …], "allow_runs": [<run id>], "not_a_holdout_declaration": "<who, when>"}`.

## 10. Tests, commits, push

- New: `tests/test_scientific_pipeline.py` (20 tests: normalisation, instrument and drift, typed preparation, parser vs letter words,
  normalised export and its refusals, the real instrument, `content-quality/5` rules and `/4` unchanged, the allow-list, the deferrals).
- Changed state assertions (not weakened): `test_autonomous_qualification` asserted an empty hold register (now exactly CPD-0048's two
  deferrals); `test_body_control_repairs` asserted the rule-set tuple (now `/2`–`/4` unchanged plus `/5`). The repository contract
  required the NLP pins to become exact runtime dependencies once NLP is implemented: done in `pyproject.toml` (nothing installed).
- Full suite on the branch before these three corrections: 2,338 passed, 15 skipped, 3 failed (exactly those three); after them the
  four affected modules pass (161). Final full run: **2,340 passed, 15 skipped, 1 failed** —
  `test_extractor_candidates` also asserted an empty dependency list; narrowed to its intent (no extractor candidate is a runtime
  dependency; the only ones are the NLP pins); its module then passes (120 passed, 7 skipped). No tracked file was modified by the
  tests.

## 11. The operator's decisions (bundled)

1. **Approve the CORE requalification design** (and so the opening of the 154-document reserve for it), or prefer a new acquisition
   of 2 per outlet instead.
2. **Accept the interim CORE cost** (599 development accepts become UNSURE; three outlets lose all positive CORE) until then — or
   commission a targeted access verification of the seven outlets that mark every page not free.
3. **Metadata qualification:** commission the agent-reference qualification of the current metadata layers on the 156 primary holdout
   cases (design to be frozen first), or keep metadata as unqualified enrichment.
4. **Regular processing operation:** the activation of extraction → CORE (interim rule) → typed stock → normalisation → NLP for new
   intake (switch and schedule are Session_D's operational side; the scientific path is ready to be run on it).

## 12. Recommendation

**The scientific path is ready for regular scientific processing of new intake under the interim CORE rule, not yet for a release.**
What is ready: BODY extraction adopted with stated limits; typed stock; faithful normalisation; NLP identical to CO.RA.PAN's and
proven so on shared text; write-once, resumable, deterministic; analysis export valid. What still bounds it: CORE inclusion carries
the interim UNSURE cost until `/5` is requalified; metadata layers are unqualified; a release needs the joint contract adoption by
CO.RA.PAN. One next run: **the `/5` requalification on the reserve**, once approved (it needs no publisher request and settles the
largest open scientific question of the path).

## 13. Files

Created: `src/coprepan/text_normalization.py`, `src/coprepan/nlp_annotation.py`, `scripts/scientific_pipeline.py`,
`scripts/study_core_repair.py`, `tests/test_scientific_pipeline.py`, CPD-0048/0049/0050, `docs/nlp/evidence_2026-12-04/` (5 files),
`docs/intake/quality/core_repair_study_2026-12-04.json`, `docs/intake/validation/CORE_REQUALIFICATION_DESIGN_2026-12-04.md`,
`…_FREEZE_2026-12-04.json`, this report. Changed: `src/coprepan/content_quality.py` (`/5` added; `/4` unchanged),
`src/coprepan/analysis_export.py` (normalised documents), `config/monitoring/source_holds.json`, `pyproject.toml`
(`[tool.coprepan.nlp]`, the NLP pins as runtime dependencies), `docs/STATUS.md`, `docs/nlp/INDEX.md`, `docs/decisions/README.md`,
`docs/architecture/INDEX.md`, `tests/suites/foundation_contract.txt`, `tests/test_autonomous_qualification.py`,
`tests/test_body_control_repairs.py`, `tests/test_extractor_candidates.py`. Outside git: the annotation store and bundle in
`<workspace>/work/session_e_nlp_dev_2026-12-04/` (derived, regenerable, publisher text) and scratch in the session scratchpad.
Nothing moved, deleted or overwritten; no frozen evidence changed.

## 14. Untouched

CO.RA.PAN and `panhispanic_studies` (read only; CO.RA.PAN's annotator code imported, nothing run that writes); the legacy
repositories; the holdout cases and the reserve; storage, acquisition, scheduling and resource code (Session_D's); the shared
interpreter (nothing installed). No network, no publisher request, no external API.

## Closing states

- **Integration:** Session_D pushed first (`f3f7f30` CPD-0051, `eddeedd` the one-hour intake authorisation); this branch was rebased
  onto `origin/main` as agreed (conflicts only in the registry rows of `docs/decisions/README.md` and `docs/architecture/INDEX.md`:
  both kept, numeric order). Full suite on the rebased state: **2,359 passed, 15 skipped, 0 failed**; no tracked file modified.
- **Changes committed** on `phase4/scientific-pipeline-nlp` (`49726da` and the report commit after it).
- **Merged into `main`** fast-forward, **`main` pushed**, report **published on `main`** with `publish_run_report.py`; the worktree is
  closed with `worktree_closure.py remove` as the last act. Where a step is recorded differently at the end of this section, the
  later line is the fact.
- **Session_D's canary:** no handover had arrived when this run closed (§9 gives the invocation).
- **Activation:** none. **Reserve:** not opened. **Publisher requests:** none.
