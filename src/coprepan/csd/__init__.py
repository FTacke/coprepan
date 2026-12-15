"""CO.PRE.PAN's own implementation of the joint scientific dataset contract ``crosscorpus-scientific-dataset/v1``.

Status: **IMPLEMENTED, NOT ADOPTED, NOT ACTIVE.** Developed against draft text revision 3.3 (CO.RA.PAN commit 6e1beef88, with the section 6.2 catalogue-form, section 5/6/7 format/seq, section 6.1 compacted_from
clarifications and the section 7 manifest-key naming; vendored verbatim in
``contracts/crosscorpus-scientific-dataset-v1``). The contract is not adopted by either repository; nothing here runs in production.
Only ``identity`` and ``spec`` work without ``pyarrow``; every other module needs the CANDIDATE pins of
``config/stack/csd-requirements.txt`` (pyarrow 26.0.1, duckdb 2.0.1), installed in an environment of their own.

Modules: ``identity`` (section 3), ``types`` (4), ``spec`` (11), ``store`` (5, 6), ``intake`` (3-5), ``release`` (7, 8),
``views`` (9), ``compaction`` (6.1), ``verify`` (fixity and content evidence), ``archive`` (10), ``press`` (the CO.PRE.PAN
corpus specification and producer adapter on the native layer objects).
"""

CONTRACT = "crosscorpus-scientific-dataset/v1"
CONTRACT_REVISION = 3                # the revision a manifest records (an integer, section 7); texts 3.x use vector set 3
CONTRACT_TEXT_REVISION = "3.3"
CONTRACT_COMMIT = "6e1beef88e9983e0e0989fa933ed5ae5a4b6c48d"
# revisions a reader of this implementation accepts (section 7: an unknown revision is refused)
READABLE_REVISIONS = (2, 3)
STATUS = "IMPLEMENTED_NOT_ADOPTED"
