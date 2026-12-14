# CSD and storage: the storage proposal P1–P5, and a retention rule for native layer objects

**Status: ASSESSMENT and PROPOSAL.** Nothing here is decided. Nothing has been migrated, removed or changed in any preservation
stock, backup, retention rule or production root. The joint storage contract `crosscorpus-storage/v1` (IN_FORCE) is unchanged.

- **Run:** CSD Phase II, branch `arch/crosscorpus-dataset`, 2026-12-14.
- **Measurements:** the quantities marked *measured* were read on 2026-12-14 from `coprepan_workspace` (read-only directory
  listings). CSD sizes are in the qualification document of this run.

## 1. Which "P1–P5"

Two different sets of rules share the letter P, and they must not be confused:

| Name | Source | Status |
|---|---|---|
| **P1–P5 of the storage proposal** (the subject of this document) | CO.RA.PAN, `docs/crosscorpus/2026-12-12_PROPOSAL_crosscorpus_storage_v1_amendments_D207.md` (D207, operator decision Q10 of 2026-12-12: "approved as a coordinated proposal; no unilateral change of joint contracts") | PROPOSAL to CO.PRE.PAN; not in force in either repository |
| the invariants of `crosscorpus-storage/v1` (e.g. "P2: every `RAW_PRESERVED` needs the bytes re-read on the primary") | the joint storage contract, cited in CPD-0033 and CPD-0035 | IN_FORCE; not touched here |

CO.PRE.PAN's own report `docs/agent-runs/2026-12-10_coprepan-adaptive-intake-and-72h-wave.md` names the first set: "The storage
proposal P1–P5 of CO.RA.PAN (crosscorpus-storage/v1) is a subject of the storage consolidation after this run".

The five proposed rules, in short:
- **P1:** ownership proof before every cleanup (Rule O).
- **P2:** compact packs (D161 ustar, members `b/<sha256>` plain or `z/<sha256>` zstd) as a permitted physical form of write-once
  JSON artefacts; a pack is a locator, not an identity.
- **P3:** logical identities stay the original SHA-256 values; no re-baseline.
- **P4:** shared verification evidence per copy and object.
- **P5:** no redundant reads.

## 2. The native stock the CSD reads (measured)

| Stock | Files | Bytes | Role |
|---|---:|---:|---|
| `layers/nlp_annotation` | 88,911 | 8,671,475,480 | NLP layer objects (write-once JSON); the only stored copy of the annotation (S8) |
| `layers/extraction` | 142,572 | 1,458,734,608 | older extraction objects (the scientific path replays extraction from the packs) |
| `layers/enrichment` | 128,961 | 341,103,445 | editorial metadata objects |
| `packs/` (local) | 22,896 (7,632 each of `.gz`, `.json`, `.jsonl`) | 3,567,298,629 | sealed WARC packs with their sidecars; preserved under `crosscorpus-storage/v1` |
| `scientific/` | 142 | 156,655,917 | processing ledger, identity register and their companions |

The per-document JSON objects are the small-file problem the storage proposal addresses: about 360,000 layer files.

## 3. Assessment per rule

| | Function | Effect on the CSD | Integration / simplification | Done on this branch | Open | Effect on storage, preservation, backup, fixity, retention |
|---|---|---|---|---|---|---|
| **P1** | no cleanup without proof of ownership | the CSD removes nothing: every move is to `retired/` or `quarantine/` inside its own store, under a recorded decision; temporary files live in `<store>/.tmp` | none needed in the CSD | by construction (`store.py`: "Nothing in this module deletes a file") | adopt Rule O for any future cleanup tool of CO.PRE.PAN (none exists in `src/` or `scripts/` today; only test and benchmark scripts remove their own directories) | none; the CO.RA.PAN temp clean-up of 2026-10-26 to 12-11, which also removed CO.PRE.PAN session temp folders, touched no CSD or preservation data |
| **P2** | fewer, larger physical files for write-once JSON artefacts | the CSD is itself a compact physical form of everything the scientific path derives: Parquet segments per (table, layer, cluster), with content addressing | for the **derived** layers, the CSD makes a second compact form (packs of layer JSON) largely redundant **if** native layer objects can later be retired (section 5); for the **raw** WARC packs, P2 does not apply (they are not JSON-class) | the CSD segment store | whether P2 is still needed for `layers/` depends on the retention decision of section 5; while the native objects are kept, P2 would shrink their file count (about 360,000 files) without changing an identity | a P2 migration would rewrite the physical form of the preserved layer objects and needs its own decision; nothing done |
| **P3** | identities never re-baselined | fully met: segment id = SHA-256 of its bytes; part id and content digest derive from the rows (contract section 3); compaction and withdrawal keep part ids; the native identities (document version, `nlp_fingerprint`, `extraction_payload_sha256`) are read and bound as pins, never rewritten | none | yes | none | none |
| **P4** | verification evidence per (copy, object), reused only for the same statement on the same copy | implemented in the CSD as contract section 9.2 (revision 3): `COPY_ID`, hash-chained `EVIDENCE.jsonl`, size and mtime, maximum age, a rotation that re-hashes 1/B of the objects on every run; content evidence keyed on the content digest; another copy's evidence never counts | the same evidence model could serve the preservation copies (share and backup); that is Session D's domain and is not touched | in the CSD (`verify.py`) | P4 for the preservation stock: a decision and Session D's work, not this run's | CSD verification cost drops to the changed objects plus the rotation share (measured in the qualification) |
| **P5** | one read serves every comparison | partly: the intake digests rows while writing; `add_segment` hashes the written file once; `verify` reads an object once for fixity and, when content evidence is missing, a second time for the content check | **a known P5 gap**: fixity and content can share one read (hash the bytes and parse the same buffer); likewise package copies are hashed again on registration | intake and registration | merge the two reads in `verify` and `archive` | lower read volume on full verification; no effect on preservation |

## 4. What the CSD changes for storage

- **New, separate stock.** A CSD store is a new physical stock beside the native objects. It is derived and reproducible from
  them, as long as they are kept.
- **Not a preservation stock yet.** Nothing of the CSD is preserved or backed up today. A CSD state that is meant to outlive
  the native objects (section 5) must first be preserved with two copies and fixity evidence, like the packs.
- **Retirement and withdrawal never delete.** Retired segments go to `retired/`, withdrawn ones to `quarantine/`. Their
  retention is open (contract open point 2). Erasing the quarantine is an operator or legal decision (CPD-0017 §6).

## 5. Retention: five things that must not be confused

| | What | Today | Who decides |
|---|---|---|---|
| **CSD segment retirement** | `Store.retire`: a segment whose every part lives on elsewhere moves to `retired/` | implemented; needs a recorded decision; nothing is deleted | the operator, per retirement |
| **Cache removal** | regenerable working files: `<workdir>/memo.json`, `reuse.pickle`, ledger cuts, `<store>/.tmp`, development venvs | not evidence; may be removed by their owner (P1) | the session that made them |
| **Native layer retention** | `layers/nlp_annotation`, `layers/enrichment`, `layers/extraction` | **protected; kept in full** | not decided; rule proposed below |
| **Original sources** | the sealed packs (`RAW_PRESERVED`) on the preservation root and its backup | governed by `crosscorpus-storage/v1` and Session D; never a CSD subject | unchanged |
| **Provenance** | processing ledger, identity register, CSD `REGISTRY.jsonl`, `INTAKES.jsonl`, `EVIDENCE.jsonl`, release manifests | kept for good | unchanged |

### 5.1 Proposed qualification rule before any native layer object may be decommissioned (PROPOSAL)

A native layer class (for example `layers/nlp_annotation`) may be proposed for decommissioning only when **all** of the
following hold. Each is recorded as evidence; the decision itself is the operator's.

1. **Field coverage.** Every field of the native object's schema is mapped either to a named CSD table, layer and column, or
   to a documented derivation from other stored rows. The map must cover 100 % of the fields.
2. **Reconstruction.** For every object of the class, a reconstruction from the CSD rows reproduces the object byte for byte
   (SHA-256 = its fingerprint). Where byte identity is impossible by design, a documented semantic equivalence with its
   limits is required instead, and the decision must accept that limit by name.
3. **S8 settled.** Either a controlled re-annotation of a sample reproduces the stored NLP objects (the check the report of
   2026-12-10 asks for), or the operator accepts in writing that the CSD rows become the only copy of the annotation.
   **Until then the NLP layer objects are the only copy and are not decommissionable.**
4. **Preserved CSD.** The CSD state that binds the reconstructed rows is preserved with two copies, fixity evidence per copy
   (P4) and an archive package (BagIt + RO-Crate) that reads on its own.
5. **Move aside, do not delete.** Decommissioned objects first move aside, as retired CSD segments do. They are deleted only
   after a stated retention period and by a second recorded decision.
6. **Records.** Steps 1–5 are recorded in a dated run report and a CPD decision.

None of steps 1–6 is done. Step 1 is prepared by the producer adapter, which keeps the fields the analysis export drops as
stand-off layers. Steps 2 and 3 are the next work items. **Not authorised in this run:** re-annotation, removal of any
object, or any change of a retention rule.
