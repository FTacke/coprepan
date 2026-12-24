# 2026-12-24 — CO.PRE.PAN: research readiness, dictionary and content audit (Session D)

```text
Status:              PASS. Not claimed: a rotation proven on the share, a scientific validation of any value, a measured recall of the article selection.
run_started_at:      2026-12-24T14:13:48+01:00 (arrival of the operator's order)
run_ended_at:        2026-12-24T15:02:52+01:00 (clock reading when the report was closed)
wall_clock_seconds:  2944
timezone:            Europe/Berlin
Kind:                contract adoption (text 4.1) + read-only content and dictionary audit + documentation + two operator calls
EXTERNAL_API_USAGE = NONE. No publisher request, no intake, no paid provider, no HPC job. External acquisition stays disabled.
```

Start: CO.PRE.PAN `main` 309e257, clean. Worktree `coprepan/research-readiness`, branch `ops/research-readiness-2026-12-24`.
Coordination with the sessions `DISTRIBUTION_Corapan` and `DISTRIBUTION_Studies`; HISTORIC had priority. No CO.RA.PAN, Studies or
legacy file was changed. No release, definition, membership, table, annotation or stored object was changed. The press releases
`coprepan-csd-2026-12-17.001` and `-22.001` stay as they are.

## 1. Contract: text 4.1 adopted

[CPD-0071](../decisions/CPD-0071_csd-contract-text-4-1-null-types-and-structural-columns.md) (commit 722bdcd): `CONTRACT.md` and
the new vectors `VECTORS_TEXT_4_1.json` are byte copies from CO.RA.PAN 6f45362; tree digest `3e3baa9a…00e99` reproduced; pins
updated; revision stays 4. Two points are now normative: a column without any observed value keeps the type `null` until its
first value; `part_id`, `document_id` and `row_ix` are structural and belong to no layer. One change in code: a `null` column can
later be typed only as `json` once rows with values exist. Historic releases read as before (vector and store tests). CO.RA.PAN
accepted the implementation as conforming and said it records the adoption on its side; there is no second text.

## 2. The ten press dictionary entries

[`CSD_PRESS_DICTIONARY_CHECK_2026-12-24.md`](../crosscorpus/CSD_PRESS_DICTIONARY_CHECK_2026-12-24.md), full counts against
release 2. **No entry deviates.** `document_version_id`, `country_id`, `production_mode`: confirmed. `document_id` (it is
`documents.editorial_id`; the release column of that name holds the version), `outlet_id`, `date`, `unit_kind`, `lemma`, `upos`,
`morph`: confirmed with limits. A technical confirmation is not a scientific validation.

Open for the project lead (nothing decided here): token categories are not validated on press text; lemma conventions
(two-word verb and clitic lemmas, `ustedes`→`tú`); 10 outlets (3.4 % of BODY words) lie outside the BODY qualification of 78;
the morphology inventory; the counting unit (versions and works coincide today). The review of `contract_only` itself is OD-20.

Outdated statements in own documents found on the way are corrected with a date (75743d0). The stage table of `STATUS.md` still
calls NLP inactive; noted, not changed.

## 3. Non-BODY content and storage

[`CSD_PRESS_CONTENT_AND_STORAGE_AUDIT_2026-12-24.md`](../crosscorpus/CSD_PRESS_CONTENT_AND_STORAGE_AUDIT_2026-12-24.md):

| | |
|---|---|
| blocks outside every text type | 8,026,253 (180.5 M characters); the earlier 8,057,831 included 31,578 typed captions |
| distinct texts among them | 235,203 |
| saving if all these rows were removed | 38.2 MB of 847.1 MB (4.5 %); text only: 10.9 MB; whole `block` layer: 90.7 MB (10.7 %) |
| scaling (34.98 B per BODY word) | 100 M: 3.5 GB; 250 M: 8.7 GB; 500 M: 17.5 GB (ranges in the audit) |
| secured classification | 1.8 % of the blocks; the rest by rules of the audit |

Assessment: storage is no reason for change. What matters is hand-over beyond the project team: e-mail addresses (13,606
documents), rendered reader comments (at least 156 blocks), social embeds and injected gambling links are in the block texts.
**Recommendation: keep the structure; no new release, no reprocessing.** Leaving out the `block` layer would need a
specification change (`reuse` declares it as input). The one measure with a plausible scientific benefit is a separate,
small measurement of the article selection against preserved raw pages.

Sub-agents read masked, truncated samples of release text locally; this session read two short advertising lines.

## 4. Code book

[Code book 1.0](../crosscorpus/CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-22.001.md) with a CSV of the same name (48cabb7): coded
values of release 2 with counts and meanings, stating what the repository does not define (NER labels, individual tags,
genre words, scope boundaries, outlet kinds). It stands beside a package and changes no package or release identity; CO.RA.PAN
passes it as a supplement file. The dictionary of the studies project stays the definition of the variables. Meanings were
spot-checked (one error in the date bases corrected), not independently reviewed. Release 1 has no code book.

## 5. Operator workflow

Own part (01d2230): `csd_press.py releases` lists the frozen releases held by the verified backup;
`csd_press.py package --release <id> --out <dir>` builds from that copy, verifies and renames only on success. The listing ran
against the real backup (both releases, 4 s); the build is covered by tests, not by a new real build. The package prepared for
the laptop acceptance (bag `b2155a1189ab…`) was not touched. The operator tool itself belongs to CO.RA.PAN. No background
packaging.

## 6. Integrity control (fixity rotation)

**Operating proof still pending.** The corrected rotation (1a89c97, on `main` 2026-12-24 13:37) has not run: the task
`COPREPAN_CSDPreserve` last ran at 12:00, before the merge; the next run is 2026-12-25 12:00 and needs the VPN. No extra share
run was forced. `STATUS.md` keeps the item open.

Load time of the state, measured on the local copy: 27.2 s for 786 objects and 386,884 parts, driven by the number of files
(4,241 catalogue files opened, a 256 MB evidence file). On the share that is the known slow start (about 36 minutes). No small
repair with a certain benefit was found, so no code changed; acceptable for a daily background task today, and it grows with
segments and evidence. The 502 historical working states were not touched.

## 7. Tests and git

Targeted: CSD vectors and store 126; repository, vectors and release contract 529; contract and identity 227; distribution 3;
repository contract 159 after the last documents.
Full gates on 8b45d4c, one after the other: CSD modules 310 passed; observatory 31 passed; full suite 3,144 passed, 26 skipped,
1 warning. The heavy runs were coordinated with the two distribution sessions.

Commits on the branch: 01d2230 (operator calls), 722bdcd (contract 4.1), 75743d0 (dictionary check), 48cabb7 (code book, audit),
8b45d4c. Merged into `main` as 1f3488a and pushed before CO.RA.PAN's gate, as agreed; the primary checkout, from which the
scheduled tasks run, was on that commit and clean, with no COPREPAN task running during the merge. This report and the status
lines follow as a documentation-only commit. The worktree `coprepan/research-readiness` is closed after publication.

## 8. What still has a use, and what does not

* Use: the rotation proof on 2026-12-25; a decision on block texts before any hand-over beyond the team; optionally the small
  selection-recall measurement; the open scientific questions of section 2.
* No further development: storage optimisation, splitting non-BODY content, further packaging features, a performance campaign
  on the rotation.
