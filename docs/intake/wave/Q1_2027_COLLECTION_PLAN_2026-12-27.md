# Collection plan for 2027-Q1 (draft, 2026-12-27)

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Status | **draft; nothing is planned, authorised or armed by it** |
| Basis | the measured state in [the wave document of 2026-12-26](next_wave_diversification_2026-12-26.md) section 1; the portfolio outputs `2026-12-27.1`; [the decision paper](../../corpus_supply/DECISION_PAPER_SPECIAL_POPULATIONS_2026-12-27.md) |
| Revise | after wave `in10` is finalised and after the first qualification wave; the outlet lists below are candidates until then |

## 1. Starting point

In the working corpus of 2026-12-25, six priority countries each rested on one outlet for 78 to 99.9 % of their words (Mexico: El
Universal). No candidate of the delivery of 2026-12-27 has been requested yet, so **no additional outlet is collectable today**.

## 2. Aim of the quarter

- Collect from the first days of January, without gaps, on every outlet that is qualified by then; add outlets as they qualify.
- Mexico first (6 to 10 or more newsrooms), then Chile, Uruguay, Nicaragua, El Salvador and Bolivia, then Costa Rica.
- More independent newsrooms, not only more words. No per-outlet cap is set now; the full holding stays, and balanced samples are
  drawn later.
- Long-term target of 1 to 2 million words per country. For scale: 1 million words in one quarter of 13 weeks is about 77,000 a week.
  This is arithmetic, not a yield forecast.

## 3. Outlet base at the start

| country | already collected (in9b or in10) | first additions to qualify (in order) |
|---|---|---|
| mx | El Universal | Diario de Yucatán, El Imparcial, NVI Noticias, Pulso, Imagen del Golfo, El Diario de Juárez, El Debate, Vanguardia, Animal Político (new channel), El Informador (terms first); Chiapas Paralelo (admission) |
| cl | La Tercera, Cooperativa, La Discusión | BioBioChile, El Día, Diario Concepción, El Rancagüino, El Pingüino, Chañarcillo, El Observador de Quillota, El Mostrador |
| uy | Montevideo Portal, El Telégrafo | El Acontecer, Diario Atlas, Crónicas, La Prensa de Salto, Hoy Canelones, Caras y Caretas |
| ni | Confidencial, Nicaragua Investiga | none without a decision (decision paper) |
| sv | El Diario de Hoy, Co Latino, El Mundo | El País (Santa Ana), ContraPunto, TCS Ahora, El Salvador Times |
| bo | El Deber, Los Tiempos | El País (Tarija), La Palabra del Beni, Correo del Sur, La Patria, El Potosí, Brújula Digital (recheck), Visión 360, Urgente.bo |
| cr | CRHoy, Delfino, El Observador CR (El Mundo is now held) | AmeliaRueda, Monumental, PZ Actual, Guana Noticias; Semanario Universidad (decision) |

Routes, risks and group relations per candidate: [reading aid, section 8](../../corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.1.md).
Shared publisher: Correo del Sur and El Potosí count as one group.

## 4. Timeline

| when | step | needs |
|---|---|---|
| 30.12., after `in10` | finalise `in10`, merge the branch of this order | nothing new |
| 30.–31.12. | desk check (publisher imprint, group, routes), registration of candidates that pass; qualification wave 1: Mexico, at most 10 outlets and 180 requests | registration (gate O-11); authorisation record for the wave |
| from 4.1. | first Q1 collection window on the outlets qualified so far | **a new intake authorisation** (not given) |
| 4.–8.1. | qualification wave 2: priority-2 countries, at most 24 outlets per wave | authorisation record |
| 11.–15.1. | second half of priority 2 and Costa Rica; add the passed outlets to the next window | plan update |
| weekly | monitoring report (section 5), then next window | standing or per-window authorisation |
| early February, early March | portfolio review: which gaps remain, which reserves to qualify | |

Request figures are upper bounds (18 per outlet, 8 of them articles), not expectations. A candidate that fails is recorded and the
next reserve of the same country takes its place.

**Avoiding time gaps.** Listings and feeds keep a limited number of days, and how many is not known for most candidates. Plan
back-to-back 72-hour windows in January, measure per channel how far back its listing reaches, and then lengthen the interval only
for channels that reach further back than the interval. Articles that leave a listing before a window are lost to the plan unless a
date archive is qualified.

## 5. Monitoring (weekly, per country and outlet)

Values are review triggers, proposed here, not stops and not caps. `scripts/intake_wave_accounting.py` gives words per country,
month and outlet, the largest outlet share and the Herfindahl index (effective number = 1 / index); the rest has to be read from the
intake state and the ledgers.

| indicator | proposed trigger for a look |
|---|---|
| words and documents per country and outlet | country below 77,000 words in a week |
| days with a document, per outlet | a weekday without one |
| largest outlet share; effective number | share above 60 %; effective number below 2 |
| share per publisher or editorial group | above 60 % |
| channel success; new candidates per poll | a channel with no new candidate for 48 hours |
| extraction acceptance per outlet | below half of its qualification result |
| requests per accepted document | rising against the previous week |
| access answers, new holds | any new hold |
| longest gap in publication dates per outlet | more than two days |

## 6. Decisions and authorisations needed

1. The five questions of the decision paper.
2. Registrations (per proposal) and one authorisation record per qualification wave.
3. Authorisation of Q1 collection: per window, or once for the quarter with a request ceiling.
4. El Observador (UY): whether a new rule version is qualified ([diagnosis](../quality/el_observador_diagnosis_2026-12-27.md)).
5. Whether date archives are to be used to close gaps (a separate backfill authorisation).

## 7. Limits

Yields, listing depth and publisher independence of the new candidates are unknown. Nothing here was tested on a publisher's site.
