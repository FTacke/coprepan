# CPD-0065 — Asynchronous preservation worker with receipts, and bounded reads of the finalizer (implemented offline, not activated)

| Field | Value |
|---|---|
| Date | 2026-12-19 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Decided by | the operator commissioned the architecture in the brief of 2026-12-19 ("Asynchronous Preservation & Intake Performance Consolidation"); the design choices below were made by the commissioned agent within that brief, on the measurements of `in7-20261218-24h`. **Activation is not decided**: it needs the operator's explicit production activation |
| Kind | acquisition architecture · intake controller · preservation · verification |
| Builds on / amends / supersedes | builds on CPD-0009 (one writer per workspace), CPD-0033 (bounded shared I/O), CPD-0035/CPD-0036 (maintenance and deferred preservation), CPD-0037 (incremental checks), CPD-0051 (slow share), CPD-0059/CPD-0060 (adaptive intake, exchange units). Supersedes the stage-2 proposal of `docs/intake/preservation_async_design_2026-12-18.md` (its stage 1 stays as the fallback route). Does not amend CPD-0037's finalizer audit |
| Does not change | the storage contract; the ledger's record format and hash-chain semantics; fixity, provenance, backup, protection and release rules; any plan, authorisation, ceiling, hold or rights reservation; `external_acquisition` (`disabled`) |

## Context

In `in7-20261218-24h` the controller preserved sealed packs itself, in front of its first request: three cycles waited 4,751 to 5,874 s and
made no item request (4.4 h of the wave), because 28 to 35 s per pack on the slow share met a 512-pack night backlog. The previous `/6`
moved the catch-up into the idle tail, but the controller still did the share I/O, could still preserve synchronously in
`_finish_open_packs()` and in the cycle's step 3, could stall when the pending bounds blocked acquisition and only it could reduce the
backlog, and the finalizer needed about 3 h without timing.

## Decision

1. **A separate preservation worker** (`src/coprepan/preservation_worker.py`, `scripts/preservation_worker.py`) preserves sealed packs
   handed over by the controller and writes one receipt per pack after re-reading both masters past the client cache. It never writes the
   ledger and never takes the workspace's writer lock. **The controller remains the ledger's only writer** and applies a receipt (a local
   check) to make a pack `RAW_PRESERVED`; the existing derivation then runs unchanged. Ownership, protocols and the failure matrix are in
   `docs/intake/preservation_async_design_2026-12-19.md` §2.
2. **`intake-controller/6`** does no share transfer when it hands over (start, cycle, `_finish_open_packs`, finalize): a bounded pass of at
   most 45 s before the first request, the rest in the idle tail; a pending-bound stall is lifted by the worker or, if none is alive, by
   the bounded inline catch-up. A `/5` plan is unchanged. Nothing in a plan or authorisation names `/6` yet.
3. **The finalizer reads less and says what it spent**: one scoped record scan (falling back, and saying so), one ledger replay, one
   resolved manifest cache, units reconciled for the intake's packs only, per-stage seconds in the receipt. The read-back of every master on
   the share is kept. Replacing the finalizer's local audit by the incremental check's state (D-F1) is **not** done and is left to the
   operator, because CPD-0037 states that audit.
4. **Receipts, not several ledger writers** (D-W1), the resource policy's budgets (D-W2), no share comparison when applying (D-W3), units
   per run, published after every apply step (D-W4, Session E's agreement). The worker is **not scheduled and not registered**.
5. **The 70 qualification fetches stay on the deferred path** (`canary_driver preserve-deferred`, a weekday, CPD-0036); the worker does not
   take packs of outlets outside the intake plan.
6. The comparison of `/5`, previous `/6` and the worker is a **model** (`scripts/simulate_preservation_modes.py`) calibrated to in7; it is
   not a production measurement. The production proof is a separate, operator-started intake (`in8`), with acceptance criteria in the
   design document §9.

## Alternatives considered

- **A ledger with several writers (the controller and the worker both append):** rejected for now (D-W1); it changes the single-writer
  contract of CPD-0009 and the recovery rules for a gain the receipts give without it.
- **Stage 1 only (the idle tail):** kept as the fallback route; it still leaves the share I/O in the controller and cannot lift the
  pending-bound stall by itself.
- **Several worker streams:** rejected; CO.RA.PAN asks for one stream, and the 28 to 35 s per pack are the share's, not the process's.
- **Replacing the finalizer's master read-back by earlier records:** rejected; a record made earlier is not the read now.
- **Per-(run, outlet) units:** not done; Session E asked not to.

## Consequences

- Offline: 40 new tests (worker, controller with the worker, finalizer reads, body-less packs, CLI, model) and one time-of-day test fixed.
- Activation needs: an operator decision; a plan naming `/6` under a new authorisation record; the worker started by the operator;
  D-W5 (scheduling); the acceptance criteria of the design document §9. Until then nothing runs differently.
- Two additive keys in the details of a `RAW_PRESERVED` transition (`applied_from_receipt`, `verified_by`) and the layout
  `work/preservation_worker/`; Session E's readers need no change and are to be told when the first such transition is written.

## Not decided here

- Activation of the worker or of `intake-controller/6` on any real intake; its scheduling (D-W5).
- D-F1: the finalizer's local audit (CPD-0037).
- Per-outlet units; the unit builder and the authorisation field for qualification runs (Session E).
- Power-failure behaviour (not qualified).
- Whether the share serves the worker's single stream beside the intake's reads as modelled (pending production proof).
