# Source qualification waves 2 and later: runbook

| Field | Value |
|---|---|
| Date | prepared 2026-12-30 |
| Status | **prepared offline; nothing of wave 2 is registered, issued, armed or requested** |
| Commission | the operator's order of 2026-12-30 (evening), quoted in every record of these waves |
| Mechanism | that of wave 1 ([runbook](QUALIFICATION_WAVE1_RUNBOOK_2026-12-30.md)); canary runbook [§11](../../canary/RUNBOOK.md); CPD-0025, CPD-0036 |
| Builder | `scripts/build_wave_qualification_proposal.py` (wave 1 stays byte for byte as issued) |
| Wave 2 files | proposal `config/registry_review/q1_w2_proposal_2026-12-30.json` (UY 10, BO 7, SV 7; from the [composition](q1_2027/q1_wave2_proposal_2026-12-30.json)) |

## 1. Scope of wave 2

| | outlets | requests at most, per outlet / all | article requests at most |
|---|---:|---:|---:|
| step `q1-w2-a`: read the channel documents | 24 | 6 / 144 | 0 |
| step `q1-w2-b`: items, after allow rules | up to 24 | 12 / 288 | 4 per outlet, 96 |
| both | | **18 / 432** | 96 |

With fewer outlets in step `b` the builder gives more articles per outlet (`min(6, 96 // outlets)`), never more than 12 requests.
Step `a` reads at most two channels per outlet. A limit of a canary is 24 outlets and 100 article requests.

## 2. Before anything

All commands run in the **primary checkout** on `main`, in Git Bash, never in a worktree (the access holds are derived from the
runtime workspace, which a worktree does not resolve).

1. The branch `sci/q1-qualification-waves` is merged into `main`, the gate passed, `main` is pushed.
2. No intake, no collection window and no other canary is running; `config/acquisition_policy.json` says `disabled`.
3. Today is inside the validity of the record (below: 2026-12-31 to 2027-01-03). **A record with `--issued-on 2026-12-31` is
   refused before 00:00 of that day**; arm after midnight, or issue with the day of arming.
4. Time: the two canaries of wave 1 took 97 and 88 minutes from arming to disarming (measured from the commit times of
   2026-12-30), with the full test suite run twice in each.

```bash
git status --porcelain                                  # empty
git fetch origin && git rev-parse HEAD origin/main      # equal
python scripts/intake_operator.py status
python scripts/storage_contract.py status               # RUNTIME available
```

Stops: any of the four not met.

## 3. Holds, fresh (no request)

```bash
python scripts/derive_access_holds.py --prepared-on 2026-12-31 --out config/source_discovery/access_holds_2026-12-31.json
python scripts/build_wave_qualification_proposal.py check-holds --proposal config/registry_review/q1_w2_proposal_2026-12-30.json --holds config/source_discovery/access_holds_2026-12-31.json
```

The second exits 1 and names the outlet when a hold reaches it: add `--exclude <outlet_id>` in section 5 and drop its `--only` in
sections 4 and 5. A hold is never lifted here. (On 2026-12-30, against the holds after wave 1: none.)

## 4. Desk check and dry run (no write)

Read `judgements_for_the_reviewer` of every outlet in the proposal. Identity and imprint are **not** shown against publishers' own
pages (gate G_IDENT), as in wave 1. An outlet with a doubt is struck.

```bash
ONLY="--only bo_correo_del_sur --only bo_el_alteno --only bo_el_dia --only bo_el_potosi --only bo_la_patria --only bo_urgente_bo --only bo_vision_360 --only sv_contrapunto --only sv_diario_el_salvador --only sv_diario_la_huella --only sv_diario_la_pagina --only sv_focos --only sv_gatoencerrado --only sv_periodico_el_pais_santa_ana --only uy_caras_y_caretas --only uy_correo_de_punta_del_este --only uy_diario_atlas --only uy_diario_cronicas_mercedes --only uy_diario_la_noticia --only uy_diario_norte --only uy_hoy_canelones --only uy_la_prensa --only uy_subrayado --only uy_telenoche"
python scripts/apply_registration_proposal.py --proposal config/registry_review/q1_w2_proposal_2026-12-30.json --approved-by "dry run, no approval" $ONLY
```

Expected (tried on 2026-12-30): 24 registered, 39 new channels, policy version unchanged (`canary/2026-10-10.1`),
`written: false`. Stops: `ProposalError`.

## 5. Issue the record, register, test, commit once, push

```bash
python scripts/build_wave_qualification_proposal.py authorization --step read --proposal config/registry_review/q1_w2_proposal_2026-12-30.json --authorization-id DOA-2026-12-31-1 --label q1-w2-a --issued-on 2026-12-31 --valid-until 2027-01-03 --holds config/source_discovery/access_holds_2026-12-31.json --out config/operator_authorizations/2026-12-31_source-qualification-w2.json
python scripts/apply_registration_proposal.py --proposal config/registry_review/q1_w2_proposal_2026-12-30.json --approved-by "Claude Code agent commissioned with the operator's order of 2026-12-30 (evening), in this repository under DOA-2026-12-31-1 (DELEGATED_OPERATOR_AUTHORIZATION; issued by Felix Tacke (operator of CO.PRE.PAN))" $ONLY --write
python scripts/gate_v1.py merge
git add -- config/outlet_registry.json config/registry_review/q1_w2_registration_<day>.json config/registry_review/outlet_review_package.json docs/corpus_supply/REGISTRY_REVIEW_PACKAGE.md config/source_discovery/access_holds_2026-12-31.json config/operator_authorizations/2026-12-31_source-qualification-w2.json
git status --porcelain                                  # nothing left unstaged
git commit -F <message file>
git push origin main
```

`<day>` is the day the `apply` command runs; it is in the command's output (`record`). The record is written once: one commit,
never edited. Stops: a refused command, a red gate. The pinned registry counts of the tests read the record
`q1_w2_registration_*.json` (as every `q1_*`), so no count is edited by hand; tried on 2026-12-30 with the 24 registered in this
worktree: 22 test modules that read the registry, 621 passed, 16 skipped, none failed (then restored).

## 6. Step a: the canary (arms and disarms itself)

```bash
python scripts/canary_operator.py --authorization config/operator_authorizations/2026-12-31_source-qualification-w2.json --wave q1-w2-a
```

Needs, stops, end state and recovery as in the wave 1 runbook §6 (`--disarm-only` after a killed run). The end state is read, not
assumed: `Disarmed: external_acquisition is 'disabled' in the file, in HEAD and on origin/main.` A failed step does not authorise
a second canary of the wave.

## 7. Evaluate, write allow rules (no request)

```bash
python scripts/evaluate_canary_run.py --run <run_id> --out docs/intake/qualification/q1_w2_a_evaluation_<run_id>.json
```

Then, from the preserved documents (read-only, `coprepan.pack.scan` / `read_body`): one reviewed entry per outlet in
`config/candidate_rules.json`, held against every same-host link those documents name, with a test as in
`tests/test_qa_candidate_rules.py`. An outlet with a hold, an unreadable listing or no decidable pattern gets no rule and does not
enter step `b`. `python scripts/gate_v1.py merge`, commit, push.

## 8. Step b: items (second record)

```bash
python scripts/derive_access_holds.py --prepared-on 2026-12-31 --out config/source_discovery/access_holds_2026-12-31_after_q1_w2_a.json
python scripts/build_wave_qualification_proposal.py authorization --step items --proposal config/registry_review/q1_w2_proposal_2026-12-30.json --authorization-id DOA-2026-12-31-2 --label q1-w2-b --issued-on 2026-12-31 --valid-until 2027-01-03 --holds config/source_discovery/access_holds_2026-12-31_after_q1_w2_a.json --outlet <id> --outlet <id> --out config/operator_authorizations/2026-12-31_source-qualification-w2-items.json
git add -- config/source_discovery/access_holds_2026-12-31_after_q1_w2_a.json config/operator_authorizations/2026-12-31_source-qualification-w2-items.json
git commit -F <message file>
git push origin main
python scripts/canary_operator.py --authorization config/operator_authorizations/2026-12-31_source-qualification-w2-items.json --wave q1-w2-b
python scripts/evaluate_canary_run.py --run <run_id> --out docs/intake/qualification/q1_w2_b_evaluation_<run_id>.json
```

The generator refuses an outlet without an allow rule or under a hold. Dated December articles are technical evidence only; they
never count into the Q1 corpus (order of 2026-12-30).

## 9. Preserve the deferred packs (later, a weekday)

The packs stay `PRESERVATION_PENDING`. Inside every gate of shared storage, once per receipt (with `PYTHONPATH=src`):

```bash
python -m coprepan.canary_driver preserve-deferred --receipt docs/canary/evidence/<run_id>/canary-receipt-<run_id>.json --out <file outside the checkout>
```

A registration or a qualification authorises no intake.

## 10. Later waves

One proposal per wave, at most 24 outlets; then sections 1 to 9 with the wave's names (`q1-w<n>-a`, `q1-w<n>-b`, new
authorisation ids).

```bash
# a prepared composition of programme outlets (waves 3 and 4)
python scripts/build_wave_qualification_proposal.py proposal --wave 3 --composition docs/intake/wave/q1_2027/q1_wave3_proposal_2026-12-30.json --prepared-on <date> --out config/registry_review/q1_w3_proposal_<date>.json
# new candidates of a later research: the candidate file is committed to the checkout first (its digest is pinned)
python scripts/build_wave_qualification_proposal.py proposal --wave 5 --candidates config/source_discovery/research/<candidates file>.json --research-id <id> --prepared-on <date> --out config/registry_review/q1_w5_proposal_<date>.json
```

From a candidate file only objects with `recommendation: qualify` and status `new` or `known_candidate` are taken (or those named by
`--research-id`); everything else is listed in `left_out` with its reason. A route counts only with an evidenced confidence, on the
outlet's own https host. The time zone must be a zone of the country (any IANA zone for an exile outlet).
