# CPD-0045 — The typed editorial text stock, agent references instead of manual full annotation, BAEA as the exception, and autonomous source maintenance

| Field | Value |
|---|---|
| Date | 2026-11-28 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | implemented and tested, nothing qualified or activated: `text-types/1`; reference codebook `gold-body-codebook/2` and annotator instructions `agent-annotator/1` (both proposed); the agent-reference workflow (`agent_reference`, schemas `agent-reference-packet/v1`, `agent-reference-annotation/v1`, `agent-reference-body/v1`); BAEA (`baea`, `baea-item/v1`, `baea-event/v1`); typed scoring in `gold_score`; `source-profile/1`, `drift-check/1`, the source-hold register `coprepan-source-holds/v1`. **Proposed, the operator's:** qualification plan v2, codebook v2, the text-types change request |
| Decided by | the operator's brief of 2026-11-28 ("CO.PRE.PAN_v3 – Autonome Quellenerschließung, typisierte Textpopulationen und agentengestützte Extraktionsvalidierung"); designs and implementations are the commissioned agent's |
| Kind | scientific method · architecture · validation · operations |
| Execution | `src/coprepan/text_types.py`, `agent_reference.py`, `baea.py` (+ `baea_app/`), `source_monitor.py`, `gold_review.py` (codebook versions), `gold_score.py` (text types, references); `scripts/agent_reference.py`, `study_agent_reference.py`, `source_monitor.py`, `gold_review.py prepare-diagnostic`; `config/monitoring/source_holds.json`; `tests/test_autonomous_qualification.py` |
| Builds on / amends / supersedes | builds on CPD-0039 (text surfaces), CPD-0043, CPD-0044; **partially supersedes CPD-0044**: the reference is built by agents, not by the operator's full annotation (plan v1 §4, §8 step 4; codebook v1 for new packages); the sample recommendation (2 → 4 per outlet). Kept: the holdout design, its separation, the sealed-reference rule, the estimators, the baseline |
| Does not change | every extractor, gate, status and threshold; the joint contracts (a change request only); the acquisition rules and the blocked holdout acquisition; frozen evidence; CPD-0039's decisions on agency and AI-made texts; the production provider policy (Claude subagents in this development workflow are not a production LLM stage) |
| Run report | [`2026-11-28 autonomous qualification`](../agent-runs/2026-11-28_coprepan-autonomous-qualification-architecture.md) |
| Evidence | [agent trial](../intake/validation/agent_trial_2026-11-28/), [qualification plan v2](../intake/validation/QUALIFICATION_PLAN_v2_2026-11-28.md), [monitoring run](../intake/monitoring/source_monitor_development_2026-11-28.json), [architecture](../architecture/TEXT_TYPES_AND_SOURCE_MAINTENANCE.md), [change request](../crosscorpus/TEXT_TYPES_CHANGE_REQUEST_2026-11-28.md) |

## Context

CPD-0044 planned an independent validation whose reference the operator would annotate in full (81–162 pages, 10–19 h), with
headings counted as running text and captions outside every population. The operator's brief of 2026-11-28 asks for a largely
autonomous, scientifically controlled corpus build: typed editorial text, agent-built references, BAEA only for questions no
agent can settle, sources qualified and maintained by agents, the operator controlling the procedure, not doing the annotation.

## Alternatives considered

- **Keep the operator's full annotation** (CPD-0044) — reliable but does not scale with sources; kept as an option for human gold.
- **One agent annotator, or several of the same model** — agreement alone is weak evidence of correctness; two models plus
  evidence-led triggers plus a human check of random clear cases are used instead.
- **Self-reported confidence as the uncertainty signal** — not used; triggers rest on disagreement and on page evidence.
- **Outlet-specific adapters for every source** — not built; no outlet has been shown to need one.

## Decision

1. **Typed stock.** Title, subtitle, subheading, body and caption are typed units of every document (`text-types/1`); the running
   text (`body`, without headings) is the default population; populations carry their own denominators; text type is kept apart
   from quality, CORE, genre, origin and provenance. Captions only when reliably attached (conservative).
2. **Agent references.** Two independent annotators (different Claude models, fresh contexts, packets without any machine output),
   validation, evidence-led triggers, adjudication by a third agent, conservative exclusion of unclear optional parts, BAEA for the
   rest; the result is sealed and never called human gold. Publisher text is processed by Claude subagents of this development
   workflow only, locally, under the session's provider; nothing goes to a paid external API; outputs hold no publisher text.
3. **BAEA** is the exception procedure for prepared, scientifically relevant questions; its targeted items give no population rate.
4. **Initial expert check** (plan v2 §3): 20 random clear cases, targeted constellations, a conservative-exclusion audit, all BAEA
   items; acceptance and escalation criteria fixed before qualification (plan v2 §4).
5. **Sources** are qualified and watched by profiles and drift; anomalies go through diagnosis, a held source never blocks others,
   and every repair is a new, regression-tested, adopted version.

## Development trial (2026-11-28; development evidence, qualifies nothing)

Six random BODY-control cases: annotators agreed on 100 % of the words' text types; 86 of 89 operator-judged blocks matched, CORE 6
of 6; the differing 18 words are a quote box (now a codebook rule); 3 procedure defects and 1 false trigger found and fixed; one
BAEA item (paywall-hidden stored text). Measured agent cost 57–83 k tokens per annotation or adjudication.

## Not decided here (the operator's decision)

- **Q1** approval of codebook v2, the annotator instructions and qualification plan v2 (including its hard gate on the procedure);
- **Q2** the BAEA item of the trial as a rule: is stored article text that the page hides behind a paywall *visible* (source state)
  and CORE-eligible?
- **Q3** the holdout acquisition commission (CPD-0044 V2, now with ≥ 6 item requests per outlet for 4 per outlet);
- **Q4** forwarding the text-types change request to CO.RA.PAN;
- **Q5** unchanged from CPD-0044: V1 (replicability claim), V4 (estimand), V5 (outlet-disjoint component).
