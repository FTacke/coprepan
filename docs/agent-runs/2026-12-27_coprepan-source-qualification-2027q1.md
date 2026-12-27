# 2026-12-27 — CO.PRE.PAN: source qualification, portfolio diversification, preparation of 2027-Q1 (Session D)

```text
Status:              IN_PROGRESS
run_started_at:      2026-12-27T12:20:00+01:00 (order received, about)
timezone:            Europe/Berlin
Kind:                offline portfolio integration + diagnosis + planning; live qualification still to come
EXTERNAL_API_USAGE = NONE. No publisher request, no registration, no switch changed by this run.
```

Order: the operator's brief of 2026-12-27, "Quellenqualifikation, Portfoliodiversifizierung und Vorbereitung der Erhebung 2027-Q1",
with a deep-discovery delivery of five files.

## 1. Result so far

**No additional medium has become collectable yet.** The research is integrated and reconciled; the live qualification has not
started. Newly registered sources: 0. Newly qualified sources: 0.

**Why the live part waits:** wave `in10-20261227-72h` runs until 2026-12-30 11:44. A qualification run arms the acquisition switch by
a commit on `main` and needs the switch disabled before it; either would stop the running wave. No gate was changed to get around
this. Live qualification follows after `in10` is finalised.

## 2. Start state

- `main` = `origin/main` (`afbff72`), clean; wave `in10` running from the primary checkout, which this run does not touch.
- Work in its own worktree, branch `sci/source-qualification-2027q1`.
- Portfolio before: version `2026-12-19.1`. It was stale: outlets registered since showed as unregistered, and some held outlets
  were still listed as live candidates.

## 3. Reconciliation of the 160 delivered entries (measured by the builder)

| status | mx | cl | uy | ni | sv | bo | cr | total |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| already collected | 1 | 3 | 2 | 2 | 3 | 2 | 3 | 16 |
| qualified, not admitted | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| registered, technical problem | 1 | 1 | 2 | 0 | 0 | 1 | 0 | 5 |
| known, not qualified | 3 | 2 | 2 | 0 | 1 | 5 | 1 | 14 |
| new | 19 | 10 | 11 | 0 | 3 | 8 | 9 | 60 |
| held or excluded | 7 | 1 | 4 | 5 | 1 | 4 | 6 | 28 |
| operator decision first | 7 | 4 | 0 | 12 | 10 | 2 | 1 | 36 |
| all | 39 | 21 | 21 | 19 | 18 | 22 | 20 | 160 |

"Already collected" means in the `in9b` or `in10` plan, not a measured yield. Portfolio version `2026-12-27.1`; the earlier versions
are kept. All identity, ownership, route and access statements of the delivery are unverified.

Where the delivery and the repository differ: wave A was not merely prepared but authorised and running; CPD-0064 already permits
admitting Chiapas Paralelo on proven own material; none of the 269 route rows is a route the repository did not already carry (new
leads come from the listing, archive and RSS-documentation columns).

## 4. Shortlist for the live qualification (nothing requested yet)

- **Mexico, first wave:** Diario de Yucatán, El Imparcial, NVI Noticias, Pulso, Imagen del Golfo, El Diario de Juárez, El Debate,
  Vanguardia, Animal Político (new channel), El Informador (its terms first). Ten candidates with no shared publisher stated in the
  delivery; independence unverified.
- **Priority 2:** 26 candidates in Chile, Uruguay, El Salvador and Bolivia (two waves). **Nicaragua: none** without a decision.
- **Costa Rica:** 4 candidates.
- Upper bounds: 180, 468 and 72 requests.

Details, routes and risks: reading aid `docs/corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.1.md`.

## 5. El Observador (UY), offline

It yields no words because a hidden paywall template is read as a shown wall. With hidden elements ignored and the publisher's
`PubliNota` pages rejected, 105 stored pages would be accepted (45,440 BODY tokens). This is a new scientific rule and needs a
qualification and the operator's adoption. Nothing was implemented. Diagnosis: `docs/intake/quality/el_observador_diagnosis_2026-12-27.md`.

## 6. Open decisions of the operator

1. Exile, state-run and thematic media; the university-published and business titles; Chiapas Paralelo:
   decision paper `docs/corpus_supply/DECISION_PAPER_SPECIAL_POPULATIONS_2026-12-27.md`, five questions with one recommendation each.
2. Authorisation of Q1 collection (none is given).
3. Whether a new El Observador rule version is qualified.

## 7. Plan for 2027-Q1

Draft `docs/intake/wave/Q1_2027_COLLECTION_PLAN_2026-12-27.md`: back-to-back windows in January, Mexico first, monitoring triggers
without caps.

## 8. Remaining deficits

All of them: six priority countries still rest on one outlet for 78 to 99.9 % of their words. The candidates would widen Mexico,
Chile, Uruguay, El Salvador, Bolivia and Costa Rica if they qualify; how many will is unknown. Nicaragua cannot be widened without
the decisions above.

## 9. Validation and state

- Portfolio and repository contract tests: 192 passed. Converter and builder reproduce their files byte for byte. The full suite
  runs before the merge.
- Access holds derived offline from every preserved answer (`scripts/derive_access_holds.py`, 2026-12-27): 19 held origins, 20 held
  URLs. **None of the 45 shortlist entries** has its origin or a named route on a held one.
- Commit `f8187cf` and later on the branch only; the files named above are on that branch. **Not merged:** it changes `config/`, `scripts/` and `tests/`, which would block the running wave.

## 10. Next steps of this run

After `in10` is finalised (30.12.): full suite, merge, push; desk check and registrations; qualification waves; update this report
with the number of outlets that actually became collectable.
