# OD-20: measured facts for release `coprepan-csd-2026-12-22.001`

Measured 2026-12-25. For the project lead. No decision and no recommendation is made here.

**Source.** The frozen release, read through `coprepan.csd` (opened without a verification seal check; `verify --full` of this release passed on 2026-12-25 in a separate run). The tables are reproduced by [`scripts/od20_facts.py`](../../scripts/od20_facts.py) `<store> <scratch>`. "Words" means counted BODY words (`tokens_counted`) unless said otherwise. Totals: 47,091 documents, 24,220,450 words, 82 outlets, 20 countries. Statements taken from repository records rather than computed are cited as such.

## 0. Provenance of every figure

- **Release:** `coprepan-csd-2026-12-22.001`, manifest (`CSD_RELEASE.json`) sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee`. The digest was recomputed from the workspace store and matches; the script stops if it differs.
- Each table carries a line with release, digest, **what it was validated against** and whether it may be quoted. Figures in the running text belong to the same release and have the basis of the table they summarise.
- **Three bases.** *Human judgement:* only the operator's expert check of the AI reference (section 5); no figure about the release was validated by a person. *Agent reference:* AI-made reference answers for a rule or instrument (BODY, text types, CORE, publication date, reuse precision). *Not validated:* counts computed once by the script, processing records, registry attributes. An agent reference validates the underlying rule on its own sample, not the counts shown here.
- **Safe to quote in Studies:** every figure here is an aggregate, an outlet id or a repository record. The file holds no article text, no titles and no addresses.
- **Not measured on this release:** the recall and precision figures of section 5 and table T14 come from the qualification pages of 2026-11-28.

## 1. In short

- **Time.** The release is not a balanced quarter. 71.1 % of words were published in December; the 7 busiest publication dates hold 44.5 %. All member pages were fetched between 2026-12-08 and 2026-12-22.
- **Outlets.** The largest outlet holds a median 54.1 % of a country's words. In six countries it holds 75 % or more (mx, cl, sv, uy, ni, bo).
- **Reuse.** 2,518 documents (5.35 %; 5.02 % of words) are marked. The mark does not always mean "copy" (section 4).
- **Validation.** The BODY and text-type figures measure agreement with an AI-made reference on 2 pages per outlet. They are not a human validation.
- **Coverage of the check.** 10 release outlets (3.37 % of words) had no page in it. They include **all four Costa Rican outlets**.
- **Selection.** Access classification removes much material from some leading outlets before the release (section 6).

## 2. Temporal concentration

Dates are the publisher's publication day in the outlet's time zone (`date`, equal to `pd_date`). Only dates in 2026-Q4 are admitted (CPD-0057). Range: 2026-10-01 to 2026-12-22, 83 distinct days.

**Missing dates:** no member lacks a date. A document whose date is unknown, contradictory or outside the quarter is not admitted (442 ledger rows held, table T18). **Dates without a UTC offset** (1,613) are read as the outlet's local wall-clock time; one further date is a day only (tables T6, T6b).

**How to read it.** Publication days follow collection: 55 % of documents (25,887) were published at most one day before they were fetched, 69 % (32,687) at most seven days (median lag 1 day). October and November material is what listings still offered at collection time. The month shares therefore do not show how much each outlet published per month.

*T1 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: publication date rule: agent reference (0/60, one day); BODY words: agent reference, not for 10 outlets; the counts themselves: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

All members. Denominators: 47,091 documents, 24,220,450 counted (BODY) words. Month = first 7 characters of `date`.

| Publication month | Documents | share | BODY words | share |
|---|---|---|---|---|
| 2026-10 | 5,401 | 11.5 % | 2,815,818 | 11.6 % |
| 2026-11 | 7,793 | 16.5 % | 4,187,852 | 17.3 % |
| 2026-12 | 33,897 | 72.0 % | 17,216,780 | 71.1 % |

*T4 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: publication date rule: agent reference (0/60, one day); BODY words: agent reference, not for 10 outlets; the counts themselves: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

The ten publication dates with most words, all members. 83 distinct dates from 2026-10-01 to 2026-12-22; top 7 dates = 44.5 % of words, 45.3 % of documents.

| Publication date | Docs | BODY words | share of all words |
|---|---|---|---|
| 2026-12-11 | 3,989 | 1,981,935 | 8.2 % |
| 2026-12-21 | 3,430 | 1,688,501 | 7.0 % |
| 2026-12-18 | 3,343 | 1,626,772 | 6.7 % |
| 2026-12-12 | 2,894 | 1,511,776 | 6.2 % |
| 2026-12-13 | 2,763 | 1,485,837 | 6.1 % |
| 2026-12-08 | 2,504 | 1,244,384 | 5.1 % |
| 2026-12-20 | 2,422 | 1,232,147 | 5.1 % |
| 2026-12-17 | 2,340 | 1,156,915 | 4.8 % |
| 2026-12-19 | 1,985 | 1,040,459 | 4.3 % |
| 2026-12-07 | 1,893 | 916,135 | 3.8 % |

*T5 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: not validated (processing records) · aggregate, safe to quote in Studies: yes (no article text or titles)*

When the members' pages were fetched (`fetch_started_at`). This is collection time, not publication time.

| Fetch date (UTC) | Docs | BODY words | share of all words |
|---|---|---|---|
| 2026-12-08 | 4,132 | 2,023,473 | 8.4 % |
| 2026-12-11 | 5,550 | 2,949,083 | 12.2 % |
| 2026-12-12 | 8,388 | 4,237,083 | 17.5 % |
| 2026-12-13 | 9,194 | 4,897,049 | 20.2 % |
| 2026-12-14 | 2,368 | 1,289,270 | 5.3 % |
| 2026-12-18 | 3,833 | 1,848,429 | 7.6 % |
| 2026-12-19 | 2,263 | 1,109,035 | 4.6 % |
| 2026-12-20 | 4,925 | 2,576,218 | 10.6 % |
| 2026-12-21 | 5,202 | 2,635,341 | 10.9 % |
| 2026-12-22 | 1,236 | 655,469 | 2.7 % |

### Per country

*T2 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: publication date rule: agent reference (0/60, one day); BODY words: agent reference, not for 10 outlets; the counts themselves: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

Per country. Month shares and top-7 shares are of the country's own words (documents for the docs column). Top 7 days = the seven calendar dates with most words (docs: most documents), not necessarily consecutive.

| Country | Docs | BODY words | words 2026-10 | words 2026-11 | words 2026-12 | top 7 days (words) | top 7 days (docs) | days with a doc | first date | last date |
|---|---|---|---|---|---|---|---|---|---|---|
| ar | 3,944 | 2,416,649 | 8.5 % | 8.4 % | 83.1 % | 65.3 % | 66.3 % | 44 | 2026-10-06 | 2026-12-22 |
| bo | 1,052 | 523,724 | 7.9 % | 16.3 % | 75.8 % | 55.3 % | 54.1 % | 39 | 2026-10-04 | 2026-12-22 |
| cl | 2,105 | 1,189,577 | 10.2 % | 9.3 % | 80.5 % | 56.4 % | 56.4 % | 28 | 2026-10-08 | 2026-12-22 |
| co | 2,052 | 1,351,849 | 6.8 % | 15.2 % | 78.0 % | 55.1 % | 56.8 % | 40 | 2026-10-07 | 2026-12-22 |
| cr | 943 | 461,107 | 0.0 % | 4.0 % | 96.0 % | 88.0 % | 89.7 % | 21 | 2026-11-11 | 2026-12-22 |
| cu | 931 | 759,929 | 22.9 % | 31.3 % | 45.8 % | 22.7 % | 23.4 % | 80 | 2026-10-01 | 2026-12-21 |
| do | 4,841 | 2,251,715 | 19.5 % | 19.5 % | 61.0 % | 45.2 % | 46.7 % | 55 | 2026-10-05 | 2026-12-22 |
| ec | 3,264 | 1,619,276 | 8.5 % | 14.8 % | 76.7 % | 49.2 % | 49.1 % | 46 | 2026-10-01 | 2026-12-22 |
| es | 2,332 | 1,663,641 | 17.5 % | 21.0 % | 61.5 % | 48.1 % | 51.4 % | 64 | 2026-10-01 | 2026-12-22 |
| gt | 2,863 | 1,564,041 | 17.1 % | 21.4 % | 61.5 % | 29.5 % | 32.2 % | 75 | 2026-10-01 | 2026-12-21 |
| hn | 3,371 | 1,508,197 | 25.9 % | 38.8 % | 35.2 % | 24.4 % | 23.2 % | 79 | 2026-10-01 | 2026-12-22 |
| mx | 1,838 | 919,931 | 0.8 % | 10.4 % | 88.9 % | 69.2 % | 69.0 % | 31 | 2026-10-03 | 2026-12-22 |
| ni | 420 | 311,358 | 8.4 % | 34.8 % | 56.8 % | 28.4 % | 37.6 % | 47 | 2026-10-02 | 2026-12-22 |
| pa | 3,335 | 1,289,595 | 5.5 % | 20.1 % | 74.4 % | 44.2 % | 44.1 % | 36 | 2026-10-07 | 2026-12-22 |
| pe | 2,732 | 1,079,174 | 13.0 % | 12.4 % | 74.6 % | 49.2 % | 48.2 % | 79 | 2026-10-01 | 2026-12-22 |
| pr | 1,748 | 828,493 | 6.2 % | 22.7 % | 71.1 % | 43.3 % | 43.1 % | 35 | 2026-10-07 | 2026-12-21 |
| py | 4,991 | 2,190,673 | 6.0 % | 11.3 % | 82.7 % | 62.3 % | 63.5 % | 45 | 2026-10-08 | 2026-12-22 |
| sv | 1,031 | 571,010 | 14.2 % | 12.0 % | 73.8 % | 40.7 % | 40.3 % | 55 | 2026-10-06 | 2026-12-21 |
| uy | 720 | 344,257 | 9.8 % | 17.2 % | 73.0 % | 54.1 % | 54.2 % | 26 | 2026-10-09 | 2026-12-22 |
| ve | 2,578 | 1,376,254 | 8.3 % | 15.8 % | 75.8 % | 41.0 % | 43.2 % | 45 | 2026-10-07 | 2026-12-22 |

### Leading outlet per country

*T3 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: publication date rule: agent reference (0/60, one day); BODY words: agent reference, not for 10 outlets; the counts themselves: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

Leading outlet = largest by BODY words in the country. Shares are of the outlet's own words / documents.

| Country | Leading outlet | Docs | BODY words | of country words | top month | share (words) | top 7 days (words) | top 7 days (docs) | days | first | last |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ar | ar_clarin | 1,434 | 870,102 | 36.0 % | 2026-12 | 96.8 % | 89.4 % | 87.4 % | 14 | 2026-10-11 | 2026-12-22 |
| bo | bo_el_deber | 738 | 408,534 | 78.0 % | 2026-12 | 77.8 % | 59.8 % | 61.5 % | 21 | 2026-10-08 | 2026-12-22 |
| cl | cl_la_tercera | 1,684 | 1,006,862 | 84.6 % | 2026-12 | 78.2 % | 54.4 % | 54.0 % | 28 | 2026-10-08 | 2026-12-22 |
| co | co_elpais | 803 | 433,689 | 32.1 % | 2026-12 | 90.7 % | 61.0 % | 60.8 % | 24 | 2026-10-07 | 2026-12-21 |
| cr | cr_crhoy | 530 | 186,866 | 40.5 % | 2026-12 | 100.0 % | 92.3 % | 92.6 % | 10 | 2026-12-07 | 2026-12-21 |
| cu | cu_havanatimes | 362 | 367,977 | 48.4 % | 2026-11 | 36.9 % | 16.4 % | 15.2 % | 74 | 2026-10-02 | 2026-12-21 |
| do | do_diario_libre | 1,602 | 770,837 | 34.2 % | 2026-12 | 46.8 % | 59.3 % | 59.4 % | 18 | 2026-10-06 | 2026-12-21 |
| ec | ec_primicias | 1,317 | 681,420 | 42.1 % | 2026-12 | 77.1 % | 41.0 % | 40.2 % | 42 | 2026-10-05 | 2026-12-22 |
| es | es_la_vanguardia | 1,522 | 1,029,366 | 61.9 % | 2026-12 | 53.8 % | 52.8 % | 54.8 % | 47 | 2026-10-01 | 2026-12-22 |
| gt | gt_prensa_libre | 1,539 | 886,042 | 56.7 % | 2026-12 | 62.9 % | 34.5 % | 34.3 % | 34 | 2026-10-06 | 2026-12-21 |
| hn | hn_hondudiario | 2,350 | 941,398 | 62.4 % | 2026-11 | 42.0 % | 15.4 % | 15.7 % | 70 | 2026-10-01 | 2026-12-21 |
| mx | mx_el_universal | 1,837 | 919,274 | 99.9 % | 2026-12 | 88.9 % | 69.2 % | 69.0 % | 31 | 2026-10-03 | 2026-12-22 |
| ni | ni_confidencial | 271 | 245,114 | 78.7 % | 2026-12 | 49.2 % | 23.6 % | 24.0 % | 47 | 2026-10-02 | 2026-12-22 |
| pa | pa_metro_libre | 1,127 | 419,516 | 32.5 % | 2026-12 | 72.0 % | 48.4 % | 47.3 % | 28 | 2026-10-07 | 2026-12-22 |
| pe | pe_diariocorreo | 1,652 | 556,804 | 51.6 % | 2026-12 | 69.8 % | 43.7 % | 43.3 % | 60 | 2026-10-06 | 2026-12-22 |
| pr | pr_el_nuevo_dia | 747 | 412,707 | 49.8 % | 2026-12 | 70.0 % | 49.3 % | 50.5 % | 28 | 2026-10-28 | 2026-12-21 |
| py | py_abc_color | 2,140 | 908,254 | 41.5 % | 2026-12 | 94.0 % | 85.8 % | 86.6 % | 19 | 2026-10-08 | 2026-12-22 |
| sv | sv_el_diario_de_hoy | 886 | 481,302 | 84.3 % | 2026-12 | 70.4 % | 37.5 % | 37.1 % | 55 | 2026-10-06 | 2026-12-21 |
| uy | uy_montevideo_portal | 622 | 289,180 | 84.0 % | 2026-12 | 84.0 % | 61.7 % | 60.8 % | 19 | 2026-10-09 | 2026-12-21 |
| ve | ve_el_nacional | 1,586 | 882,409 | 64.1 % | 2026-12 | 70.3 % | 34.7 % | 35.1 % | 40 | 2026-10-07 | 2026-12-22 |

*T6 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: publication date rule: agent reference (0/60, one day); BODY words: agent reference, not for 10 outlets; the counts themselves: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

Missing `date`: 0 of 47,091; `date` differs from `pd_date`: 0.

| Date precision (`pd_precision`) | Docs | share | BODY words |
|---|---|---|---|
| datetime_with_offset | 45,477 | 96.57 % | 23,638,627 |
| datetime_outlet_wall_clock | 1,613 | 3.43 % | 581,352 |
| date | 1 | 0.00 % | 471 |

*T6b · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: publication date rule: agent reference (0/60, one day); BODY words: agent reference, not for 10 outlets; the counts themselves: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

Where the dates without a UTC offset come from.

| Outlet | Docs without offset (or day only) | of the outlet's docs |
|---|---|---|
| pa_metro_libre | 1,127 | 100.0 % |
| cr_crhoy | 468 | 88.3 % |
| pr_es_noticia | 18 | 100.0 % |
| mx_el_universal | 1 | 0.1 % |

## 3. Outlet concentration

*T7 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: BODY words: agent reference; outlet and country attribution: not validated (registry review partial) · aggregate, safe to quote in Studies: yes (no article text or titles)*

Denominator: the country's words / documents. Effective number = 1 / sum of squared word shares. Median over the 20 countries of the largest outlet's word share: 54.1 %.

| Country | Outlets | Docs | BODY words | of all words | largest outlet | its share (words) | its share (docs) | effective number of outlets | outlets >= 5 % |
|---|---|---|---|---|---|---|---|---|---|
| ar | 6 | 3,944 | 2,416,649 | 10.0 % | ar_clarin | 36.0 % | 36.4 % | 4.3 | 5 |
| bo | 3 | 1,052 | 523,724 | 2.2 % | bo_el_deber | 78.0 % | 70.2 % | 1.6 | 3 |
| cl | 3 | 2,105 | 1,189,577 | 4.9 % | cl_la_tercera | 84.6 % | 80.0 % | 1.4 | 3 |
| co | 4 | 2,052 | 1,351,849 | 5.6 % | co_elpais | 32.1 % | 39.1 % | 3.6 | 4 |
| cr | 4 | 943 | 461,107 | 1.9 % | cr_crhoy | 40.5 % | 56.2 % | 3.1 | 4 |
| cu | 3 | 931 | 759,929 | 3.1 % | cu_havanatimes | 48.4 % | 38.9 % | 2.3 | 3 |
| do | 4 | 4,841 | 2,251,715 | 9.3 % | do_diario_libre | 34.2 % | 33.1 % | 3.6 | 4 |
| ec | 5 | 3,264 | 1,619,276 | 6.7 % | ec_primicias | 42.1 % | 40.3 % | 3.1 | 4 |
| es | 5 | 2,332 | 1,663,641 | 6.9 % | es_la_vanguardia | 61.9 % | 65.3 % | 2.1 | 3 |
| gt | 5 | 2,863 | 1,564,041 | 6.5 % | gt_prensa_libre | 56.7 % | 53.8 % | 2.7 | 4 |
| hn | 5 | 3,371 | 1,508,197 | 6.2 % | hn_hondudiario | 62.4 % | 69.7 % | 2.1 | 3 |
| mx | 2 | 1,838 | 919,931 | 3.8 % | mx_el_universal | 99.9 % | 99.9 % | 1.0 | 1 |
| ni | 3 | 420 | 311,358 | 1.3 % | ni_confidencial | 78.7 % | 64.5 % | 1.6 | 3 |
| pa | 6 | 3,335 | 1,289,595 | 5.3 % | pa_metro_libre | 32.5 % | 33.8 % | 4.5 | 5 |
| pe | 6 | 2,732 | 1,079,174 | 4.5 % | pe_diariocorreo | 51.6 % | 60.5 % | 2.9 | 4 |
| pr | 4 | 1,748 | 828,493 | 3.4 % | pr_el_nuevo_dia | 49.8 % | 42.7 % | 2.3 | 3 |
| py | 4 | 4,991 | 2,190,673 | 9.0 % | py_abc_color | 41.5 % | 42.9 % | 2.9 | 3 |
| sv | 3 | 1,031 | 571,010 | 2.4 % | sv_el_diario_de_hoy | 84.3 % | 85.9 % | 1.4 | 2 |
| uy | 3 | 720 | 344,257 | 1.4 % | uy_montevideo_portal | 84.0 % | 86.4 % | 1.4 | 2 |
| ve | 4 | 2,578 | 1,376,254 | 5.7 % | ve_el_nacional | 64.1 % | 61.5 % | 2.2 | 4 |

The ten largest outlets of the release hold 36.8 % of all words. In Cuba, `cu_havanatimes` and `cu_14ymedio` together hold 93.7 % of the words; CPD-0064 says Cuban exile press and weeklies stay distinguishable source profiles, and records that this flag is **not yet implemented**.

**Consequences of the weighting options.** Material weighting lets the large outlets and the dense days set a country's value. Outlet balancing gives small outlets (some with fewer than 10 documents) the same weight as large ones. Neither can create a second outlet where there is in effect one (Mexico).

## 4. Text reuse

**What the mark is** (`text-reuse/2`, `src/coprepan/text_reuse.py`): an automatic comparison of 8-word sequences of BODY. A pair is related if at least 90 % of the shorter text's sequences occur in the longer one. The later document (publication date, then fetch time, then id) is marked.

**What it does not show:**
- Not who wrote a text and not who published it first in the world, only the order within this corpus.
- Not how many copies are missed: **no recall was measured**. Precision was checked on small samples against an AI reference (exact 7/7, near-identical 10/10, contained 10/10; code book, CPD-0055/0060).
- Texts under 50 words are not compared. Texts copied from sources outside the release are not seen.
- **A marked document can be the longer one.** Of the 1,461 `contained` relations, in 690 the later (marked) document has more words than the earlier one: it contains the earlier text and adds to it. In 771 it is not longer.
- Marks do not identify agency texts. The agency credit field is rated **not usable** (CPD-0060).

*T8 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: reuse marks: agent reference, precision only on small samples; recall not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

Relations (pairs, later document -> earlier one), members only; 4,782 in total. A document can have several.

| Relation | exact | near_identical | contained | total |
|---|---|---|---|---|
| across outlets (`syndicated_copy_of`) | 159 | 2,290 | 1,321 | 3,770 |
| within one outlet (`duplicate_of`) | 696 | 176 | 140 | 1,012 |

*T9 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: reuse marks: agent reference, precision only on small samples; recall not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

A marked document is the later one of at least one relation (the `text_reuse_copy` of the Studies adapter).

| Marked documents | Docs | of all docs | BODY words | of all words |
|---|---|---|---|---|
| across only | 2,153 | 4.57 % | 1,058,071 | 4.37 % |
| within only | 345 | 0.73 % | 149,586 | 0.62 % |
| both | 20 | 0.04 % | 9,271 | 0.04 % |
| all marked | 2,518 | 5.35 % | 1,216,928 | 5.02 % |

*T10 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: reuse marks: agent reference, precision only on small samples; recall not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

The 15 outlets with the largest share of their own words marked. `across` / `within` can overlap (a document with both).

| Outlet | Outlet docs | Marked docs | of docs | marked words | of outlet words | across | within |
|---|---|---|---|---|---|---|---|
| pa_la_prensa | 557 | 114 | 20.5 % | 75,769 | 23.3 % | 23.3 % | 0.0 % |
| ec_la_republica_ec | 139 | 28 | 20.1 % | 12,652 | 20.7 % | 20.7 % | 0.0 % |
| pa_midiario | 507 | 54 | 10.7 % | 33,241 | 19.7 % | 19.7 % | 0.0 % |
| ve_correo_del_caroni | 193 | 34 | 17.6 % | 20,183 | 16.9 % | 16.4 % | 0.8 % |
| ni_despacho_505 | 55 | 11 | 20.0 % | 4,435 | 16.6 % | 16.6 % | 0.0 % |
| do_listin_diario | 1,394 | 202 | 14.5 % | 98,806 | 14.0 % | 13.4 % | 0.9 % |
| pa_diaadia | 125 | 14 | 11.2 % | 6,185 | 13.1 % | 13.1 % | 0.0 % |
| pa_critica | 607 | 63 | 10.4 % | 24,368 | 12.5 % | 12.2 % | 0.5 % |
| ar_la_nacion | 287 | 40 | 13.9 % | 19,760 | 11.5 % | 1.0 % | 10.5 % |
| py_abc_color | 2,140 | 255 | 11.9 % | 96,937 | 10.7 % | 9.9 % | 0.8 % |
| do_diario_libre | 1,602 | 189 | 11.8 % | 79,438 | 10.3 % | 10.1 % | 0.4 % |
| cr_el_observador | 43 | 3 | 7.0 % | 2,776 | 10.1 % | 10.1 % | 0.0 % |
| ve_el_nacional | 1,586 | 137 | 8.6 % | 87,774 | 9.9 % | 9.9 % | 0.0 % |
| pa_metro_libre | 1,127 | 96 | 8.5 % | 41,253 | 9.8 % | 8.2 % | 1.8 % |
| bo_el_deber | 738 | 41 | 5.6 % | 38,471 | 9.4 % | 9.4 % | 0.0 % |

63 of the 82 outlets have at least one marked document.

*T11 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: reuse marks: agent reference, precision only on small samples; recall not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

Per country.

| Country | Marked docs | of docs | marked words | of words |
|---|---|---|---|---|
| ar | 172 | 4.4 % | 70,080 | 2.9 % |
| bo | 47 | 4.5 % | 40,638 | 7.8 % |
| cl | 8 | 0.4 % | 6,032 | 0.5 % |
| co | 12 | 0.6 % | 7,420 | 0.5 % |
| cr | 30 | 3.2 % | 18,105 | 3.9 % |
| cu | 68 | 7.3 % | 33,620 | 4.4 % |
| do | 530 | 10.9 % | 233,731 | 10.4 % |
| ec | 124 | 3.8 % | 58,135 | 3.6 % |
| es | 22 | 0.9 % | 12,139 | 0.7 % |
| gt | 84 | 2.9 % | 56,074 | 3.6 % |
| hn | 177 | 5.3 % | 82,954 | 5.5 % |
| mx | 47 | 2.6 % | 21,094 | 2.3 % |
| ni | 22 | 5.2 % | 11,024 | 3.5 % |
| pa | 363 | 10.9 % | 190,270 | 14.8 % |
| pe | 57 | 2.1 % | 23,379 | 2.2 % |
| pr | 131 | 7.5 % | 66,113 | 8.0 % |
| py | 414 | 8.3 % | 161,417 | 7.4 % |
| sv | 10 | 1.0 % | 3,478 | 0.6 % |
| uy | 6 | 0.8 % | 2,433 | 0.7 % |
| ve | 194 | 7.5 % | 118,792 | 8.6 % |

*T12 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: reuse marks: agent reference, precision only on small samples; recall not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

The outlet pairs with most across-outlet relations (either direction).

| Outlet pair | Relations | of all across-outlet relations |
|---|---|---|
| do_diario_libre / do_listin_diario | 70 | 1.9 % |
| do_diario_libre / py_abc_color | 69 | 1.8 % |
| pa_la_prensa / pa_midiario | 65 | 1.7 % |
| ar_clarin / py_abc_color | 61 | 1.6 % |
| pr_metro_puerto_rico / py_abc_color | 55 | 1.5 % |
| hn_el_heraldo / py_abc_color | 53 | 1.4 % |
| do_diario_libre / pa_metro_libre | 44 | 1.2 % |
| pa_la_prensa / py_abc_color | 43 | 1.1 % |

**Consequences of the options.** Keeping marked documents counts shared text once per publication (it weighs most in pa 14.8 %, do 10.4 % of words). Removing them drops 5.0 % of words unevenly across countries and, in the `contained` case, can drop text that is partly new while keeping the shorter original.

## 5. What was validated: BODY extraction and text types

### What the check was (CPD-0046, CPD-0048; qualification of 2026-11-28)

*The two tables of this subsection: repository records about the qualification pages, not measured on the release (release `coprepan-csd-2026-12-22.001`, manifest `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee`, uses the same extractor and text types). Basis: agent reference. Quotable: yes, with "agent reference" and "2 pages per outlet".*

| Point | Fact |
|---|---|
| Sample | 156 pages: 2 per outlet, 78 outlets, new articles of the holdout acquisition of 2026-11-28; frozen design |
| Reference | **AI-made**: two Claude models annotated each page independently, a third Claude context adjudicated. The record marks it `not_human_gold` |
| Human part | One expert check by the operator: 44 items (20 random clear cases, 14 targeted, 10 excluded segments). 0 material errors in the 20 random cases. The 46 answers took 7.3 minutes; how thoroughly each case was read cannot be shown. 0 of 20 bounds the material error rate at about 14 % (one-sided 95 %) |
| Systems | extractor `article_html/0.4.2`, `text-types/2` (both as in the release), CORE rule `content-quality/4` (the release uses `/5`) |
| Claim | replication on those outlets only; no claim for other newspapers |

| Population | Recall | Precision | Status (CPD-0048) |
|---|---|---|---|
| body | 97.2 % [94.7, 99.8] | 97.0 % [95.8, 98.2] | adopted |
| title | 86.2 % [84.0, 88.5] | 88.1 % [85.9, 90.2] | usable with stated quality |
| subtitle | 84.2 % [81.3, 87.0] | 92.3 % [88.4, 96.2] | usable with stated quality |
| subheading | 31.9 % [8.2, 55.6] | 79.7 % [67.4, 92.0] | not a qualified population |
| caption | 50.2 % [42.7, 57.7] | 79.9 % [72.5, 87.3] | not a qualified population |

Outlet-equal estimates with 95 % intervals (run report 2026-11-28). 3,425 words the reference marked `unsure` (about 4 % of the output) count neither way. Weak page types (very few cases): live tickers recall 59.6 % (4), sports with tables 60.3 % (1), paywall teasers 77.0 % (8), galleries precision 78.3 % (7).

**Not validated:** any outlet outside the 78; subheading and caption as populations; any human annotation of the reference; lemma, tags and parses (no accuracy measured on press text). The extractor source file has changed since the freeze (a later candidate version was added). The records state that `0.4.2` is byte-identical; that was not re-run for this paper.

**Inclusion rule (CORE, `content-quality/5`, CPD-0057):** false accepts 3.3 % on 154 reserve documents (7.9 % under `/4`), AI reference, **no human validation**; about one document in seven of a representative sample stays `UNSURE` and is not admitted; eight outlets had no positive case on the reserve.

**Publication date** (`publication-date/1`): 0 of 60 differences against an AI reader, one day of acquisition, no quarter boundary, no human reference.

### Release outlets outside the check

*T13 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: list and counts: not validated (computed from the release and the qualification record) · aggregate, safe to quote in Studies: yes (no article text or titles)*

Release outlets without any case among the 156 qualification pages: 10 outlets, 1,577 docs, 816,330 words = 3.37 % of 24,220,450.

| Outlet (no page in the qualification) | Country | Docs | BODY words | of all words | of country words |
|---|---|---|---|---|---|
| ec_el_comercio | ec | 369 | 242,920 | 1.00 % | 15.0 % |
| cr_crhoy | cr | 530 | 186,866 | 0.77 % | 40.5 % |
| cr_delfino_cr | cr | 231 | 155,993 | 0.64 % | 33.8 % |
| cr_el_mundo | cr | 139 | 90,705 | 0.37 % | 19.7 % |
| uy_el_telegrafo | uy | 95 | 51,444 | 0.21 % | 14.9 % |
| bo_lostiempos | bo | 125 | 45,110 | 0.19 % | 8.6 % |
| cr_el_observador | cr | 43 | 27,543 | 0.11 % | 6.0 % |
| sv_diario_el_mundo | sv | 26 | 8,514 | 0.04 % | 1.5 % |
| pr_es_noticia | pr | 18 | 6,578 | 0.03 % | 0.8 % |
| mx_noroeste | mx | 1 | 657 | 0.00 % | 0.1 % |

72 of the 82 release outlets are among the 78 checked. Six checked outlets are not in the release: `co_el_nuevo_siglo`, `cr_la_nacion`, `uy_el_observador`, `co_elcolombiano`, `cr_diario_extra`, `uy_el_pais`.

**Consequence of restricting a study to checked outlets:** 3.37 % of words go, but Costa Rica disappears completely and Ecuador loses 15.0 % of its words.

### Outlets with weak results within the check

*T14 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: agent reference, 2 pages per outlet; MEASURED ON THE QUALIFICATION PAGES of 2026-11-28, not on the release (the release columns are release counts) · aggregate, safe to quote in Studies: yes (no article text or titles)*

Outlets whose two qualification pages together fall below 90 % recall or precision (pooled words, descriptive, computed from `per_case` of the result file; precision = included / (included + contamination)). Two pages say little about an outlet.

| Outlet | reference BODY words (2 pages) | recall | precision | in release | of all release words |
|---|---|---|---|---|---|
| ar_perfil | 0 | - | 0.0 % | yes | 0.40 % |
| hn_el_heraldo | 0 | - | 0.0 % | yes | 1.85 % |
| pa_metro_libre | 0 | - | 0.0 % | yes | 1.73 % |
| pr_metro_puerto_rico | 0 | - | 0.0 % | yes | 1.44 % |
| es_el_correo | 1,296 | 31.9 % | 98.1 % | yes | 0.18 % |
| uy_ladiaria | 175 | 42.3 % | 100.0 % | yes | 0.01 % |
| co_el_nuevo_siglo | 533 | 69.6 % | 63.5 % | no | 0.00 % |
| ve_ultimas_noticias | 765 | 100.0 % | 69.5 % | yes | 0.70 % |
| cu_trabajadores | 978 | 75.3 % | 99.5 % | yes | 0.20 % |
| ec_primicias | 419 | 100.0 % | 79.7 % | yes | 2.81 % |
| es_abc | 2,870 | 80.1 % | 99.2 % | yes | 0.42 % |
| cr_la_nacion | 817 | 93.8 % | 84.2 % | no | 0.00 % |
| sv_el_diario_de_hoy | 347 | 100.0 % | 85.3 % | yes | 1.99 % |
| ni_confidencial | 695 | 100.0 % | 87.5 % | yes | 1.01 % |
| pe_diario_uno | 959 | 100.0 % | 88.6 % | yes | 0.32 % |

For the four outlets with 0 reference words, the two pages were index or video pages without article text; the extractor still emitted a few words (run report 2026-11-28). This says nothing about their article pages.

## 6. Known limits of single outlets

### Outlets missing from the release

*Release `coprepan-csd-2026-12-22.001`, manifest `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` (ledger rows from its `decisions` table); reasons from repository records. Basis: processing records, not validated. Quotable: yes.*

| Outlet | Why (measured, or as recorded) |
|---|---|
| `co_el_nuevo_siglo` | scientific hold `SH-2026-12-04-1`: BODY extraction not qualified (341 ledger rows held) |
| `cr_la_nacion` | scientific hold `SH-2026-12-04-2`: paid teasers accepted, BODY precision 84.2 % (1,034 rows held). Neither hold is lifted (CPD-0066, CPD-0067) |
| `uy_el_observador` | 1,083 rows not admitted by CORE, 4 held for the date; mainly paid teasers (table T17) |
| `uy_diario_cambio` | all 48 rows held for the publication date (no date statement, per the source-yield analysis of 2026-12-19) |
| `cr_diario_extra`, `uy_el_pais` | no ledger rows; both on the access-held list of `docs/STATUS.md` (run of 2026-10-09) |
| `co_elcolombiano` | no ledger rows; reason not established here |

### Losses through the access and content rules

*T15 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: CORE rule: agent reference on the reserve, no human validation; per-outlet shares: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

`DONE_NOT_CORE` ledger rows by CORE reason (a row can have several). All ledger rows: 65,720.

| Reason (CORE, not admitted) | Fetches |
|---|---|
| access_unclear | 10,225 |
| too_short | 5,094 |
| paid_teaser | 1,306 |
| not_running_prose | 988 |
| live_coverage | 438 |
| gallery_page | 281 |
| incomplete_against_stated_body | 192 |
| no_body | 190 |
| repetitive | 121 |
| sponsored | 109 |
| paywall_text | 106 |
| index_page | 47 |
| not_editorial_page | 1 |

How this relates to the [access-loss study](../intake/quality/access_losses_2026-12-25.md): its 10,159 `access_unclear` pages are pages whose **verdict** is *unsure* for this reason, held outlets included; the 10,225 here are not-admitted rows **carrying** the reason (9,226 unsure and 999 rejected for another reason too), held rows excluded.

*T16 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: CORE rule: agent reference on the reserve, no human validation; per-outlet shares: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

`access_unclear` (page declares itself not free, no wall visible): the 8 largest.

| Outlet | Fetches with the reason | All ledger rows | share | Member docs | Member BODY words |
|---|---|---|---|---|---|
| co_semana | 2,049 | 2,557 | 80.1 % | 467 | 377,406 |
| ar_la_nacion | 1,774 | 2,144 | 82.7 % | 287 | 171,787 |
| uy_ladiaria | 1,347 | 1,352 | 99.6 % | 3 | 3,633 |
| es_el_correo | 1,050 | 1,193 | 88.0 % | 86 | 43,266 |
| es_eldiario_es | 696 | 1,372 | 50.7 % | 563 | 487,831 |
| es_abc | 681 | 883 | 77.1 % | 159 | 102,737 |
| co_el_espectador | 678 | 1,450 | 46.8 % | 591 | 393,633 |
| ar_perfil | 624 | 776 | 80.4 % | 149 | 96,037 |

`access_unclear` means: the page declares itself not free, but no wall and no shortened text is visible in the stored page. It is neither accepted nor rejected. It is unknown whether an anonymous reader sees the text (CPD-0052 diagnosis, CPD-0067). What remains of such an outlet is the part the publisher declares free or does not declare. That may differ in genre and topic from the rest; this has not been measured.

*T17 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: CORE rule: agent reference on the reserve, no human validation; per-outlet shares: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

`paid_teaser` (rejected as truncated by a paywall): the 8 largest.

| Outlet | Fetches with the reason | All ledger rows | share | Member docs | Member BODY words |
|---|---|---|---|---|---|
| uy_el_observador | 830 | 1,087 | 76.4 % | 0 | 0 |
| es_la_vanguardia | 154 | 2,058 | 7.5 % | 1,522 | 1,029,366 |
| co_el_espectador | 129 | 1,450 | 8.9 % | 591 | 393,633 |
| es_eldiario_es | 105 | 1,372 | 7.7 % | 563 | 487,831 |
| gt_prensa_libre | 30 | 1,737 | 1.7 % | 1,539 | 886,042 |
| es_abc | 19 | 883 | 2.2 % | 159 | 102,737 |
| es_el_mundo | 16 | 420 | 3.8 % | 2 | 441 |
| co_semana | 12 | 2,557 | 0.5 % | 467 | 377,406 |

*T18 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: publication date rule: agent reference (0/60, one day); counts: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

`HELD_PUBLICATION_DATE` (outside the quarter, unknown or contradictory): 442 rows; 8 largest.

| Outlet | Fetches held for the date | share of its ledger rows |
|---|---|---|
| hn_el_heraldo | 187 | 11.0 % |
| uy_diario_cambio | 48 | 100.0 % |
| es_la_vanguardia | 37 | 1.8 % |
| ve_el_nacional | 28 | 1.6 % |
| mx_el_universal | 24 | 1.2 % |
| ar_clarin | 24 | 1.3 % |
| pa_metro_libre | 18 | 1.3 % |
| es_abc | 12 | 1.4 % |

### Other recorded limits

- **Truncation:** paid teasers were the main class of CORE false accepts under `/4` (5 of 8: `cr_la_nacion` ×2, `es_abc`, `ar_el_tribuno`, `uy_el_observador`). `/5` reduces but does not remove false accepts.
- **Dates:** `pa_metro_libre` (all documents) and `cr_crhoy` (88.3 %) give times without offset. `cr_crhoy` members start only on 2026-12-07.
- **Registry:** all 82 release outlets are `registered`, but the full human review (O-11) is `PARTIAL`; most registrations are by rule. Outlet type, group and scope are mostly unknown in the release. The regional-daily flag of CPD-0064 is not implemented.

## 7. Figures of the OD-20 paper, checked

*Release `coprepan-csd-2026-12-22.001`, manifest `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee`. The check compares the paper with counts and repository records; it is not a validation of any value. Quotable: yes.*

**Confirmed against the data:** the text-type table (words, units, documents); 47,091 articles = 47,091 versions; 82 outlets, 20 countries; median largest-outlet share 54 %; Mexico 99.9 %; 2,518 marked documents, 5.0 % of words; 3,770 relations across and 1,012 within outlets; 1,613 dates without offset; 91 % of units are blocks without words; ten outlets outside the check, 3.4 % of running text; the listed dictionary columns have no null; `ustedes`/`vosotros` → `tú` (one `vosotros` → `vosotro`), `vos` → `vo` (capitalised forms differ); two-word lemmas for verbs with pronouns occur (103,016 verb tokens have a space in the lemma, whatever the cause). The dictionary "wording" judgements were not re-checked.

**Wrong, or incomplete in a way that matters:**

| Where in the paper | Problem | What the sources say |
|---|---|---|
| "CO.PRE.PAN has checked them on 78 outlets" | reads like a validation by people | AI-made reference, 2 pages per outlet; human only a 7.3-minute expert check (section 5). Only 72 of the release's 82 outlets are among the 78 |
| "`body` is found with 97 % recall and precision" | number right, meaning not stated | agreement with the AI reference, outlet-equal mean |
| Guideline F: agency texts and reuse "can be left out in a sensitivity analysis" | **unsupported for agency texts** | agency credit is not usable (CPD-0060); only text-match copies can be left out |
| "marked as a copy of an earlier document" | incomplete | in 690 `contained` relations the marked document is the longer one; no recall measured |
| not in the paper | temporal concentration | section 2 |
| not in the paper | the inclusion rule and its losses | CORE `/5` has no human validation; `access_unclear` marks 10,225 fetches that are not admitted (section 6) |
| not in the paper | Costa Rica is entirely outside the extraction check | section 5 |

## Appendix: all release outlets

*A1 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: mixed, per column as in T2, T7, T8-T12, T13, T16; registry column: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

All release outlets. Shares as defined in sections 1-5.

| Outlet | Docs | BODY words | of country | top 7 days | first date | marked words | in qualification | access_unclear (of ledger) | registry |
|---|---|---|---|---|---|---|---|---|---|
| ar_clarin | 1,434 | 870,102 | 36.0 % | 89.4 % | 2026-10-11 | 4.4 % | yes | 1.6 % | registered |
| ar_infobae | 790 | 550,305 | 22.8 % | 37.8 % | 2026-10-06 | 1.1 % | yes | 0.0 % | registered |
| ar_rio_negro | 759 | 434,278 | 18.0 % | 77.8 % | 2026-10-09 | 0.7 % | yes | 0.0 % | registered |
| ar_el_tribuno | 525 | 294,140 | 12.2 % | 54.4 % | 2026-10-08 | 0.9 % | yes | 0.0 % | registered |
| ar_la_nacion | 287 | 171,787 | 7.1 % | 75.6 % | 2026-10-10 | 11.5 % | yes | 82.7 % | registered |
| ar_perfil | 149 | 96,037 | 4.0 % | 86.8 % | 2026-10-09 | 0.0 % | yes | 80.4 % | registered |
| bo_el_deber | 738 | 408,534 | 78.0 % | 59.8 % | 2026-10-08 | 9.4 % | yes | 0.0 % | registered |
| bo_opinion | 189 | 70,080 | 13.4 % | 62.3 % | 2026-10-04 | 0.0 % | yes | 0.0 % | registered |
| bo_lostiempos | 125 | 45,110 | 8.6 % | 90.2 % | 2026-10-08 | 4.8 % | **no** | 0.0 % | registered |
| cl_la_tercera | 1,684 | 1,006,862 | 84.6 % | 54.4 % | 2026-10-08 | 0.3 % | yes | 5.0 % | registered |
| cl_cooperativa | 250 | 95,966 | 8.1 % | 68.4 % | 2026-10-09 | 1.8 % | yes | 0.0 % | registered |
| cl_la_discusion | 171 | 86,749 | 7.3 % | 83.4 % | 2026-11-14 | 1.3 % | yes | 0.0 % | registered |
| co_elpais | 803 | 433,689 | 32.1 % | 61.0 % | 2026-10-07 | 0.0 % | yes | 0.0 % | registered |
| co_el_espectador | 591 | 393,633 | 29.1 % | 62.1 % | 2026-10-09 | 1.0 % | yes | 46.8 % | registered |
| co_semana | 467 | 377,406 | 27.9 % | 60.3 % | 2026-10-09 | 0.9 % | yes | 80.1 % | registered |
| co_diario_del_huila | 191 | 147,121 | 10.9 % | 77.6 % | 2026-11-14 | 0.0 % | yes | 0.0 % | registered |
| cr_crhoy | 530 | 186,866 | 40.5 % | 92.3 % | 2026-12-07 | 4.3 % | **no** | 0.0 % | registered |
| cr_delfino_cr | 231 | 155,993 | 33.8 % | 84.5 % | 2026-11-27 | 2.2 % | **no** | 0.0 % | registered |
| cr_el_mundo | 139 | 90,705 | 19.7 % | 96.4 % | 2026-11-11 | 4.2 % | **no** | 0.0 % | registered |
| cr_el_observador | 43 | 27,543 | 6.0 % | 100.0 % | 2026-12-17 | 10.1 % | **no** | 0.0 % | registered |
| cu_havanatimes | 362 | 367,977 | 48.4 % | 16.4 % | 2026-10-02 | 5.9 % | yes | 0.0 % | registered |
| cu_14ymedio | 509 | 343,913 | 45.3 % | 27.8 % | 2026-10-01 | 3.5 % | yes | 0.0 % | registered |
| cu_trabajadores | 60 | 48,039 | 6.3 % | 91.5 % | 2026-11-13 | 0.0 % | yes | 0.0 % | registered |
| do_diario_libre | 1,602 | 770,837 | 34.2 % | 59.3 % | 2026-10-06 | 10.3 % | yes | 0.0 % | registered |
| do_listin_diario | 1,394 | 704,184 | 31.3 % | 48.0 % | 2026-10-06 | 14.0 % | yes | 0.0 % | registered |
| do_hoy | 962 | 425,021 | 18.9 % | 56.3 % | 2026-10-05 | 6.4 % | yes | 0.0 % | registered |
| do_el_nacional | 883 | 351,673 | 15.6 % | 57.3 % | 2026-10-07 | 8.0 % | yes | 0.0 % | registered |
| ec_primicias | 1,317 | 681,420 | 42.1 % | 41.0 % | 2026-10-05 | 1.7 % | yes | 0.0 % | registered |
| ec_el_universo | 1,232 | 552,795 | 34.1 % | 56.7 % | 2026-10-01 | 5.2 % | yes | 0.0 % | registered |
| ec_el_comercio | 369 | 242,920 | 15.0 % | 91.7 % | 2026-11-10 | 0.0 % | **no** | 0.0 % | registered |
| ec_el_mercurio | 207 | 81,033 | 5.0 % | 80.7 % | 2026-11-14 | 6.5 % | yes | 0.0 % | registered |
| ec_la_republica_ec | 139 | 61,108 | 3.8 % | 69.3 % | 2026-11-14 | 20.7 % | yes | 0.0 % | registered |
| es_la_vanguardia | 1,522 | 1,029,366 | 61.9 % | 52.8 % | 2026-10-01 | 0.9 % | yes | 12.1 % | registered |
| es_eldiario_es | 563 | 487,831 | 29.3 % | 45.6 % | 2026-10-06 | 0.0 % | yes | 50.7 % | registered |
| es_abc | 159 | 102,737 | 6.2 % | 67.6 % | 2026-10-09 | 3.2 % | yes | 77.1 % | registered |
| es_el_correo | 86 | 43,266 | 2.6 % | 53.6 % | 2026-10-04 | 0.0 % | yes | 88.0 % | registered |
| es_el_mundo | 2 | 441 | 0.0 % | 100.0 % | 2026-12-11 | 0.0 % | yes | 95.7 % | registered |
| gt_prensa_libre | 1,539 | 886,042 | 56.7 % | 34.5 % | 2026-10-06 | 4.7 % | yes | 5.4 % | registered |
| gt_elsiglo | 330 | 275,753 | 17.6 % | 15.1 % | 2026-10-01 | 0.9 % | yes | 0.0 % | registered |
| gt_lahora | 366 | 181,107 | 11.6 % | 79.0 % | 2026-10-09 | 4.0 % | yes | 0.0 % | registered |
| gt_publinews | 436 | 146,849 | 9.4 % | 51.0 % | 2026-10-07 | 1.1 % | yes | 0.0 % | registered |
| gt_emisoras_unidas | 192 | 74,290 | 4.7 % | 51.3 % | 2026-11-13 | 3.7 % | yes | 0.0 % | registered |
| hn_hondudiario | 2,350 | 941,398 | 62.4 % | 15.4 % | 2026-10-01 | 4.5 % | yes | 0.0 % | registered |
| hn_el_heraldo | 946 | 448,217 | 29.7 % | 51.8 % | 2026-11-12 | 8.9 % | yes | 1.8 % | registered |
| hn_contracorriente | 35 | 89,823 | 6.0 % | 58.7 % | 2026-11-04 | 0.0 % | yes | 0.0 % | registered |
| hn_radio_progreso | 32 | 21,401 | 1.4 % | 62.2 % | 2026-11-11 | 1.8 % | yes | 0.0 % | registered |
| hn_criterio | 8 | 7,358 | 0.5 % | 100.0 % | 2026-12-07 | 0.0 % | yes | 0.0 % | registered |
| mx_el_universal | 1,837 | 919,274 | 99.9 % | 69.2 % | 2026-10-03 | 2.3 % | yes | 0.1 % | registered |
| mx_noroeste | 1 | 657 | 0.1 % | 100.0 % | 2026-12-17 | 0.0 % | **no** | 90.5 % | registered |
| ni_confidencial | 271 | 245,114 | 78.7 % | 23.6 % | 2026-10-02 | 2.3 % | yes | 0.0 % | registered |
| ni_nicaragua_investiga | 94 | 39,555 | 12.7 % | 67.3 % | 2026-11-12 | 2.1 % | yes | 0.0 % | registered |
| ni_despacho_505 | 55 | 26,689 | 8.6 % | 100.0 % | 2026-11-13 | 16.6 % | yes | 0.0 % | registered |
| pa_metro_libre | 1,127 | 419,516 | 32.5 % | 48.4 % | 2026-10-07 | 9.8 % | yes | 0.0 % | registered |
| pa_la_prensa | 557 | 325,795 | 25.3 % | 48.7 % | 2026-11-11 | 23.3 % | yes | 23.0 % | registered |
| pa_critica | 607 | 194,906 | 15.1 % | 53.3 % | 2026-10-08 | 12.5 % | yes | 0.0 % | registered |
| pa_midiario | 507 | 168,429 | 13.1 % | 44.6 % | 2026-10-07 | 19.7 % | yes | 0.2 % | registered |
| pa_el_siglo | 412 | 133,679 | 10.4 % | 52.5 % | 2026-11-12 | 7.1 % | yes | 0.0 % | registered |
| pa_diaadia | 125 | 47,270 | 3.7 % | 67.4 % | 2026-11-14 | 13.1 % | yes | 0.0 % | registered |
| pe_diariocorreo | 1,652 | 556,804 | 51.6 % | 43.7 % | 2026-10-06 | 1.5 % | yes | 0.0 % | registered |
| pe_elperuano | 571 | 266,949 | 24.7 % | 53.6 % | 2026-10-01 | 4.7 % | yes | 0.0 % | registered |
| pe_el_buho | 191 | 107,212 | 9.9 % | 66.8 % | 2026-11-13 | 1.0 % | yes | 0.0 % | registered |
| pe_diario_uno | 186 | 77,681 | 7.2 % | 75.9 % | 2026-11-14 | 1.7 % | yes | 0.0 % | registered |
| pe_la_republica | 74 | 49,252 | 4.6 % | 49.3 % | 2026-11-09 | 0.0 % | yes | 0.0 % | registered |
| pe_diario_los_andes | 58 | 21,276 | 2.0 % | 88.2 % | 2026-11-13 | 0.0 % | yes | 0.0 % | registered |
| pr_el_nuevo_dia | 747 | 412,707 | 49.8 % | 49.3 % | 2026-10-28 | 7.9 % | yes | 0.0 % | registered |
| pr_metro_puerto_rico | 870 | 348,911 | 42.1 % | 45.2 % | 2026-10-07 | 9.2 % | yes | 0.0 % | registered |
| pr_noticel | 113 | 60,297 | 7.3 % | 58.9 % | 2026-11-12 | 2.1 % | yes | 0.0 % | registered |
| pr_es_noticia | 18 | 6,578 | 0.8 % | 100.0 % | 2026-12-19 | 0.0 % | **no** | 0.0 % | registered |
| py_abc_color | 2,140 | 908,254 | 41.5 % | 85.8 % | 2026-10-08 | 10.7 % | yes | 0.0 % | registered |
| py_la_nacion | 1,551 | 661,035 | 30.2 % | 52.9 % | 2026-10-09 | 6.3 % | yes | 0.0 % | registered |
| py_ultima_hora | 1,295 | 619,511 | 28.3 % | 48.1 % | 2026-11-11 | 3.7 % | yes | 0.0 % | registered |
| py_noticias_cde | 5 | 1,873 | 0.1 % | 100.0 % | 2026-12-11 | 0.0 % | yes | 0.0 % | registered |
| sv_el_diario_de_hoy | 886 | 481,302 | 84.3 % | 37.5 % | 2026-10-06 | 0.7 % | yes | 0.0 % | registered |
| sv_diario_co_latino | 119 | 81,194 | 14.2 % | 73.2 % | 2026-11-14 | 0.3 % | yes | 0.0 % | registered |
| sv_diario_el_mundo | 26 | 8,514 | 1.5 % | 100.0 % | 2026-12-18 | 0.0 % | **no** | 0.0 % | registered |
| uy_montevideo_portal | 622 | 289,180 | 84.0 % | 61.7 % | 2026-10-09 | 0.8 % | yes | 0.0 % | registered |
| uy_el_telegrafo | 95 | 51,444 | 14.9 % | 100.0 % | 2026-10-30 | 0.0 % | **no** | 20.2 % | registered |
| uy_ladiaria | 3 | 3,633 | 1.1 % | 100.0 % | 2026-11-12 | 0.0 % | yes | 99.6 % | registered |
| ve_el_nacional | 1,586 | 882,409 | 64.1 % | 34.7 % | 2026-10-07 | 9.9 % | yes | 0.4 % | registered |
| ve_eldiario | 331 | 206,110 | 15.0 % | 45.5 % | 2026-10-07 | 3.6 % | yes | 0.0 % | registered |
| ve_ultimas_noticias | 468 | 168,594 | 12.3 % | 82.1 % | 2026-10-09 | 2.0 % | yes | 0.0 % | registered |
| ve_correo_del_caroni | 193 | 119,141 | 8.7 % | 76.5 % | 2026-11-14 | 16.9 % | yes | 0.0 % | registered |

### Text types (recomputed)

*C1 · release `coprepan-csd-2026-12-22.001` · manifest sha256 `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` · validated against: text types: agent reference (title and subtitle with stated quality; subheading and caption not qualified); word counts: not validated · aggregate, safe to quote in Studies: yes (no article text or titles)*

Recomputed from `units`.

| Text type | Words (`tokens_words`) | Units | Documents |
|---|---|---|---|
| body | 24,220,450 | 607,878 | 47,091 |
| subtitle | 904,658 | 32,540 | 32,217 |
| title | 646,045 | 46,637 | 46,637 |
| caption | 598,402 | 31,578 | 18,533 |
| subheading | 383,199 | 54,863 | 21,359 |
