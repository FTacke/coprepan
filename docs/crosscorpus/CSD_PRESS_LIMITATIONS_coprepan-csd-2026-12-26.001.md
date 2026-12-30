# Release `coprepan-csd-2026-12-26.001`: what changed and what it cannot do (as of 2026-12-26)

Release manifest (`CSD_RELEASE.json`) sha256 `8215bae1a41db042ead5de961f100bf50c4b1231a1a139992477eee500672279`: 48,064
documents, 82 outlets, 20 countries, 24,539,136 counted words (`tokens_counted`), `holding: PRESS`. This file is a
supplement: it explains the release and changes nothing in it. **Every judgment behind it was made by AI agents. No person
has validated any of it.** Release 2 (`coprepan-csd-2026-12-22.001`) is unchanged and stays citable.

## 1. What changed against release 2

The two releases differ for two reasons: documents were added to the working corpus, and the population rules were tightened.
The numbers below compare the fetched pages behind the members of the two releases.

| change | documents | counted words |
|---|--:|--:|
| release 2 | 47,091 | 24,220,450 |
| pages that left | −975 | −638,401 |
| pages that joined | +1,948 | +956,569 |
| word-count change in members of both releases (re-extraction) | 0 | +518 |
| release 3 | 48,064 | 24,539,136 |

**Why pages left.** Each was rejected by a rule that reads what the publisher itself says about the page (label, section
address, markup).

| reason | documents | counted words | rule in place since |
|---|--:|--:|---|
| `service_page`: lottery numbers, horoscopes, exchange-rate and weather templates | 333 | 126,791 | 2026-12-25 |
| `sponsored`: paid or brand content the publisher marks | 316 | 289,267 | 2026-12-25 (298) and 2026-12-26 (18, Semana's support line) |
| `reader_contribution`: letters and replies from readers | 184 | 95,457 | 2026-12-26 |
| `commercial_content`: shopping and affiliate sections | 86 | 102,854 | 2026-12-26 |
| `company_release`: company sections | 36 | 17,256 | 2026-12-26 |
| `not_editorial_page`: death notices, advertisements | 20 | 6,776 | 2026-12-25 |

**Who joined.** 1,893 of the 1,948 are `co_semana`: its pages declare themselves "not free" but were observed to open without
a wall. This changes the weight of that outlet and of Colombia; do not read a difference between releases 2 and 3 there as
language change.

**Extraction.** El Espectador's opening paragraphs, missing from the BODY of 20 documents listed with release 2, were
recovered for 19 (new document version ids). One is unchanged and listed as `body_possibly_incomplete`.

**Versions in the data.** `core_ruleset` names the rule set that processed the row: `content-quality/5` (46,096 documents) or
`content-quality/9` (1,968); extractors `article_html/0.4.2` and `0.4.4`. The rules in force on 2026-12-26 are
`content-quality/11`. They were applied to the existing corpus by checking all candidate pages and reprocessing only those
whose membership changed, so **a member keeps the older rule set name**. The layer note of the corpus specification still
names `content-quality/5`; the per-document column is authoritative. A release's `exclusions` table does not say which rule
set rejected a page beyond the reason given there.

## 2. Listed documents that are in the release although they are doubtful

The ids are in `CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-26.001_documents.csv` (113 rows, 112 documents: one document can
have two findings). A study should exclude them or say that it did not.

| `finding` | documents | counted words | meaning |
|---|--:|--:|---|
| `archive_material` | 47 | 18,775 | El Nacional VE files the page as archive material: **the text may be years older than the date of the page.** Leave them out of any comparison over time |
| `brand_mark_judged_paid` | 8 | 7,481 | La Vanguardia address mark `-brl`; both AI judges read paid content |
| `brand_mark_judged_editorial` | 2 | 1,093 | the same mark; both judges read an editorial article |
| `brand_mark_not_judged` | 4 | 4,080 | the same mark, not judged |
| `candidate_company_publinews_gt` | 15 | 5,758 | `/business/` of Publinews GT; the section rule failed (2 editorial of 8 judged) |
| `candidate_branded_lavanguardia` | 12 | 10,880 | company section of La Vanguardia; failed (2 editorial of 8) |
| `candidate_letters_elheraldo_hn` | 10 | 3,258 | "letters" section of El Heraldo HN; failed (none of 8 judged is a reader letter for both judges) |
| `candidate_branded_elespectador` | 8 | 7,384 | `/punto-de-encuentro/` of El Espectador; failed (1 editorial of 8) |
| `candidate_releases_prensa_pa` | 6 | 2,524 | release sections of La Prensa PA; failed (1 editorial article) |
| `body_possibly_incomplete` | 1 | 519 | see section 1 |

`candidate_…` means: a rule matched these pages, too many judged pages were not what the rule meant, so no page was removed.
Some of them are what the rule meant.

## 3. What the rules do not catch

- A **company release printed in an ordinary news section** carries no usable mark and stays in. No dateline of a release
  service (PRNewswire, BusinessWire, GlobeNewswire) was found in the corpus; that does not show there is none.
- **Undeclared advertorials** exist and are not detected. Their number among the members of any outlet is unknown.
- Paid-content wording other than the exact labels the rules know stays in. Screens of release 2 counted 23 Delfino
  documents "En colaboración con" and 38 El Espectador documents of content type "Comercial" (half of a judged sample was
  ordinary journalism); neither was re-measured on this release.
- **Text inside the BODY that is not article text** (link and promotion lines, captions) is as described for release 2; it was
  not re-measured.

## 4. What the rules wrongly exclude

- The paid labels "Ofrecido por" (La Vanguardia) and "PRESENTADO POR" (El Nuevo Día) also reject some editorial articles (2 of
  7 and 2 of 3 judged). They stay on because without them mostly paid pages enter.
- Pages under 150 words are excluded, including complete short articles: of 40 sampled pages rejected only for length, 14
  were editorial and complete for both judges. One sample across all outlets; not a rate.

## 5. Who is missing, and how unequal the countries are

- The project does not contact publishers, does not go around paywalls, registration or visit limits, and accepts the gap. The
  free articles of several leading outlets are therefore missing; Perfil and La Nación AR stay out because both showed a wall
  after some loads.
- Outlets and countries differ strongly in what is missing. Samples of different outlets or countries **are not samples of
  the same population**, and weighting does not make them so.

| country | documents | counted words | outlets | share of the largest outlet (words) |
|---|--:|--:|--:|--:|
| ni | 420 | 311,358 | 3 | 78.7 % |
| uy | 720 | 344,257 | 3 | 84.0 % |
| cr | 938 | 457,322 | 4 | 40.0 % |
| bo | 1,037 | 514,933 | 3 | 77.6 % |
| sv | 1,031 | 571,010 | 3 | 84.3 % |
| cu | 919 | 743,158 | 3 | 49.5 % |
| pr | 1,720 | 809,313 | 4 | 48.7 % |
| mx | 1,742 | 813,608 | 2 | 99.9 % |
| pe | 2,764 | 1,089,031 | 6 | 52.0 % |
| cl | 2,037 | 1,172,053 | 3 | 84.4 % |
| pa | 3,334 | 1,290,103 | 6 | 32.5 % |
| ve | 2,558 | 1,366,972 | 4 | 64.6 % |
| es | 2,124 | 1,451,003 | 5 | 58.0 % |
| hn | 3,340 | 1,491,513 | 5 | 63.1 % |
| gt | 2,840 | 1,554,863 | 5 | 56.5 % |
| ec | 3,216 | 1,601,705 | 5 | 42.7 % |
| py | 4,971 | 2,170,778 | 4 | 41.5 % |
| co | 3,887 | 2,239,770 | 4 | 56.4 % |
| do | 4,837 | 2,249,786 | 4 | 34.3 % |
| ar | 3,629 | 2,296,600 | 6 | 33.9 % |

- The release is not a balanced quarter: 71.0 % of its words were published in December.

## 6. What is not validated

- **The newest rules have no human validation.** The review is an open task: a person judges, blind to the outcome, a sample
  of the pages rejected on 2026-12-25 and 2026-12-26 by each reason, the listed documents of section 2 and the sampled short
  pages, against code book 4. Until then, the exclusion rules are AI-qualified only.
- BODY precision and recall were measured against an AI-made reference, not against people, and not for every outlet.
- `lemma`, `upos` and `morph` have no validation on press text.
- Section labels and agency credit are not usable (CPD-0060).
- Text-reuse figures are a lower bound; only near-identical and contained copies have a qualified precision.
- Every layer is `ACCEPTED_WITH_LIMITATION`, a dataset admission status and not a validation verdict.

## 7. Verb forms with a wrong lemma (reported 2026-12-30)

Reported by the Panhispanic Studies session on 30.12.2026 (their PHS-D035); not reproduced by CO.PRE.PAN. The parser
(`es_dep_news_trf` 3.8.0) has no label for the second person of the imperfect subjunctive, so `-ras`/`-ses`/`-rais`/`-seis`
forms are read as first or third person and the rule lemmatiser returns the form itself (`hubieras`, `hubieses`, `tuvieras`,
`fueras`). Reported count in this release: 54 unambiguous verbal forms of `haber` under another lemma. The person tag is
wrong as well. Studies corrects the lemma when reading; nothing in the release was changed. Candidate for a versioned
post-lemma correction of the next planned annotation version.

Also reported, not checked in context for press text: voseo presents such as `acordás`, `sabés`, `tenés` tagged as
preterites.
