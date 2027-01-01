# CPD-0087 — The daily CSD backup keeps 14 daily and 8 weekly copies, never the last copy of anything

> **2027-01-01:** superseded in its code by [CPD-0089](CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md), addendum: no code makes or
> removes a dated copy any more. The record stays as written; the dated directories that exist await a separate release.

| Field | Value |
|---|---|
| Date | 2026-12-30 |
| Status | `PARTIALLY_SUPERSEDED` |
| In force | **the retention (14 daily, 8 weekly) is suspended since 30.12.2026 and was never activated**; [CPD-0083](CPD-0083_csd-backup-rotation-suspended.md) stands and nothing is removed. In force are only the checks: expected against present, a copy altered since, removal as one rename |
| Decided by | the operator (30.12.2026), quoted below. How a dependency is read, and the protections beyond those of the order, are this record's choices and are not confirmed |
| Kind | retention rule · change of the backup record's readers · new refusals |
| Scope | `src/coprepan/csd/backup.py`, `backup_retention.py` (new); `csd_press.py backup` and `backup-retention` (new); `scripts/install_csd_tasks.ps1`. The number 0086 is taken on another branch |
| Does not change | the copy, its verification (CPD-0079), any release, the working store, any state; the copies on PRESERVATION (not thinned: `--keep 100000`; `preserve.py` untouched) |
| Evidence | `tests/test_csd_backup_retention.py` (synthetic stores); the read-only check of the real root below |

## Suspended (30.12.2026, about 13:00)

The project lead's addendum of the same day replaces the retention of this record. Verbatim:

> Die bisher diskutierte beziehungsweise freigegebene Strategie mit 14 Tages- und 8 Wochenvollkopien wird hiermit ausgesetzt. Keine
> weitere Entwicklung einer auf regelmäßig wiederholten physischen Vollkopien beruhenden langfristigen Sicherungsarchitektur.
> Bereits begonnene Implementierungen und Aktivierungen zunächst prüfen. Keine darauf beruhenden neuen Löschungen durchführen.
> Die Reparatur der Verlusterkennung in CO.PRE.PAN, Integritätsprüfungen und sonstige unabhängige Verbesserungen ausdrücklich
> fortsetzen. Bestehende funktionierende Sicherungen bis zur nachgewiesenen Ablösung aufrechterhalten.

The order reached this session as the file the audit session wrote
(`corapan_workspace/work/operator_orders/2026-12-30_incremental-backup-architecture.md`). The backup is to become incremental
(one physical copy of unchanged content per backup holding); the audit session holds the architecture. Checked on 30.12.: the
rule was never in a task, the registered task runs `--keep 100000`, nothing has been removed. The installer no longer states
`--keep-daily` or `--keep-weekly`. The code and its dry run stay, unused for removal.

**Replaced the same day** by [CPD-0089](CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md): one lasting copy per medium. The loss checks and the dry run stay for the dated
copies that exist.

## Context

Each dated copy is a full copy of the CSD store and nothing is removed since 28.12. (CPD-0083). Nine verified copies, 27.4 GB,
lay on the second volume on 30.12. The order:

> Ich bestätige grundsätzlich die vorgeschlagene Aufbewahrungsstrategie: 14 tägliche Sicherungsstände; 8 wöchentliche
> Sicherungsstände. Diese Entscheidung ersetzt für die regulären täglichen CSD-Arbeitskopien die bisherige pauschale unbegrenzte
> Aufbewahrung, sobald die nachfolgenden Voraussetzungen nachweislich erfüllt sind. Voraussetzungen für die produktive
> Bereinigung: Backup-Reparaturen integriert und aktiv; erfolgreicher realer Sicherungsnachweis; erwartete Vollständigkeit anhand
> des Registers geprüft; Wiederherstellbarkeit der verbleibenden Stände nachgewiesen; Dry-Run mit nachvollziehbarer Liste und
> Speicherwirkung; keine Entfernung der letzten gültigen Kopie; keine Zerstörung von Abhängigkeiten inkrementeller Sicherungen.
> Explizit geschützte Kopien, versiegelte Releases, Forschungsarchive, Rohdaten und anderweitig angeordnete Aufbewahrungen bleiben
> unangetastet. Bei unklaren Abhängigkeiten die betroffenen Kopien erhalten.

## Decision

1. **Kept by the rule.** The newest 14 verified dated copies; of the older ones the newest of each of the 8 most recent ISO weeks
   that have one.
2. **Kept besides.** The newest completely verified copy; today's; the source of an unfinished preservation; the local
   counterpart of the newest preserved copy; a directory holding more than the copy, its record and the started marker (the
   `KEEP_BY_ORDER_2026-12-27.txt` of seven copies is such a file). Unverified and foreign directories are never candidates.
3. **Nothing unique goes.** A copy is removed only if the retained copies hold every file of it (same path and size; a `.jsonl`
   register at least as long and beginning with the same bytes; the type register with every registration of the older one) and
   have verified or carried every state it verified or carried. Per-copy artifacts (`COPY_ID`, evidence, seals, locks) and
   temporary files are not compared. A file a recorded decision moved to `retired/` or `quarantine/` counts as not held: the
   older copy stays.
4. **Carried dependency** (CPD-0079). A carried entry rests on the full verification made on an earlier copy: that copy's seals
   and evidence are the proof. The retained copy's own bytes do not depend on it (every object is hashed on each copy) and the
   code reads only the fields of the newer record, but removing the copy destroys the evidence. It is therefore **kept while a
   retained copy carries from it**, the proof is within the record's limit and no retained copy has verified the same
   inputs itself. After that the entry proves nothing and nothing depends on the copy. The task states `--reverify-days 14`, the
   daily window (CPD-0079 had proposed 30): with 30 days about 30 daily copies would be held, with 14 the window itself covers
   the basis copies. Each unchanged state is then verified in full every 14 days instead of 30.
5. **A failed fixity rotation** of a protection copy stops every removal.
6. **Expected against present.** Besides the states (`STATES_MISSING`), every file of the earlier verified copies must be in
   today's (`FILES_MISSING`): missing, shortened or changed. Not counted: temporary files, the directory of a retired or
   unfinished state, recorded moves, sealed registry epochs. Either finding removes nothing and ends with exit code 1.
7. **Removal.** One rename to `.removing-<date>`, then the deletion. A killed or failed removal leaves nothing that reads as a
   verified copy (before: a half-deleted directory with its record still did). The next run finishes it if the log shows this
   module began it and everything left is held elsewhere; exit code 3 while something is left.
8. **A verified copy altered since** (files or bytes differ from its record, found by a second run of the day): nothing removed,
   exit code 3.
9. `--keep N` stays: N daily copies and no weekly one, with the same protections.

## Before the first removal

| Condition of the order | State on 30.12. |
|---|---|
| repairs integrated and active | open: this branch is not merged |
| a successful real backup of this code | open |
| completeness checked against the register | implemented; a read-only comparison of the nine real copies with the live store found nothing missing (30.12.) |
| the remaining copies restorable | open: a verified copy is not a restore test |
| dry run with list and storage effect | `csd_press.py backup-retention`; run on 30.12.: 9 verified copies, 27.4 GB, none to remove |
| task arguments | open: the installer says `--keep-daily 14 --keep-weekly 8 --reverify-days 14`; re-installing or changing the task is the operator's act |

The merge alone removes nothing: the registered task still runs `--keep 100000`. It does turn the checks of item 6 on.

## Forecast

One copy a day is assumed. A copy was 4.07 GB on 29.12. (measured, evidence included). Growth of one copy per quarter:
**A** +7 GB, **B** +28 GB (the scenario assumptions of the [proposal](../storage/DECISION_PAPER_CSD_BACKUP_RETENTION_2026-12-28.md);
22.–29.12., during a wave, lies between them). Every daily copy is taken to be the basis of a carried proof for the
re-verification limit (dry run on the real root, 30.12., `--carry-days` 14 and 30).

| | 15.02.2027 | 05.04.2027 |
|---|---|---|
| copies, limit 14 days (as decided) | 27 | 29 |
| GB, limit 14 days, A / B | 156 / 320 | 246 / 656 |
| copies, limit 30 days | 40 | 42 |
| GB, limit 30 days, A / B | 234 / 474 | 373 / 1,006 |
| no removal: copies; GB A / B | 57; 313 / 584 | 106; 787 / 1,884 |

## Consequences

- The disk holds more than 22 copies: the seven marked ones come on top.
- A removed copy's seals and evidence are gone; its record stays in `backup_log.jsonl`.
- A retired or withdrawn state or object keeps one older copy for good. Whether a withdrawal must reach the backups is open.
- A loss the check names keeps the run at exit 1 and stops removal until the store holds the file again, the retirement is
  journalled, or a person accepts the path with a reason in `accepted_file_losses.json` of the backup root (the older copy
  that holds the file is still kept).

## Alternatives considered

- **Remove the basis copies and keep their evidence aside** (seals, `EVIDENCE.jsonl`, record). It gives exactly 14 and 8 at
  about 55 MB per removed copy compressed (one evidence file of 29.12.: 269 MB, 55 MB zlib). Not built; unnecessary with the
  14-day limit.
- **Remove them and keep only the record.** The dependency would be destroyed; the order keeps unclear cases.
- **Compare names only, or trust the newest copy.** A lost file would go with the last copy that holds it.

## Not decided here

Lifting the `KEEP_BY_ORDER` markers; thinning the share; `preserve.prune` still deletes in place (the same half-removal
weakness, without effect while it runs with `--keep 100000`).
