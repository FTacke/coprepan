# 2026-12-19 — CO.PRE.PAN readiness for the next larger acquisition under asynchronous preservation (Session D)

```text
Status:              PARTIAL. Verdict for the next acquisition: NOT READY, with two operator acts and one weekday step open (section 2). Everything that
                     can be prepared offline is prepared and tested; nothing was started, armed or registered.
                     It does not claim: that the worker works on the real share (no production proof); that the selection repairs raise the yield
                     (offline-tested, effect not measured); that the 70 qualification fetches are preserved (a Saturday: no maintenance; not attempted);
                     that any hold, access protection or rights reservation changed (none did).
run_started_at:      2026-12-19 (Europe/Berlin), first clock reading kept; not read at the true start
run_ended_at:        2026-12-19, see the merge commit
timezone:            Europe/Berlin
Kind:                preflight + implementation + offline qualification + documentation
EXTERNAL_API_USAGE = NONE. Publisher requests: NONE. PRESERVATION share: not read, not written. SPOOL, RUNTIME store: read only (spool status, no write).
                     No worker process started, no scheduled task registered, no acquisition armed, no plan or authorisation written.
Branch / worktree:   ops/acquisition-readiness-2026-12-19, worktrees/coprepan/acquisition-readiness (from main 1ebff1f)
```

## 1. Brief

`Bereite CO.PRE.PAN auf die nächste größere Acquisition unter der neuen asynchronen Preservation-Architektur vor` (given in German): preflight; prepare the separate
preservation worker for regular operation independent of VS Code; repair the selection findings of the qualification report (El Telégrafo, Es Noticia, Diario
Cambio, Noroeste, comparable sources); complete CPD-0064; secure the pending qualification packs in the next permitted window; draft a not-armed plan; end with a
READY / NOT READY finding. No acquisition, no hold lifted, no additional publisher request.

## 2. Result and finding: **NOT READY** (three items)

| # | Open item | Who / when | Why it is not done here |
|---|---|---|---|
| 1 | Arm `in8`: a plan derived from `main` with its own baseline, and a new `DIA` record naming its digest | operator | an authorisation is the operator's act; the old baseline digest of `in7` no longer matches `config/candidate_rules.json` and the registry |
| 2 | Start the worker (D-W5); optionally register the logon task | operator | an activation step; the task installer is written and never run |
| 3 | Secure the qualification packs (`scripts/preserve_qualification_backlog.py`) | any weekday after the 08:00 backup, outside the quiet windows | 2026-12-19 is a Saturday (`SCHEDULED_PAUSE`); the gates decide, nothing was attempted |

Everything else needed to arm is prepared: supervised start and stop, the readiness check, the measurement of the gain, the selection repairs, the profile
flag, the plan. Operator decisions that are *not* blocking are listed in the plan ([section 5](../intake/next_acquisition_plan_2026-12-19.md)).

## 3. Preflight (2026-12-19, measured)

* `main` = `origin/main` = `1ebff1f`, clean. Worktrees of other sessions untouched. AGENTS.md, `docs/STATUS.md`, the reports of 2026-12-17/19 (Sessions D and E) read.
* Processes: no CO.PRE.PAN process; the running Python processes belong to CO.RA.PAN. Scheduled tasks present: `COPREPAN_PreservationBackup` (weekdays 08:00), CSD tasks,
  `CoPrepan-ScientificProcessing` (all `Ready`); no `coprepan-intake-*`, no worker task.
* Storage: `scripts/storage_spool.py status` 08:01Z: share advisory `SHARE_NORMAL` (probe 0.64 s); 11 pending packs only in the workspace, 514 spooled packs (1,028 objects, 131 MB),
  oldest 2026-12-18; maintenance held (`SCHEDULED_PAUSE`: Saturday).
* Operator decisions open (from the reports): D-W5 (worker scheduling), D-F1 (finalizer's local audit), Session E's D1 to D3; none blocks this run's offline scope.

## 4. Work done

### 4.1 Worker operation (Sonnet High; reviewed by the lead through the test run)
* `scripts/preservation_worker_supervisor.py` (`start`, `supervise`, `stop`, `status`): detached, no console; refuses a second supervisor and an orphan worker; refuses a leftover STOP
  file unless `--clear-stale-stop` and nothing alive; restart after a crash with backoff 10 s doubling to 300 s, given up after 8 falls in a row; `stop [--intake ID] [--require-drained]`
  writes STOP, waits, confirms that no process holds a lock.
* `scripts/preservation_worker.py readiness [--phase pre-arm|post-disarm] [--expect-task absent|present]`: PASS / FAIL / INFO per prerequisite, local reads only, never resolves the share.
* `scripts/install_preservation_worker_task.ps1` (`-Plan` default, `-Install`, `-Uninstall`, `-Status`): **written, never run**; logon trigger only.
* **Defect found and fixed:** `_run_step` wrote `status.json` only at the end of a step, so a worker killed mid-step forgot the hourly budget already spent and could exceed it by up to one step (50 packs) after
  a restart. It now writes after every pack; the new test fails without the change.
* `scripts/measure_async_gain.py`: offline, read only; criteria 1 to 6 of design §9 as PASS / FAIL / NOT_MEASURABLE; the `in7` baseline is labelled (5,874 s and 15,708 s measured in the receipt; the finalizer's 3 h approximate).
  Two defects found by its tests and fixed (a render crash; an empty ledger reported as PASS).
* Arm and disarm order: [design §8.1](../intake/preservation_async_design_2026-12-19.md). Fixity, backup and the storage contract are unchanged; nothing was weakened.
* Not closed: power failure is unqualified (as for the workspace); a real detached start of the whole chain was not run (needs real roots); the share's behaviour under the worker's single stream is unproven.

### 4.2 Selection repairs (Sonnet Medium)
* **`uy_el_telegrafo`:** item URLs `/2026/11/<slug>` carry year and month only; the day-path test needed a day, and the `archive` channel kind was never upgraded, so 0 requests. `quarter.url_path_month`: a month wholly before the quarter is
  `EARLIER`, after today `FUTURE`, inside the quarter `UNKNOWN_PLAUSIBLE` (basis `url_path_month`); never `CURRENT`, so the fetched page's own date still decides and the scientific publication-date check is untouched
  (`publication_date.py` unchanged). A published statement, a pre-quarter `lastmod` and a day-path date keep priority. No blanket upgrade of a channel kind.
* **`pr_es_noticia`:** plausible candidates were ordered only by first listing. They are now ranked by date evidence (URL month, then sitemap `lastmod` in the quarter newest first, then the rest); `lastmod` only ranks, it is never a publication date.
  Why es_noticia lost the clarify draw in `in7` stays a **hypothesis** (its country level not `BELOW`; the 10 % clarify share with no backlog picks; the pick order), because the request log was not replayed. Whether its sitemap carries `lastmod` is unknown.
* **Fair clarify allocation:** `quarter_intake.fair_clarify_slots` (a minimum share per outlet with candidates, at most half of the slots to one outlet) is implemented and tested but **not wired** into `intake_adaptive.cycle`: the cause of the starvation is unproven, and a
  controller-allocation change belongs after `in8` has measured the tier. The exact wiring is recorded by the agent (`cycle()` lines 260 and 309-310) and can be applied on a decision.
* **`mx_noroeste`:** the outlet had no entry in `config/candidate_rules.json`, so every section-page candidate was `DEFERRED`. An allow rule from the article form evidenced by nine URLs (six measured in `qa-1`, three sourced) was added, with feeds and `/wp-json` rejected; 6 tests. Its fit to the whole
  `/culiacan` listing could not be checked without the store. The access-class question (19 of 21 pages declare `isAccessibleForFree: false`) is an **operator policy question**, not touched.
* **`uy_diario_cambio`:** no reliable date source exists in the repository's evidence (no feed or sitemap channel, robots 403, a widget date identical on all pages); it stays `HELD_PUBLICATION_DATE`. A three-step request plan, each step needing authorisation, is in
  [the evidence plan](../intake/qualification/diario_cambio_date_evidence_plan_2026-12-19.md). The 121 `/index.php/<slug>` candidates are **not** admitted by an allow rule (90 would be duplicates); the registry's `strip_path_prefixes` identity rule is the mechanism, after a byte comparison of the 90 twin pairs that needs store access.
* **Comparable sources:** `cr_el_observador`, `sv_diario_el_mundo`: their loss is the clarify budget, not a rule; `sv_diario_el_mundo`'s allow rule knows four sections (a hypothesis that others are rejected, unverified); `pr_claridad`, `es_el_mundo`, `uy_ladiaria`, `cr_la_nacion`, `co_el_nuevo_siglo`: no config selection error; their yield depends on the access policy.

### 4.3 CPD-0064 implemented (Sonnet Medium)
Optional outlet field `editorial_profile` (`regional_general_daily`, `exile_press`, `weekly_press`: `yes`/`no`/`unverified`; `admission_condition`: `none_recorded`/`own_editorial_material_only`), closed vocabulary, fail-closed validation, accessor, vocabulary in
`TERMINOLOGY_AND_NAMING.md` §5.5.1 and `docs/corpus_supply/INDEX.md` §4, assignment record `config/registry_review/cpd0064_profile_assignment_2026-12-19.json` with the registry digests before and after, `scripts/assign_outlet_profiles.py`, 35 tests. Set only where the record decides:
`uy_diario_cambio` and `uy_el_telegrafo` regional general daily = yes; `pr_claridad` no and weekly = yes; five national dailies no; `cu_cibercuba`, `cu_diario_de_cuba`, `cu_cubanet` exile = yes; `mx_noroeste`, `pr_es_noticia`, `mx_chiapas_paralelo`, `cr_delfino_cr` and the other Cuban outlets `unverified`
(`mx_chiapas_paralelo` carries `own_editorial_material_only`). Every outlet without an entry reads as `unverified`. **Not done on purpose:** the profile does not reach the pinned `crosscorpus-analysis/v1` outlets table or the sealed CSD `OUTLET` columns (a contract change; a test pins the unchanged row). No admission, ownership or independence claim; no hold touched.

### 4.4 Frozen evidence kept valid
`config/candidate_rules.json` and the registry changed, so the frozen `BASELINE_FROZEN_2026-12-17_in7-20261218-24h.json` (pins sha `f982813c…`) no longer matches the live files: it is frozen evidence, **not edited**, and cannot start a new intake (a new baseline is part of arming). `test_derive_intake_plan` re-derives the frozen `in7` plan; it now reads the rules of that time from a byte copy
(`tests/fixtures/derive/candidate_rules_in7_2026-12-18.json`, documented in the fixtures README) instead of the live file, so the plan's reproducibility is still tested and not weakened.

## 5. The pending qualification packs (item 4 of the brief)

Not attempted: a Saturday is a `SCHEDULED_PAUSE`, and `canary_driver.preserve_deferred` refuses before any contact outside a weekday, in the quiet windows, without a current backup or with the share gate closed. The wrapper `scripts/preserve_qualification_backlog.py` runs it for the three 2026-12-17 qualification receipts (28 packs: 9, 8 and 11) in order, writes one record per
step under `<RUNTIME>/work/preserve_deferred/`, makes no publisher request and stops at the first held gate. After it: `scripts/qualification_import.py census` (Session E's tool) lists the deliverable articles; the references go to Session E, which owns the unit builder and the authorisation question (D3, `DOA-2026-12-17-1/-2` authorise requests, not scientific processing).
Session E's last census (before preservation): `qa-1` 12 and `qa-2` 6 deliverable, `qr-1` 0 (30 waiting, 18 pending). **Open until a weekday.**

## 6. Plan of the next acquisition

[`docs/intake/next_acquisition_plan_2026-12-19.md`](../intake/next_acquisition_plan_2026-12-19.md): 72 h, `intake-controller/6` with the worker, the `in5` protection limits unchanged (20,000 per 24 h, 60,000 in total). Deficit to 2 M BODY words per country after `in7`: 22,823,479 words (arithmetic on the in7 stock); at 335 words per item request about 68,000 item requests, more than a
72 h wave under the unchanged limits can make (about 38,000 in `in5`): the wave is the measurement of what is reachable, not a promise to close the deficit. The derivation command was dry-run into a scratch file (81 outlets, 128 channels); no plan was written to the repository.

## 7. Verification

| check | result |
|---|---|
| new and changed tests (worker 44 new + 1 budget test, selection 9 + 6, profile 35, supervisor/readiness/measure included) | pass (see the agents' counts below) |
| agents' targeted runs | worker set 234 passed; quarter set 37 passed; selection rules and neighbours 289 passed, 8 skipped; registry-touching suites 540 passed, 9 skipped |
| `test_derive_intake_plan` after the fixture | 4 passed |
| full suite on the integrated tree | **2,824 passed, 20 skipped, 0 failed** (13 min 50 s, `--basetemp` on `C:`, 2026-12-19, measured); the 20 skips are the baseline's |

Known skips (8 to 9): the `phase3` extra is not installed (7 in `test_extractor_candidates`); inventory-built-from-an-earlier-registry skips (`test_discovery_portfolio`, `test_source_discovery`, `test_source_qualification`): the registry and `candidate_rules.json` changed, so the portfolio inventory
(`config/source_discovery/portfolio/inputs.json`) would need to be rebuilt with `--write`: an operator step, not done.

## 8. Remaining limits

1. No production proof of the worker; the finalizer's 3 h in `in7` stays unexplained until `stage_seconds` of `in8`.
2. The effect of the selection repairs on yield is unmeasured; the clarify-tier starvation cause is a hypothesis.
3. `mx_noroeste` and `uy_ladiaria` words depend on an operator access-policy decision ("declared not free, complete text served"); the held outlets of CPD-0048 stay held.
4. The portfolio inventory and the `in7` baseline digest no longer match; a new baseline is created when `in8` is armed.
5. The qualification packs are not yet preserved (a weekday).

## 9. Collaboration

Session E (`COPREPAN_Session E`) asked four questions on 2026-12-19 and was answered (runs, pending state, no unit written by me, no change on `main` by me; the unit builder stays theirs); the interface is unchanged: `RAW_PRESERVED` only, ledger chain unchanged.
After the weekday step the unambiguous references of the deliverable articles go to Session E. Four Sonnet subagents (one High for the worker, three Medium for selection, config and the profile) worked on disjoint files; their first runs were refused by an inherited plan mode and were redone after it ended; no double reviews.

## 10. Closing facts

The order is: commit, publish the report, merge, push, remove the worktree last; the last step cannot be recorded in a file that precedes it and is confirmed in the operator message.

* **Report published on `main`:** with `scripts/publish_run_report.py` (status PARTIAL, ref `ops/acquisition-readiness-2026-12-19`); a report on `main` is not a merge.
* **Committed on:** branch `ops/acquisition-readiness-2026-12-19` (from `main` 1ebff1f), explicit pathspecs, no `git add -A`.
* **Merged into `main`:** a normal merge, no force; the content is code, tests, configuration (`candidate_rules.json`, the registry's profile data), documentation. No hold lifted, nothing adopted, nothing armed.
* **Pushed:** `main`, without force.
* **Worktree removed:** `scripts/worktree_closure.py remove` as the last step.
* **Tree classification:** every changed or untracked entry of the worktree is committed; scratch files (`D:\ClaudeTmp\...`: the dry-run plan, the deficit script, the full-suite log) stay outside git and are temporary.
