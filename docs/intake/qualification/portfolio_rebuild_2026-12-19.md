# Source discovery portfolio: rebuild 2026-12-19.1

Status: IMPLEMENTED offline (derived files only). No network, no registry, hold, policy, plan or authorisation was changed.

## What was done

`output_version` in `config/source_discovery/portfolio/inputs.json` was raised from `2026-12-17.2` to `2026-12-19.1`
(the only edit to that file), and `python scripts/build_discovery_portfolio.py --write` produced a new version:

- `config/source_discovery/portfolio/portfolio_inventory_2026-12-19.1.json`
- `config/source_discovery/portfolio/qualification_program_2026-12-19.1.json`
- `docs/corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-19.1.md`

Versions `2026-12-17.1` and `2026-12-17.2` are superseded and kept byte-identical. The research files and their
pins, the frozen baselines and the review layer are untouched. `--check` passes for `2026-12-19.1`.

## Delta against 2026-12-17.2 (`--delta`)

`added 0, changed 0, removed 0, unchanged 450` (by `entry_key` and `entry_hash`: hypotheses, research records, routes).
The qualification program differs only in its `version` field. The inventory differs in `meta` (version, `inputs_sha256`,
the evidence digests below) and in the reconciliation block that reads today's repository state.

## Evidence digests that changed (as read by the builder, sha256)

The builder hashes the evidence files itself; `inputs.json` carries paths, not digests. Recorded in `.2` versus now:

| Evidence | `.2` | now | Why legitimate |
|---|---|---|---|
| `config/outlet_registry.json` | `ca36ae7d2de4` | `4027d6046a75` | Registrations and amendments of 2026-12-17 (qualification waves qa-1, qa-2, qr-1), then the `editorial_profile` field of CPD-0064 added to outlets (run of 2026-12-19, commit 5ccdd10). |
| `config/candidate_rules.json` | `81b6b58b9853` | `ecb9ad99ea65` | Allow rules for nine outlets (2026-12-17) and the `mx_noroeste` allow rule (`mx_noroeste-candidate-rules/v1`, 2026-12-19). |
| `config/acquisition_policy.json` | `97ce2395580f` | `fdb75e647af9` | `disabled_channels` grew by thirteen entries of the 2026-12-17 repairs (bo_lostiempos, cr_crhoy, cr_el_observador, mx_noroeste rss_r003, pr_es_noticia, uy_diario_cambio, uy_el_telegrafo); armed and disarmed around waves, left disarmed. |

All other pinned evidence (dispositions, October readiness, IN5 wave plan, IN5 scientific result, scientific holds,
access holds) is unchanged. No digest is unexplained. The `.2` files were already stale against the 2026-12-17 changes
of the registry, rules and policy (their drift is why the tests skipped); the rebuild reads the repository as it is.

## What this does not claim

Nothing in the portfolio is a registration, authorisation or measurement; routes stay `NOT_PROBED`.
