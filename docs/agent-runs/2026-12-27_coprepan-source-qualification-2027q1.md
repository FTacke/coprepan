# 2026-12-27 — CO.PRE.PAN: source qualification, portfolio diversification, preparation of 2027-Q1 (Session D)

```text
Status:              IN_PROGRESS
run_started_at:      2026-12-27T12:20:00+01:00 (order received, about)
timezone:            Europe/Berlin
Kind:                offline portfolio, rules and metadata on a branch; live qualification, merge and reprocessing still to come
EXTERNAL_API_USAGE = NONE. No publisher request, no registration, no switch changed by this run.
```

Orders: the operator's brief of 2026-12-27, "Quellenqualifikation, Portfoliodiversifizierung und Vorbereitung der Erhebung
2027-Q1" (with a deep-discovery delivery), and the supplement of the same evening, "Wissenschaftliche Freigabe und Erweiterung des
Quellenportfolios".

## 1. Result so far

- **No additional medium is collectable yet.** Newly registered: 0. Newly technically qualified: 0. Live qualification cannot start
  before wave `in10-20261227-72h` ends (2026-12-30 11:44): a qualification run arms the acquisition switch by a commit on `main`
  and needs it disabled before, either of which would stop the wave. No gate was changed to get around this.
- **The population questions are decided** (CPD-0080) and built in: 104 candidates are now in the qualification plan (before: 75).
- **El Observador (UY) has a qualified rule** (`content-quality/12`, CPD-0081), adopted on the branch only.
- **Nothing is merged.** The branch changes code and the registry, which would block the running wave.

## 2. Scientifically suitable, technically qualified, ready to collect

Three different things; none implies the next.

| | outlets of the 160 delivered entries |
|---|---|
| **scientifically suitable** as population (CPD-0080), by the claims of the research; no article checked | 125 |
| **technically qualified**: collected in `in9b` or `in10`, or access checked | 16 collected, plus Chiapas Paralelo (access checked, six pages) |
| **ready to collect** today (needs only a plan and its authorisation) | the same 16 |
| newly ready through this run | **0**; after the merge El Observador (UY), which is registered and yielded nothing until now |

- **The 16 ready ones:** bo El Deber, Los Tiempos · cl Cooperativa, La Discusión, La Tercera · cr CRHoy, Delfino.cr, El Observador ·
  mx El Universal · ni Confidencial, Nicaragua Investiga · sv Diario Co Latino, Diario El Mundo, El Diario de Hoy · uy El Telégrafo,
  Montevideo Portal. "Ready" means they are in a wave plan; it is not a measured yield.
- **Chiapas Paralelo is not ready:** it is admitted, but its admission condition is now enforced: a document counts only with a
  recorded review verdict that it is the outlet's own material. None is recorded, so nothing from it would count.
- **Suitable, not yet qualified (108):** 5 registered with a technical problem (Brújula Digital, BioBioChile, Animal Político,
  Diario Cambio, El Observador UY), 22 known and unqualified, 81 new; 104 of them are candidates for a live check. Names and
  properties per candidate:
  `docs/corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.2.md` §7.
- **Not suitable or held (35):** 34 held or excluded (14 of them for access holds; the rest identity, access, activity or missing own
  written articles) and 1 news agency (Fides, BO).

| status | mx | cl | uy | ni | sv | bo | cr | total |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| already collected | 1 | 3 | 2 | 2 | 3 | 2 | 3 | 16 |
| admitted, not collected | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| registered, technical problem | 1 | 1 | 2 | 0 | 0 | 1 | 0 | 5 |
| known, not qualified | 4 | 2 | 2 | 2 | 5 | 5 | 2 | 22 |
| new | 24 | 13 | 11 | 8 | 7 | 9 | 9 | 81 |
| held or excluded | 8 | 2 | 4 | 7 | 3 | 4 | 6 | 34 |
| news agency | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| all | 39 | 21 | 21 | 19 | 18 | 22 | 20 | 160 |

All identity, ownership, route and access statements of the delivery are unverified.

## 3. Qualification plan (nothing requested)

82 candidates in four waves (24, 24, 24, 10); 22 wait, mostly for lack of any known route. Caps per outlet: 18 transport requests,
8 articles. **Wave 1** (at most 432 requests, 192 articles):

- **ni (9):** Divergentes, 100% Noticias, Agenda Propia Nicaragua, La Mesa Redonda, Onda Local, Darío Medios Internacional, La Lupa
  Feminista, Nicaragua Actual, Radio Vos.
- **mx (15):** Diario de Yucatán, El Debate, El Diario de Juárez, El Imparcial, El Informador (terms first), Imagen del Golfo, Pulso,
  Vanguardia, NVI Noticias, AM, ZETA, Amapola, El Sol de México, Animal Político (identity of the new host first), Aristegui.

None is on a held origin or address (19 origins, 20 addresses derived offline from every preserved answer). All but Animal Político
still need a desk check and registration.

## 4. Outlet metadata (CPD-0080)

- New optional registry fields: institutional control, editorial control, media type, publication rhythm, thematic profile; absent
  means `unverified`. News agencies are refused at registration and planning.
- Values assigned with evidence on 23 outlets. Many rest on registration records that are themselves third-party research; each value
  names its basis. **Institutional control is documented for only three outlets** from their own preserved pages: El Peruano (state,
  government-directed: the page says "Diario Oficial"; this reading is the agent's), Diario Co Latino (cooperative), Trabajadores
  (trade union; the value was added for it). The other Cuban state media stay `unverified`: no preserved page states their publisher.
- For CSD and Studies: a versioned side table per registry version (`config/outlet_profiles/`,
  interface `docs/corpus_supply/OUTLET_PROFILE_INTERFACE.md`). The pinned CSD table and the analysis contract are unchanged. The
  Studies session confirmed on 2026-12-27 that a side table is enough for now; its five requirements are built in. Not yet consumed.

## 5. El Observador (UY) and the own-material gate (CPD-0081)

- Rule, bound to `www.elobservador.com.uy`: a hidden wall template is no shown wall; public access must be declared; `PubliNota` and
  brand-studio pages and service listings are rejected. Replay of 1,009 pages of 85 other outlets: no difference.
- Stored pages (1,087), dry run: accepted 0 → 91 (41,441 BODY whitespace tokens, not corpus words). Most others stay out because
  public access is not declared (833).
- Blind review by AI agents, two per case plus adjudication, **no human check**: accepted 30 of 30 articles; listing exclusions 0 of
  19 genuine; advertising exclusions 1 of 20 genuine. All three criteria pass
  (result and its limits: `docs/intake/validation/CQ12_RESULT_2026-12-27.md`).
- Targeted reprocessing of 903 documents is prepared and **not run**; it follows the merge.

## 6. Start state

`main` = `origin/main` (`afbff72` at the start), clean; wave `in10` runs from the primary checkout, which this run does not touch.
Work in its own worktree, branch `sci/source-qualification-2027q1`. The portfolio before (`2026-12-19.1`) was stale.

## 7. Remaining deficits for 2027-Q1

- Six priority countries still rest on one outlet for 78 to 99.9 % of their words. How many candidates will qualify is unknown.
- No state-aligned Nicaraguan outlet is in the plan (access hold on El 19 Digital; TN8 and Canal 4 without evidenced written articles).
- Chiapas Paralelo yields nothing until verdicts are recorded.
- Q1 collection and any request budget beyond the existing qualification caps are not authorised.
- No human has checked the rules `/11` and `/12`.

## 8. Validation

- Full test suite on the branch: 3,721 passed, 16 skipped, 2 failed. Both failures came from the third metadata record not yet
  being listed in its test; after that one-line fix the affected files passed (246). The suite runs again before the merge.
- Outside the repository, preserved pages were only read (replay and evidence); nothing was written to the runtime.

## 9. Next steps of this run

After `in10` is finalised (2026-12-30): merge and push; activate by the [runbook](../extraction/VERSION_ACTIVATION_RUNBOOK.md) and
reprocess the named documents; desk check, registrations and qualification wave 1; update the three lists above with what actually
became collectable.
