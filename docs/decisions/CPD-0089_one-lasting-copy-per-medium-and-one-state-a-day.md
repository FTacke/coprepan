# CPD-0089 — One lasting copy per medium, supplemented with what is new; one CSD working state a day

| Field | Value |
|---|---|
| Date | 2026-12-30 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | each of the three tasks follows it only from its switch (see "Switching over") |
| Decided by | the operator, 30.12.2026: storage principles (13:47) and the direct switch without parallel operation (after 16:26), quoted below. The mechanism and its limits are this record's choices |
| Kind | storage principle · backup mechanism · rhythm of the working states |
| Scope | `src/coprepan/csd/lasting.py` (new), `backup.py`, `backup_verify.py`, `preserve.py`, `distribution.py`, `retention.py`, `idle.py`, `cycle.py`; `observatory_export.py`; `scripts/csd_press.py`, `scripts/install_csd_tasks.ps1` |
| Does not change | any release or its pin, any existing state or copy, the store's format, the joint contract, acquisition, processing |
| Replaces | the daily full copy of D7 and the retention of [CPD-0087](CPD-0087_csd-backup-retention-daily-and-weekly.md); [CPD-0083](CPD-0083_csd-backup-rotation-suspended.md) stays in force for the dated copies that exist: none is removed |
| Counterpart | CO.RA.PAN D237 (the same principles) |

## Context

Since 17.12. each daily backup was a full copy of an append-only, content-addressed store. No reason for full copies is recorded.
Nine copies of 17.–29.12. take 27.4 GB; one supplemented copy that holds every state of 22.–29.12. takes 3.75 GB. A cycle froze
a new working state whenever a batch had been processed, 12 to 18 a day, each with its own complete part and document tables.

The operator on the principles (order of 13:47, A and E; full text in `corapan_workspace/work/operator_orders/`):

> Der dauerhafte physische Speicherverbrauch soll im Wesentlichen mit dem tatsächlich hinzukommenden wissenschaftlichen
> Forschungsbestand wachsen. […] Sicherungsbedarf entsteht durch neue oder geänderte erhaltungswürdige Informationen, nicht durch den
> bloßen Ablauf eines Kalendertages.

and on the switch:

> Der 14-tägige Parallelbetrieb entfällt vollständig. Auch keinen verkürzten produktiven Parallelbetrieb vorsehen. Ich autorisiere
> die direkte produktive Umstellung auf die neue inkrementelle CO.PRE.PAN-Sicherung nach erfolgreicher technischer Qualifikation. […]
> Anschließend direkt umstellen, bisherigen Vollkopiermechanismus deaktivieren und den ersten produktiven inkrementellen Lauf
> verifizieren. Die letzte vollständig verifizierte Alt-Kopie als Rückfallmöglichkeit erhalten. Weitere Bereinigung der Altbestände
> separat ausweisen und zur Freigabe vorlegen.

## Decision

1. **Principles.** An unchanged object is stored once per independent medium. States and releases refer to what they share. A daily
   check is not a daily copy. A further copy needs a purpose that no existing one serves. The rule and its seven questions are in
   `AGENTS.md` §6.
2. **One lasting copy per medium**, `<root>/lasting/store`, on D: (`csd_press.py backup --lasting`) and on the share
   (`preserve --lasting`). It is a complete store in the store's own format: no chain of differences, no second format. A run adds
   what is not held, content first and the statement that it is there last.
3. **What a run never does:** delete, replace a held file by another content, or take over an object whose bytes do not have its
   name. A register is replaced only by one that contains it. What vanished at the source stays and is named.
4. **Damage.** A held file with other bytes is replaced only by a source file with exactly the bytes this copy had recorded; the
   damaged one is set aside. Otherwise it is a conflict: nothing is touched, the run ends with exit code 1.
5. **Checking.** New bytes are read back before they count. The states are verified as before (CPD-0079, carried at most 30 days).
   Every run also reads again the files read longest ago (default 300 s); `--reread-all` reads all of them.
6. **The dated full copy ends** when the lasting copy on that medium is verified: from then on `backup` without `--lasting` refuses,
   and so does the dated transfer. This cannot be turned back by re-registering an old task.
7. **The share is supplemented from the local copy**, within the same windows, pace and time budget as before. A stopped transfer
   keeps what arrived. Its record says which content is preserved; anything newer is a pending protection job.
8. **One working state a day.** `cycle --state-after 21:00`: ordinary news waits until 21:00 has passed since the head was frozen.
   No state when nothing changed. A withdrawal, a begun intake and any doubt never wait. A cycle without the option (before a release,
   on demand) freezes at once. The ledger is append-only and the cursor moves only with a state, so nothing is lost by waiting.
9. **Observatory.** Collection, progress, stock and faults stay as current as before. The composition of the working state may be a
   day old. Each figure names its date, and waiting documents are shown as waiting, not as a fault. Nothing is recomputed for this.

## Qualification before the switch

Isolated copies only; real data read from existing backup copies. Figures: `docs/storage/CSD_LASTING_COPY_QUALIFICATION_2026-12-30.md`.
The tests `tests/test_csd_lasting.py` hold the same properties: first copy, addition, unchanged run, missing, damaged and shortened
file at either side, interruption at any point, withdrawal, restore of an old and the newest state, refusal of further dated copies.

## Switching over

1. Merge after the gate. The merge alone changes no task: without the new options every command behaves as before.
2. Change the arguments of `COPREPAN_CSDCycle`, `COPREPAN_CSDBackup` and `COPREPAN_CSDPreserve` (definitions saved first).
3. First lasting copy on D:, verified; then an incremental run, verified. The same on the share within its windows.
4. The newest verified dated copy on each medium stays as the fallback. The others are listed for a separate release.

**Back:** restore the saved task definitions. The dated copies are untouched; for a new dated copy a person has to move
`lasting/` aside first.

## Alternatives considered

- **Daily full copies with retention** (CPD-0087): bounded, but every day writes the whole store again.
- **Hard links between dated copies:** one damaged file is damaged in every date, and the share's behaviour is not established.
- **A backup tool with its own repository:** a second format between us and a restore; the store already addresses by content.
- **Differences against a base copy:** a restore would depend on a chain.

## Consequences

- One copy per medium: a fault that the checks do not see would have no older version beside it on that medium. The protection is
  the second medium, the refusal to replace held content, and the regular re-reading.
- A removed or superseded state stays in the lasting copy; ending it needs a recorded decision.
- A withdrawal reaches the lasting copies with the next run, but not the dated copies that still exist.

## Not decided here

The release of the older dated copies; short lists for parts a state leaves out (next revision of the joint contract); any release
package.

## Addendum 2027-01-01: the full-copy code is removed

Order of the project lead of 31.12./01.01.: *"Alte Vollkopiermechanismen endgültig außer Betrieb nehmen"*, *"Kein produktiver
Parallelbetrieb alter und neuer Sicherungsverfahren"*. Replaces point 6 and the section "Switching over" as far as they describe a
way back.

- **Removed:** the dated copy and its retention (`backup.run_backup`, `prune`, the removal of interrupted copies,
  `backup_retention.py`, `backup_coverage.py`), the dated transfer and its thinning (`preserve.run_preserve`, `prune`, staging), the
  commands `backup-retention` and `backup-coverage`, the options `--keep`, `--keep-daily`, `--keep-weekly` and `--date`.
- `backup` and `preserve` are the lasting ones; `--lasting` is accepted without effect, so the registered tasks need no change.
- **Kept:** every reader of a dated directory that still exists (status, distribution, Observatory, retention proof), and
  `copy-store` as the restore and relocation tool. `tests/test_csd_no_full_copies.py` enforces that nothing else copies a store.
- **No way back** to a dated copy by re-registering an old task: its options are refused. Going back would mean restoring the code.
- CPD-0083 (rotation suspended) and CPD-0087 (daily and weekly retention, never active) have no code left to act on. The dated
  directories that exist are removed only under a separate release of the project lead.

## Addendum 2027-01-01: the redundant dated copies are removed

Release of the project lead (01.01.), after the first incremental run to the share and a content check: D: nine dated copies (17.12., 22. to 29.12.)
and the share's 17.12., 23.12. and unfinished staging directory of 29.12. are removed; **kept as fallback: D: 30.12., share 27.12.** The records,
seals, markers, manifest and file list of each removed copy are kept under `lasting/retired_copies/` on the same medium. Figures and checks:
[run report](../agent-runs/2026-12-30_csd-lasting-copy.md).
