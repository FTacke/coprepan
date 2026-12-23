# CPD-0070 — CSD preservation: what a preserved copy is, and when a new one is made

| Field | Value |
|---|---|
| Date | 2026-12-23 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Decided by | the operator, 2026-12-23: a preservation policy harmonised with the BACKUP architecture; complete byte integrity of the copy and successful verification of all required tiers suffice; historical working states that are not fully verified are reported separately and transparently |
| Kind | operation · protection policy of the CSD |
| Builds on / amends | CPD-0062 (CSD contract), CPD-0063, CPD-0069; the local-first protection path of 2026-12-17. Amends the rule of `csd/preserve.py` that every frozen state had to be verified before a copy counted |
| Does not change | the contract bundle, any scientific rule, gate, layer, version or row; the BACKUP record; the share protection window, quiet windows and CO.RA.PAN's priority |

## Context

On 2026-12-23 the preservation copy of release `coprepan-csd-2026-12-22.001` could not be completed. The copy held 511 frozen states; the rule required every one to be verified; over the institutional share one state takes 17 to 32 minutes, so
the verification would have needed more than six days. The verification budget was 40 minutes per run and the task was ended after 2 h 30 min; a newer BACKUP date would have discarded the unfinished copy from 2026-12-25.

## The contract

`crosscorpus-scientific-dataset/v1` text 4.0 keeps the kinds of verification apart ("none stands in for another", §9.2) and qualifies a state for reading from the evidence on its own copy (§15.5). It states **no rule for when a copy of a store counts
as protected**. That rule is the implementation's. It may therefore be set here, under one condition: no state is reported as verified or read as qualified without its own passing seal on that copy.

## Decision

1. **Three levels, reported separately**, never one for another:
   * **File fixity** of the copy: every payload file is the BACKUP copy's and was read on PRESERVATION. Files that are not content-addressed are compared by SHA-256; content-addressed objects are hashed against their name, by the verification of a state or, where
     no verified state binds them, directly.
   * **Required states**: release-pinned, base and head states (`copying.verification_order`) are verified on the copy and sealed.
   * **Historical working states**: listed in the record as verified or not verified. A state without a seal of this copy is `UNVERIFIED` there: a reader refuses it, and no report calls it verified.
2. **A copy is preserved** when the first two levels pass. The record says `verification_complete: false` while historical states are open, as the BACKUP record does.
3. **A new copy is made** only when there is something new to protect: another set of releases, another membership or other layer versions of the newest state; or the preserved copy is older than 30 days. Newer BACKUP dates that add only history
   (further working states, decision and exclusion rows) are reported as covered for releases and current corpus, **and as not on PRESERVATION for that history**.
4. **Nothing done is done again.** Files already read on a copy are recorded beside it (`FILE_FIXITY.jsonl`) and not read again while size and time are unchanged (at most 30 days); a cut-off transfer is carried on; a verification continues on the copy's
   evidence; what was begun is finished before a newer date.
5. **No time limit decides success.** The required levels have no time budget, and the task `COPREPAN_CSDPreserve` has no execution time limit. The share protection window, the maintenance calendar and quiet windows, the pause file, CO.RA.PAN's
   observation of the share and the share gate still stop a run between files; the next run carries on. The transfer keeps its byte rate and its minutes per run, which cost time and not progress.
6. **Historical states** are verified only on an explicit order: `csd_press.py preserve … --verify-max-minutes <n>` for a copy in work, or `csd_press.py verify --store <copy>/store --state <id>` on a preserved copy.

## Consequences

* The preserved copy is weaker than a fully verified one in one respect: the content of a historical working state has not been checked against its digests on the share. Its files are byte-identical with the BACKUP copy, in which every state is verified.
* A damaged file on the share is found by file fixity at preservation time, later only by the bounded rotation of the release states.
* Exclusion and decision rows newer than the preserved copy exist on `C:` and `D:`; the scientific ledger they come from is backed up daily by the preservation backup.

## Alternatives considered

- **Keep "every state verified":** rejected; over the share it cannot be reached, so no copy would ever count.
- **Verify only the releases:** rejected; base and head are what a chain and the present corpus stand on, and the BACKUP record requires them too.
- **Remove historical working states from the store before preserving:** rejected here; retiring states needs its own recorded retention decision.
- **Stop the daily preservation task over the holidays:** not needed; without new releases or corpus no new copy is made.
- **One rolling copy on the share that only receives new files:** not built; it changes a verified copy in place and would need its own design.

## Not decided here

- Which historical working states are to be retired, and when (retention stays its own operator decision).
- Whether and when the historical states of a preserved copy are verified.
- The 30 days after which a copy is made again: a working value of this record, to be revisited with operating experience.

