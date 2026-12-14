"""CO.PRE.PAN's own implementation of the joint scientific dataset contract ``crosscorpus-scientific-dataset/v1``.

Status: **IMPLEMENTED, NOT ADOPTED, NOT ACTIVE.** Developed against draft revision 2 (CO.RA.PAN commit 11d6b4dd5; vendored verbatim in
``contracts/crosscorpus-scientific-dataset-v1``). The contract is not adopted by either repository; nothing here runs in production.
Only ``identity`` and ``spec`` work without ``pyarrow``; every other module needs the CANDIDATE pins of
``config/stack/csd-requirements.txt`` (pyarrow 26.0.1, duckdb 2.0.1), installed in an environment of their own.

Modules: ``identity`` (section 3), ``types`` (4), ``spec`` (11), ``store`` (5, 6), ``intake`` (3-5), ``release`` (7, 8),
``views`` (9), ``compaction`` (6.1), ``verify`` (fixity and content evidence), ``archive`` (10), ``press`` (the CO.PRE.PAN
corpus specification and producer adapter on the native layer objects).
"""

CONTRACT = "crosscorpus-scientific-dataset/v1"
CONTRACT_REVISION = 2
CONTRACT_COMMIT = "11d6b4dd5a6a86ef6dd5bebfcaf380d338e95dbe"
STATUS = "IMPLEMENTED_NOT_ADOPTED"
