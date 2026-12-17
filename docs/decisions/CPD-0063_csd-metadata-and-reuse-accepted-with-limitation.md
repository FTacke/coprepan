# CPD-0063 — CSD layers `metadata` and `reuse` raised to `ACCEPTED_WITH_LIMITATION` by a declared restatement

| Field | Value |
|---|---|
| Date | 2026-12-17 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Decided by | the operator, 2026-12-17, about 09:55 (Europe/Berlin), verbatim: "Ja, reuse und metadata auf ACCEPTED_WITH_LIMITATION heben". Executed by the commissioned agent |
| Kind | cross-corpus dataset · layer admission status · specification change |
| Builds on / amends / supersedes | builds on CPD-0062 (clean baseline) and CPD-0060 (what the metadata components and `text-reuse/2` are qualified for); amends the layer statuses of the press specification `coprepan-press-csd/1-dev` (`press.spec_json`). Supersedes nothing |
| Does not change | any layer version, instrument, population, row or part content; the processing ledger and its labels; every scientific rule, gate and threshold |

## Context

The first binding CO.PRE.PAN CSD release is to be frozen from the clean-baseline working state `base-1` on 2026-12-17. A
release refuses a `PROVISIONAL` layer (contract §3.3/§3.5, `release.freeze` rule 6). In the press specification two layers were
`PROVISIONAL`: `documents/metadata` (`editorial-metadata/3`) and `relations/reuse` (`text-reuse/2`). The alternative already
built (`csd_press freeze --without-layer`) would leave both layers out of the release.

A part binds its layer's status (§3.3: `binds.status` enters the bound part id). A changed status is therefore a changed
specification (`spec_sha256`) and needs new parts for the same rows; `press_incremental` refuses a specification change as a side
effect of an intake (`release.check_continuation`).

## Decision

1. The admission status of the CSD layers `metadata` (`editorial-metadata/3`) and `reuse` (`text-reuse/2`) is
   `ACCEPTED_WITH_LIMITATION`. Their limitations stay as recorded: of the metadata components, section labels and agency credit
   are not usable, the AI declaration is (CPD-0060); `text-reuse/2` is a CANDIDATE instrument (CPD-0040) whose
   `near_identical`/`contained` relations are qualified for precision (CPD-0060).
2. **Nothing else changes**: no version, instrument, population or row.
3. **The CSD admission status is decoupled from the ledger label.** `scientific_processing` writes `"status": "PROVISIONAL"` into
   the `metadata` entry of a ledger row: the enrichment's state at processing time, write-once evidence. That label stays as it
   is, in the ledger and in the `decisions` table rows that copy it; no ledger row is rewritten. The layer status in the CSD
   specification is what a release may bind; it is set by a decision and applied by a declared restatement, never derived from
   the ledger.
4. **The change is a step of its own** (`csd_press restate-status`, `src/coprepan/csd/restate.py`): from the work index's head, a
   new working state in which every bound part of the two layers is re-bound under the new status. Its rows are read back and
   must give the old content digest; its binds must be the old ones but for the status. It is frozen with a declared
   `spec_change` (`from_spec_sha256` of the head, the reason naming this decision), and the index's head and validation record
   move to it in one transaction, so that the next intake continues from it without a rebuild. No row is recomputed; that the
   rows are byte-identical is proven per layer (`restate.layer_rows_digest`, both states).

## Alternatives considered

- **Leave both layers out of the first release** (`freeze --without-layer`): rejected by the operator; the layers are wanted in
  the release with their limitations.
- **Change the specification and rebuild from the ledger:** rejected; it recomputes every row for a label, and a rebuild is not
  needed when the rows are unchanged.
- **Change the specification and let the next intake carry it:** impossible by design; an intake continues only under its
  previous state's specification (CO.RA.PAN's chain defect of 2026-12-14).
- **Rewrite the ledger label to match:** rejected; the ledger is write-once evidence (AGENTS.md §10, §11).

## Execution on the workspace store (2026-12-17, measured)

`csd_press restate-status --state base-2 --layer metadata --layer reuse --status ACCEPTED_WITH_LIMITATION --decision CPD-0063`
(commit `986529a`), 10:06:29–10:07:08 local time:

| | |
|---|---|
| From | `base-1`, manifest `5577168e…cb7b8c`, spec `39d2263e…ebd0e2` |
| To | working state `base-2`, manifest `e9edbe94935261eb3ac3f3bf7c4df0bd8e274ed4a7f609808ab6258e73768991`, spec `406ef444ee6736960c0c9e5c675158893f30606df316cf0e8b98505c62481ede` (the code's `press.spec_json`) |
| Re-bound | `metadata` 29,633 parts / 29,633 rows, `reuse` 1,432 parts / 2,552 rows; 31,065 new parts in 2 staging segments (4,544,556 bytes); 355,819 parts unchanged; 386,884 bound |
| Rows | identical: `metadata` rows digest `e0f51cc5…0c7a51`, `reuse` `177a1e08…ba494d`, the same in both states |
| Freeze | full validation of 386,884 entries (the specification changed, nothing carried); 10.9 s; restatement 35.7 s in all |
| Index | head `base-2`, validation record under the new spec; the stored head binding equals `base-2`'s binding files and is proven; journal entry 2 `COMMITTED` (kind `restate`) |
| Verify | `verify --full` of `base-2`: `PASS` (27 objects, 386,884 parts, 2,552 relation rows, 3 declared references, 0 findings), 281.6 s, seal `base-2.json` |

## Not decided here

- The release itself (its id, members, decision record) and its freeze: a separate step under its own release decision.
- Any further qualification of the metadata components or of `text-reuse/2`; an instrument change of either layer.
- `PRODUCTION` status for any layer: CO.PRE.PAN has no production stack.

## Validation debt

The limitations named in point 1 remain. The restatement is proven on synthetic stores (`tests/test_csd_restate.py`) and on the
real store by the row proof and a full verification of the new working state (run report of the session, 2026-12-17).
