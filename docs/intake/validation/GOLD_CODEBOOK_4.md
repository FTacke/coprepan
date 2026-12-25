# Reference codebook `gold-body-codebook/4` (operator order of 2026-12-25/26, point B)

**[`gold-body-codebook/3`](GOLD_CODEBOOK_3.md) with the population decisions below.** Everything else of `/3` (and through it of
`/2`) applies unchanged, including CORE and access. It binds references made after 2026-12-26 and changes no earlier reference
and no result measured against one.

## 5. What is editorial press language

| case | CORE | reason code |
|---|---|---|
| advertorial, sponsored or "content made with the support of" texts | `no` | `sponsored` |
| a company's or institution's press release taken over as it stands (company news sections, release services, wire releases) | `no` | `company_release` |
| advertising and commercial service texts: shopping, offers, affiliate recommendations, coupons | `no` | `commercial_content` |
| reader letters and other texts written by readers (letters to the editor, reader forums, reader photo or puzzle columns, published replies) | `no`: classified on their own, **not counted as editorial press language** | `reader_contribution` |
| archive material: a reprint of an older text, or a piece that presents an old edition or old reporting | CORE eligibility is judged as for any text; the document is **marked** `archive_material`, and analyses over time leave it out | (mark, no rejection) |
| editorial business and economic reporting, whatever the section is called | can be `yes` | |

## 6. Length

The minimum of about 150 words of running text stays. Complete editorial articles below it are counted and studied as a
candidate for a later change; until then they are not CORE (`too_short`).

## 7. Evidence for an exclusion

An exclusion under §5 rests on what the publisher itself says about the text: its own section, its own label on the page, or
the mark of a release service in the text. **A single unreliable metadata field excludes nothing.** A reviewer judges the text;
the section name alone is no ground for a verdict.

## Case answers

`category`: `editorial`, `reader_contribution`, `company_release`, `commercial_or_paid`, `archive_material`,
`other_non_editorial`, `unsure`. `core`: `yes`, `no`, `unsure`. `complete`: `yes`, `no`, `unsure`. `note`: one short sentence,
required unless `category` is `editorial` and `core` is `yes`.

A news report **about** a company, its figures or its product, written by the newsroom, is `editorial`. A text is a
`company_release` when it speaks for the company: announces its own product, event, anniversary or programme in promotional
terms, quotes only the company, and offers no journalistic distance. A consumer test or a price report by the newsroom is
`editorial`; a text whose purpose is to sell listed offers is `commercial_or_paid`.
