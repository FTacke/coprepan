# CPD-0096 — The lemma of a word the lemmatiser empties

| Field | Value |
|---|---|
| Date | 2027-01-01 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged; every export of the analysis contract (CSD states and releases) from then on |
| Decided by | the project lead ordered the repair on 01.01.2027 ("no scientifically unfounded substitute lemmas"); the rule is the implementing session's, within that order |
| Kind | export rule |
| Scope | `analysis_export.lemma_of`, `csd.press_incremental`, `csd.idle` |
| Does not change | the instrument, its pins and fingerprints; any stored annotation; any sealed state or frozen release; the contract (`lemma` stays never empty); the shared annotation bundle; CO.RA.PAN |
| Evidence | `tests/test_csd_linguistic_layers.py` (synthetic); read-only look at the two refused documents; the model's rule tables |

## Context

Two press documents were left out of every state and of release 2 onwards as `analysis_contract_violation`: one token each with
`lemma = ""`. Both tokens are a lone `s`: a typing error for *se* (`py_abc_color`, tagged `PRON`) and the symbol of the second after
a time (`cl_la_tercera`, tagged `NOUN`, plural). The cause is in spaCy 3.8.15's Spanish rule lemmatiser: a suffix rule that deletes
the ending (here the plural `-s`) applied to a word that *is* the ending yields the empty string, and the empty string is kept as a
candidate. The model's rule tables allow the same for other words that equal a deleted ending (`es`, `as`, `os`, `é`, `á`, `a`,
`ía`, …). The exclusion is therefore not two accidents: any document containing such a token would be dropped.

## Decision

Where the instrument's lemma is the empty string, the exported lemma is the **lower-cased form** (`lemma-of-unreduced-form/1`).
This is what the same lemmatiser returns for a noun no rule reduces (`lemmatize_noun`, `return [word]`).

- It asserts nothing about what the word should have been: the typing error stays `s`, it does not become `se`.
- It acts only where the instrument gave nothing. Every other lemma, and the output for every document accepted before, is unchanged.
- The stored annotation keeps the empty string. The rule is applied when rows are exported.
- The incremental intake reads again what it had refused for this finding; any other refusal stays. Release 2, 3 and sealed states
  keep their content.

## Alternatives considered

- **Keep the exclusion.** Honest, but loses whole documents for one token and repeats with every such token.
- **A declared "no lemma" state.** Would need a change of the joint contract (`lemma` is a plain field there); not this decision. The
  Morphology session of Studies, asked on 01.01., found no rule for the case in the shared contract and advised against using the
  word form. That advice is recorded; the rule above is kept because it repeats the instrument's own behaviour and invents no analysis.
- **Change the annotation.** Would change every fingerprint and require re-annotating the stock.

## Not decided here

Whether the contract should be able to state that a token has no lemma; lemma conventions and their validation on press text.

## Validation debt

- The value is not validated linguistically; `lemma` is `NOT_VALIDATED` on press text as a whole.
- A user of the data cannot tell such a lemma from another one. How many tokens are concerned can be counted in the stored
  annotations.
- Proven on synthetic data; on the two real documents only once the next working state is built.
