# 2026-12-24 — CO.PRE.PAN: preservation closure and research distribution (Session D)

```text
Status:              PASS. Not claimed: state verification of the 502 historical working states, a proven rotation on the share, a legal or scientific clearance of the package.
run_started_at:      2026-12-24T11:03:59+01:00 (arrival of the operator's order)
run_ended_at:        2026-12-24T13:52:52+01:00 (clock reading when the report was closed)
wall_clock_seconds:  10133
timezone:            Europe/Berlin
Kind:                operation (preservation closure) + implementation (package manifest, verifier, rotation budget) + read-only check
EXTERNAL_API_USAGE = NONE. No publisher request, no intake, no paid provider, no HPC job. External acquisition stays disabled.
```

Start: CO.PRE.PAN `main` 4a18220, clean. Worktree `coprepan/obs-export`, branch `fix/csd-package-manifest-2026-12-24`. CO.RA.PAN, Studies and legacy repositories were not changed by this session.
This run continues [the run of 22 to 24 December](2026-12-22_coprepan-consolidation-release2-observatory.md); its open item "record of the preservation copy" is closed here.

## 1. Preservation of release 2

The task `COPREPAN_CSDPreserve` of 2026-12-24 12:00 ran from `main` and ended with result 0: **`PRESERVED`**, date 2026-12-23. It resumed the unfinished copy (`.staging-2026-12-23-6a9b420a`): no byte was transferred again.

| | Result |
|---|---|
| **A. Physical copy and fixity** | PASS. 9,896 files, 2,630,488,184 bytes. 2,105 content-addressed objects; 969 of them bound by no sealed state, hashed in this run; 1,136 covered by seals. Comparison with the BACKUP copy: no difference, no problem |
| **B. Sealed required states** | PASS, 6 states: releases `2026-12-17.001` and `2026-12-22.001`, `base-1`, `base-2`, the head `w-20261222T164202`, `w-20261222T165702` |
| **C. Historical working states** | 505 such states: 3 verified, **502 not individually state-verified** (listed by name in the record). Their files are part of A. No retention or deletion decision was taken |
| **D. Registration** | done: `PRESERVE_VERIFIED.json` on PRESERVATION (2026-12-24T11:27:51Z, policy `coprepan-csd-preservation/2`, `verification_complete: false` because of C) and `preserve_state.json` (`last_preserved`, `pending: null`) |

Copy `copy-c0fdc72c20a7493782f458eb156338a4` (its `COPY_ID` on the share), made from BACKUP copy `copy-78c44e1ff3364a3a805a91eecf86af9f`. Protection key: membership `a089522b5a8869951f2e76971eee0f0f5a3c8dd2e28358f508cb8298a9b81a00`, release 2 manifest
`d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee`, release 1 manifest `f9be50121de57ebd0ba6220b4a3ba87819bcc539662a82d248202eadf73e6e51`.

The run took 65 minutes: verification of the copy 1,194 s, then the fixity rotation (BACKUP: PASS, 54 s; PRESERVATION: see section 2).

## 2. Found in that run: the rotation of the preservation copy checked nothing

`protection.rotate_copy` on the share ended `INCOMPLETE` after 2,156 s with **0 objects checked** (budget: 300 s). The budget's clock started before the state was loaded, and the budget is asked only between objects: loading over the share used all of it.
It was the first rotation that reached the share, and it would have repeated at every noon.

Changed: the clock starts when the budget is first asked, before the first object; loading is not counted. Verdicts, the set of objects and the seals are unchanged. A run over the share can take up to 300 s longer and then does re-read objects.
**Not measured on the share**: the first proof is the task of 2026-12-25 12:00 or the next day it reaches the share (`protection_status.json`, entry `PRESERVATION`). The long loading time itself is not changed.

## 3. Packaging fault: a package restamped the release

A `PACKAGED` or `MINIMISED` package carried a new `frozen_utc` (and new `seconds`, `statistics`), against contract section 10: every manifest field other than `binding`, `registry_head` and `package_derivation` is the release's.
Cause: `release.freeze`, used to build the package, computed the whole manifest again; `archive` compared three fields only.

Changed (6e1c37c): `freeze(..., release_manifest=...)` writes the release's fields and the package's own; it refuses if the package's computed content (table names, layer versions, computed content fields) differs from the release's. `verify_package` reports every field that differs
(`release_fields_differing`). `SUBSET` packages describe themselves, as before. Nothing frozen was changed: the release, the backups and the preservation copy were only read.

Packages built before this change still carry the own time of their building; they are older package versions of the same release and fail the new field check. They are not reinterpreted.

## 4. Verifier compatibility

CO.RA.PAN's catalogues name the structural columns `part_id`, `document_id`, `row_ix` among a layer's columns; our verifier read `contribution_units_v3.document_id` as JSON text and failed. Changed (d64db1c): the structural columns of contract section 5 are not layer columns;
a data column without an entry in `TYPES.json` is now a named error (before: read as JSON); a column registered `null` is read as JSON text, as before. Checked: 2,105 segment headers of the BACKUP copy of 23 December hold no untyped data column and name no structural column, so no
verdict on our data changes.

| Verifier → package | CO.PRE.PAN release 2 | CO.RA.PAN `corapan-csd-2026-12-23.001` |
|---|---|---|
| CO.PRE.PAN, with d64db1c | PASS (3,432 files, 1,136 objects) | PASS, run by the CO.RA.PAN session on a copy of the verifier with the same change (1,216 of 1,216 objects) |
| CO.RA.PAN | PASS, run by the CO.RA.PAN session | the producer's own verifier |

Their proposal for the contract's wording on `null` columns (CO.RA.PAN `docs/crosscorpus/2026-12-24_PROPOSAL_csd_type_registration.md`) was read; it agrees with this implementation. Adoption is the project lead's decision; nothing was adopted.

## 5. Content check of the press package (decisions and exclusions)

Read-only check of the earlier test package (independent sub-agent, Sonnet). No full sensitive value is reproduced here.

* `decisions` (65,720 rows) is the processing ledger and includes documents that are not members; `exclusions` has 18,624 rows. Not found in them: credentials, drive, UNC or user paths, host names, stack traces, costs, titles, text or addresses of non-members.
* Found elsewhere in the package: the operator's name, "Session D" and a decision id in the release manifest; 4 distinct e-mail addresses in bylines (28 documents); 3,125 lines of registry history; 3 test rows (`mode=named`).
* `units.block_text` holds page blocks classified as not body text (8,057,831 blocks, 184 million characters), possibly including reader comments; e-mail addresses occur in such blocks of 13,606 documents.
* State and reason codes are not defined inside the package.
* Not checked: checksums, body and token text for sensitive content, personal names.

Assessment: suitable for **internal** hand-over including decisions and exclusions, with a code book and a note on the non-body blocks. A wider hand-over needs operator decisions (licence and recipients, full text including non-body blocks, decisions and exclusions, bylines and addresses, names and history).
This is no legal or scientific clearance. No table or column was removed; filtering is possible only in a new release.

## 6. New test package of release 2

`D:\ClaudeTmp\coprepan_csd_package_2026-12-24\coprepan-csd-2026-12-22.001\`, built from the verified BACKUP copy of 23 December (read only). Bag manifest SHA-256 `b2155a1189ab5f6181f93e5cd33503dc242c3bace656f14e543fde3b00223f2c`.
The earlier package (`14defe55…`) was not touched.

| Check | Result |
|---|---|
| Release identity | unchanged: `coprepan-csd-2026-12-22.001`, manifest `d02573c6…`, membership `a089522b…` |
| `frozen_utc` | 2026-12-22T22:34:07.210295Z, the release's |
| Content | 47,091 documents, 24,220,450 body words (as released), physically `MINIMISED` |
| Verification of the whole package | ok, no problem: 3,432 files, store PASS, 1,136 objects (repeated with the merged code, 881 s) |
| Against the earlier package | 1,136 data objects and all provenance files identical; `CSD_RELEASE.json` differs (now the release's fields); catalogue headers differ only in `written_utc`; registry, store and RO-Crate files differ |

The first verification run took 1,753 s under a profiler, the repetition without it 881 s (both while other work ran on the machine); 472 s had been measured for the earlier package. The profile shows no file or object check worth removing: most of the time is computing the content digests of 79.6 million rows again, which the check requires. Nothing was optimised.

## 7. Hand-over

* `DISTRIBUTION_Studies`: confirmed package `b2155a11…` (3,432 files verified, same release pin, no data object changed, its 8 tables identical). No further check needed.
* `DISTRIBUTION_Corapan`: received the content check, the merge commit and the preservation evidence of section 1. It read the two records itself, merged `docs/STATUS.md` and the storage index (9f8d0a9) and completed its audit report of 23 December. It handed `STATUS.md` back to this session for the line on the rotation.

## 8. Tests, commits, merge

On the branch after the last change: CSD modules with the CSD interpreter 299 passed; Observatory export modules with the CSD interpreter 31 passed; full suite with the shared interpreter 3,141 passed, 25 skipped, 1 warning. New tests: the manifest fields of a whole package,
structural and untyped columns, the start of the rotation budget.

| Commit | Content |
|---|---|
| 6e1c37c | package manifest keeps the release's fields |
| d64db1c | structural columns are no data; untyped data column is named |
| 1a89c97 | rotation budget starts at the first object |
| 1f69c83 | merge into `main` (`--no-ff`), pushed |

Displays after the run: the Observatory export of 12:32Z lists both releases `VERIFIED` on PRESERVATION (copy of 23 December, from the local record; the share is not contacted). It does not list the 502 historical states; they are in the record on the share.
Report: committed on `fix/csd-package-manifest-2026-12-24`, published on `main`; the worktree `coprepan/obs-export` is removed after the publication.

Nothing was deleted or overwritten in any store, release or copy. Created: the package of section 6 (and its `source-copy-state` and profile files beside it) and scratch files.

## 9. Open decisions

* Wider hand-over of the press package (section 5).
* Contract wording for `null` and structural columns (section 4).
* The 502 historical working states: later verification and retention.
* Unchanged from before: a real share outage, a reboot with pending preservation and a start without the share are not validated (CPD-0068).

## Recommended next run

After the holidays: read the result of the first bounded rotation of the preservation copy and, if the loading time over the share stays near 36 minutes, decide whether that is acceptable for a daily task.
