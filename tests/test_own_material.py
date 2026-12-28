"""``own-editorial-material/1`` (CPD-0081): the admission condition of an outlet, in the gate, in processing, in targeted
reprocessing, in the export and in the CSD increment. Synthetic pages; the real registry; no model, no network."""

from __future__ import annotations

import json
import shutil

import pytest

import test_targeted_reprocessing as TR
from coprepan import own_material as OM
from coprepan import registry
from coprepan import scientific_processing as SP

CHIAPAS = "mx_chiapas_paralelo"
NEWS = "https://www.chiapasparalelo.com/noticias/chiapas/2026/12/las-obras-del-sur/"
OPINION = "https://www.chiapasparalelo.com/opinion/invitados/2026/12/una-mirada/"
BODY_SHA = "a" * 64


def page(*, post_classes: str = "category-noticias", teaser_classes: str = "category-opinion") -> bytes:
    data = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": TR.HEADLINE, "datePublished": "2026-12-10T10:00:00-05:00"}
    paragraphs = TR._paragraphs(range(2, 15))
    return (f'<html lang="es"><head><meta charset="utf-8"><script type="application/ld+json">{json.dumps(data)}</script></head>'
            f'<body class="single postid-7"><main><article class="post-7 {post_classes}"><h1>{TR.HEADLINE}</h1>{paragraphs}</article>'
            f'</main><div class="post-8 {teaser_classes}"></div></body></html>').encode("utf-8")


def conditioned() -> frozenset[str]:
    return OM.conditioned_outlets(registry.load_registry(TR.REPO / "config" / "outlet_registry.json"))


def verdict(value: str = OM.OWN, *, document: str = f"{CHIAPAS}:doc:x", sha: str = BODY_SHA) -> dict[str, str]:
    return OM.check_entry({"outlet_id": CHIAPAS, "fetch_id": "ft1:x", "document_id": document, "body_canonical_sha256": sha,
                           "verdict": value, "reviewed_by": "a test reviewer", "reviewed_at": "2026-12-28T10:00:00+00:00",
                           "evidence": "invented for the test"})


def judge(verdicts=(), *, url: str = NEWS, html: bytes | None = None, sha: str = BODY_SHA, outlet: str = CHIAPAS):
    return OM.judge(outlet, conditioned=conditioned(), verdicts=verdicts, document_id=f"{CHIAPAS}:doc:x", body_sha256=sha, url=url,
                    html=(page() if html is None else html).decode("utf-8"))


def test_the_condition_comes_from_the_registry_and_only_binds_the_outlets_that_carry_it() -> None:
    assert CHIAPAS in conditioned() and "uy_el_observador" not in conditioned()
    assert judge(outlet="uy_el_observador") is None


def test_without_a_verdict_a_news_item_is_held_with_a_named_reason() -> None:
    answer = judge()
    assert (answer["decision"], answer["reason"], answer["publisher_marks"]) == (OM.HOLD, OM.UNPROVEN, [])
    core = OM.apply({"ruleset": "r", "decision": "ACCEPT", "reasons": [], "unsure": []}, answer)
    assert core == {"ruleset": "r", "decision": "UNSURE", "reasons": [], "unsure": [OM.UNPROVEN]}
    rejected = OM.apply({"ruleset": "r", "decision": "REJECT", "reasons": ["too_short"], "unsure": []}, answer)
    assert rejected["decision"] == "REJECT"


def test_opinion_and_guest_writing_stays_out_whatever_a_verdict_says() -> None:
    for answer in (judge([verdict()], url=OPINION), judge([verdict()], html=page(post_classes="category-invitados"))):
        assert (answer["decision"], answer["reason"]) == (OM.EXCLUDE, OM.NOT_OWN) and answer["publisher_marks"]
    assert judge()["publisher_marks"] == []                                     # a teaser's classes beside the post mark nothing


def test_the_latest_verdict_of_a_document_and_its_text_holds() -> None:
    own, no = verdict(), verdict(OM.NOT_OWN_VERDICT)
    assert judge([own])["decision"] == OM.ADMIT and judge([own])["verdict"]["reviewed_by"] == "a test reviewer"
    assert judge([own, no])["decision"] == OM.EXCLUDE
    assert judge([own], sha="b" * 64)["decision"] == OM.HOLD                    # another text is a new question
    assert judge([verdict(document=f"{CHIAPAS}:doc:other")])["decision"] == OM.HOLD


def test_an_agent_does_not_override_a_person() -> None:
    person = {**verdict(OM.NOT_OWN_VERDICT), "reviewer_kind": OM.HUMAN}
    agent = {**verdict(OM.OWN), "reviewer_kind": OM.AGENT}
    assert judge([person, agent])["decision"] == OM.EXCLUDE
    assert judge([agent, person])["decision"] == OM.EXCLUDE
    assert judge([agent])["decision"] == OM.ADMIT


def test_an_export_or_the_stock_takes_an_admitted_row_only_while_the_verdict_stands() -> None:
    row = {"outlet_id": CHIAPAS, "document_id": f"{CHIAPAS}:doc:x", "body_canonical_sha256": BODY_SHA}
    admitted = {**row, "admission": judge([verdict()])}
    assert OM.blocks(row, conditioned=conditioned(), verdicts=[verdict()])                # made without the gate
    assert not OM.blocks(admitted, conditioned=conditioned(), verdicts=[verdict()])
    assert OM.blocks(admitted, conditioned=conditioned(), verdicts=[])                    # register entry gone
    assert OM.blocks(admitted, conditioned=conditioned(), verdicts=[verdict(), verdict(OM.NOT_OWN_VERDICT)])
    assert not OM.blocks({**row, "outlet_id": "co_semana"}, conditioned=conditioned(), verdicts=[])


def test_the_register_is_required_checked_and_appended_by_the_tool(tmp_path, monkeypatch) -> None:
    with pytest.raises(OM.VerdictError, match="missing"):
        OM.load_verdicts(tmp_path)
    assert OM.load_verdicts(TR.REPO) == OM.load_verdicts(TR.REPO)                # the tracked register reads
    with pytest.raises(OM.VerdictError):
        OM.check_entry({**verdict(), "evidence": " "})
    with pytest.raises(OM.VerdictError, match="time zone"):
        OM.check_entry({**verdict(), "reviewed_at": "2026-12-28T10:00:00"})
    (tmp_path / "config" / "validation").mkdir(parents=True)
    shutil.copy(TR.REPO / "config" / "outlet_registry.json", tmp_path / "config" / "outlet_registry.json")
    (tmp_path / OM.VERDICTS_PATH).write_text(json.dumps({"schema": OM.VERDICTS_SCHEMA, "verdicts": []}), encoding="utf-8")
    monkeypatch.syspath_prepend(str(TR.REPO / "scripts"))             # not on the test path by itself
    import record_own_material_verdict as tool

    row = {"outlet_id": CHIAPAS, "fetch_id": "ft1:x", "document_id": f"{CHIAPAS}:doc:x", "body_canonical_sha256": BODY_SHA}
    with pytest.raises(OM.VerdictError, match="reviewer register is required"):
        tool.record(tmp_path, row, verdict=OM.OWN, by="a test reviewer", evidence="invented")
    register = [{"reviewer_id": "a test reviewer", "kind": OM.HUMAN, "registered_by": "test", "registered_at": "2026-12-28"}]
    (tmp_path / OM.REVIEWERS_PATH).write_text(json.dumps({"schema": OM.REVIEWERS_SCHEMA, "reviewers": register}), encoding="utf-8")
    with pytest.raises(OM.VerdictError, match="not in the reviewer register"):
        tool.record(tmp_path, row, verdict=OM.OWN, by="somebody", evidence="invented")
    entry = tool.record(tmp_path, row, verdict=OM.OWN, by="a test reviewer", evidence="invented")
    assert OM.load_verdicts(tmp_path) == [{**entry, "reviewer_kind": OM.HUMAN}]
    with pytest.raises(OM.VerdictError, match="no admission condition"):
        tool.record(tmp_path, {**row, "outlet_id": "co_semana"}, verdict=OM.OWN, by="x", evidence="y")


@pytest.fixture
def bench(tmp_path, monkeypatch):
    """The reprocessing bench with one Chiapas news item and one guest column, and a verdict register held in memory."""
    register: list[dict[str, str]] = []
    monkeypatch.setattr(OM, "load_verdicts", lambda *a, **k: list(register))
    monkeypatch.setitem(TR.PAGES, "news", (CHIAPAS, NEWS, page()))
    monkeypatch.setitem(TR.PAGES, "column", (CHIAPAS, OPINION, page(post_classes="category-invitados")))
    b = TR.Bench(tmp_path, monkeypatch)
    b.register = register
    b.deliver(["news", "column", "plain_s"])
    assert b.process()["processed"] == 3
    return b


EXPECT = {CHIAPAS: TR.OLD_EXTRACTOR}


def reprocess(bench, names=("news", "column")):
    return bench.reprocess(list(names), core=TR.OLD_CORE, extractors=EXPECT)


def admit(bench, name: str, value: str = OM.OWN) -> None:
    row = bench.rows()[name][-1]
    bench.register.append(verdict(value, document=row["document_id"], sha=row["body_canonical_sha256"]))


def exported(bench) -> list[str]:
    names = {v: k for k, v in bench.ids.items()}
    return sorted(names[f["row"]["fetch_id"]] for f in SP.export_candidates(bench.workspace, bench.scope, store_root=bench.layers))


def test_processing_holds_the_news_item_and_excludes_the_column(bench) -> None:
    rows = {name: found[-1] for name, found in bench.rows().items()}
    assert rows["news"]["state"] == SP.DONE_NOT_CORE and rows["news"]["core"]["unsure"] == [OM.UNPROVEN]
    assert rows["column"]["state"] == SP.DONE_NOT_CORE and rows["column"]["core"]["reasons"] == [OM.NOT_OWN]
    assert rows["news"]["admission"]["gate"] == OM.GATE_VERSION and "nlp" not in rows["news"]
    assert rows["plain_s"]["state"] == SP.DONE_ANNOTATED and "admission" not in rows["plain_s"]
    assert exported(bench) == ["plain_s"]
    assert reprocess(bench)["written"] == 0                                        # nothing changed, nothing is due


def test_a_recorded_verdict_admits_by_targeted_reprocessing_and_its_withdrawal_takes_the_document_out(bench) -> None:
    admit(bench, "news")
    admit(bench, "column")                                                         # a verdict cannot admit a guest column
    out = reprocess(bench)
    assert out["written"] == 2 and out["errors"] == {}
    rows = {name: found[-1] for name, found in bench.rows().items()}
    assert rows["news"]["state"] == SP.DONE_ANNOTATED and rows["news"]["admission"]["verdict"]["reviewed_by"] == "a test reviewer"
    assert rows["column"]["state"] == SP.DONE_NOT_CORE
    assert exported(bench) == ["news", "plain_s"]
    assert reprocess(bench)["written"] == 0
    admit(bench, "news", OM.NOT_OWN_VERDICT)
    assert exported(bench) == ["plain_s"]                                          # held before any reprocessing


def test_the_csd_increment_follows_the_verdict(bench) -> None:
    pytest.importorskip("pyarrow")
    pytest.importorskip("duckdb")
    bench.increment("w-1")
    assert set(TR._named_members(bench, "w-1")) == {"plain_s"}
    admit(bench, "news")
    reprocess(bench)
    bench.increment("w-2")
    assert set(TR._named_members(bench, "w-2")) == {"news", "plain_s"}
    admit(bench, "news", OM.NOT_OWN_VERDICT)                                       # no new ledger row at all
    bench.increment("w-3")
    assert set(TR._named_members(bench, "w-3")) == {"plain_s"}
