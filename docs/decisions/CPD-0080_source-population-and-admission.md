# CPD-0080 — Source population and admission

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Status | `ACTIVE` |
| Implementation | in progress on the branch `sci/source-qualification-2027q1` |
| Decided by | the operator, in the supplement "Wissenschaftliche Freigabe und Erweiterung des Quellenportfolios" of 2026-12-27, sections 1 to 4 |
| Kind | policy (source population) · scope statement · conditional change authorisation |
| Scope | which Spanish-language news sources belong to the corpus, and which properties of an outlet are recorded |
| Builds on / amends / supersedes | builds on CPD-0019, CPD-0064 and CPD-0075; **amends CPD-0064 point 4** (the scope clarification it reserved is now given); answers the decision paper of 2026-12-27 |
| Does not change | any hold, access protection or rights reservation; any request budget, plan or authorisation; the 150-word threshold; any sealed release; the separation of qualification, admission and collection |
| Evidence | [decision paper](../corpus_supply/DECISION_PAPER_SPECIAL_POPULATIONS_2026-12-27.md) |

## Context

The reconciliation of the external deep discovery left a large group of candidates waiting for population questions: exile and state
media, business and university titles, weeklies, investigative and regional newsrooms, news agencies, and Chiapas Paralelo.

## Decision

The aim is a broad collection of professionally edited journalistic own production in Spanish with a national anchoring.

1. **Exile media are admitted** and belong to the country whose journalistic tradition they continue and whose public they address.
   Exile status is recorded. This expressly includes Nicaragua, El Salvador and Cuba.
2. **State and state-aligned media are admitted** where there is professional journalistic own production. Institutional affiliation
   and editorial control are recorded traceably.
3. **Business newspapers** are admitted as ordinary sources; their thematic profile is documented.
4. **University-published newspapers** are admitted as ordinary sources where they are professional journalistic offers.
5. **Weekly newspapers and news magazines** are admitted; their publication rhythm is recorded.
6. **Investigative and regional media** are admitted as ordinary sources, also with a low text volume.
7. **News agencies are not collected as sources of their own for now**, mainly because their texts are published many times over.
8. **Chiapas Paralelo is admitted under CPD-0064** where suitable editorial own production is proven. The declared admission condition
   is made technically effective and traceable.
9. **Political orientation, ownership, thematic specialisation and publication frequency are metadata.** None of them is a reason for
   exclusion by itself. Low text volume alone is no reason for exclusion.
10. **No minimum volumes and no concentration ceilings are introduced.** A broad source base is to allow scientifically reasoned
    samples and subpopulations later.

### Metadata

Exile status, institutional control, media type and thematic profile are recorded for outlets, using existing fields where they fit.
A property that is unknown or not sufficiently documented is stated as unknown. The properties are to become available to research
queries in CSD and Studies; interface changes are coordinated with the responsible sessions.

### Qualification

This admission is scientific. It replaces neither the technical qualification of an outlet nor the check of an article. Qualification
may be staggered by scientific value, expected yield and effort; Mexico and Nicaragua have priority. No publisher contact, no
registration, no circumvention. Additional request budgets and the regular 2027-Q1 collection need their own authorisation.

### El Observador (UY)

The development and qualification of a publisher-bound extraction and quality rule is approved: hidden HTML elements no longer count as
a shown paywall; `PubliNota` and other demonstrably advertising content are excluded; pure service lists without sufficient
journalistic running text are excluded; real paywalls and articles whose public access is not clear stay excluded. Preserved bytes are
used; the rule is versioned, validated on an independent sample and its effect quantified. **After a successful qualification and the
existing scientific gates** the rule may be activated and the affected preserved documents reprocessed by name (`AGENTS.md` §11).
Sealed releases stay unchanged.

## Consequences

- Candidates held back only for one of the profiles above return to the qualification plan.
- A new outlet profile carries the metadata; values are assigned with evidence, never from a name or an assumption.
- News agencies are kept out of plans and registrations as collection sources.
- The rule changes are integrated only after the intake `in10` is finalized.

## Alternatives considered

- **A separate stratum or a later round for exile, state, investigative or low-volume outlets** (the recommendations of the decision
  paper in part): not taken; they are ordinary sources with recorded properties.
- **Collect news agencies with duplicate detection:** not taken for now.

## Not decided here

- The admission of any single outlet, which follows its technical qualification.
- The 2027-Q1 collection and any request budget beyond the existing ones.
- Whether and when news agencies are added.
