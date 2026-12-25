# CPD-0074 — `crosscorpus-scientific-dataset/v1` text 4.2: the manifest key `holding`

| Field | Value |
|---|---|
| Date | 2026-12-26 |
| Status | `ACTIVE` |
| Decided by | the operator, in the order of 2026-12-25 (late evening), point D: take over the joint contract text 4.2 from CO.RA.PAN commit `bf6947468`, with new pin, decision record and a consistency check across the repositories |
| Kind | contract addition, jointly adopted (CO.RA.PAN D223) |
| Builds on / amends | CPD-0071 (text 4.1), whose bundle becomes `previous_revisions[0]` |
| Does not change | contract revision 4, any conformance vector, any release, package, digest, part id, verdict, scientific rule, layer or row |

## Context

CO.RA.PAN separates its two holdings into research populations of their own (its D223) and states in every release manifest which one the
release belongs to. Text 4.2 names that key in section 7. CO.PRE.PAN reviewed the wording before (its Session D).

## Decision

1. The bundle of CO.RA.PAN commit `bf6947468f98dbdb2c0cf5e313c4803bac7b69a8` is vendored **byte for byte** (four files, tree digest
   `aba2663e9853777d41a49ff3bb41801d82bb41f1bdf6ddd08579b201a8219d99`). Only `CONTRACT.md` differs from text 4.1.
2. **`holding`** is optional: `PRODUCTION`, `HISTORIC` or `PRESS`, the holding every member belongs to. A reader never infers it from a path
   or a release id; absent means nothing is stated.
3. **CO.PRE.PAN states `holding: PRESS`** in every release frozen from now on. Every member of the press store is press. Working states
   carry no such key.
4. Releases frozen before (`coprepan-csd-2026-12-17.001`, `coprepan-csd-2026-12-22.001`) stay as they are and state nothing.

## Consequences

* A consumer can tell a press release from a radio release from the manifest alone, for releases from this text on.
* A reader that assumes one holding for an earlier CO.PRE.PAN release does so from its own knowledge, not from the manifest.

## Alternatives considered

* **Vendor the text and state nothing:** possible, the key is optional; rejected, the statement costs one line and saves a consumer the guess.
* **Add the key to the frozen releases:** rejected; a release is never altered.

## Not decided here

Nothing about CO.RA.PAN's holdings; their status file of the joint adoption (`CSD_V1_ADOPTION.json`, canonical home) is CO.RA.PAN's to update.
