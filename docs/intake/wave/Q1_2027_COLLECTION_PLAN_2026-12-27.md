# Collection plan for 2027-Q1 (draft, 2026-12-27)

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Status | **draft; nothing is planned, authorised or armed by it** |
| Basis | the measured state in [the wave document of 2026-12-26](next_wave_diversification_2026-12-26.md) section 1; the portfolio outputs `2026-12-27.2`; [CPD-0080](../../decisions/CPD-0080_source-population-and-admission.md) (answers [the decision paper](../../corpus_supply/DECISION_PAPER_SPECIAL_POPULATIONS_2026-12-27.md)) |
| Revise | after wave `in10` is finalised and after the first qualification wave; the outlet lists below are candidates until then |

## 1. Starting point

In the working corpus of 2026-12-25, six priority countries each rested on one outlet for 78 to 99.9 % of their words (Mexico: El
Universal). No candidate of the delivery of 2026-12-27 has been requested yet, so **no additional outlet is collectable today**.

## 2. Aim of the quarter

- Collect from the first days of January, without gaps, on every outlet that is qualified by then; add outlets as they qualify.
- Mexico and Nicaragua first, then Chile, Uruguay, El Salvador, Bolivia and Costa Rica.
- A broad base of professionally edited journalistic own production (CPD-0080): more independent newsrooms, not only more words. No
  minimum volume and no concentration ceiling; the full holding stays, and balanced samples are drawn later.
- Long-term target of 1 to 2 million words per country. For scale: 1 million words in one quarter of 13 weeks is about 77,000 a week.
  This is arithmetic, not a yield forecast.

## 3. Outlet base: three different states

**Scientific admission is not technical qualification, and neither is collection readiness.** Admission (CPD-0080) says that an outlet
may belong to the corpus. Qualification is the bounded technical check of one outlet under the normal gates. Collection readiness
means a qualified, registered outlet in a wave plan with its own intake authorisation. **By the candidates of this order, no outlet is
newly qualified or newly ready for collection.**

| country | already collected (in9b or in10) | admitted and qualified, without a wave plan | qualification wave 1 | later waves (2 to 4) | waiting: something is cleared first |
|---|---|---|---|---|---|
| mx | El Universal | Chiapas Paralelo (its own-material condition) | Diario de Yucatán, El Debate, El Diario de Juárez, El Imparcial, El Informador (terms first), Imagen del Golfo, Pulso, Vanguardia, NVI Noticias, AM, ZETA, Amapola, El Sol de México, Animal Político (new channel), Aristegui Noticias | Ríodoce, Por Esto!, Excélsior, ZonaDocs, El Financiero, Perimetral | La Jornada Maya, El Diario de Chihuahua, El Heraldo, La Silla Rota, Proceso, SinEmbargo, El Economista, Pie de Página |
| ni | Confidencial, Nicaragua Investiga | | Divergentes, 100% Noticias, Agenda Propia Nicaragua, La Mesa Redonda, Onda Local, Darío Medios Internacional, La Lupa Feminista, Nicaragua Actual, Radio Vos | | Mosaico CSI |
| cl | La Tercera, Cooperativa, La Discusión | | | Diario Concepción, Chañarcillo, El Pingüino, El Rancagüino, El Mostrador, El Desconcierto, La Prensa Austral, BioBioChile, ADN Radio, CIPER, Interferencia | El Día, El Observador (Quillota), El Divisadero, 24 Horas |
| uy | Montevideo Portal, El Telégrafo | | | Caras y Caretas, Diario Atlas, Hoy Canelones, Crónicas, La Prensa, Correo de Punta del Este, Diario Norte, La Noticia, Subrayado, Telenoche, Búsqueda | El Acontecer, El Pueblo |
| sv | El Diario de Hoy, Co Latino, El Mundo | | | El País (Santa Ana), ContraPunto, Diario El Salvador, La Huella, La Página, FOCOS, TCS Ahora, El Faro, Revista Factum, GatoEncerrado | El Salvador Times, Voz Pública |
| bo | El Deber, Los Tiempos | | | El Potosí, Brújula Digital (recheck), Correo del Sur, La Patria, Urgente.bo, Visión 360, El Alteño, El Día, Unitel, ERBOL | El País (Tarija), La Palabra del Beni, Red Uno, Revista Nómadas |
| cr | CRHoy, Delfino, El Observador CR (El Mundo is now held) | | | AmeliaRueda, Guana Noticias, La Región, La República, El Guardián, PZ Actual, San Carlos Digital, Semanario Universidad, Monumental, Noticias Repretel | Teletica |

Tier, reason, routes, known facts and risks per candidate:
[qualification plan, section 8](../../corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.2.md). Shared publisher:
Correo del Sur and El Potosí count as one group. Every planned address was checked offline against the holds derived on 2026-12-27
(19 origins, 20 addresses); the derivation is repeated at the start of every wave, and a new hold takes an outlet out.

## 4. Timeline

| when | step | needs |
|---|---|---|
| 30.12. after 11:44, `in10` ended | finalise `in10`, merge the branch of this order | nothing new |
| 30.–31.12. | desk check (publisher imprint, group, routes), registration of candidates that pass; qualification wave 1: Mexico and Nicaragua, at most 24 outlets, 432 transport requests and 192 articles | registration (gate O-11); an authorisation record for the wave |
| from 4.1. | first Q1 collection window on the outlets qualified so far | **a new intake authorisation** (not given) |
| 4.–8.1. | qualification wave 2 (24 outlets, at most 432 requests): rest of Mexico, then the highest-ranked candidates elsewhere | authorisation record |
| 11.–15.1. | waves 3 (24) and 4 (10), at most 612 requests together; add the passed outlets to the next window | authorisation record; plan update |
| weekly | monitoring report (section 5), then next window | standing or per-window authorisation |
| early February, early March | portfolio review: which gaps remain, which waiting candidates to clear | |

Request figures are upper bounds (18 per outlet, 8 of them articles), not expectations. A candidate that fails is recorded; a waiting
candidate takes a place only after what it waits for is cleared.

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

## 6. Authorisations needed

The population questions are decided (CPD-0080). Still needed, each its own act:

1. Registrations (per proposal) and one authorisation record per qualification wave; request budgets beyond the existing ones need
   their own authorisation.
2. Authorisation of the Q1 collection: per window, or once for the quarter with a request ceiling.
3. Whether date archives are to be used to close gaps (a separate backfill authorisation).

**El Observador (UY):** `content-quality/12` passed its blind AI review on 2026-12-27 and is adopted on the branch (CPD-0081,
[result](../validation/CQ12_RESULT_2026-12-27.md)). After the merge the outlet goes back into the Uruguayan wave plan: it yielded
nothing before; on the stored pages 91 are now accepted. Live access was not tested.

**Chiapas Paralelo:** a document counts only with a recorded verdict that it is the outlet's own material (CPD-0081). When it is
collected, the verdicts are recorded after each window by an agent review, marked as such, unless a person takes this over.

## 7. Limits

Yields, listing depth and publisher independence of the new candidates are unknown. Exile status, control, media type, rhythm and
thematic profile of the candidates are claims of the research material, not checked on a publisher's pages. Nothing here was tested
on a publisher's site.
