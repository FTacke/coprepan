# CPD-0058 — Documents reserved in the wave, the independent test of `content-quality/6`, `section-map/2` and the second metadata control

| Field | Value |
|---|---|
| Date | 2026-12-07 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | the reservation `RSV-2026-12-07-1` (`OPEN`); the frozen test designs; `section-map/2` as the mapping table of processing (table correctness only). **Debt / not done:** `content-quality/6` is **not qualified and not adopted**, its live access observation is **not authorised**; page-level metadata stay `PROVISIONAL`; text reuse is qualified for `exact` precision only |
| Decided by | the operator's brief of 2026-12-07 (Session_E, "Wissenschaftliche Adoption, Quartalszulässigkeit, CORE-/Metadatenabschluss und reguläre Verarbeitung", §5–§7) |
| Kind | validation · data protection for qualification · taxonomy |
| Execution | `coprepan.reservations`, `config/validation/document_reservations.json`, `config/taxonomy/section-map_2.json`, `scripts/m2_declared_check.py` |
| Builds on / amends | CPD-0054 (candidate `/6`), CPD-0055 (failed M2 control, two wrong entries of `section-map/1`) |
| Run report | [`2026-12-07 adoption, quarter eligibility and activation`](../agent-runs/2026-12-07_coprepan-adoption-quarter-and-activation.md) |
| Evidence | [`/6` design](../intake/validation/CORE6_QUALIFICATION_DESIGN_2026-12-07.md) ([freeze](../intake/validation/CORE6_QUALIFICATION_FREEZE_2026-12-07.json)); [section-map check](../intake/validation/SECTION_MAP_2_CHECK_2026-12-07.md); [metadata and reuse design](../intake/validation/METADATA2_AND_REUSE_DESIGN_2026-12-07.md) ([freeze](../intake/validation/METADATA2_FREEZE_2026-12-07.json)) |

## Context

The consumed CORE reserve cannot test `/6`, and no unused set exists for a second metadata control. The next intake is the
chance to hold back new documents, which is only independent if the rule is fixed before they are fetched.

The designs were fixed naming the intake `in3-20261208-24h`. Session_D replaced it, before any request, by `in4-20261208-24h`: what
the fixed documents say about the former applies to the latter (the design of the date check included). Rules, criteria and the
reservation's window, salt and shares are unchanged; the two freeze records carry the amendment.

## Decision

1. **Reservation by address digest.** `RSV-2026-12-07-1`, fetches from 2026-12-08 to 2026-12-11 (UTC): 35 % of the requested
   addresses of `ar_perfil` and `co_semana` (`q6_candidate`), 10 % of `es_abc` and `es_el_correo` (`q6_wall_control`), 5 % of every
   other outlet (`m2_metadata`). Reserved documents are left out of scientific processing and of development until the
   reservation is `CLOSED`; acquisition and preservation are untouched. A missing or foreign register refuses processing.
2. **`content-quality/6`** is tested as frozen: 30 newly accepted documents per host, a blind content reference, and a live access
   observation, because stored HTML cannot show whether an anonymous reader gets the article. That observation needs publisher
   requests the brief does not authorise; the smallest scope is stated in the design (66 page loads, at most 700 transport
   requests, at most 60 minutes). Without it the qualification is **incomplete** and `/6` is not adopted.
3. **`section-map/2`** corrects the two entries of `/1` that the sealed reference found wrong. An independent reviewer classed
   `nuestra palabra` correct and `infraestructura` defensible; the criterion was fixed before. It is used by processing; what it
   maps stays provisional, because the section label a page publishes is not qualified.
4. **Second metadata control:** reference rules `agent-annotator-metadata/2` (stated candidates judged one by one; AI keywords are
   no declaration; no disclosure is no proof of a human author; `WebPage` is no article type), objective statements checked by a
   second parser instead of agents, acceptance unchanged. Run on the `m2_metadata` documents of the wave. No layer is changed: no
   layer error is proven.
5. **Text reuse:** `near_identical`, `contained` and below-threshold pairs are examined on the wave under the same design; no
   recall is claimed.

## Alternatives considered

- **Qualify `/6` from stored pages alone** — rejected: the question is access, which they cannot show.
- **Hold back whole outlets or whole runs** — rejected: a share by address gives the test its documents and keeps the outlets in
  production.
- **Reuse the 156 cases of the failed metadata control** — rejected: the refined rules were derived from their disputes.

## Not decided here

- Whether the access observation is authorised.
- What happens to `/6` hosts that pass in the observed week and wall later: a monitoring question once `/6` is adopted.
