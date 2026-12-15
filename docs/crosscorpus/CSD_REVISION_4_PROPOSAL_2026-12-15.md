# `crosscorpus-scientific-dataset/v1` — revision 4: CO.PRE.PAN's proposal text (2026-12-15)

**Update 2026-12-15: text 4.0 is adopted jointly (CPD-0062 here, D211 at CO.RA.PAN, bundle digest `7150c214…`), not activated.
The points are implemented in the readers (R4.10 at `provenance/registry/` in the store; R4.4 skipped for SUBSET packages, an
interpretation to be confirmed; a package payload store has no sealed epochs of its own). R4.3 stays deferred, R4.5 point 1
stays open. The text below is the historical proposal.**

**Status (at writing):** PROPOSAL. This is CO.PRE.PAN's text for the joint revision 4, written against the point list agreed with
CO.RA.PAN's Dataset session on 2026-12-15. That session had no draft and no numbering of its own and added points R4.2(b) and
R4.5(c). It is not part of the vendored bundle and does not change 3.3. The canonical home (CO.RA.PAN) takes, reworks or refuses
each point. **Nothing here is adopted.** Adoption is a joint act of both operators (CPD-0061, "Not decided here").

Implemented on CO.PRE.PAN's side as a candidate, outside the 3.3 specification digest:
- `withdrawal.reference_findings`;
- `verify_state(..., references=)` with the outcome `WITHDRAWN_REFERENCES`;
- `press.REFERENCES`;
- the handling of withdrawals in `press_incremental`;
- the vectors `docs/crosscorpus/csd_rev4_reference_vectors.json`, which `tests/test_csd_store.py::test_revision_4_candidate_reference_vectors` runs.

## R4.1 `corpus_scoped` tables

3.3 already carries `kind: corpus_scoped` and `group_column` in the manifest's `tables` (CO.PRE.PAN's `decisions`,
`exclusions` and `outlets` since Phase II), but its text names neither. Proposed text:

> A table of kind `corpus_scoped` holds facts about the corpus state, not about one member document. Its parts are keyed by a
> **group key** (the value of `group_column`, e.g. an acquisition run or an outlet). A group is bound like a document's part.
> Rules 1–5 of §8 apply with "group" for "document". A group key is never a member, and a group part never carries a document
> pin or an `on:` reading. A reader exposes the table without document order and without the `_for_documents` macro. A delta
> (§6) may carry, restate or drop a group. A group that is dropped is not "withdrawn": withdrawal (§6.3) concerns documents.

## R4.2 `GROUPS` binding entry and digest

(a) **Digest.** The fourth binding entry `GROUPS {file, rows, sha256}` lists `(table, group_key)`. It is checked like
`SEGMENTS`, `PARTS` and `DOCUMENTS` before any read: SHA-256 and row count. `(table, group_key)` is unique within `GROUPS`;
a duplicate is refused. The row count is part of the check, as for `SEGMENTS` and `PARTS`. A manifest whose `groups` names a
table without `GROUPS`, or the reverse, is refused. CO.PRE.PAN already writes and checks it (3.3 allows further binding entries). Revision 4
makes it mandatory when a `corpus_scoped` table is bound.

(b) **Order.** The rows are ordered by `(table, group_key)` in code-point order, so that the digest does not depend on the
order of delivery. A reader refuses unordered rows only in a state of revision 4 or later. CO.PRE.PAN's Phase II writer kept
the order of delivery, so states of revision 3 such as Studies' `full-1` stay readable. CO.PRE.PAN's incremental writer
sorted the keys from the start; since 2026-12-15 `freeze` sorts them for every caller.

(c) **Reader gate (CO.PRE.PAN, 2026-12-15).** `release.groups_problems` holds every R4.2 rule. `check_release` applies it, and
so do all read paths: views, verify and package. The rules:
- the manifest's `groups` and the `GROUPS` entry exist together, with the same rows per table;
- no duplicate keys;
- the order of (b), from revision 4;
- every bound group of a `corpus_scoped` table is listed.

Before this, the reader refused only a digest mismatch and a duplicate key; a missing entry or a bound but unlisted group was
caught only at the freeze. On the real states (`full-1`, `q4`, `q13`) the gate passes and the check costs 0.01 s.

## R4.3 Table-level deltas

Measured in Phase III: each intake restates only the changed relation subjects and groups. The **binding** of a complete state,
however, is O(members): `DOCUMENTS` lists every member, and `PARTS` lists every part of a `PARTIAL` segment. Proposed for
discussion, not yet implemented:

> A manifest may bind a table by reference: `binding_carried: {table: {from_state, from_manifest_sha256}}` means that
> the table's binding is the named earlier state's binding for that table. That state must be in the same store and lie on this
> state's `previous_release` chain, and the reader resolves it with the same checks. A table bound by reference counts as
> unchanged.

Open: whether readers and packages must then follow chains (cost against bytes), and how retirement keeps the referenced binding
readable. CO.RA.PAN's condition for a later return (review 2026-12-15): retirement must keep the referenced binding readable,
or the reference is refused. **Both sides defer this point** (CO.RA.PAN, measured on its 12-07 chain: 3,614 documents, about
101k parts, the binding cost is not yet a problem there). The measured binding cost is in the Phase III report; R4.3 can wait
for a corpus where that cost matters.

## R4.4 Corpus-wide text-reuse relations

> A `release_wide` table whose layer has `scope: "release"` (text reuse) is a function of the **membership** of the state. A row
> may name another member (`target_document_id`). A state restates a subject's part whenever the membership changes a pair of
> that subject. Every target named by a bound row is a member of the same state; `target_in_state` is then always true and
> remains only as a check.

CO.PRE.PAN's incremental intake restates exactly the subjects whose pairs changed (Phase III report §3).

## R4.5 References to withdrawn documents (declared semantics)

**The case.** After a withdrawal of document A (§6.3), a later state still binds B's relation part, whose row names A in
`target_document_id`. 3.3 verifies such a state `PASS`. Measured: `test_a_reference_to_a_withdrawn_document_is_found`, vector
`ref-stale-relation`. A logical filter in a reader does not help: an archive package carries B's bytes to the outside.

(a) **Declaration.** The corpus specification declares every column that holds a document id of the corpus:

```json
"references": [
  {"table": "relations",  "layer": "reuse",     "column": "target_document_id",                 "rule": "recompute"},
  {"table": "exclusions", "layer": "exclusion", "column": "document_version_id",                "rule": "null"},
  {"table": "exclusions", "layer": "exclusion", "column": "detail", "path": ["newer"],          "rule": "null"}
]
```

(b) **Rules**, declared before any withdrawal:
- `recompute`: the producer restates the referring part without the withdrawn document;
- `null`: the value becomes null and the row stays;
- `remove_row`: the row is dropped.

Any other value refuses the specification.

(c) **Machine check per reference column.** A state or a package passes only if no bound row names a withdrawn document in a
declared column or JSON path. `verify` reports the findings per column (`WITHDRAWN_REFERENCES`, never `PASS`), and the reader
refuses such a state unless the caller declares a reduced reading. A package (§10) is never built from such a state.

(d) **Withdrawal itself** stays as in 3.3 (rewrite, quarantine, `WITHDRAW` event). The next state of the producer applies the
rules. A frozen state from before the withdrawal keeps failing closed.

**Open points and CO.RA.PAN's review (2026-12-15):** CO.RA.PAN accepts (a)–(d).
1. Identifiers that are not document ids of the corpus can still point to the withdrawn text: fetch ids, work ids and addresses
   in press `decisions` and `documents.provenance`. Does a withdrawal reach them? This is a legal question as much as a
   technical one. *Review:* for CO.RA.PAN the point does not split (its `document_id` is the recording id); it stays open for
   CO.PRE.PAN's fetch and work ids. CO.RA.PAN audits its tables and declares references (expected: few or none).
2. *Agreed:* a declared reduced reading may apply `null` and `remove_row` logically in views, but it must be named in the
   reader call and recorded in its result. A package or archive is never built from such a state.
3. *Agreed:* adding a `references` declaration is a specification change in the sense of §5.

## R4.7 Read qualification (evidence, §9.2)

Agreed in substance (CO.RA.PAN review 2026-12-15); text proposed:

> Before a scientific read, a reader qualifies the state on its copy from the copy-bound evidence alone, without opening a
> segment or hashing a payload, as one of `QUALIFIED`, `STALE`, `UNVERIFIED` or `FAILED`. Missing, stale or negative evidence
> means refusal, unless the caller opts in explicitly; the opt-in is recorded in the reader's result.

The carrier of the evidence is left to the implementation: CO.RA.PAN keeps per-object evidence records
(`verification.qualify_for_read`); CO.PRE.PAN keeps a seal per (state, copy) beside its per-object `EVIDENCE.jsonl`. The
reader's **default** differs today: CO.PRE.PAN's development reader refuses by default; CO.RA.PAN's refuses only from
activation on. CO.PRE.PAN's position: the contract need not fix the default before activation; at activation the default is
refusal.

## R4.8 Copy identity is a file identity

Found by CO.PRE.PAN and confirmed by CO.RA.PAN on 2026-12-15 (both implementations had the gap; both fixed it the same way:
CO.PRE.PAN `ac4233a`, CO.RA.PAN `4079989e0`). A byte copy of a store (backup, restore, duplicated directory, mtimes kept) carries
`COPY_ID`, the evidence register and any seal. Size and mtime cannot tell it from the original, so evidence of one physical copy
counted for another. Proposed text:

> `COPY_ID` names one physical copy. The copy state binds it to the identity of the file that holds it: the file system's
> volume and file identity, or the resolved path where the file system gives no file identity. Size and mtime are not a copy
> identity. A copy whose `COPY_ID` file no longer has the bound identity is **inherited**: no evidence under that id counts on
> it, and its read qualification is `UNVERIFIED`. The next verification on it sets the inherited id aside (it is kept, not
> deleted), assigns a new `COPY_ID`, binds it, and re-establishes fixity for every object from the bytes.
>
> A move that keeps the file identity keeps the copy, and so does a hard-linked or otherwise same-file directory: a new path
> is not a new copy; only a new file identity is.
>
> A copy without a binding is bound by its next verification. A reader **MUST** expose the binding status of the copy it
> reads (`BOUND`, `UNBOUND` or `INHERITED`) and **MAY** refuse `UNBOUND` in a strict mode; it cannot bind the copy itself and
> cannot tell an unbound copy from its original. A store must be bound before it is copied.
>
> The binding lives with `COPY_ID` in the copy's evidence root and is bound to that file. Where the copy state lies outside
> the store (a package's `data/` is payload only, §10), the binding is in that outside evidence root, never in `data/`. The
> binding is copy state and never payload.
>
> Limits: (1) a copy taken before the store was bound cannot be told from its original; (2) where the file system gives no
> file identity and the resolved path stands in for it, a restore to the **same path** cannot be detected.

Both readers are now strict. They refuse the evidence of an `UNBOUND` copy unless the reader declares an opt-in, which is
recorded. CO.PRE.PAN's reader exposes the status in `csd_access.copy_binding`. CO.RA.PAN made its reader strict on
2026-12-15 (opt-in `accept_unbound_copy`, recorded in `opt_ins`; its candidate vector `unbound-copy-strict`, commit
`52ee197cb`); before that it accepted such evidence and reported `copy_binding: UNBOUND`. Both implementations rotate
verification every 7 days (CO.RA.PAN `config/csd_verification_policy.json`; CO.PRE.PAN D6 of the activation guide).

Measured: CO.PRE.PAN, first verification of a byte copy of a 29,633-member state: 134 objects, 467 MB re-hashed, 10.4 s from
the OS cache. CO.RA.PAN, a 3,593-member shadow release: 1,111 objects, 1.79 GB, 21.2 s; next run 0.8 s.

## R4.6 Conformance vectors

Proposed vectors for the canonical home's `VECTORS.json`:
- the eight reference cases of `csd_rev4_reference_vectors.json`;
- for R4.2:
  - `groups-digest-mismatch` (refuse);
  - `groups-entry-missing-while-groups-declared` (refuse);
  - `groups-unordered` (refuse, R4.2(b));
  - `groups-duplicate-key` (refuse; CO.PRE.PAN's freeze and reader check this since 2026-12-15,
    `test_a_group_key_listed_twice_is_refused`);
  - `group-bound-but-not-listed` (refuse; 3.3 freeze already does this);
- for R4.4:
  - `relation-target-not-member` (refuse).
- for R4.8 (supported by CO.RA.PAN):
  - `evidence-from-byte-copy` (refuse: the reader treats a byte copy carrying the original's `COPY_ID` and evidence as
    `UNVERIFIED`); CO.PRE.PAN `test_a_byte_copy_of_a_verified_store_is_not_verified`, CO.RA.PAN
    `test_evidence_carried_by_a_byte_copy_is_not_evidence_of_the_copy`;
  - `moved-on-same-volume` (accept: the copy and its evidence stay valid), so that a reader which always refuses cannot pass
    (proposed by CO.RA.PAN; CO.PRE.PAN's test covers it in the same test function).

Changes come as comments on this text, not as a competing draft.

**Candidate vector file (2026-12-15):** CO.RA.PAN keeps the candidates at its canonical home in
`docs/crosscorpus/CSD_REV4_CANDIDATE_VECTORS.json` (commit `52ee197cb`). That file is not `conformance/VECTORS.json`, which
belongs to the pinned 3.3 bundle. It holds:
- the eight reference cases, checked here as verbatim copies of `csd_rev4_reference_vectors.json`;
- eleven named vectors, each with the read paths it is asserted in. These are the cases above plus `unknown-contract-revision`,
  `binding-order-independent` and `unbound-copy-strict`.

CO.RA.PAN's results (its candidate checker `rev4.py`):
- the eight reference cases match;
- the five `groups-*` cases and `relation-target-not-member` are refused;
- `unknown-contract-revision` is refused in all three read paths.

**R4.2 and R4.9 inputs as data (CO.PRE.PAN, 2026-12-15):** `docs/crosscorpus/csd_rev4_groups_vectors.json`, drafted at
CO.RA.PAN's request so that both checkers run the same data:
- nine GROUPS cases: seven refusals and two accept controls, `groups-valid` and `groups-unordered-revision-3`;
- one binding-order case.

They use rows and manifest fields, not Parquet bytes. A digest case writes the rows in each implementation's own format and
checks them against a wrong entry. CO.PRE.PAN runs them through its reader rule
(`test_the_rev4_groups_vectors_give_their_verdict_in_the_reader_rule`, `test_the_rev4_binding_order_vector_is_the_writers_order`).
Differences go into the candidate vector file at the canonical home.

**CO.RA.PAN's run (commit `f0ae170f6`):**
- It reproduces all ten verdicts; its copy is byte-identical (same git blob).
- Its checker closed three gaps: no revision gate, a total count instead of a count per table, and no bound-key check.

**Recorded difference:** CO.RA.PAN's 3.3 read paths still refuse a `GROUPS` entry as unknown. Text 3.3 §7 requires this of a
reader that does not know the entry, and routing it to the R4.2 rules now would be a one-sided adoption.
- **The consequence:** every CO.PRE.PAN press state binds `corpus_scoped` tables and so carries `GROUPS`. Such a state cannot
  be read by CO.RA.PAN's readers until revision 4 is adopted. This is one reason to adopt R4.1/R4.2.
- **CO.PRE.PAN's own reader** has known `GROUPS` since Phase II, as its own further binding entry. It reads such states under
  3.3; this does not adopt revision 4.

Reviewed by CO.PRE.PAN, with two points to settle before adoption:
- The named vectors are descriptions. To become conformance vectors they need inputs and expected verdicts as data, as the
  eight reference cases have.
- CO.RA.PAN asserts the R4.2 and R4.4 refusals in its candidate checker, not in its `verify` and reader. It binds no
  `corpus_scoped` or relation table, so this is enough today. For adoption, the rule must sit in every read path, as for
  `unknown-contract-revision`.

**R4.5 point 1, CO.RA.PAN's audit:** in `dev-shadow-2026-12-15` (3,593 members, 260 columns), no column names another member's
document id. CO.RA.PAN's `references` declaration would therefore be empty.

## Reader compatibility

Agreed by CO.RA.PAN (review 2026-12-15).

- A 3.3 reader of a revision-4 state: `GROUPS` is a known further entry and is checked. A `references` key in the specification
  is opaque to it. A 3.3 reader therefore reads a revision-4 state, but cannot see stale references. The revision must say that
  only a revision-4 reader may claim `PASS` for a state with declared references.
- **Proposed settlement (Phase III closure, 2026-12-15):** a state that declares `references` (or uses any other rule of
  revision 4 that changes a verdict) records `contract_revision: 4` in its manifest. A 3.3 reader refuses a revision it does
  not know (§7: CO.PRE.PAN's `check_release` returns "contract revision 4 is unknown to this reader", and `verify` and the views
  refuse; `test_a_revision_3_reader_never_passes_a_later_revision`). An older reader therefore never claims `PASS` for
  withdrawal semantics it does not know; it does not read such a state at all. A state without revision-4 rules keeps
  recording 3 and stays readable by both. Proposed vector: `unknown-contract-revision` (refuse), asserted in **every** read path:
  the view/connect, verify, and read qualification. A reader that refuses in one path and passes in another is the failure
  mode. **Confirmed by CO.RA.PAN (2026-12-15):** before that day only its view path refused, while its verify and
  qualification passed on bytes and digests alone. It fixed this in `feaa51a66`
  (`test_verification_and_qualification_never_pass_an_unknown_contract_revision`). CO.PRE.PAN's test covers `check_release`,
  `verify` and the views.

## R4.9 Canonical order of the binding files (proposed, closure 2026-12-15)

> The rows of `PARTS` are ordered by `(segment, table, layer, document_id)` and those of `SEGMENTS` by `(segment,
> layer_version, status)`, in code-point order (CO.PRE.PAN's writer). The same binding then gives the same bytes whatever path produced it (a
> chain or a build from scratch, an incremental or a full validation).

Found by CO.PRE.PAN: the order of corpus-scoped group keys came from a Python set, so two processes wrote the same binding in
different `PARTS` orders. Fixed in the writer (PARTIAL rows sorted). CO.RA.PAN's writer is deterministic but follows the
order in which entries were carried, so the same state reached by two paths is not guaranteed byte-identical. Today this is an
implementation property. The rule makes it a contract property and lets a byte-equality vector hold on both writers. Proposed
vector: `binding-order-independent` (the same binding assembled in two orders gives the same `PARTS` digest). A reader does
not need to check the order (R4.2(b) already orders `GROUPS`). **CO.RA.PAN takes it as a rule** and writes this order since
commit `52ee197cb` (its test `test_binding_files_do_not_depend_on_the_order_of_the_binding`).

## R4.10 Location of sealed registry epochs (proposed by CO.RA.PAN, 2026-12-15)

> The open epoch is `REGISTRY.jsonl`. A sealed epoch `k` is `provenance/registry/epoch-<kkkk>.jsonl` (`k` zero-padded to 4
> digits, as text 3.3 §10 already fixes for packages), relative to the store root in a store and to `data/` in a package. A
> reader orders epochs by the parsed `k`. A missing epoch, a gap or a duplicate `k` fails closed.

Today 3.3 fixes the location only for packages (§10). The store location is implementation-defined:
- CO.RA.PAN: `<store>/provenance/registry/epoch-<k>.jsonl`;
- CO.PRE.PAN: `<store>/registry/epoch-<kkkk>.jsonl`.

The Studies reader already implements CO.RA.PAN's rule, so a store of CO.PRE.PAN's with a sealed epoch would fail closed there.

**CO.PRE.PAN's position: agreed, with the 4-digit padding.**
- A reader of epoch files must accept a CO.RA.PAN store's file name until the padding is the rule: CO.PRE.PAN's
  `archive.epoch_files` already accepts the unpadded names that packages built before text 3.3 carry.
- **No CO.PRE.PAN store has ever rotated.** The only epoch files on this machine are the three package files
  `data/provenance/registry/epoch-0000.jsonl`, which already conform. Moving the store location therefore needs no migration.
- CO.PRE.PAN changes its store path (`Store._epoch_path`) when the rule is adopted. Fail-closed is already its behaviour:
  `registry_head_problems` refuses a missing epoch, and `epoch_files` refuses a gap, a duplicate or an unreadable name.
- Proposed vectors: `epoch-missing` (refuse), `epoch-gap` (refuse), `epoch-unpadded-name` (accept, same `k`).

## Adoption status

**Text 4.0 at the canonical home (2026-12-15):** CO.RA.PAN adopted the revision-4 text by its record D211. The commit is
`c49a95a18` on its branch; at the time of this review it was not yet on its remote. The bundle holds:
- `CONTRACT.md` with the new §15;
- `VECTORS.json`, unchanged;
- `VECTORS_REV4.json`.

**CO.PRE.PAN's review, read only:**
- **Digest:** our `release_contract.tree_digest` reproduces the bundle digest
  `cdf736a6f288cce5a3281dac85784e8921e19749373b2a44e877693e3d641174`.
- **Vectors:** all 18 CO.PRE.PAN cases are verbatim in `VECTORS_REV4.json`: the eight reference cases, the nine groups cases
  and the binding-order case.
- **§15:** it matches the points agreed here. R4.3 is deferred, and R4.5 point 1 stays a legal question (§14 point 10).

Two text points stand before CO.PRE.PAN pins the bundle:
1. **The header claims CO.PRE.PAN's adoption.** It reads "jointly adopted … by CO.RA.PAN (D211) and CO.PRE.PAN (its own
   record)", but no such record exists. Because the header is pinned text, this repeats the problem of the 3.3 "DRAFT"
   header, the other way round. A neutral header that points to `CSD_V1_ADOPTION.json` would avoid it.
2. **The introduction contradicts §15.8.** It says every state that records `3` "stays readable by a revision-3 reader".
   §15.8 correctly says that a state carrying `GROUPS` is refused by a reader that does not know the entry, and that covers
   every CO.PRE.PAN press state.

**Both points fixed (CO.RA.PAN commit `3c1c190a6`, on its remote):**
- the header is neutral: "The adoption status is kept outside this text, in `docs/crosscorpus/CSD_V1_ADOPTION.json`. NOT
  ACTIVATED.";
- the introduction says "… unless it carries `GROUPS` (§15.8)".

Re-checked here:
- only those two sentences of `CONTRACT.md` changed (blob `b02dcde1`); `VECTORS.json` `39b8d351` and `VECTORS_REV4.json`
  `16ebcdaa` are unchanged, and all 18 CO.PRE.PAN cases are still verbatim;
- **the final bundle digest is `7150c214ebb0a3717ad2b19b9eeb51949b7c358ad48a177aca43aa986aed4f33`**, reproduced with our
  `tree_digest`. `cdf736a6…` is void.

**Not done here:** neither vendoring the bundle nor a CO.PRE.PAN decision. The Phase III closure brief authorises revision 4 up
to adoption readiness only, and forbids a unilateral adoption. Adopting revision 4 is a decision for CO.PRE.PAN's operator.
On adoption, CO.PRE.PAN's store moves its sealed epochs to `provenance/registry/` (R4.10; no store has rotated, so no
migration is needed).

- Status for adoption: R4.1, R4.2, R4.4, R4.5 (with point 1 left open as a legal question), R4.7 and R4.8 have text,
  implementation on CO.PRE.PAN's side and vectors, and are ready for the joint adoption decision. R4.9 is implemented in both
  writers. R4.10 is agreed in principle; CO.PRE.PAN's store path changes on adoption. R4.3 stays deferred on both sides:
  - the incremental freeze here (closure report) removed the corpus-proportional validation without a manifest chain;
  - CO.RA.PAN measures a full binding validation at 0.29 s for 100,592 parts, after a packed segment index, and keeps full
    validation with a recorded validation record.
- Before adoption, the named vectors must become data, and the R4.2/R4.4 rules must sit in every read path (R4.6).
- A revision-4 reader of a 3.3 state: no declaration exists, so nothing is checked. It reports "references undeclared", not
  `PASS` on references.
