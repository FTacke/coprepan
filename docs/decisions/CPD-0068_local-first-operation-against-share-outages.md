# CPD-0068 — Local-first operation against temporary outages of the preservation share (active since 2026-12-22)

| Field | Value |
|---|---|
| Date | 2026-12-20 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Activation | **active since 2026-12-22**: merged as 1469224 after `in9b-20261220-48h` was finalized and disarmed and the full suite passed; resource policy `2026-12-20.1` in force, task `coprepan-preservation-watch` registered. Validation debt: no outage of several days, reboot with pending preservation or deferred start has been observed |
| Decided by | the operator commissioned the architecture in the brief of 2026-12-20 ("konsequent lokal arbeitende, gegenüber temporären NEW_FS-Ausfällen resiliente Produktionsarchitektur, analog zu den DEGRADED_LOCAL-Prinzipien von CO.RA.PAN"); the design choices below were made by the commissioned agent within that brief |
| Kind | storage · acquisition architecture · intake lifecycle · scientific processing |
| Builds on / amends | builds on CPD-0015 and CPD-0051 (outage spool, spool on another device), CPD-0033/CPD-0035 (bounded shared I/O, back-off), CPD-0036 (deferred preservation of canary waves), CPD-0053/CPD-0057/CPD-0060 (scientific processing, exchange units), CPD-0065 (preservation worker, receipts, the controller as the only ledger writer). **Amends** AGENTS.md §10 ("Extraction reads only objects that are `RAW_PRESERVED`") by one narrow, labelled exception (§3 below) and the resource policy (`2026-12-20.1`) |
| Reference | CO.RA.PAN 3.0 `docs/architecture/STORAGE_AND_RETENTION_POLICY.md` §13w/§13y (degraded production, CAPACITY offline policy), its decisions D149 and D164, `docs/architecture/NEWFS_ACCESS_RECOVERY.md` (read 2026-12-20, read-only) |
| Does not change | the meaning of `RAW_PRESERVED` (a verified master on the share); the ledger's record format and hash chain; the storage contract; fixity, backup, protection and release rules; holds, scientific criteria, publisher limits, plans, authorisations and ceilings; the single-copy pending bounds (`pending`: 5,000 packs / 5 GiB / 72 h); the NEW_FS logon routine (CO.RA.PAN's `newfs_recovery`, not reimplemented here) |

## Context

On 2026-12-20 the share was unreachable from about 00:40 (expired logon) to 10:51; the start of `in9b-20261220-48h` crashed at 01:13
with an uncaught `StorageRootUnreachable` after its local arming commit, and the wave started ten hours late. `in8-20261219-72h` stayed
armed for 2 h 11 min after its last request because its finalizer ran before the disarm. A survey of the code (2026-12-20) found the
share on the critical path at six places: the start (readiness, target identity, preflight), the finalizer, the release of spool
copies (never done by `intake-controller/6`; a non-empty spool then blocked the next start), the publication of units (only when every
item is `RAW_PRESERVED`), scientific processing (only units), and the worker's restart after a reboot (none).

## Decision

1. **Local states are named and bounded, never called preserved.** A pending pack whose sealed pack and index have a verified copy in
   the spool, on a volume other than the runtime workspace's, is **dual-copy** (`local_first.DUAL`); anything less is **single-copy**.
   Single-copy packs keep the unchanged `pending` bounds. Dual-copy packs are bounded by capacity: 15,000 packs, 16 GiB, the SPOOL
   free-space floor, and an age of 336 h that stops new requests; an age above 72 h is a risk signal (`preservation_risk`), not a stop
   (CO.RA.PAN's CAPACITY policy). Sizing from measurements of 2026-12-20 in `config/resource_policy.json` → `local_first.why`.
2. **Acquisition does not wait for the share.** With `local_first.start_without_share`, an authorised intake whose share is
   unavailable (an availability refusal only — a wrong marker, a read-only root, an unreachable spool or runtime still refuse) starts in
   `DEFERRED_LOCAL` mode when the local safety state permits: spool on its own volume and above its floor, runtime above its floor, the
   preservation debt within the bounds of §1, and a cached last verified identity of the configured target
   (`<RUNTIME>/state/preservation_target_identity.json`, written by every successful readiness check of a start). The baseline pins
   that identity with `identity_source: CACHED_LAST_VERIFIED`. Every refusal after arming ends in a clean disarm.
   An earlier intake no longer blocks a start once it is **closed out**: disarmed cleanly and its local close-out done (open packs of
   its outlets sealed, its unfinished runs closed, receipts applied, its units — regular or local — published, all without the share).
   Its preservation and finalization may still wait. One lock on `<RUNTIME>/intake` keeps the controllers, close-outs, drains and
   finalizers of all intakes to one ledger writer at a time; a running controller publishes the units of closed-out intakes beside it;
   the pending bounds of §1 apply to every pending pack of the workspace, not only to the running intake's outlets; a finalization
   waits while another intake is running or not closed out (its recovery diagnosis reads the whole workspace).
3. **Local scientific processing on dual-copy raw data, with the basis recorded.** A closed run whose items are `RAW_PRESERVED` or lie
   in verified dual-copy packs (the sealed pack re-verified against its seal, both spool copies re-hashed) is published as a **local
   unit** (`coprepan-exchange-local-unit/v1`, `units_local/`, write-once, `raw_basis: LOCAL_VERIFIED`). Scientific processing admits
   it under the same checks as a regular unit and records `delivery.raw_basis` in its ledger. This is the exception to AGENTS.md §10:
   *extraction and annotation may read a dual-copy local object, the result carries `LOCAL_VERIFIED`, and nothing derived from it is
   exported, released, built into the cross-corpus dataset or used for a deletion approval until the regular unit of its run is
   admitted* (`current_raw_basis` → `RAW_PRESERVED`); until then it is counted as `PRESERVATION_PENDING_LOCAL`. A document is not
   processed twice: the regular unit supersedes the local one, which stays as written. The stock counts local documents (so the
   adaptive country balance does not over-collect during an outage) and states them apart (`local_basis`).
4. **Preservation catches up by itself and idempotently.** The worker spools the whole queue while held (dual-copy packs skipped
   cheaply), preserves from the workspace when the share returns, and releases a spool copy only after its pack has a receipt and the
   master verifies on the share; the controller's drain releases the copies of packs preserved without a receipt (inline catch-up)
   the same way. One spool policy (ceiling 32 GiB, floor of `free_space_floor_gib.SPOOL`) for intake, worker and manual drain.
5. **Four phases, separately stated.** Acquisition end (the switch is disarmed at the first tick after the controller ended, before
   drain and finalization), preservation completion, scientific processing, and release eligibility (only a finalized intake with
   verification `PASS`) are separate states in the intake's status (`lifecycle`). A finalization that needs the share waits without
   keeping anything armed.
6. **Restart after a reboot.** Every tick of an unfinalized `/6` intake ensures the preservation worker
   (`preservation_worker_supervisor.py ensure`); an operator's STOP is respected. The tasks run in the interactive session (DPAPI
   credential, SMB session and VPN belong to it): without a logon nothing runs, and the local data waits safely.
7. **Tasks live as long as their work.** The intake task repeats without end (before: 10 days, shorter than the 336 h debt bound)
   and also runs at logon; it removes itself when the intake is finalized, reported and disarmed cleanly. A permanent **preservation
   watch** (`coprepan-preservation-watch`: at logon and every 15 minutes; `intake_operator.py watch`) keeps the worker alive while the
   inbox holds packs or a finalization waits, with or without an acquisition, and registers again the task of an unfinalized intake
   that lost it. It never resumes a running acquisition and never touches an intake from before local-first (no `preservation_mode`).
8. **A finalization is overtaken once.** The next start after an intake ended may begin while that intake still waits (a start never
   waits for the share). When a later intake has been started already and the earlier finalization can run now (share reachable, no
   transfer hold, no backup running), a further start is refused until it has run. Back-to-back acquisitions cannot postpone a
   finalization for ever. Nor can a finalization that cannot finish block acquisition for good: 72 hours after the first refusal
   (`start_waited.json`) a start goes ahead with a warning and records `finalization_overdue_at_start`.

## Alternatives considered

- **A local ledger state (`RAW_LOCAL`)**: rejected. It changes the ledger's closed vocabulary and its hash-chained records for a state
  that the spool records and a re-hash already prove; the copy state is computed, the ledger stays as it is.
- **Keeping the 72 h age bound for every pending pack**: rejected for dual-copy packs. It stops acquisition after three days of an outage
  although two verified copies on two devices exist; CO.RA.PAN's CAPACITY policy treats the age as a risk signal. Kept for single-copy packs.
- **Processing only after `RAW_PRESERVED`** (as before): rejected by the brief. During an outage the stock goes stale after 12 h and
  the adaptive balance over-collects; the basis label and the export gate keep the separation instead.
- **A second preservation target on local disk**: rejected. A local copy is never preservation (CO.RA.PAN: "a promise of work still
  owed, not a form of safety").

## Not decided here

- A separate backup device (the backup shares the spool's USB disk) — an infrastructure decision.
- Narrowing the finalizer's recovery diagnosis (D-F1 of CPD-0065) — open as before.
- Tasks that run without a logon (S4U) — not adopted; CO.RA.PAN found that they misreport the share as refused.
- The NEW_FS logon routine — CO.RA.PAN's, improved there.

## Consequences and limits

- Still bound to the share, unchanged: `RAW_PRESERVED`, the finalizer's read-back and recovery diagnosis, regular units, release,
  export, the cross-corpus dataset, deletion approvals, the backup.
- C: (runtime, NVMe) and D: (spool and backup, USB) were measured as two physical disks on 2026-12-20; the code checks volumes, not
  devices. The backup shares the spool's device: the dual copy is two devices, not three.
- A finalizer holds the ledger-writer lock for its whole run (about 2 h in in8): a new intake's controller waits that long; an intake
  whose deadline passes meanwhile is closed and disarmed without the lock. Conversely a closed-out intake cannot finalize (and is not
  release-eligible) while another intake runs, up to that intake's duration.
- A closed-out intake finalizes **only in a gap between waves**: its finalization needs the ledger-writer lock and a workspace in
  which no other intake runs, and a running controller holds the lock for the wave's whole duration. Its final verification, its
  release eligibility and its deletion approvals wait for that gap; its units are published meanwhile (by the running controller,
  `serve_closed_intakes`), so scientific processing is not delayed. Decision 8 bounds the wait to one later wave while the share is
  there; after a long outage the next-but-one start therefore waits for the catch-up and the finalization (hours; at the catch-up budget
  of 200 packs an hour a backlog above about 14,000 packs takes longer than the 72 hours, and the start then goes ahead). A finalization
  that keeps failing is reported at each start and stays an operator's task.
- While CO.RA.PAN holds transfers (degraded, recovering) preservation and finalization wait, and that time counts against the debt
  bounds. NEW_FS access is brought back by CO.RA.PAN's recovery task (it only adds connections); CO.PRE.PAN reads none of that routine's
  files (it reads CO.RA.PAN's preservation mode, as before, to hold transfers) and resumes by its own probes, which may lag behind a
  restored connection.
- Only a `/6` intake is closed out locally. An older controller's intake is not (its open packs need a share to be sealed *and preserved*): it
  blocks a next start and the other finalizations as before. A failure of a close-out is recorded (`close_out_error`) and fail-closed: the
  intake keeps blocking until a later tick closes it out.
- Pending packs count toward the bounds, and are caught up inline when no worker is alive, only when they are **handed over to the worker** (an
  inbox entry stands). Pending packs of other outlets that nobody handed over (the deferred qualification packs of CPD-0036, packs of an outlet a
  new plan dropped) are reported (`foreign_unmanaged_pending`, and in the debt of a start) and never bound or refuse anything: nothing of a
  running intake can preserve them, so a bound on them could only hold acquisition for good. They stay under their own gates (`canary_driver
  preserve-deferred`), and their age is the operator's to watch.
- A pack the worker refused for its content (`status.json` → `refused`) stays pending with its inbox entry. One of the intake's own
  outlets counts toward the bounds and holds acquisition at the single-copy age until an operator clears it (unchanged); a refused
  foreign pack is reported (`foreign_refused_pending`) and bounds nothing.
- A spool copy whose two record names exist is not re-verified by every held worker step (cost of a multi-day outage); a damaged copy
  is found by the full re-hash before a local unit names its pack (the pack then stays single-copy, no local unit).
- Not proven in production: a real multi-day outage, a real reboot with pending preservation, a deferred start. The proofs are offline
  tests (run report of 2026-12-20).
