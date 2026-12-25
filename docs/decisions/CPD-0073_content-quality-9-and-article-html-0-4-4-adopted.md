# CPD-0073 — `content-quality/9` adopted, `article_html/0.4.4` for El Espectador, and a targeted reprocessing

| Field | Value |
|---|---|
| Date | 2026-12-25 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Decided by | the operator, in the order of 2026-12-25 (evening), quoted below; which rule families passed is the result of the frozen design, applied by the agent |
| Kind | policy (CORE definition) · change decision (targeted reprocessing) |
| Scope | the CORE rule set for new processing; the extractor of `co_el_espectador`; the named documents of the change below |
| Builds on / amends / supersedes | supersedes `content-quality/5` (CPD-0057) as the adopted rule; amends CPD-0048 for one outlet; builds on CPD-0058 (access of one host), CPD-0067; uses the mechanism of the version-activation runbook |
| Does not change | any preserved byte, pack or fetch record; any earlier ledger row; release `coprepan-csd-2026-12-22.001` and every earlier release; the 150-word threshold; acquisition policy (disabled); access holds |
| Run report | [`docs/agent-runs/2026-12-25_coprepan-qualification-activation-and-press-limitations.md`](../agent-runs/2026-12-25_coprepan-qualification-activation-and-press-limitations.md) |
| Evidence | [result](../intake/validation/CQ9_RESULT_2026-12-25.md), [design](../intake/validation/CQ9_QUALIFICATION_DESIGN_2026-12-25.md), [judgments](../intake/validation/CQ9_REVIEW_2026-12-25.json), [live observation](../intake/validation/CQ9_LIVE_RESULT_2026-12-25.json) |

## Context

The operator's order of 2026-12-25, in its points on this matter, verbatim:

> 1. OD20 und die im Audit empfohlenen methodischen Festlegungen für Presse-Studies werden grundsätzlich freigegeben.
> Harmonisiere die verbindlichen Verträge mit Studies. Dokumentiere verbleibende wissenschaftliche Validierungslücken
> ausdrücklich.
>
> 2. Qualifiziere die vorbereiteten Verbesserungen content-quality/8 und article_html/0.4.4 unabhängig und anhand geeigneter
> realer Stichproben.
>
> 3. Eine gezielte Live-Untersuchung problematischer Verlage ist autorisiert, insbesondere Semana, La Nación und Perfil.
> Bestehende Akquisitions- und Zugriffsregeln bleiben verbindlich. Keine Umgehung von Zugangsbeschränkungen.
>
> 4. Bei erfolgreicher Qualifikation darfst du die Verbesserungen aktivieren. Eine gezielte erneute Verarbeitung betroffener
> Artikel ist autorisiert, soweit sie mit vorhandenen Daten und ohne kostenpflichtige externe Modellverarbeitung möglich ist.
> Kein pauschales Reprocessing des Gesamtbestands.

A quality screen of release `coprepan-csd-2026-12-22.001` found more than the two candidates covered: accepted paid content,
service pages and three false exclusions of `/5`. They were composed into one candidate, `content-quality/9`, and judged by
family.

## Decision

1. **`content-quality/9` is the adopted CORE rule set** (`coprepan.content_quality_9`): `/5`, the two brand sections of `/8`,
   the paid sections and paid labels, notices and service pages that passed, the three corrected false exclusions, and for
   **`www.semana.com` alone** a "not free" declaration with no shown wall no longer holds a page back.
2. **`article_html/0.4.4` is the adopted extractor of `co_el_espectador`.** Every other outlet stays on `article_html/0.4.2`.
3. **Not adopted:** the hidden-element rule of `/8` (it accepted undeclared advertorials and listings on El Observador); the
   access relaxation for `www.perfil.com` (a registration wall at the 15th load) and `www.lanacion.com.ar` (content failed
   twice; a subscription wall at the 13th load); El Espectador's content type "Comercial" (half of the judged pages were not
   paid). `content-quality/8` as a rule set of its own is therefore not adopted.
4. **OD-20.** The methodological stipulations for press studies are approved in principle. Their binding text is a matter of
   the Studies repository (`PHS-D032`, `docs/methodology/PRESS_STUDIES.md` there); in CO.PRE.PAN they change no code and no
   data. The limitations of the existing release are stated in its supplement.

## Change decision (targeted reprocessing)

| Field | Value |
|---|---|
| Affected stages and cohort | CORE decision, and for `co_el_espectador` BODY and annotation; the fetches named by a dry run as differing from their standing ledger row, not the stock |
| Change class | rule correction; extractor correction for one outlet |
| Cause | free articles held back (Semana), paid and service pages accepted, false exclusions, missing opening paragraphs |
| Analytic consequence without reprocessing | the working corpus would mix two definitions by date of processing, keep known paid content and miss opening paragraphs |
| Cost | local processing and annotation on this workstation; no paid or external processing |
| Invalidated artefacts | none preserved: the earlier rows, layers and states stay and are superseded by later rows |
| Reusable artefacts | all packs, fetch records, extraction rules and every unaffected document |
| Bridge validation | dry run before, rows counted after, one CSD increment, membership difference against the dry run, `verify` of the new state |
| Operator approval | the order of 2026-12-25, point 4 |

## Effect

Dry run of 2026-12-25 over 5,835 candidate fetches (every fetch whose page-level verdict or BODY the candidate had changed): 2,621
differ in what belongs to the corpus and are the cohort of the reprocessing: **1,949 join** (1,894 of `co_semana`), **652
leave** (254 of `ar_clarin`, 94 of `mx_el_universal`) and **20 stay with a longer BODY** (`co_el_espectador`). Fetches whose
verdict changes without any effect on membership are not reprocessed; their ledger rows keep the earlier verdict. In release
`coprepan-csd-2026-12-22.001`, 651 documents (410,045 counted words) would now be rejected and 20 have a longer BODY. The
counts of the real run are in the [run report](../agent-runs/2026-12-25_coprepan-qualification-activation-and-press-limitations.md).

## Validation debt

- **No human judged anything.** The reviewers are AI agents; the access check is an observation of one day and one browser.
- The rules were derived from the pages they were then sampled from (except the access rule's documents).
- Missed paid content is not estimated: the review measured what the rules exclude and include, not what they overlook.
- Semana: zero walls in 30 loads bounds the share of withheld documents at about 9.5 %; it is no proof that Semana never meters.

## Alternatives considered

- **Adopt `content-quality/8` unchanged.** Its hidden-element rule failed the review.
- **Adopt the whole candidate and list its errors.** A family that fails its criterion is dropped, not tolerated (design).
- **Count a registration or metered wall as free reading** (codebook §4.6 allows an article that is readable in full within a
  free quota). The stored page does not show which side of a quota a reader is on, and the criterion fixed for the access
  rule is a sequence without any wall. Changing it is the operator's decision, not an outcome of this run.
- **Reprocess everything.** Not authorised and not needed.

## Not decided here

Perfil, La Nación AR and every other host whose declaration alone holds pages back; El Observador's undeclared advertorials;
the 150-word threshold; archive reprints; reader letters, company releases and commerce sections; defects of opening
paragraphs on outlets other than El Espectador; any new release.
