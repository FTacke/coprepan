# CPD-0076 — Population decisions, codebook/4, `content-quality/11` adopted, and a targeted reprocessing

| Field | Value |
|---|---|
| Date | 2026-12-26 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Decided by | the operator (the population decisions, order of 2026-12-25, late evening, point B); which rules passed is the result of the frozen design, applied by the agent |
| Kind | policy (CORE definition) · change decision (targeted reprocessing) |
| Scope | the CORE rule set for new processing; the named documents of the change below |
| Builds on / amends / supersedes | supersedes `content-quality/9` (CPD-0073) as the adopted rule; `gold-body-codebook/4` follows `/3` (CPD-0057) for references made after 2026-12-26 |
| Does not change | any preserved byte, pack or fetch record; any earlier ledger row; any frozen release; the 150-word threshold; extractors; acquisition policy; access holds |
| Evidence | [result](../intake/validation/CQ10_RESULT_2026-12-26.md), [design](../intake/validation/CQ10_DESIGN_2026-12-26.md), [judgments](../intake/validation/CQ10_REVIEW_2026-12-26.json) |

## Context

The operator's order, verbatim:

> - Die bestehende 150-Wort-Schwelle bleibt vorerst bestehen. Untersuche vollständig vorliegende kürzere redaktionelle Artikel
>   gezielt als möglichen späteren Anpassungskandidaten.
> - Advertorials, Sponsored Content und unmittelbar übernommene Firmenmitteilungen gehören nicht in CORE.
> - Leserbriefe separat klassifizieren und nicht als redaktionelle Pressesprache zählen.
> - Archiv-Nachdrucke gesondert kennzeichnen und zeitliche Verzerrungen vermeiden.
> - Redaktionelle Wirtschaftsberichterstattung bleibt unabhängig vom Namen der Rubrik zulässig. Werbung und kommerzielle
>   Servicetexte ausschließen.
>
> Prüfe diese Festlegungen gegen bestehende Verträge und qualifiziere erforderliche Regeländerungen. Keine pauschalen Ausschlüsse
> allein aufgrund unzuverlässiger Metadaten.

## Decision

1. **[`gold-body-codebook/4`](../intake/validation/GOLD_CODEBOOK_4.md)** states these decisions for references made from now on.
2. **`content-quality/11`** is the CORE rule set: `/9` plus the rules that passed (reader contributions, company sections, shopping
   sections, Semana's support line, the archive mark). `/10`, the same with two paid labels of `/9` switched off, was in force for a few
   minutes and wrote 379 rows; it stays registered so that those rows keep their meaning.
3. **Every rule is bound to one publisher and to what that publisher says about the page.** Five candidate rules failed and are off, and
   so did the branded mark of La Vanguardia (amendment 1). The paid labels of `/9` stay on: the design would have switched two off, which
   readmitted mostly paid pages ([result](../intake/validation/CQ10_RESULT_2026-12-26.md)). Where the order's points conflict, advertorials
   stay out, at the cost of some editorial articles under those two labels.
4. **Archive material keeps its CORE verdict and is marked.** A release carries the list of marked documents; analyses over time leave
   them out.
5. **Reader contributions are classified** by the reason `reader_contribution` in the ledger and are not part of the press corpus. A
   release lists those it removed.
6. **Change decision (AGENTS §11):** the fetches whose dry run under `/10` changes membership are reprocessed by name, from preserved
   bytes, with local processing only. No other document is touched.

## Consequences

* Release counts change; the earlier releases stay as they are.
* Documents processed under earlier rule sets keep their rows; the ledger is append-only.
* Going back means setting `adoption.CORE` to `content-quality/9` and naming the documents again.

## Alternatives considered

* **Exclude by metadata fields or title words across all publishers:** rejected; unreliable, and the order forbids blanket exclusions.
* **Remove archive material from CORE:** rejected; the order says to mark it, and a mark keeps the text available for other questions.
* **Repair the five failed rules and test again on the same sample:** rejected by the frozen design.

## Not decided here

A lower word threshold; detection of releases and advertorials that carry no mark; a human review of any of these rules (open task).
