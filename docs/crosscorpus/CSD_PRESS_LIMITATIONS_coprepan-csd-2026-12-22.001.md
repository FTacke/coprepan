# Known limitations of release `coprepan-csd-2026-12-22.001` (as of 2026-12-25)

Release manifest (`CSD_RELEASE.json`) sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee`: 47,091
documents, 82 outlets, 20 countries, 24,220,450 counted words (`tokens_counted`). This file is a supplement: it explains the
release and changes nothing in it. **Every judgment behind it was made by AI agents. No person has validated any of it.**

## 1. Documents the rules now in force would reject or extract differently

On 2026-12-25 the CORE rule `content-quality/9` and, for El Espectador, `article_html/0.4.4` replaced the rules this release
was built with (CO.PRE.PAN decision CPD-0073). The documents concerned are listed by id in
`CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-22.001_documents.csv`.

| `finding` | documents | counted words | meaning |
|---|--:|--:|---|
| `service_page` | 333 | 126,791 | lottery numbers, horoscopes, exchange-rate and weather templates |
| `sponsored` | 298 | 276,478 | paid or brand content that the publisher itself marks |
| `not_editorial_page` | 20 | 6,776 | death notices and advertisements |
| `body_incomplete` | 20 | — | El Espectador: opening paragraphs missing from the BODY; the document itself belongs to the corpus |

The first three together are 651 documents and 410,045 words (1.7 % of the release). They are unevenly spread: 255 are of
`ar_clarin` (18 % of that outlet's documents), 94 of `mx_el_universal`, 46 of `es_la_vanguardia`, 45 of `co_semana`, 33 of
`ar_rio_negro`. **A comparison of outlets or countries that keeps them compares different shares of non-journalistic text.** A
study should exclude the listed ids or say that it did not.

## 2. What these rules do not catch

The following was found by a screen of the release and is **not** removed by the rules now in force. Counts are screen hits,
not confirmed cases; a study that depends on editorial authorship should check a sample.

| kind | accepted documents | counted words |
|---|--:|--:|
| reader letters and reader texts | 180 | 92,500 |
| commerce and affiliate sections | 173 | 206,287 |
| company or institutional releases | 105 | 75,755 |
| archive reprints (El Nacional, `/hemeroteca/`) | 47 | 18,775 |
| footnote "con el apoyo" (Semana) | 38 | 29,676 |
| content type "Comercial" (El Espectador; half of a judged sample was ordinary journalism) | 38 | 28,212 |
| "En colaboración con" (Delfino) | 23 | 13,799 |

Undeclared advertorials exist (seen on `uy_el_observador`, in pages that are not in this release). Their number among accepted
documents of any outlet is unknown.

## 3. Text inside the BODY that is not article text

A phrase screen found link and promotion lines in the BODY of 3,065 documents (63,930 words, 0.26 % of the release), most
densely in `es_abc`, `mx_el_universal`, `co_el_espectador` and `ni_confidencial`; captions occur in 1,635 documents. Single
words and short formulas of these lines can dominate a frequency list of one outlet. Missing opening paragraphs are possible
beyond El Espectador (candidates on `cr_crhoy`, `gt_prensa_libre`, `ve_el_nacional`, `hn_el_heraldo`; not confirmed).

## 4. Who is missing

- The release does not hold the free articles of several leading outlets, because their pages declare them "not free" and no
  observation had cleared them. Semana's are accepted into the working corpus since 2026-12-25 and are **not in this
  release**. Perfil and La Nación AR stay held back: both showed a wall after some loads.
- Pages under 150 words are excluded, including many complete short articles.
- Outlets and countries differ strongly in what is missing. Samples of different outlets or countries **are not samples of
  the same population**, and weighting does not make them so.

## 5. What is not validated

- BODY precision and recall were measured against an AI-made reference, not against people, and not for every outlet.
- `lemma`, `upos` and `morph` have no validation on press text.
- Section labels and agency credit are not usable (CPD-0060).
- Text-reuse figures are a lower bound; only near-identical and contained copies have a qualified precision.
- The release is not a balanced quarter: 71.1 % of its words were published in December.
