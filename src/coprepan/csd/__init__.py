"""CO.PRE.PAN's own implementation of the joint scientific dataset contract ``crosscorpus-scientific-dataset/v1``.

Status: **IMPLEMENTED, ADOPTED JOINTLY (text 4.0, CPD-0062; text 3.3 before it, CPD-0061), NOT ACTIVE.** Developed against text
revision 4.0 (CO.RA.PAN commit 3c1c190a6, record D211; vendored verbatim in ``contracts/crosscorpus-scientific-dataset-v1``:
``CONTRACT.md``, ``conformance/VECTORS.json`` of revision 3 and ``conformance/VECTORS_REV4.json``). Text 4.0 adds section 15
(R4.1, R4.2, R4.4, R4.5, R4.7, R4.8, R4.9, R4.10); R4.3 is deferred. Adoption is not activation: nothing here runs in production,
and a state built here stays a development ``working_state``.
Only ``identity`` and ``spec`` work without ``pyarrow``; every other module needs the CSD pins of
``config/stack/csd-requirements.txt`` (pyarrow 26.0.1, duckdb 2.0.1), installed in an environment of their own.

Modules: ``identity`` (section 3), ``types`` (4), ``spec`` (11), ``store`` (5, 6), ``intake`` (3-5), ``release`` (7, 8),
``views`` (9), ``compaction`` (6.1), ``verify`` (fixity and content evidence), ``relations`` (15.3), ``archive`` (10),
``press`` (the CO.PRE.PAN corpus specification and producer adapter on the native layer objects).
"""

CONTRACT = "crosscorpus-scientific-dataset/v1"
# the revision a manifest records (an integer, section 7): 3, or 4 for a state whose specification declares ``references``
# (section 15.8: the one rule of revision 4 that changes a verdict); texts 3.x and 4.x do not change it
CONTRACT_REVISION = 3
CONTRACT_REVISION_REFERENCES = 4
CONTRACT_TEXT_REVISION = "4.0"
CONTRACT_COMMIT = "3c1c190a61b113c839be16e6c2bb7285cbbd2efd"
# revisions a reader of this implementation accepts, in every read path (section 7: an unknown revision is refused)
READABLE_REVISIONS = (2, 3, 4)
STATUS = "IMPLEMENTED_ADOPTED_JOINTLY_NOT_ACTIVATED"
