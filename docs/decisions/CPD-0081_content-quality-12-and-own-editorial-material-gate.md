# CPD-0081 — `content-quality/12` for El Observador, the own-editorial-material gate, and a targeted reprocessing

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Implementation | `content-quality/12` adopted on the branch after the CQ12 review passed ([result](../intake/validation/CQ12_RESULT_2026-12-27.md)); the gate and the rule take effect with the merge; the reprocessing has not run |
| Decided by | the operator (CPD-0080: El Observador rule approved, activation after qualification; point 8, the admission condition made effective); the form of both is the agent's |
| Kind | policy (CORE definition) · conditional change authorisation (targeted reprocessing) |
| Scope | the CORE rule set for new processing; outlets whose registry profile names an admission condition; the named documents of the change below |
| Builds on / amends / supersedes | builds on CPD-0064, CPD-0076, CPD-0080; on adoption supersedes `content-quality/11` as the adopted rule |
| Does not change | any preserved byte, pack or fetch record; any earlier ledger row; any sealed release; the 150-word threshold; extractors; acquisition policy; access holds |
| Evidence | [diagnosis](../intake/quality/el_observador_diagnosis_2026-12-27.md), [design](../intake/validation/CQ12_DESIGN_2026-12-27.md), [plan](../intake/validation/CQ12_QUALIFICATION_PLAN_2026-12-27.json) |

## Context

CPD-0080 approves a publisher-bound rule for El Observador and requires that the admission condition of Chiapas Paralelo
(`own_editorial_material_only`, so far only declared) is made effective and traceable.

## Decision

### 1. `content-quality/12` (in force only after the CQ12 review passes)

`/11`, and for `www.elobservador.com.uy` only:

- a wall prompt inside a subtree the markup hides is not a shown wall;
- admission needs positive evidence of public access (declared free, no "not free" or "protected" mark); otherwise `UNSURE`;
- `PubliNota` and the Brand Studio section are `sponsored`;
- a page whose text blocks are at least 0.4 list items and whose paragraphs hold fewer than 300 words is `service_page`.

No rule reads title words. The extractor is unchanged.

### 2. Own-editorial-material gate (`own-editorial-material/1`)

For every outlet whose registry profile has `admission_condition: own_editorial_material_only`, under **every** rule set:

- a document enters CORE only with a recorded verdict `own_editorial` for that document and that BODY (by hash);
- without one it is held, `own_authorship_unproven`; with a `not_own_editorial` verdict, or in a section the publisher marks as
  opinion or guest writing, it is excluded, `not_own_editorial_material`. A publisher mark overrides any verdict;
- verdicts are recorded in `config/validation/own_material_verdicts.json` (who, when, evidence) by
  `scripts/record_own_material_verdict.py`; a later verdict supersedes an earlier one, none is removed;
- the gate applies in processing, targeted reprocessing, export, the CSD increment and the scientific stock.

**Why nothing is admitted automatically:** the six preserved Chiapas Paralelo pages give a byline link, category classes and an
address section, and a literary story is filed under the news section with a byline. None of these proves own editorial authorship.

### 3. Change decision (AGENTS §11), effective with the adoption of `/12`

The El Observador documents whose decision differs between `/11` and `/12` are reprocessed by name from preserved bytes, with local
processing only. No other document is touched. The list is derived by `scripts/cq12_qualification.py` (`decide`, then `list`).
Dry run of 2026-12-27: 903 documents differ, 91 of them join the dataset, none leaves it.

## Consequences

- Chiapas Paralelo contributes nothing until verdicts are recorded.
- Going back means setting `adoption.CORE` to `content-quality/11` and naming the documents again; the gate is not tied to it.

## Alternatives considered

- **Exclude service pages by title words:** rejected; blanket title rules are unreliable.
- **Admit a Chiapas page on its byline:** rejected; a byline also stands on literary and guest texts.

## Not decided here

Who reviews the Chiapas documents and in what rhythm; automatic evidence of own authorship for any publisher; a lower word
threshold; a human review of these rules (open task).
