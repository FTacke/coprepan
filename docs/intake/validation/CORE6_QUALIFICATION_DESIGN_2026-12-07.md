# Independent qualification of `content-quality/6` — design, frozen before its documents are fetched (CPD-0058)

Frozen 2026-12-07 with [`CORE6_QUALIFICATION_FREEZE_2026-12-07.json`](CORE6_QUALIFICATION_FREEZE_2026-12-07.json). Nothing of the
24-hour intake `in3-20261208-24h` had been requested when this was committed. Operator brief of 2026-12-07 (Session_E, §5).

## Question

`/6` differs from the adopted `/5` in one thing: on `www.semana.com` and `www.perfil.com` a "not free" statement alone no longer
makes a page `UNSURE`. The question is whether the documents it newly accepts are really CORE — above all, complete and readable
for an anonymous reader — and how much suitable material it recovers.

## Documents

- **Reservation** `RSV-2026-12-07-1`
  ([register](../../../config/validation/document_reservations.json)): a share of the requested addresses, fixed by their digest,
  of fetches from 2026-12-08 to 2026-12-11 (UTC). Stratum `q6_candidate`: 35 % of ar_perfil and co_semana. Stratum
  `q6_wall_control`: 10 % of es_abc and es_el_correo. Reserved documents are processed by no path and read by no development.
- The consumed CORE reserve and every document seen while `/6` was written are not used.
- **Frame per host:** reserved items of the intake, 2xx, preserved, with a publication date in the quarter of their acquisition,
  that `/5` holds `UNSURE` for the statement alone and `/6` accepts.
- **Sample per host:** the first 30 of the frame in the order of `position("coprepan-core6-sample/2026-12-07", address)`.
  Positive controls: up to 5 co_semana documents both rule sets accept. Wall controls: 3 per control outlet, same order.

## References

1. **Content**, from the stored page, blind to every rule output: two annotators with different models under
   `agent-annotator-core/1` with [codebook/3](GOLD_CODEBOOK_3.md), differences adjudicated,
   then the control of [`autonomous-reference-control/1`](AUTONOMOUS_REFERENCE_CONTROL_1.md). The annotators answer the content
   question (is this a complete article of running prose that belongs in CORE); they do not judge live access.
2. **Access**, which a stored page cannot show: one live observation per document, with the instrument and judging rules of the
   access check of 2026-12-07 (`scripts/access_check.py`), in the order of the sample, **one browser profile per host, never
   reset**, no login, nothing clicked but an ordinary consent. A host's sequence stops at its first walled page. The wall
   phrases of that instrument are extended, now and not after observing, by the two wordings that check met on uy_ladiaria, as
   these two expressions (case ignored, on the visible text), added to the phrases of the 2026-12-07 plan:
   `cre[aá] una cuenta[^.]{0,120}para (?:seguir|continuar) leyendo` and `contenido exclusivo[\s\S]{0,200}suscr`.

A document is CORE `yes` only when its content reference is `yes` **and** it was shown complete; walled is `no`; an unresolved
observation is `unsure`.

## Acceptance, per host — all must hold

| # | criterion |
|---|---|
| A1 | at least 30 sampled documents of the frame with both references |
| A2 | none of them withheld from the anonymous reader, and no wall at any position of the sequence |
| A3 | at most 1 of the 30 `no` for any reason (`/5` had 3.3 % false accepts among accepted) |
| A4 | at most 3 of the 30 `unsure` |
| A5 | instrument check: every wall control whose page declares itself not free is classed walled |

A host that meets them is qualified **for that host, as observed in that week**; `/6` is then adopted with exactly those hosts. A
host with fewer than 30 documents, or without the access observation, is **incomplete**, not passed. Zero withheld of 30 bounds
the share of withheld documents at about 9.5 % (one-sided 95 %): this is not a proof that a host never walls.

Reported either way: documents and BODY words recovered, the effect on outlet and country shares, and every disagreement.

## What is missing to run it

The access observation needs requests to the publishers, which no standing authorisation covers. The smallest scope:

- co_semana and ar_perfil: at most 30 article page loads each; es_abc and es_el_correo: at most 3 each (66 in all);
- at most 700 transport requests (about 250 per candidate host, 70 per control outlet), one at a time, at least 20 s between loads
  of one host, within one block of at most 60 minutes;
- addresses only from the reserved sample; no login, no subscription, no profile reset, no way around a wall, a block or robots;
- as soon as possible after the intake, because the observation should describe the pages as acquired.

Until such a record exists, no live request is made and `/6` stays a candidate.
