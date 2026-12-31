"""CPD-0095: no CO.PRE.PAN release holds a country above the ceiling of words per quarter (CPD-0092).

A synthetic store under the press specification; every text and number is invented. ``ceiling_words`` tightens the ceiling to a
few words; one test keeps the binding 3,000,000. Needs the CANDIDATE pins pyarrow / duckdb; everything is written below
``tmp_path``.
"""

import json
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
duckdb = pytest.importorskip("duckdb")

from coprepan import quarter_selection, quota  # noqa: E402
from coprepan.csd import archive, press as P, quarter_ceiling as QC, release as R, restate, spec as S, verify, views  # noqa: E402
from coprepan.csd.identity import sha256_file  # noqa: E402
from coprepan.csd.intake import Intake  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402
from coprepan.csd.work_index import WorkIndex  # noqa: E402

CONTRACT_DIR = Path(__file__).resolve().parents[1] / "contracts" / "crosscorpus-scientific-dataset-v1"
DECISION = {"id": "TEST-REL", "by": "test", "at": "2027-04-02T10:00:00+02:00"}
Q1, Q4 = "2027-02-10", "2026-11-10"
EARLIER = ("cl_x:doc:9001:v:aaa", "cl_x:doc:9002:v:aaa")


def _row(spec, table: str, layer: str, **values) -> dict:
    return {c: values.get(c) for c in spec.table(table).layer_columns(layer)}


def doc(spec, i: int, *, country="ar", day=Q1, body=10, target=None, work=None, fetched=None, zone=None):
    """One invented member: ``body`` BODY words (and three title words, which the ceiling does not count). ``fetched`` and ``zone``
    matter for a member without a date (``day=None``)."""
    dvid = f"{country}_x:doc:{i:04d}:v:aaa"
    meta = {"document": {"country_id": country, "outlet_id": f"{country}_x", "date": day,
                         "editorial_id": work or f"{country}_x:doc:{i:04d}"},
            "provenance": {"fetch_id": f"f{i}", "nlp_fingerprint": f"fp{i}", "extraction_payload_sha256": f"{i:064d}",
                           "scope_version": "scope/1", "fetch_started_at": fetched},
            "publication_date": {"pd_rule": "publication-date/1", "pd_date": day, "pd_time_zone": zone,
                                 "publication_month": day and day[:7]},
            "nlp": {"nlp_version": "nlp/1", "nlp_parser_words_by_text_type": None if body is None else {"body": body, "title": 3}}}
    tables = {"documents": {layer: [_row(spec, "documents", layer, **values)] for layer, values in meta.items()},
              "tokens": {"token": [_row(spec, "tokens", "token", token_id=f"{dvid}:TOKEN:0", form=f"inventada{i}", counted=True)]}}
    if target:
        tables["relations"] = {"reuse": [_row(spec, "relations", "reuse", relation="syndicated", rule="text-reuse/2",
                                              target_document_id=t, target_in_state=True, outlet_of=[f"{country}_x"])
                                         for t in target]}
    return dvid, tables


def grow(store: Store, spec, state: str, docs, *, previous=None):
    """A working state holding ``previous``'s binding and ``docs``. A first state also gets what every real press state has, so
    that the specification's declared references have their tables: an exclusion row and one reuse row, here between two
    documents of 2026 (:data:`EARLIER`, no ceiling)."""
    documents, clusters, binding, groups = [], {}, {}, {}
    if previous:
        documents, clusters, binding, groups = R.binding_of(store, previous)
    else:
        docs = [doc(spec, 9001, country="cl", day=Q4), doc(spec, 9002, country="cl", day=Q4, target=[EARLIER[0]]), *docs]
    intake = Intake(store, spec, intake_id=f"in-{state}", staging=True)
    for dvid, tables in docs:
        intake.add_document(dvid, tables)
    if not previous:
        intake.add_group("exclusions", "run-1", {"exclusion": [_row(spec, "exclusions", "exclusion", fetch_id="f-x", reason="held")]})
    intake.close()
    R.freeze(store, spec, state_id=state, kind="working_state", documents=documents + intake.order,
             cluster_of={**clusters, **intake.cluster_of}, binding={**binding, **intake.binding},
             groups={**groups, **intake.groups}, previous=previous)


@pytest.fixture
def stock(tmp_path):
    store = Store(tmp_path / "store", create=True)
    spec = P.load_spec()
    store.register_types(P.types_json(), source=P.SPEC_NAME)
    return store, spec


def members(store, state) -> list[str]:
    """The members of a state, without the two :data:`EARLIER` documents every state holds."""
    held = R.binding_of(store, state)[0]
    assert set(EARLIER) <= set(held)
    return [d for d in held if d not in EARLIER]


def release(store, spec, state, name, **kw):
    return R.freeze_release(store, spec, from_state=state, release_id=name, decision=DECISION, **kw)


def targets(store, state) -> dict[str, list[str]]:
    con = views.connect(store.root, state, allow_working_state=True, verification="unverified")
    out: dict[str, list[str]] = {}
    for subject, target in con.execute("SELECT document_id, target_document_id FROM relations ORDER BY 1, 2").fetchall():
        if subject not in EARLIER:
            out.setdefault(subject, []).append(target)
    return out


def expected_kept(docs, ceiling: int, label="2027-Q1") -> set[str]:
    """The pure cut on the work ids, independently of the release path."""
    rows = [(t["documents"]["document"][0]["editorial_id"], t["documents"]["document"][0]["country_id"],
             t["documents"]["nlp"][0]["nlp_parser_words_by_text_type"]["body"]) for _d, t in docs]
    kept, _left = quarter_selection.cut(rows, label, ceiling=ceiling)
    return {d for d, t in docs if t["documents"]["document"][0]["editorial_id"] in kept}


def test_a_country_above_the_ceiling_is_cut_and_the_release_says_so(stock, tmp_path):
    store, spec = stock
    above = [doc(spec, i) for i in range(5)]                                 # 50 words of one country in 2027-Q1
    below = [doc(spec, 10 + i, country="mx") for i in range(2)]              # 20
    earlier = [doc(spec, 20 + i, day=Q4, body=1000) for i in range(3)]       # no ceiling before 2027
    grow(store, spec, "s1", above + below + earlier)
    state_before = {p.name: sha256_file(p) for p in store.release_dir("s1").iterdir()}
    segments_before = set(store.segments())

    out = release(store, spec, "s1", "r1", ceiling_words=25)

    kept = expected_kept(above, 25)
    assert len(kept) == 2
    assert set(members(store, "r1")) == kept | {d for d, _t in below + earlier}
    assert out["previous_release"] == "s1" and set(store.segments()) == segments_before      # no relation crossed: no part added
    record = out["readings"]["quarter_selection"]
    assert record["version"] == "quarter-selection/1" and record["excluded_reason"] == "quarter_ceiling"
    assert record["counted_text_type"] == "body" and record["from_state"] == "s1"
    assert record["candidates"]["documents"] == 12 and record["excluded"]["documents"] == 3
    assert record["quarters"] == {"2027-Q1": {"ceiling_body_words_per_country": 25, "countries": {
        "ar": {"selected_documents": 2, "selected_body_words": 20, "excluded_documents": 3, "excluded_body_words": 30},
        "mx": {"selected_documents": 2, "selected_body_words": 20, "excluded_documents": 0, "excluded_body_words": 0}}}}
    # nothing is deleted or changed: the working state binds every document as before
    assert {p.name: sha256_file(p) for p in store.release_dir("s1").iterdir()} == state_before
    assert len(members(Store(store.root), "s1")) == 10
    # the record reproduces from the state it names
    every, _clusters, binding, _groups = R.binding_of(store, "s1")
    again, said = QC.select(store, spec, binding, every, ceiling_words=25)
    assert set(again) - set(EARLIER) == set(members(store, "r1")) and said == {k: v for k, v in record.items() if not k.startswith("from_state")}
    assert verify.verify_state(store, "r1")["ok"]

    packaged = tmp_path / "package"                                          # a package freezes again: the check holds there too
    archive.package(store, spec, "r1", packaged, cleared=None, external=False, contract_dir=CONTRACT_DIR, include_corpus_scoped=True)
    assert archive.verify_package(packaged)["ok"]


def test_the_binding_ceiling_needs_no_parameter_and_cannot_be_raised(stock):
    store, spec = stock
    assert quota.ceiling_for("2027-Q1") == 3_000_000 and quota.ceiling_for("2026-Q4") is None
    grow(store, spec, "s1", [doc(spec, i, body=1_600_000) for i in range(2)])
    documents, clusters, binding, groups = R.binding_of(store, "s1")
    for words in (None, 10 ** 9):
        with pytest.raises(R.FreezeRefused, match="QUARTER_CEILING_EXCEEDED: 2027-Q1 ar: 3200000"):
            R.freeze(store, spec, state_id=f"direct-{words}", kind="release", documents=documents, cluster_of=clusters,
                     binding=binding, groups=groups, readings={"release_decision": DECISION}, ceiling_words=words)
    out = release(store, spec, "s1", "r1", ceiling_words=10 ** 9)
    assert out["documents"] == 3 and len(members(store, "r1")) == 1
    assert out["readings"]["quarter_selection"]["quarters"]["2027-Q1"]["ceiling_body_words_per_country"] == 3_000_000


def test_the_members_a_decision_names_are_cut_like_any_other(stock):
    store, spec = stock
    docs = [doc(spec, i) for i in range(6)]
    grow(store, spec, "s1", docs)
    named = docs[1:5]
    out = release(store, spec, "s1", "r1", members=[*EARLIER, *(d for d, _t in named)], ceiling_words=20)
    assert set(members(store, "r1")) == expected_kept(named, 20) and out["documents"] == 4
    assert out["readings"]["quarter_selection"]["candidates"]["documents"] == 6


def test_a_later_release_of_a_larger_stock_stays_under_the_ceiling(stock):
    store, spec = stock
    first = [doc(spec, i) for i in range(3)]
    grow(store, spec, "s1", first)
    one = release(store, spec, "s1", "r1", ceiling_words=35)
    assert len(members(store, "r1")) == 3 and one["readings"]["quarter_selection"]["excluded"]["documents"] == 0
    manifest = sha256_file(store.release_dir("r1") / "CSD_RELEASE.json")

    later = [doc(spec, i) for i in range(3, 20)]
    grow(store, spec, "s2", later, previous="s1")
    two = release(store, spec, "s2", "r2", ceiling_words=35)
    assert set(members(store, "r2")) == expected_kept(first + later, 35) and len(members(store, "r2")) == 3
    assert two["readings"]["quarter_selection"]["quarters"]["2027-Q1"]["countries"]["ar"]["selected_body_words"] <= 35
    assert sha256_file(store.release_dir("r1") / "CSD_RELEASE.json") == manifest
    assert verify.verify_state(store, "r2")["ok"]


def test_reuse_rows_naming_a_document_left_out_are_stated_again_in_a_working_state(stock):
    store, spec = stock
    plain = [doc(spec, i) for i in range(4)]
    ids = [d for d, _t in plain]
    kept = expected_kept(plain, 20)
    inside, outside = sorted(kept), sorted(set(ids) - kept)
    # one kept document names the other kept one and one left out; one left-out document names a kept one
    subject, other = inside
    named = {subject: sorted([other, outside[0]]), outside[1]: [subject]}
    grow(store, spec, "s1", [doc(spec, i, target=named.get(d)) for i, d in enumerate(ids)])
    assert targets(store, "s1") == named
    source = sha256_file(store.release_dir("s1") / "CSD_RELEASE.json")

    out = release(store, spec, "s1", "r1", ceiling_words=20)

    state = out["previous_release"]
    assert state.startswith("s1.cut-") and R.manifest(store, state)["freeze_kind"] == "working_state"
    assert R.manifest(store, state)["previous_release"] == "s1" and out["readings"]["quarter_selection"]["from_state"] == "s1"
    assert set(members(store, "r1")) == set(members(store, state)) == kept
    assert targets(store, "r1") == {subject: [other]}
    assert targets(store, "s1") == named and sha256_file(store.release_dir("s1") / "CSD_RELEASE.json") == source
    result = verify.verify_state(store, "r1", full=True)
    assert result["ok"] and result["quarter_ceiling"]["ok"] and result["relations"]["ok"]
    # a second release of the same members uses the same state and writes nothing but itself
    segments, states = set(store.segments()), set(store.states())
    assert release(store, spec, "s1", "r2", ceiling_words=20)["previous_release"] == state
    assert set(Store(store.root).segments()) == segments and set(store.states()) == states | {"r2"}


def test_a_release_of_a_restated_state_is_cut(stock, tmp_path):
    store, spec = stock
    docs = [doc(spec, i) for i in range(4)]
    grow(store, spec, "s1", docs)
    index = tmp_path / "index.sqlite"
    _seed_index(store, "s1", index)
    raw = P.spec_json()
    raw["layers"]["reuse"]["status"] = "PRODUCTION"
    restated = S.load(raw)
    restate.restate_status(store_root=store.root, index_path=index, state_id="s2", layers=["reuse"], status="PRODUCTION",
                           decision="CPD-TEST", expected_spec=restated)
    store = Store(store.root)
    release(store, restated, "s2", "r1", ceiling_words=20)
    assert set(members(store, "r1")) == expected_kept(docs, 20)
    assert verify.verify_state(store, "r1")["ok"]


def test_quarters_before_2027_are_not_touched(stock):
    store, spec = stock
    grow(store, spec, "s1", [doc(spec, i, day=Q4, body=5_000_000) for i in range(3)])
    segments = set(store.segments())
    out = release(store, spec, "s1", "r1", ceiling_words=5)
    assert out["documents"] == 5 and out["previous_release"] == "s1" and "quarter_selection" not in out["readings"]
    assert set(store.segments()) == segments and set(store.states()) == {"s1", "r1"}
    result = verify.verify_state(store, "r1")
    assert result["ok"] and result["quarter_ceiling"] == {"ok": True, "problems": []}


BA = "America/Argentina/Buenos_Aires"                                        # UTC-3, the year round
# (fetch instant, zone, whether the fetch proves a quarter before the first ceiling)
UNDATED = [("2026-12-05T12:00:00Z", BA, True),
           ("2027-01-01T02:59:59Z", BA, True),                                # 31.12. 23:59:59 for the outlet
           ("2027-01-01T03:00:00Z", BA, False),                               # 1.1. 00:00 for the outlet
           ("2026-12-31T23:30:00Z", "Europe/Madrid", False),                  # already 2027 for the outlet
           ("2026-12-30T12:00:00Z", None, True),                              # no zone: every zone still in 2026
           ("2026-12-31T11:00:00Z", "unknown", False),                        # no zone: UTC+14 is in 2027
           ("2027-02-01T12:00:00Z", BA, False),
           (None, BA, False),
           ("2026-12-05T12:00:00", BA, False)]                                # no offset: no instant


def test_an_undated_member_is_judged_by_its_fetch(stock):
    store, spec = stock
    docs = [doc(spec, i, day=None, fetched=fetched, zone=zone) for i, (fetched, zone, _ok) in enumerate(UNDATED)]
    early = {d for (d, _t), (_f, _z, ok) in zip(docs, UNDATED) if ok}
    dated = [doc(spec, 20, day=Q4)]
    grow(store, spec, "s1", docs + dated)
    every, clusters, binding, groups = R.binding_of(store, "s1")
    assert QC.release_problems(store, spec, binding, every) == [
        f"QUARTER_CEILING_UNCHECKABLE: 6 member(s) without a publication date whose fetch does not prove a quarter without a "
        f"ceiling, e.g. {docs[2][0]}"]
    with pytest.raises(R.FreezeRefused, match="whose fetch does not prove"):
        R.freeze(store, spec, state_id="direct", kind="release", documents=every, cluster_of=clusters, binding=binding,
                 groups=groups, readings={"release_decision": DECISION})

    out = release(store, spec, "s1", "r1")

    assert set(members(store, "r1")) == early | {dated[0][0]} and len(early) == 3
    record = out["readings"]["quarter_selection"]
    assert record["quarters"] == {} and record["excluded"]["documents"] == 6
    assert record["undated_left_out"] == {
        "reason": "undated_no_provable_quarter", "documents": 6, "body_words": 60, "documents_without_word_count": 0,
        "documents_without_fetch_time": 2, "membership_sha256": record["excluded"]["membership_sha256"]}
    result = verify.verify_state(store, "r1")
    assert result["ok"] and result["quarter_ceiling"]["ok"]
    assert len(members(store, "s1")) == 10                                      # nothing is deleted


def test_undated_members_fetched_before_2027_change_nothing(stock):
    store, spec = stock
    grow(store, spec, "s1", [doc(spec, i, day=None, fetched="2026-12-05T12:00:00Z", zone=BA) for i in range(3)])
    out = release(store, spec, "s1", "r1", ceiling_words=5)
    assert out["documents"] == 5 and out["previous_release"] == "s1" and "quarter_selection" not in out["readings"]
    assert verify.verify_state(store, "r1")["ok"]


def test_a_reuse_row_naming_an_undated_member_left_out_is_stated_again(stock):
    store, spec = stock
    left = doc(spec, 1, day=None, fetched="2027-02-01T12:00:00Z", zone=BA)
    grow(store, spec, "s1", [left, doc(spec, 2, target=[left[0]]), doc(spec, 3, day=None, body=None)])
    out = release(store, spec, "s1", "r1")
    assert out["previous_release"].startswith("s1.cut-") and targets(store, "r1") == {}
    said = out["readings"]["quarter_selection"]["undated_left_out"]
    assert (said["documents"], said["body_words"], said["documents_without_word_count"]) == (2, 10, 1)
    assert verify.verify_state(store, "r1", full=True)["ok"]


@pytest.mark.parametrize("change,why", [({"body": None}, "no BODY word count"), ({"day": "2027"}, "is no calendar date")])
def test_what_cannot_be_counted_is_not_released(stock, change, why):
    store, spec = stock
    grow(store, spec, "s1", [doc(spec, 1), doc(spec, 2, **change)])
    with pytest.raises(R.FreezeRefused, match=why):
        release(store, spec, "s1", "r1")
    assert set(store.states()) == {"s1"}


def test_a_release_cannot_leave_out_the_layer_it_is_counted_by(stock):
    store, spec = stock
    grow(store, spec, "s1", [doc(spec, 1)])
    with pytest.raises(R.FreezeRefused, match="lies in nlp"):
        release(store, spec, "s1", "r1", without_layers=["nlp"])


def test_two_versions_of_one_article_are_refused(stock):
    store, spec = stock
    grow(store, spec, "s1", [doc(spec, 1, work="ar_x:doc:same"), doc(spec, 2, work="ar_x:doc:same")])
    with pytest.raises(R.FreezeRefused, match="counted once"):
        release(store, spec, "s1", "r1")


def test_verification_reports_a_release_that_got_past_the_freeze(stock, monkeypatch):
    store, spec = stock
    grow(store, spec, "s1", [doc(spec, i) for i in range(3)])
    documents, clusters, binding, groups = R.binding_of(store, "s1")
    with monkeypatch.context() as patched:                          # another code path that does not check
        patched.setattr(QC, "release_problems", lambda *a, **k: [])
        R.freeze(store, spec, state_id="r1", kind="release", documents=documents, cluster_of=clusters, binding=binding,
                 groups=groups, previous="s1", readings={"release_decision": DECISION})
    monkeypatch.setattr(quota, "CEILING_BODY_WORDS", 25)
    result = verify.verify_state(store, "r1")
    assert result["outcome"] == "FAIL" and not result["quarter_ceiling"]["ok"] and "seal" not in result
    assert result["quarter_ceiling"]["problems"] == ["QUARTER_CEILING_EXCEEDED: 2027-Q1 ar: 30 qualified BODY words, at most 25"]
    working = verify.verify_state(store, "s1")                       # a working state is not judged
    assert working["ok"] and "quarter_ceiling" not in working


def _seed_index(store: Store, state: str, path: Path) -> None:
    """What ``press_incremental`` leaves after committing ``state``."""
    idx = WorkIndex(path)
    idx.begin()
    idx.sync_catalogue(store)
    _docs, _clusters, binding, groups = R.binding_of(store, state)
    located = {}
    for key, pid in binding.items():
        seg, start, rows = store.current_location(pid)
        binds = next(p for p in idx.catalogue(seg) if p["part_id"] == pid)["binds"]
        located[key] = (pid, seg, start, rows, str(binds["layer_version"]), binds["status"])
    idx.set_head(located, groups)
    man = R.manifest(store, state)
    sha = sha256_file(store.release_dir(state) / "CSD_RELEASE.json")
    idx.put("head", {"state": state, "manifest_sha256": sha})
    idx.put("head_validation", {"state": state, "manifest_sha256": sha, "validator": R.FREEZE_VALIDATOR,
                                "spec_sha256": man["corpus_spec"]["sha256"], "types_sha256": man["types_sha256"],
                                "binding_sha256": WorkIndex.binding_digest(located), "mode": "full"})
    number = idx.journal_begin(state, 0)
    idx.journal_end(number, "COMMITTED", 0, {"state": state})
    idx.commit()
    idx.close()
