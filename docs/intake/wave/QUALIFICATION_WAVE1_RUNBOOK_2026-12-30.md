# Source qualification wave 1 (Mexico, Nicaragua): runbook for 2026-12-30

| Field | Value |
|---|---|
| Date | 2026-12-28 |
| Status | **prepared offline; nothing is registered, issued, armed or requested** |
| Commission | the operator's order of 2026-12-28: "Anschließend El Observador nachverarbeiten und die bereits autorisierte Quellenqualifikation für Mexiko und Nicaragua durchführen." |
| Plan | [qualification plan, section 8](../../corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.2.md), wave 1; [CPD-0080](../../decisions/CPD-0080_source-population-and-admission.md) |
| Mechanism | that of 2026-12-17 ([run report](../../agent-runs/2026-12-17_coprepan-source-qualification-adaptive-repair-targeted-intake.md)); canary runbook [§11](../../canary/RUNBOOK.md) |
| Files | proposal `config/registry_review/q1_mx_ni_proposal_2026-12-28.json`; [draft record](QUALIFICATION_WAVE1_AUTHORIZATION_DRAFT_2026-12-30.json); `scripts/build_wave_qualification_proposal.py` |

## 1. Scope

| | outlets | requests at most, per outlet / all | article requests at most |
|---|---:|---:|---:|
| step `q1-mxni-a`: read the listings | 22 | 6 / 132 | 0 |
| step `q1-mxni-b`: items, after allow rules | up to 22 | 12 / 264 | 4 per outlet, 88 |
| both | | **18 / 396** (plan: 18 / 432) | 4 per outlet (plan: 8) |

- Every channel of the wave is an HTML listing and no allow rule exists, so step `a` requests no article. Articles come in step `b`,
  under a second record written after step `a`.
- 4 article requests per outlet follow from the driver's ceiling of 100 item requests per canary. Up to 8 would need step `b` in two
  canaries of at most 12 outlets, with two records.
- Step `a` reads at most two channels per outlet: the third tag listing of El Sol de México is registered and not read.
- Not in the wave: **Animal Político** (registered; its new host is not identified; not asked) and **El Informador** (terms review
  first; in the proposal, struck from `--only`). The delivery names a terms page on the publisher's site; its text is not in the
  repository and reading it is left to the operator.

## 2. Before anything

All commands run in the **primary checkout** on `main`, in Git Bash. The canary never runs from the integration worktree.

Needs, each checked, none assumed:

1. `in10` is finalised and disarmed: `python scripts/intake_operator.py status` shows no running intake, and
   `config/acquisition_policy.json` says `"external_acquisition": "disabled"`. (On 2026-12-28 the branch carries `enabled`, the
   state of the running wave.)
2. The integration branch is merged into `main`, the full suite passed, `main` is pushed.
3. The El Observador reprocessing the order places first is finished.
4. Today is inside the record's validity (drafted: 2026-12-30 to 2026-12-31). The canary runs the full test suite twice; the
   2026-12-17 run met a time-of-day dependent test between 01:15 and 07:45, so do not arm in that window.

```bash
git status --porcelain                                  # empty
git fetch origin && git rev-parse HEAD origin/main      # equal
python scripts/intake_operator.py status
python scripts/storage_contract.py status               # RUNTIME available
```

Stops: any of the four not met.

## 3. Holds, fresh (no request)

```bash
python scripts/derive_access_holds.py --prepared-on 2026-12-30 --out config/source_discovery/access_holds_2026-12-30.json
python scripts/build_wave_qualification_proposal.py check-holds --proposal config/registry_review/q1_mx_ni_proposal_2026-12-28.json --holds config/source_discovery/access_holds_2026-12-30.json
```

The second exits 1 and names the outlet when a hold reaches it. Add `--exclude <outlet_id>` for each such outlet in section 5 and
leave it out of the `--only` list in section 4. A hold is never lifted here.

## 4. Desk check and dry run (no write)

Read `judgements_for_the_reviewer` of every outlet in the proposal. Identity and imprint are **not** shown against publishers' own
pages (gate G_IDENT); as on 2026-12-17 the registration is then the agent's and stays to be confirmed by the operator. An outlet
with a doubt is struck (`--exclude` and no `--only`).

```bash
ONLY="--only mx_am --only mx_amapola --only mx_aristegui_noticias --only mx_diario_de_yucatan --only mx_el_debate --only mx_el_diario_de_juarez --only mx_el_imparcial --only mx_el_sol_de_mexico --only mx_imagen_del_golfo --only mx_nvi_noticias --only mx_pulso_diario_de_san_luis --only mx_vanguardia --only mx_zeta --only ni_100_noticias --only ni_agenda_propia_nicaragua --only ni_dario_medios_internacional --only ni_divergentes --only ni_la_lupa_feminista --only ni_la_mesa_redonda --only ni_nicaragua_actual --only ni_onda_local --only ni_radio_vos"
python scripts/apply_registration_proposal.py --proposal config/registry_review/q1_mx_ni_proposal_2026-12-28.json --approved-by "dry run, no approval" $ONLY
```

Result on 2026-12-28: 22 registered, 26 new channels, policy version unchanged (`canary/2026-10-10.1`), `written: false`; the
whole proposal without `--only`: 23 and 27. Stops: `ProposalError` (an id or host is taken in the meantime).

## 5. Issue the record, register, test, commit once, push

The record is **generated directly to its final path**, not copied from the draft, so that holds, date and policy version are those
of the day. It is written once: one commit, never edited.

```bash
python scripts/build_wave_qualification_proposal.py authorization --step read --proposal config/registry_review/q1_mx_ni_proposal_2026-12-28.json --authorization-id DOA-2026-12-30-1 --label q1-mxni-a --issued-on 2026-12-30 --valid-until 2026-12-31 --holds config/source_discovery/access_holds_2026-12-30.json --out config/operator_authorizations/2026-12-30_source-qualification-mx-ni.json
python scripts/apply_registration_proposal.py --proposal config/registry_review/q1_mx_ni_proposal_2026-12-28.json --approved-by "<issued_to of the record> under DOA-2026-12-30-1 (DELEGATED_OPERATOR_AUTHORIZATION; issued by <issued_by of the record>)" $ONLY --write
```

```bash
python -m pytest -q -p no:cacheprovider
git add -- config/outlet_registry.json config/registry_review/q1_mx_ni_registration_2026-12-30.json config/registry_review/outlet_review_package.json docs/corpus_supply/REGISTRY_REVIEW_PACKAGE.md config/source_discovery/access_holds_2026-12-30.json config/operator_authorizations/2026-12-30_source-qualification-mx-ni.json
git status --porcelain                                  # nothing left unstaged
git commit -F <message file>
git push origin main
```

The registration record's file name carries the day the command runs. `acquisition_policy.json` and `candidate_rules.json` are
rewritten with identical bytes (tried in a scratch copy). Pushing `main` publishes every local commit of `main`.
Stops: a failed test (do not arm; repair first); a refused `apply`.

The registry's pinned counts in the tests read the registration record `q1_mx_ni_registration_*.json`, so no count is edited by
hand. Tried on 2026-12-28 in a scratch copy with the 22 registered: the whole suite in the shared interpreter had seven failures,
all from those pinned expectations (`test_readiness`, `test_canary_findings`, `test_registry_profile`,
`test_discovery_portfolio`); with the repaired tests the affected files pass. The whole suite was not repeated there after the
repair, and the CSD tests are skipped in that interpreter. It took 6 to 10 minutes per third, three thirds in parallel; the canary
tool runs it in one process, twice.

The portfolio files `2026-12-27.2` are **not** rebuilt: with these outlets registered, the builder's wave 1 no longer holds both
countries and its own test fails. A new portfolio version is separate work.

## 6. Step a: the canary (arms and disarms itself)

```bash
python scripts/canary_operator.py --authorization config/operator_authorizations/2026-12-30_source-qualification-mx-ni.json --wave q1-mxni-a
```

Needs: clean tree, `HEAD` = `origin/main`, switch `disabled`, runtime workspace with 20 GiB free, the CO.RA.PAN advisory not
degraded. It makes the arming commit, tests, baseline, preflight, run, verification, evidence commit, disarm and push.

Stops (each disarms): record not written once, modified or unpushed; proposal digest differs; canary not exactly the wave or above a
limit; policy version not named; out of date; wave already frozen; a test fails; baseline not `READY_TO_FREEZE`; preflight not
`READY`. A block, 401, 403, 429, CAPTCHA or bot challenge stops that path, is recorded as a hold and is not retried.

**End state, to be read, not assumed:** the output says `Disarmed: external_acquisition is 'disabled' in the file, in HEAD and on
origin/main.` Exit 2 or `NOT DISARMED CLEANLY`, or a killed process:

```bash
python scripts/canary_operator.py --disarm-only
git show origin/main:config/acquisition_policy.json | grep external_acquisition     # "disabled"
```

A failed step does not authorise a second canary of the wave; that needs a new record from a new commission.

## 7. Evaluate, write allow rules (no request)

```bash
python scripts/evaluate_canary_run.py --run <run_id> --out docs/intake/qualification/q1_mxni_a_evaluation_<run_id>.json
```

Then, by hand (no ready command exists): read the preserved listing pages from the runtime workspace read-only
(`coprepan.pack.scan` / `read_body`), add one reviewed entry per outlet to `config/candidate_rules.json`, held against every
same-host link those pages name, with a test as in `tests/test_qa_candidate_rules.py`. For El Sol de México the pattern is bound to
`/elsoldemexico/`. An outlet with a hold, an unreadable listing or no decidable pattern gets no rule and does not enter step `b`.
Dead or duplicate channels may be disabled in the policy, which changes what the next record has to name. Full suite, commit, push.

## 8. Step b: items (second record)

```bash
python scripts/build_wave_qualification_proposal.py authorization --step items --proposal config/registry_review/q1_mx_ni_proposal_2026-12-28.json --authorization-id DOA-2026-12-30-2 --label q1-mxni-b --issued-on 2026-12-30 --valid-until 2026-12-31 --holds <holds file derived after step a> --outlet <id> --outlet <id> --out config/operator_authorizations/2026-12-30_source-qualification-mx-ni-items.json
```

Derive the holds again first (section 3, another file name). Commit the record once (and the holds file), push, then:

```bash
python scripts/canary_operator.py --authorization config/operator_authorizations/2026-12-30_source-qualification-mx-ni-items.json --wave q1-mxni-b
python scripts/evaluate_canary_run.py --run <run_id> --out docs/intake/qualification/q1_mxni_b_evaluation_<run_id>.json
```

Needs and stops as in section 6; the generator also refuses an outlet without an allow rule or under a hold. Qualification follows
the criterion of 2026-12-17: dated, extractable articles of the running quarter in the sample. After 2026-12-31 the running quarter
is 2027-Q1 and the record has expired.

The packs stay `PRESERVATION_PENDING`. Later, on a weekday, inside every gate of shared storage, once per receipt:

```bash
python -m coprepan.canary_driver preserve-deferred --receipt docs/canary/evidence/<run_id>/canary-receipt-<run_id>.json --out <file outside the checkout>
```

(with `PYTHONPATH=src`).

## 9. Records afterwards

One run report for the whole run (the run's owner), the disarmed state read back, the holds that arose, per outlet the requests and
the result. Still open after it: the outlet profiles of CPD-0080 for the new outlets (none is assigned here; the side table under
`config/outlet_profiles/` is per registry version) and a new portfolio version. A registration or a qualification authorises no
intake.
