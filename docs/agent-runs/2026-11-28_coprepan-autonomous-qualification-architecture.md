# 2026-11-28 — CO.PRE.PAN autonomous qualification: typed text stock, agent references, BAEA, source maintenance

**Status:** `PARTIAL` (architecture, implementation, tests and a development trial done; independent qualification still waits for
the holdout acquisition commission; codebook v2, plan v2 and the change request await the operator) · `EXTERNAL_API_USAGE = NONE`
(no paid external model API; the annotators were Claude subagents of this session)

| Field | Value |
|---|---|
| Kind | architecture + implementation + development trial (AGENTS §8). **Not** a qualification, **not** an activation |
| Start | `main` = `origin/main` = `b7c3772`, clean; worktree `C:\dev\panhispanic_media_corpora\worktrees\coprepan\autonomous-qualification`, branch `phase3/autonomous-qualification` |
| Brief | "CO.PRE.PAN_v3 – Autonome Quellenerschließung, typisierte Textpopulationen und agentengestützte Extraktionsvalidierung" (2026-11-28) |
| Decision | [CPD-0045](../decisions/CPD-0045_typed-text-stock-agent-references-baea-and-source-maintenance.md) (partially supersedes CPD-0044) |
| External | no publisher request, no web page, no paid API; a foreign `hybrid_sim.py` process (another project) and my earlier practice server were running and were left alone |

## 1. Start state

CPD-0038…0044 in force; candidate `article_html/0.4.2` + `content-quality/4` + `body-quality/2`; gold reviewer, codebook v1 and
validation plan v1 (operator full annotation of 81–162 pages); holdout acquisition `BLOCKED`; no holdout exists. Analysis contract:
surfaces `primary` / `title` / `auxiliary` — subheadings counted with the running text, captions not annotatable; `subtitle` change
request open.

## 2. Architecture decisions

- **Typed stock** `text-types/1` — title, subtitle, subheading, body, caption; the running text without headings the default
  population; populations with own denominators; text type kept apart from quality, CORE, genre, origin, provenance; captions only
  when reliably attached. ([architecture](../architecture/TEXT_TYPES_AND_SOURCE_MAINTENANCE.md))
- **Conservative extraction**: running text first; unclear optional parts left out with a reason; doubtful BODY boundaries
  diagnosed and held, never silently repaired.
- **Adapter layers**: general extractor, CMS/structure rules, outlet-derived template table, outlet supplements (specified, not built
  — no outlet has been shown to need one), profiles, monitoring.
- **Agent references** replace the operator's full annotation; **BAEA** is the exception; a compact **expert check** tests the
  procedure once; acceptance and escalation criteria fixed before qualification ([plan v2](../intake/validation/QUALIFICATION_PLAN_v2_2026-11-28.md)).
- **Maintenance**: profiles → drift → diagnosis → new version → regression → requalification → adoption; holds as labels.
- **Cross-corpus**: a [change request](../crosscorpus/TEXT_TYPES_CHANGE_REQUEST_2026-11-28.md) (surface `secondary`,
  running-text-only denominator, `subtitle` unit kind, a text-type layer); the joint export unchanged until adoption.

## 3. Implementations (and what was reused)

New: `text_types.py`, `agent_reference.py`, `baea.py` + `baea_app/`, `source_monitor.py`; `scripts/agent_reference.py` (packets,
ingest, triage, resolve, expert-check, serve-baea), `study_agent_reference.py`, `source_monitor.py`; `gold_review.py
prepare-diagnostic`; `config/monitoring/source_holds.json`; codebook v2, annotator instructions. Changed: `gold_review` (codebook
versions; v1 packages still served), its client (labels from the package's codebook; key H for subheadings), `gold_score` (per text
type: target, mixing, foreign; agent references accepted with their digest). Reused unchanged: `docview/1`, the inert source page,
the holdout register and exclusion, `survey_stats`, the word alignment, the extractors and gates.

## 4. Development trial of the agent reference (development evidence; qualifies nothing)

Six random cases of the BODY control (`B23`, `B13`, `B17`, `B10`, `B03`, `B38`), whose operator verdicts are frozen. Package
`622327d4abf7dd4ec67fba70` (runtime workspace). 12 annotations (A: Opus, B: Sonnet), 3 adjudications.

| Result | Value |
|---|---|
| annotations refused by validation | 1 (a source-state option) — a validator gap, fixed |
| annotator agreement (text type, words) | **6,671 of 6,671** (100 %) |
| triggers | 30 single → **10 items** after merging per run; routes: 9 adjudicate, 1 conservative exclusion |
| adjudications | 9 decided, **1 escalated to BAEA** (paywall-hidden stored text: source state and CORE) |
| against the operator's block verdicts | **86 of 89** blocks agree; 3 blocks (18 words) differ — a quote box with name and role in `B03` that the agents read as text |
| CORE against the operator | **6 of 6** |
| agent cost | 57–80 k tokens per annotation, 58–83 k per adjudication (measured) |

Found and fixed: options of a doubt limited to labels (source states were refused); a merged decision would have overwritten a
subheading inside a hidden run (D01); a source-state escalation would have blanked agreed labels (D05); the stated-body comparison
fired falsely on punctuation-stripped JSON-LD (found by an adjudicator, D06); triggers fragmented per segment. The quote-box
disagreement became a codebook rule before any holdout use. Limits: six development cases, one outlet each; the operator judged
only the 0.3.0/0.4.0 BODY blocks; agents share model families — independence is by context, not by kind. ([result](../intake/validation/agent_trial_2026-11-28/trial_result.json), [reference](../intake/validation/agent_trial_2026-11-28/agent_reference.json))

## 5. Monitoring on the development pages

[`source_monitor_development_2026-11-28.json`](../intake/monitoring/source_monitor_development_2026-11-28.json): 4,759 pages, 221
profiles (outlets and sections), 87 sources comparable October vs November: 8 OK, **4 anomalies**, 75 with too few pages. Text-type
presence: title 94.6 %, subtitle 63.5 %, subheading 43.9 %, caption 37.3 % of pages. Diagnosis of the strongest (`pa_el_siglo`): the
October fetches were section pages taken as items — acquisition composition, not extraction.

## 6. Tests

`tests/test_autonomous_qualification.py` (9) and `tests/test_gold_review.py` (12, adjusted to codebook versions and typed scoring).
Full suite `python -m pytest tests`: **2,210 passed, 15 skipped** (the known skips), 839 s, below normal priority. A first run
stopped at the decision-header contract (CPD-0045 lacked `## Context`); fixed and re-run in full.

## 7. Operator effort (expected)

Initial expert check about 1.5–2.5 h (*scenario assumption*, plan v2 §3), once; BAEA items as they arise — in the trial 1 of 6
cases, and its answer, stated as a rule, settles every similar case. Regular annotation or source maintenance by the operator is no
longer planned.

## 8. Decisions needed (CPD-0045 *Not decided here*)

Q1 codebook v2, instructions and plan v2 (with the hard gate on the procedure) · Q2 the trial's BAEA question as a rule (paywall-hidden
stored text) · Q3 the holdout commission (≥ 6 item requests per outlet) · Q4 forwarding the change request to CO.RA.PAN · Q5 CPD-0044
V1, V4, V5.

## 9. Git, closure, local artefacts

- Local (runtime workspace, publisher text, outside the repository): `coprepan_workspace\review\agent_trial_2026-11-28` (the trial
  package with packets, annotations, decisions, BAEA items); the page cache under `%LOCALAPPDATA%\Temp\coprepan-aq` (deleted at the end).
- Repository: code, tests, docs, the agent reference and trial result (labels, digests, numbers — no publisher text).
- Committed on `phase3/autonomous-qualification` (explicit pathspecs), merged into `main` by fast-forward when `main` had not
  moved, pushed, this report published with `scripts/publish_run_report.py`, the worktree removed last with
  `scripts/worktree_closure.py`. Every change committed; nothing left in the repository.

## 10. Recommendation

Approve codebook v2 and plan v2 (Q1), answer the one BAEA question (Q2), issue the holdout commission (Q3). Then the agents build
the reference of the holdout, the operator does the expert check once, and the candidate is evaluated against the baseline.
