# Decision paper: special source populations (Nicaragua, El Salvador, Chiapas Paralelo)

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Status | **decided by [CPD-0080](../decisions/CPD-0080_source-population-and-admission.md) on 2026-12-27**; the text is the proposal as it was made, the outcome is in the last section; nothing here is active by itself |
| For | the operator |
| Basis | the external deep-discovery delivery of 2026-12-27 (research evidence, not verified outlet by outlet), [CPD-0064](../decisions/CPD-0064_operator-decisions-on-the-fourteen-new-sources-and-source-profiles.md), [CPD-0075](../decisions/CPD-0075_no-publisher-contact-accept-access-gaps-diversify.md), the outlet registry |

Statements about an outlet below are taken from the delivery unless a repository file is named. None of them has been checked on the
publisher's own pages in this run, and no outlet named here was requested.

## Question 1: where does an outlet produced outside its country belong?

**Recommendation:** the national population is that of the country whose journalism the newsroom continues and whose public it
addresses. The place where it works, its server and its domain do not decide. An exile newsroom stays distinguishable by the existing
profile flag `exile_press`; a study includes or excludes it by that flag.

- This continues CPD-0064 point 4 (Cuban exile press kept as a distinguishable profile) and needs no new field and no new population.
- No editorial location and no nationality of authors is recorded. It is not needed for the corpus question, and recording where exiled
  journalists work could harm them.
- Confidencial and Nicaragua Investiga stay in the Nicaraguan stock. Their profile should be set from documented evidence, not
  retrospectively from an assumption (the registry carries no `editorial_profile` for them today).

## Question 2: are state-run and state-aligned media part of the corpus?

**Recommendation:** yes, as a separately flagged stratum, never unflagged. Political orientation is not a quality criterion, and leaving
them out would make a national subcorpus a corpus of one kind of newsroom. The registry has no field for this. The smallest change is one
profile field `institutional_control` with the values `independent`, `state`, `state_aligned`, `unverified`. **Until that field exists, no
such outlet is collected.** Adding it is a registry change under its own decision record.

## Question 3: per outlet

"Qualify" means a bounded technical check under the normal gates. It is not an admission: an outlet enters a collection plan only after
it has passed. "Own pages" means that the editorial continuity and the current situation are documented from the publisher's own imprint.

| Outlet | Kind per delivery | Recommendation |
|---|---|---|
| 100% Noticias (NI) | exile, national | qualify; admit as `ni`, `exile_press: yes` once its own pages document it |
| Nicaragua Actual (NI) | exile, partly multimedia | qualify written articles only; same admission condition |
| Darío Medios Internacional (NI) | rooted in León; location not fully documented | qualify; admit as `ni`; `exile_press` stays `unverified` until documented |
| La Mesa Redonda (NI) | exile/digital lead, weakly documented | qualify only after identity and newsroom are documented |
| Divergentes (NI) | investigative, transnational | qualify; admit with the same condition; expect low volume |
| Onda Local (NI) | digital, partly audio | qualify only if written original articles are regular |
| TN8, Canal 4 (NI) | possibly state-controlled television, network ties open | not for 2027-Q1: video-centred, independence between brands unclear |
| El 19 Digital (NI) | state; **access hold** | no action; the hold stands |
| El Faro (SV) | investigative, operations moved abroad | qualify; admit as `sv`, `exile_press: yes` once documented |
| FOCOS (SV) | audiovisual, moved abroad | qualify only if written original articles are regular |
| Revista Factum, GatoEncerrado (SV) | investigative, independent | qualify; admit as ordinary independent outlets with their thematic profile |
| Diario El Salvador (SV) | state newspaper | admit as state stratum **after** `institutional_control` exists |

Despacho 505, Artículo 66, La Prensa (NI) and La Prensa Gráfica (SV) are not part of this question: they are registered, and existing
holds or access limits apply to some of them. Nothing here retests them.

## Question 4: Chiapas Paralelo (MX)

**What is already decided:** CPD-0064 point 3 allows admission on proven own editorial material; other material stays out. A new
admission decision in principle is therefore not needed. (The wave proposal of 2026-12-26 describes it as awaiting an operator decision;
the later-dated wording does not replace CPD-0064.)

**What is missing:** the registry records `admission_condition: own_editorial_material_only`, but no code enforces it; the field is only
validated ([`registry.py`](../../src/coprepan/registry.py)).

**Existing evidence:** six item pages preserved on 2026-12-17. By section and content three are news reports, two are opinion or guest
columns and one is a literary or reflective text. None carries an author meta tag. Six pages are too few for a share.

**Recommendation:** include it in the first 2027-Q1 wave as a registered regional outlet. Before its documents count in the corpus, a
person reviews the collected pages for external origin; documents without evident own authorship stay out, recorded per document. No
extraction or quality rule is changed for this.

## Question 5: the other entries the portfolio holds back for a decision

The reconciliation put every delivery entry of class C into the group "operator decision first", including kinds you may not regard as
special ([reading aid, section 7](research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.1.md)).

| Kind | Entries | Recommendation |
|---|---|---|
| Business titles (MX) | El Economista, El Financiero, Expansión | treat as ordinary outlets with their thematic type recorded; they widen Mexico's base |
| University-published | Semanario Universidad (CR); compare Diario Concepción (CL), owned by a university company and already treated as new | treat both as ordinary outlets and record the publisher |
| News agency | Agencia de Noticias Fides (BO) | not for 2027-Q1: agency texts recur in other outlets |
| Public or citizen-contribution outlets | 24 Horas (CL), El Morrocotudo (CL) | not for 2027-Q1: authorship of the text population is open |
| Investigative, thematic or community newsrooms | CIPER, Interferencia, ZonaDocs, Amapola, Perimetral, Pie de Página, Revista Nómadas and similar | later round: low volume, so little effect on the quarterly targets |

## What a yes to these recommendations would authorise

Only the qualification of the outlets marked "qualify", within the budgets already authorised for this order, and the drafting of the
registry change for `institutional_control`. No collection, no backfill, no publisher contact, no change to a hold.

## Decided (2026-12-27): what [CPD-0080](../decisions/CPD-0080_source-population-and-admission.md) settled

The operator's decision is the authority; the sections above are kept as the proposal that was made. An admission is scientific: it
qualifies no outlet technically and makes none ready for collection.

| Question | Decided | Against the recommendation |
|---|---|---|
| 1. Country of an outlet produced abroad | exile media are admitted and belong to the country whose journalistic tradition they continue and whose public they address, expressly including Nicaragua, El Salvador and Cuba; exile status is recorded | as recommended |
| 2. State-run and state-aligned media | admitted where there is professional journalistic own production; institutional affiliation and editorial control are recorded | **differs:** ordinary sources with recorded properties, not a separate stratum; two dimensions (`institutional_control`, `editorial_control`) instead of one field with `independent`, `state`, `state_aligned` |
| 3. Nicaragua and El Salvador, per outlet | exile, investigative, state and low-volume outlets are no longer held for that reason; each one still has to qualify | **differs:** Diario El Salvador needs no separate stratum. TN8 and Canal 4 stay held, not for state control but because written own articles are not evidenced and their independence is unclear |
| 4. Chiapas Paralelo | admitted under CPD-0064 where suitable own editorial production is proven; the declared condition is made technically effective and traceable | **differs:** the condition becomes technical instead of resting on a person's review alone; no new qualification |
| 5. Business and university titles | ordinary sources; thematic profile and publisher recorded | as recommended |
| 5. News agencies | not collected as sources of their own for now | as recommended (Agencia de Noticias Fides) |
| 5. Public or citizen-contribution outlets | not named by CPD-0080; read under its points 2 and "professional own production": 24 Horas is a candidate whose written own text has to be shown (no route known yet), El Morrocotudo stays held until separable professional own content is evidenced | **differs** for 24 Horas |
| 5. Investigative, thematic and community newsrooms | ordinary sources, also with a low text volume; qualification may be staggered | **differs:** no later round by volume alone |

The order of qualification that follows from this is the generated
[qualification plan](research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.2.md), section 8.
