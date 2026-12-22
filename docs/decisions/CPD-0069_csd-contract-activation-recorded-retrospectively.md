# CPD-0069 — Activation of `crosscorpus-scientific-dataset/v1` (text 4.0) recorded retrospectively

| Field | Value |
|---|---|
| Date | 2026-12-22 |
| Records | a state in force since 2026-12-17 (retrospective) |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Decided by | the operator, in the binding addenda of 2026-12-17 (07:18 and, local-first protection, about 09:00) and addendum 5 of 2026-12-18 (productive activation), stored at CO.RA.PAN as `docs/plans/2026-12-17_csd-clean-baseline-integration-operator-addendum*.md` and `docs/plans/2026-12-18_*`. The decision is **not new here**: this record only writes it down at CO.PRE.PAN. Executed by the commissioned sessions; this record by an audit-repair agent |
| Authority (where it is documented) | CO.RA.PAN `docs/agent-runs/2026-12-17_csd-clean-baseline-integration.md`: section 17.2 (CO.PRE.PAN: fresh baseline `base-1`, BACKUP copy, restate to `base-2` under CPD-0063, first binding release, tasks registered), section 20.5 (production activation, 2026-12-18) |
| Kind | architecture · cross-corpus dataset contract · activation (retrospective record) |
| Builds on / amends / supersedes | builds on CPD-0061, CPD-0062, CPD-0063. **Amends** the wording of CPD-0062 ("adopted jointly, not activated"): that stays true of 2026-12-15 and is superseded as a statement of the present. Supersedes nothing |
| Does not change | the contract bundle (byte for byte as vendored), any scientific rule, gate or threshold, any layer, version or row |

## Context

CPD-0062 adopted text 4.0 jointly on 2026-12-15 and recorded "not activated". On 2026-12-17 the operator decided otherwise
(addendum of 07:18): a fresh clean baseline, the first binding release, protected copies, scheduled operation. None of that was
written into CO.PRE.PAN's decision register; `config/crosscorpus/contract_pins.json` kept `activated: false`, its test pinned
that value, and `docs/STATUS.md` and `docs/crosscorpus/INDEX.md` said "nothing activated" while the cycle was running. The
cross-corpus audit of 2026-12-21 (finding CSD-4) found the contradiction.

## What is in force (facts, checked 2026-12-22)

- **Release `coprepan-csd-2026-12-17.001`**, frozen 2026-12-17 10:13 from working state `base-2` (which continues `base-1`):
  manifest `f9be50121de57ebd0ba6220b4a3ba87819bcc539662a82d248202eadf73e6e51`, 29,633 documents, 386,884 parts, 50,667,057 rows,
  no predecessor, decision `OPERATOR-ADDENDUM-2026-12-17-ITEM-1+CPD-0063`. Verified in full on the workspace store
  (10:13–10:18) and on the first BACKUP copy (copy-bound, 10:18–10:33).
- **Scheduled tasks** (registered 2026-12-17 from the main checkout): `COPREPAN_CSDCycle` every 15 min (the working head
  advances with the intake: 45,350 documents at 2026-12-21 23:12), `CSDCompact` daily 20:50, `CSDBackup` daily 22:20,
  `CSDPreserve` daily 12:00, `CSDReconcile` and `CSDLifecycle` weekly.
- **Protection copies of the release:** BACKUP on `D:` (verified 2026-12-17) and PRESERVATION on the share (verified under its
  own copy id), both verified once, with the release's seal.

## Decision recorded

1. The contract `crosscorpus-scientific-dataset/v1`, text 4.0 (bundle `7150c214…4aed4f33`), is **activated at CO.PRE.PAN** as of
   2026-12-17, under the operator decision named above. `contract_pins.json` says `activated: true` with the authority, the
   release and this record. The pin status stays `ADOPTED` (the joint adoption of CPD-0062 is unchanged).
2. What activation means here and what it does not: the CSD is the dataset CO.PRE.PAN builds and releases; it **does not** mean
   that every validation of the contract is closed (below), nor that PRODUCTION status is given to a layer (CPD-0063: CO.PRE.PAN
   has no production stack).

## Remaining validation debts (nothing here is closed by this record)

- **Layer limitations** stay as recorded in CPD-0060 and CPD-0063: of the metadata components, section labels and agency credit
  are not usable; `text-reuse/2` is a CANDIDATE instrument qualified for precision of `near_identical` / `contained` only.
- **Contract text:** R4.3 is deferred; the legal question of R4.5 point 1 is open; the text itself still carries its pinned
  "DRAFT" header line until the next text revision.
- **Joint status file** `docs/crosscorpus/CSD_V1_ADOPTION.json` at CO.RA.PAN read `NOT_ACTIVATED`; it is corrected by the same audit
  (CO.RA.PAN branch `audit/cross-corpus-2026-12-21`), which names both activations.
- **Operation proof:** the daily backup of the growing store did not finish between 2026-12-17 and 2026-12-22 (audit finding
  OPS-1, repaired in `csd.backup` / `csd.copying`), the protection copies of the release were verified once and not re-read
  (CSD-3, bounded rotation added), `CSDReconcile` has not yet run, and two documents are refused by the CSD for an empty lemma
  (OPS-4). These are operations defects, tracked in `docs/STATUS.md`.
- **Documents:** the stock and the CSD differ by the 2 refused documents; one scientific-processing document is ESCALATED
  (a year-1 placeholder publication date), pending an operator acknowledgement or a retry.

## Alternatives considered

- **Leave the pin at `false` and call the release a development release:** rejected; it is a binding release under an operator
  decision, with studies pinned to it.
- **Edit CPD-0062:** rejected; a decision record is not rewritten. This record amends it.

## Not decided here

- Any change of the contract text, of a layer's admission status or of a scientific rule.
- The correction of CO.RA.PAN's `CSD_V1_ADOPTION.json` (its repository, its operator record).
- Whether the validation debts above are accepted as the price of operation or are to be closed first: they stay open, and
  each is tracked where it arises.
- Retiring or replacing the legacy releases, and anything about the studies' pins.
