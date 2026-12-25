"""CO.PRE.PAN's own implementation of the joint scientific dataset contract ``crosscorpus-scientific-dataset/v1``.

Status: **IMPLEMENTED, ADOPTED JOINTLY, IN PRODUCTIVE USE** since 2026-12-17 (CPD-0069). The text in force here is revision 4.2
(CO.RA.PAN commit bf6947468, record D223; CPD-0074), additive to 4.1 (CPD-0071) and 4.0 (CPD-0062), vendored verbatim in
``contracts/crosscorpus-scientific-dataset-v1``: ``CONTRACT.md``, ``conformance/VECTORS.json`` of revision 3,
``conformance/VECTORS_REV4.json`` and ``conformance/VECTORS_TEXT_4_1.json``. Text 4.0 adds section 15 (R4.1, R4.2, R4.4, R4.5,
R4.7, R4.8, R4.9, R4.10); R4.3 is deferred. Text 4.1 adds section 4 points 6 and 7 (``null`` column types, structural columns); text 4.2 names the optional manifest key
``holding`` (section 7).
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
CONTRACT_TEXT_REVISION = "4.2"
CONTRACT_COMMIT = "bf6947468f98dbdb2c0cf5e313c4803bac7b69a8"
# section 7 (text 4.2): the holding every member of a release of this corpus belongs to
HOLDING = "PRESS"
# revisions a reader of this implementation accepts, in every read path (section 7: an unknown revision is refused)
READABLE_REVISIONS = (2, 3, 4)
STATUS = "IMPLEMENTED_ADOPTED_JOINTLY_ACTIVATED"
