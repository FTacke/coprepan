"""``scientific-processing/2`` (CPD-0057): the order of the path (date before CORE counts), run admission of completed intakes,
reserved documents, and the adopted CORE rule. Synthetic pages and records; no workspace of the project, no model, no network."""

from __future__ import annotations

import json

import pytest

from coprepan import adoption, editorial_metadata as M, layer_store, nlp_annotation as NLP, scientific_processing as SP
from coprepan.canonical import sha256_bytes
from coprepan.validation_holdout import HoldoutRuns

RUN = "acq1-20261208T070000000000Z-aaaaaaaaaaaa"
PARAGRAPHS = (
    "La obra comenzó en la ciudad con una reunión de los vecinos y de las autoridades, que explicaron cómo se hará el trabajo durante los próximos meses y por qué se eligió ese lugar para la nueva biblioteca.",
    "El alcalde dijo que el edificio tendrá dos plantas, una sala de lectura amplia y un patio con árboles donde los niños podrán sentarse a escuchar cuentos las tardes de los viernes y de los sábados.",
    "Según el proyecto presentado ayer, la mayor parte del dinero procede del presupuesto municipal, mientras que una fundación local aportará los muebles, las computadoras y una primera colección de novelas.",
    "Varias maestras del barrio pidieron que haya un horario especial para las escuelas, porque muchos alumnos no tienen en casa un sitio tranquilo para hacer las tareas ni conexión estable a la red.",
    "La constructora calcula que los trabajos terminarán antes del verano, siempre que las lluvias no obliguen a detener la excavación y que los materiales lleguen en las fechas que se acordaron.",
    "Quienes viven frente al terreno celebraron la noticia y recordaron que durante años aquel solar sirvió apenas como estacionamiento improvisado, sin luz suficiente y con basura acumulada en las esquinas.",
)


def page(published="2026-12-08T08:00:00-05:00", declared_free=True):
    ld = {"@type": "NewsArticle", "headline": "La nueva biblioteca", "datePublished": published, "isAccessibleForFree": declared_free}
    paragraphs = "".join(f"<p>{text}</p>" for text in PARAGRAPHS)
    return (f'<html lang="es"><head><title>La nueva biblioteca</title><script type="application/ld+json">{json.dumps(ld)}</script>'
            f"</head><body><article><h1>La nueva biblioteca</h1>{paragraphs}</article></body></html>").encode("utf-8")


@pytest.fixture
def process(tmp_path, monkeypatch):
    def one(body: bytes, *, outlet="co_example", acquired=None):
        stored = {"body_sha256": sha256_bytes(body),
                  "response": {"status": 200, "content_type": "text/html", "content_encoding": "identity", "headers": []}}
        monkeypatch.setattr(SP.pack, "read_fetch_record", lambda path, entry: stored)
        monkeypatch.setattr(SP.pack, "read_body", lambda path, entry: body)
        monkeypatch.setattr(NLP, "annotate_stored", lambda store, **kw: ({"tokens": 1, "parser_words_by_text_type": {}}, "f" * 64, False, 0.0))
        record = {"fetch_id": "ft1:x", "outlet_id": outlet, "run_id": RUN, "fetch_started_at": "2026-12-08T15:00:00.000000Z",
                  "request": {"requested_url": "https://example.org/nota"}, "response": {"status": 200}}
        (tmp_path / "layers").mkdir(exist_ok=True)
        return SP.process_document(record, tmp_path / "pack", None, store=layer_store.LayerStore(tmp_path / "layers"), annotator=object(),
                                   holds=[], section_map=M.load_section_map(adoption.SECTION_MAP_QUALIFIED), country_id="co",
                                   timezone_name="America/Bogota",
                                   acquired=acquired or {"scope_at": None, "feed_published": []})
    return one


def test_a_current_free_article_is_annotated_under_the_adopted_rule_with_its_date(process):
    row = process(page())
    assert row["state"] == SP.DONE_ANNOTATED and row["core"] == {"ruleset": "content-quality/11", "decision": "ACCEPT", "reasons": [], "unsure": []}
    assert adoption.CORE == "content-quality/11"
    assert (row["publication_date"]["verdict"], row["publication_date"]["date"], row["publication_date"]["quarter_in_force"]) == \
        ("IN_QUARTER", "2026-12-08", "2026-Q4")
    assert row["metadata"]["status"] == "PROVISIONAL"


def test_an_older_or_undated_article_is_kept_back_with_its_core_state_recorded(process):
    older = process(page(published="2026-09-30T23:00:00-05:00"))
    assert older["state"] == SP.HELD_DATE and older["publication_date"]["verdict"] == "OUTSIDE_QUARTER"
    assert older["core"]["decision"] == "ACCEPT" and "nlp" not in older
    undated = process(page(published=""))
    assert undated["state"] == SP.HELD_DATE and undated["publication_date"]["verdict"] == "UNKNOWN"


def test_a_not_free_statement_gives_no_positive_core(process):
    row = process(page(declared_free=False))
    assert row["state"] == SP.DONE_NOT_CORE and row["core"]["decision"] == "UNSURE"


def _intake(tmp_path, intake_id, *, verification="PASS", clean=True, runs=(RUN,)):
    folder = tmp_path / "runtime" / "intake" / intake_id
    folder.mkdir(parents=True)
    state = {"intake_id": intake_id, "run_ids": list(runs), "finalized": {"verification": verification}, "disarmed": {"clean": clean}}
    (folder / "state.json").write_text(json.dumps(state), encoding="utf-8")


def test_only_the_runs_of_a_finished_verified_disarmed_and_authorised_intake_are_admitted(tmp_path):
    authorised = SP.intake_authorizations()
    assert authorised
    intake_id = sorted(authorised)[-1]
    runtime = tmp_path / "runtime"
    _intake(tmp_path, intake_id)
    _intake(tmp_path, "in3-nobody-authorised", runs=("acq1-20261209T070000000000Z-bbbbbbbbbbbb",))
    assert list(SP.admitted_runs(runtime)) == [RUN]
    for change in ({"verification": "FAIL"}, {"clean": False}):
        other = tmp_path / str(sorted(change))
        _intake(other, intake_id, **change)
        assert SP.admitted_runs(other / "runtime") == {}
    blocked = tmp_path / "blocked" / "runtime" / "intake" / intake_id          # a start that made no request
    blocked.mkdir(parents=True)
    (blocked / "state.json").write_text(json.dumps({"intake_id": intake_id, "run_ids": [], "disarmed": True,
                                                    "finalized": {"verification": "not applicable: no request was made"}}), encoding="utf-8")
    assert SP.admitted_runs(tmp_path / "blocked" / "runtime") == {} and SP.intake_running(tmp_path / "blocked" / "runtime") is None


def test_admission_opens_a_protected_run_but_never_a_listed_holdout_or_a_reserved_document():
    scope = SP.Scope(version="v", status="INACTIVE", fetched_from="2026-12-08T00:00:00Z", allow_runs=frozenset(), max_documents=5,
                     threads=1, max_attempts=1, respect_pause=False, respect_quiet=False)
    holdout = HoldoutRuns({"acq1-20261208T090000000000Z-cccccccccccc"})
    holdout.protected_from = SP.datetime(2026, 11, 28, tzinfo=SP.timezone.utc)

    def record(fid, run=RUN, outlet="co_x"):
        return {"fetch_id": fid, "run_id": run, "fetch_kind": "item", "outcome": "FETCHED", "outlet_id": outlet,
                "fetch_started_at": "2026-12-08T10:00:00.000000Z", "request": {"requested_url": f"https://example.org/{fid}"},
                "response": {"status": 200}}

    records = [record("a"), record("b", run="acq1-20261208T090000000000Z-cccccccccccc")]
    stored = {r["fetch_id"]: "RAW_PRESERVED" for r in records}
    assert SP.eligible(records, stored, scope, holdout, reserved=[]) == []
    assert [r["fetch_id"] for r in SP.eligible(records, stored, scope, holdout, reserved=[],
                                               admitted=[RUN, "acq1-20261208T090000000000Z-cccccccccccc"])] == ["a"]
    everything = [{"reservation_id": "R", "status": "OPEN", "salt": "s", "fetched_from": "2026-12-08T00:00:00Z",
                   "fetched_before": "2026-12-09T00:00:00Z", "strata": [{"stratum": "all", "outlets": "*", "share": 1.0}]}]
    assert SP.eligible(records, stored, scope, holdout, reserved=everything, admitted=[RUN]) == []


def test_the_scope_of_the_repository_names_the_adopted_rule_and_admits_completed_intakes():
    scope = SP.load_scope()
    assert scope.version == "scientific-processing/3" and scope.carries == {"scientific-processing/2"} and scope.admit_units and scope.admit_completed_intakes and scope.fetched_from >= "2026-12-08"
    assert (scope.max_documents, scope.threads, scope.respect_pause, scope.respect_quiet) == (500, 6, True, True)


def test_the_study_tool_reads_no_reserved_document_either(tmp_path, monkeypatch):
    import sys
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import scientific_pipeline as tool

    held = {"fetch_id": "f1", "outlet_id": "co_semana", "run_id": "r", "fetch_started_at": "2026-12-08T10:00:00Z",
            "request": {"requested_url": "https://example.org/a"}}
    monkeypatch.setattr(tool.D, "fetch_records", lambda workspace: [held])
    monkeypatch.setattr(tool, "holdout_runs", frozenset)
    (tmp_path / "p.warc.gz").write_bytes(b"")
    scanned = []
    monkeypatch.setattr(tool.pack, "scan", lambda path, identifier: scanned.append(identifier) or
                        [type("E", (), {"fetch_id": "f1", "body_sha256": "0" * 64})()])
    workspace = type("W", (), {"packs": tmp_path})()
    monkeypatch.setattr(tool.reservations, "reserved", lambda record, register: None)
    assert len(list(tool.pages(workspace, {"f1"}, frozenset({"r"})))) == 1
    monkeypatch.setattr(tool.reservations, "reserved", lambda record, register: ("RSV", "stratum"))
    assert list(tool.pages(workspace, {"f1"}, frozenset({"r"}))) == [] and scanned
