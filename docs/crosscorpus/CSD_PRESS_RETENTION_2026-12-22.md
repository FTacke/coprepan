# CSD press: retention of working states and compacted-away segments (audit closure 2026-12-22)

> **2027-01-01 ([CPD-0089](../decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md), addendum):** dated backup copies,
> `--keep` and `backup-coverage` described below no longer exist. The retention of working states is unchanged; its proof is the
> lasting copy. Historical text.

Status: implemented and qualified on synthetic stores; **no retention task is scheduled and no default period exists**. Nothing is
deleted by it: a state directory is moved into an archive root, a segment is retired by the contract's own `Store.retire`.

## Rule (alike in meaning to the CO.RA.PAN side, not in code)

1. Compaction merges small staging segments no release binds; logical equality is proven before the switch (existing step).
2. Never a candidate: a segment bound by any release or pinned state, by a retained working state, or whose compacted form is not
   protected; a staging segment not yet compacted; a cluster-pure segment.
3. Retirement is a separate step. `retention-plan` is read-only and prints exact states and segments, bytes, reasons and the proof
   of recoverability (the newest complete BACKUP copy that is verified **and** locally recorded as preserved holds the state, with the
   same manifest SHA and equal binding-file sizes; `--deep` hashes every file on both sides). `--retain-days` and `--keep-last` are
   required; the plan shows 7, 30 and 90 days side by side (plus 1/2/3 days, informative, because the store is young).
4. `retention-execute` needs a recorded decision (`coprepan-csd-retention-decision/v1`: `id`, `by`, `at`, `retention_rule`
   `{retain_days, keep_last}` equal to the call's arguments, `scope` a subset of `["states","segments"]`, optional `archive_root`).
   It takes the writer lock without waiting (`BLOCKED_LOCK` otherwise, never a hold), is bounded by `--max-minutes` (`PARTIAL`, the
   next call continues), reconciles an interrupted move from the journal and can be limited to a reviewed plan (`--plan`).
5. `retention-restore` moves a state back from the archive after a hash check against the journal.

States go to `--archive-root` (same volume, outside the store) by an atomic rename; the store-local journal
`STATE_RETIREMENTS.jsonl` records BEGUN / RETIRED / ABORTED / RESTORED with file hashes. The contract bundle and its registry events
are unchanged; a retired state id can never be frozen again (guard in `release.freeze`).

## What happens to BACKUP and PRESERVATION copies

Untouched: retention never writes to a backup root or the share, and never reads the share (preservation is read from the local
`preserve_state.json` / `preserve_log.jsonl`). After a retirement the next BACKUP simply no longer carries the retired states. The
archive is the only copy of such a state once the pre-retirement backups have rotated out (`--keep 7`); it must be protected like a
backup. Retired segments move to `retired/` inside the store and still travel in backups (no bytes are freed there); excluding
`retired/` from backups would change the CPD-0068 backup behaviour and is an operator decision.

## Unfinished backup directories

`backup-coverage` (read-only) lists every dated directory without `BACKUP_VERIFIED.json` (size, files, states, content) and says
whether a *later* complete verified copy covers each file (identical / prefix / relocated / retired-state / missing / conflict).
Nothing is deleted by it; deletion needs its own authorisation after a new complete verified backup exists.
