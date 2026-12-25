"""Activating a new extractor / CORE version with targeted reprocessing: rows name their versions and replay with them, a named
list is processed once more (and nothing else), and the dataset follows by an increment without touching what is released.

Real packs, real units, the real registry, holds and processing scope, and the registered extractors and rule sets; synthetic pages
(every sentence invented) and a stand-in annotator (no model is loaded). The CSD tests need pyarrow and duckdb and are skipped
without them. Everything is written below ``tmp_path``.
"""

from __future__ import annotations

import dataclasses
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from coprepan import acquisition, adoption, core_pipeline as C, exchange as X, pack, pipeline_versions as V, registry
from coprepan import scientific_processing as SP
from coprepan.acquisition import RecordedExchange
from coprepan.canonical import sha256_bytes
from coprepan.validation_holdout import HoldoutRuns

REPO = Path(__file__).resolve().parents[1]
ESPECTADOR, SEMANA, TIEMPO = "co_el_espectador", "co_semana", "ar_infobae"
INTAKE, AUTH = "in-test", "DIA-x"
OLD_EXTRACTOR, NEW_EXTRACTOR = "article_html/0.4.2", "article_html/0.4.4"
OLD_CORE, NEW_CORE = "content-quality/5", "content-quality/8"
EXPECT = {ESPECTADOR: NEW_EXTRACTOR, SEMANA: OLD_EXTRACTOR}
AT = datetime(2026, 12, 14, 11, 0, tzinfo=timezone.utc)

SENTENCES = [
    "El concejo de la ciudad aprobó anoche el presupuesto de las obras que se harán en los barrios del sur durante el año.",
    "La votación terminó con nueve apoyos y cuatro rechazos después de una discusión que duró varias horas en el recinto.",
    "Los vecinos de la zona dijeron que esperaban esta decisión desde hace tiempo porque las calles se inundan con cada lluvia.",
    "La alcaldía explicó que el dinero saldrá de una parte del impuesto que pagan los dueños de los locales del centro.",
    "Algunos concejales pidieron que se publique cada contrato para que cualquier persona pueda revisar en qué se gasta.",
    "El secretario de obras respondió que los documentos estarán a disposición del público antes de que empiece el trabajo.",
    "Según el calendario presentado, las primeras máquinas llegarán en marzo y el plan deberá estar listo para el verano.",
    "Una comerciante del mercado contó que ha perdido muchos clientes por el polvo y el ruido de reparaciones anteriores.",
    "Por su parte, la oposición advirtió que no hay un estudio serio sobre el estado de las tuberías que pasan por allí.",
    "El ingeniero encargado aseguró que antes de levantar el asfalto se harán pruebas en los tramos con mayor riesgo.",
    "Las escuelas del sector pidieron que las obras cercanas a sus puertas se hagan cuando los niños estén de vacaciones.",
    "Para el próximo mes se anunció una reunión abierta en la que se escucharán las quejas y propuestas de la comunidad.",
    "La empresa de acueducto informó que habrá cortes de agua en horario nocturno mientras se cambian las válvulas viejas.",
    "Quienes viven en las calles afectadas podrán presentar sus reclamos ante una oficina creada solo para este programa.",
    "El presupuesto incluye además la siembra de árboles en las aceras y la instalación de nuevas lámparas en los parques.",
    "Varios transportadores señalaron que los desvíos anunciados alargarán el recorrido de los buses en las horas de más uso.",
]
PROMPT = "Suscríbete para leer este artículo completo."
HEADLINE = "El concejo aprobó el plan de obras para los barrios del sur"


def _paragraphs(indices):
    return "".join(f"<p>{SENTENCES[i]}</p>" for i in indices)


def _page(inner: str, *, free: bool | None = None, after: str = "") -> bytes:
    data = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": HEADLINE, "datePublished": "2026-12-10T10:00:00-05:00"}
    if free is not None:
        data["isAccessibleForFree"] = free
    return (f'<html lang="es"><head><meta charset="utf-8"><script type="application/ld+json">{json.dumps(data)}</script></head>'
            f"<body><main><article><h1>{HEADLINE}</h1>{inner}</article></main>{after}</body></html>").encode("utf-8")


def _gated() -> bytes:
    """0.4.2 takes the metered part alone; 0.4.4 takes the shown opening with it."""
    return _page(f'<div class="entry-content"><div class="ee-gated-content"><div class="ee-gated-content__visible">{_paragraphs([0, 1])}'
                 f'</div><div class="ee-gated-content__metered">{_paragraphs(range(2, 14))}</div></div></div>', free=True)


# name -> (outlet, address, page). Under the old versions / under the new ones:
PAGES = {
    "gated": (ESPECTADOR, "https://www.elespectador.com/bogota/obras-del-sur-aprobadas/", _gated()),          # other blocks
    "plain_e": (ESPECTADOR, "https://www.elespectador.com/bogota/plan-de-obras-explicado/",
                _page(_paragraphs(range(3, 16)))),                                                             # same blocks
    "brand": (SEMANA, "https://www.semana.com/hablan-las-marcas/articulo/obras-para-el-barrio/202600/",
              _page(_paragraphs([1, 3, 5, 7, 9, 11, 13, 15, 0, 2, 4, 6]))),                                    # ACCEPT -> REJECT
    "hidden": (SEMANA, "https://www.semana.com/nacion/articulo/las-obras-del-sur/202601/",
               _page(_paragraphs([15, 13, 11, 9, 7, 5, 3, 1, 14, 12, 10, 8]),
                     after=f'<div class="stopper" hidden><p>{PROMPT}</p></div>')),                             # UNSURE -> ACCEPT
    "plain_s": (SEMANA, "https://www.semana.com/nacion/articulo/reunion-de-vecinos/202602/",
                _page(_paragraphs([8, 0, 9, 1, 10, 2, 11, 3, 12, 4, 13, 5]))),                                 # ACCEPT -> ACCEPT
    "other": (TIEMPO, "https://www.infobae.com/america/2026/12/10/obras-en-el-sur-de-la-ciudad/",
              _page(_paragraphs([8, 0, 9, 1, 10, 2, 11, 3, 12, 4, 13, 5]))),                                    # never named: plain_s reused
}


class Annotator:
    """A stand-in for the pinned instrument: one sentence per unit, a token per word or mark. ``fail_on``: a text part that fails."""

    threads, batch_size = 1, 8

    def __init__(self, fail_on: str | None = None) -> None:
        self.fail_on, self.calls = fail_on, 0

    def annotate(self, texts):
        self.calls += 1
        if self.fail_on and any(self.fail_on in text for text in texts):
            raise RuntimeError("the instrument failed on this document")
        out = []
        for text in texts:
            tokens = [{"form": m.group(), "lemma": m.group().lower(), "upos": "NOUN" if m.group()[0].isalnum() else "PUNCT", "xpos": None,
                       "morph": {}, "deprel": "ROOT" if n == 0 else "dep", "head": None if n == 0 else 0, "char_start": m.start(),
                       "char_end": m.end(), "ent_type": "", "ent_iob": "O"} for n, m in enumerate(re.finditer(r"\w+|[^\w\s]", text))]
            out.append([tokens] if tokens else [])
        return out


def _adopt(monkeypatch, *, new: bool) -> None:
    monkeypatch.setattr(adoption, "EXTRACTOR", OLD_EXTRACTOR)
    monkeypatch.setattr(adoption, "EXTRACTOR_BY_OUTLET", {ESPECTADOR: NEW_EXTRACTOR} if new else {})
    monkeypatch.setattr(adoption, "CORE", NEW_CORE if new else OLD_CORE)


class Bench:
    def __init__(self, tmp_path: Path, monkeypatch) -> None:
        self.monkeypatch = monkeypatch
        self.workspace = C.Workspace(tmp_path / "ws")
        self.workspace.root.mkdir(parents=True)
        (self.workspace.root / "intake" / INTAKE / X.UNITS_DIRECTORY).mkdir(parents=True)
        self.layers = self.workspace.root / "layers"
        self.ledger = SP.ledger_path(self.workspace)
        self.store = self.workspace.root / "csd" / "store"
        self.index = self.workspace.root / "csd" / "index.sqlite"
        self.registry = registry.load_registry(REPO / "config" / "outlet_registry.json")
        self.scope = dataclasses.replace(SP.load_scope(), respect_pause=True, respect_quiet=False)
        self.ids: dict[str, str] = {}
        monkeypatch.setattr(SP, "intake_authorizations", lambda root=None: {INTAKE: AUTH})
        monkeypatch.setattr(SP.reservations, "load", lambda: [])
        monkeypatch.setattr("coprepan.validation_holdout.holdout_runs", lambda *a, **k: HoldoutRuns(()))
        _adopt(monkeypatch, new=False)

    def deliver(self, names, *, minute=0) -> None:
        """Acquire the named pages as one closed run per outlet, seal the packs and publish each run's unit."""
        outlets: dict[str, list[str]] = {}
        for name in names:
            outlets.setdefault(PAGES[name][0], []).append(name)
        for n, (outlet, chosen) in enumerate(sorted(outlets.items())):
            at = AT + timedelta(minutes=minute + n)
            run = C.recorded_replay_run(at, [outlet], {"batch": minute + n})
            exchanges = [RecordedExchange(requested_url=PAGES[name][1], fetch_started_at=at + timedelta(seconds=i),
                                          fetch_finished_at=at + timedelta(seconds=i + 1), status=200,
                                          response_headers=(("Content-Type", "text/html; charset=utf-8"),), body=PAGES[name][2],
                                          channel_id=f"{outlet}:ch:rss_001") for i, name in enumerate(chosen)]
            got = C.acquire_recorded(self.workspace, self.registry, run, outlet, exchanges)
            acquisition.close_run(self.workspace.root, run, finished_at=at + timedelta(minutes=1), status="COMPLETED", counts={},
                                  pack_ids=[], errors=[])
            items, packs = [], []
            for identifier in got["open_pack_ids"]:
                C._seal_and_mark_pending(self.workspace, identifier, at)
                sealed = self.workspace.packs / f"{identifier}.warc.gz"
                data = sealed.read_bytes()
                packs.append({"pack_id": identifier, "sha256": sha256_bytes(data), "bytes": len(data)})
                for entry in pack.scan(sealed, identifier):
                    record = pack.read_fetch_record(sealed, entry)
                    name = next(k for k in chosen if PAGES[k][1] == record["request"]["requested_url"])
                    self.ids[name] = entry.fetch_id
                    items.append({"fetch_id": entry.fetch_id, "pack_id": identifier, "outlet_id": outlet, "requested_url": PAGES[name][1],
                                  "fetch_started_at": record["fetch_started_at"], "status": 200, "candidate_id": None,
                                  "feed_published": ["2026-12-10T15:00:00Z"], "selection": None})
            X.write_unit(self.workspace.root, {
                "schema": X.UNIT_SCHEMA, "intake_id": INTAKE, "run_id": run.run_id, "authorization_id": AUTH, "plan_sha256": "b" * 64,
                "closed_at": "2026-12-14T12:00:00Z", "quarter_scope": {"rule": "quarter-scope/1", "at": "2026-12-14T11:00:00Z"},
                "holdout": False, "verification": {"status": "PASS", "method": X.VERIFICATION_METHOD}, "backup_state": "NOT_YET",
                "counts": {"item_fetches": len(items), "items_2xx": len(items), "raw_preserved": len(items)},
                "packs": packs, "items": items})

    def process(self, annotator=None):
        return SP.run(self.workspace, self.scope, store_root=self.layers, regular=True, annotator=annotator or Annotator())

    def reprocess(self, names, *, core=NEW_CORE, extractors=EXPECT, dry_run=False, annotator=None, decision="CPD-TEST"):
        return SP.reprocess(self.workspace, self.scope, fetch_ids=[self.ids[n] for n in names], core=core, extractors=extractors,
                            decision=decision, store_root=self.layers, dry_run=dry_run, annotator=annotator or Annotator())

    def rows(self) -> dict[str, list[dict]]:
        names = {v: k for k, v in self.ids.items()}
        out: dict[str, list[dict]] = {}
        for row in SP.ledger_rows(self.workspace):
            out.setdefault(names[row["fetch_id"]], []).append(row)
        return out

    def increment(self, state_id):
        from coprepan.csd import press_incremental

        return press_incremental.build_increment(runtime=self.workspace.root, ledger=self.ledger, store_root=self.store,
                                                 index_path=self.index, state_id=state_id)

    def files(self) -> dict[str, str]:
        return {p.relative_to(self.workspace.root).as_posix(): sha256_bytes(p.read_bytes()) for p in sorted(self.workspace.root.rglob("*")) if p.is_file()}


@pytest.fixture
def bench(tmp_path, monkeypatch):
    b = Bench(tmp_path, monkeypatch)
    b.deliver(list(PAGES))
    result = b.process()
    assert result["processed"] == len(PAGES), result
    return b


NAMED = ["gated", "plain_e", "brand", "hidden", "plain_s"]


def test_a_name_stands_for_registered_code_and_an_unknown_one_is_refused():
    assert V.extractor(OLD_EXTRACTOR).version == "0.4.2" and V.extractor(NEW_EXTRACTOR).version == "0.4.4"
    assert V.ruleset(OLD_CORE).name == OLD_CORE and V.ruleset(NEW_CORE).name == NEW_CORE
    for lookup, name in ((V.extractor, "article_html/0.4.3"), (V.extractor, None), (V.ruleset, "content-quality/6")):
        with pytest.raises(V.UnknownVersion):
            lookup(name)
    from coprepan.analysis_export import ExportRefused

    with pytest.raises(ExportRefused):
        SP.replay_extractor({"fetch_id": "ft1:x", "extractor": "article_html/9.9.9"})


def test_under_the_old_versions_the_pages_stand_as_the_old_code_decides(bench):
    rows = {name: found[-1] for name, found in bench.rows().items()}
    assert {r["extractor"] for r in rows.values()} == {OLD_EXTRACTOR} and {r["core"]["ruleset"] for r in rows.values()} == {OLD_CORE}
    decisions = {name: (r["core"]["decision"], r["state"]) for name, r in rows.items()}
    assert decisions["hidden"] == ("UNSURE", SP.DONE_NOT_CORE)
    assert all(decisions[n] == ("ACCEPT", SP.DONE_ANNOTATED) for n in ("gated", "plain_e", "brand", "plain_s", "other")), decisions


def test_a_dry_run_writes_nothing_and_says_what_would_change(bench):
    before = bench.files()
    out = bench.reprocess(NAMED, dry_run=True, decision="")              # not adopted yet: a preview may name it
    assert bench.files() == before
    assert out["adopted"] is False and out["written"] == 0 and out["errors"] == {} and out["due"] == 5
    by_id = {v: k for k, v in bench.ids.items()}
    assert {by_id[d["fetch_id"]]: d["annotated"] for d in out["documents"]} == {
        "gated": "STAYS", "plain_e": "STAYS", "brand": "LEAVES", "hidden": "JOINS", "plain_s": "STAYS"}


def test_a_real_run_refuses_what_is_not_adopted_named_or_decided_and_writes_nothing(bench):
    before = bench.files()
    with pytest.raises(SP.ReprocessRefused, match="adoption"):
        bench.reprocess(NAMED)                                            # the constants are still the old ones
    _adopt(bench.monkeypatch, new=True)
    for arguments, pattern in ((dict(extractors={ESPECTADOR: NEW_EXTRACTOR}), "no expected extractor"),
                               (dict(extractors={**EXPECT, ESPECTADOR: OLD_EXTRACTOR}), "adoption"),
                               (dict(core="content-quality/6"), "no registered CORE"),
                               (dict(decision=" "), "decision")):
        with pytest.raises(SP.ReprocessRefused, match=pattern):
            bench.reprocess(NAMED, **arguments)
    assert bench.files() == before


def test_only_the_named_documents_are_processed_again_once_and_earlier_lines_stay(bench):
    ledger_before = bench.ledger.read_bytes()
    first_rows = bench.rows()
    _adopt(bench.monkeypatch, new=True)
    assert SP.plan(bench.workspace, bench.scope, check_units=False)["due"] == []          # an activation alone makes nothing due
    out = bench.reprocess(NAMED)
    assert out["written"] == 5 and out["errors"] == {} and out["skipped"] == {}
    assert bench.ledger.read_bytes().startswith(ledger_before)
    rows = bench.rows()
    assert len(rows["other"]) == 1
    for name in NAMED:
        new = rows[name][-1]
        assert (new["mode"], new["reprocess_decision"], new["scope_version"]) == ("reprocess", "CPD-TEST", bench.scope.version)
        assert new["delivery"] == first_rows[name][0]["delivery"] and new["fetch_started_at"] == first_rows[name][0]["fetch_started_at"]
        assert (new["extractor"], new["core"]["ruleset"]) == (EXPECT[new["outlet_id"]], NEW_CORE)
    assert rows["brand"][-1]["state"] == SP.DONE_NOT_CORE and rows["brand"][-1]["core"]["reasons"] == ["sponsored"]
    assert rows["hidden"][-1]["state"] == SP.DONE_ANNOTATED
    assert rows["gated"][-1]["body_canonical_sha256"] != rows["gated"][0]["body_canonical_sha256"]
    assert rows["plain_e"][-1]["body_canonical_sha256"] == rows["plain_e"][0]["body_canonical_sha256"]
    after = bench.ledger.read_bytes()
    again = bench.reprocess(NAMED)
    assert again["written"] == 0 and set(again["skipped"].values()) == {"already at the target"} and bench.ledger.read_bytes() == after
    assert bench.process()["processed"] == 0 and bench.ledger.read_bytes() == after        # the tick takes nothing up again


def test_a_document_that_fails_leaves_no_row_and_its_earlier_row_stands(bench):
    _adopt(bench.monkeypatch, new=True)
    before = bench.ledger.read_bytes()
    out = bench.reprocess(["gated"], annotator=Annotator(fail_on="La votación terminó"))
    assert out["written"] == 0 and list(out["errors"]) == [bench.ids["gated"]] and bench.ledger.read_bytes() == before
    unknown = SP.reprocess(bench.workspace, bench.scope, fetch_ids=["ft1:nothing"], core=NEW_CORE, extractors=EXPECT, decision="CPD-TEST",
                           store_root=bench.layers, annotator=Annotator())
    assert unknown["written"] == 0 and "not eligible" in unknown["skipped"]["ft1:nothing"] and bench.ledger.read_bytes() == before


def test_an_outlet_without_a_change_is_processed_as_before_under_the_new_adoption(bench):
    row = bench.rows()["other"][0]
    _adopt(bench.monkeypatch, new=True)
    bench.monkeypatch.setattr(adoption, "CORE", OLD_CORE)                  # the extractor mapping alone: another outlet's change
    out = bench.reprocess(["other"], core=OLD_CORE, extractors={TIEMPO: OLD_EXTRACTOR})
    assert out["skipped"] == {bench.ids["other"]: "already at the target"}
    preview = bench.reprocess(["other"], core=NEW_CORE, extractors={TIEMPO: OLD_EXTRACTOR}, dry_run=True)
    (document,) = preview["documents"]
    assert document["after"]["extractor"] == row["extractor"] and document["after"]["body_canonical_sha256"] == row["body_canonical_sha256"]
    assert document["after"]["core_decision"] == row["core"]["decision"]


# --- the dataset ------------------------------------------------------------------------------------------------------------------


def _members(bench, state_id):
    from coprepan.csd import release as R
    from coprepan.csd.store import Store

    documents, _clusters, binding, _groups = R.binding_of(Store(bench.store), state_id)
    return documents, binding


def _named_members(bench, state_id) -> dict[str, str]:
    """{page name: its document version} of the members of a state."""
    import duckdb  # noqa: F401
    import pyarrow.parquet as pq

    from coprepan.csd.store import Store

    store = Store(bench.store)
    documents, binding = _members(bench, state_id)
    names = {v: k for k, v in bench.ids.items()}
    out = {}
    for document in documents:
        part = binding[("documents", "provenance", document)]
        segment, start, _rows = store.current_location(part)
        fetch = pq.read_table(store.object_path(segment), columns=["fetch_id"]).column("fetch_id")[start].as_py()
        out[names[fetch]] = document
    return out


def test_old_and_new_rows_replay_together_and_the_earlier_release_is_unchanged(bench):
    pytest.importorskip("pyarrow")
    pytest.importorskip("duckdb")
    from coprepan.csd import release as R, verify
    from coprepan.csd.press import load_spec
    from coprepan.csd.store import Store

    bench.increment("s1")
    old = _named_members(bench, "s1")
    assert sorted(old) == ["brand", "gated", "other", "plain_e", "plain_s"]
    R.freeze_release(Store(bench.store), load_spec(), from_state="s1", release_id="r1",
                     decision={"id": "CPD-TEST-RELEASE", "by": "test", "at": "2026-12-15T00:00:00Z"})
    released = {p.name: sha256_bytes(p.read_bytes()) for p in (bench.store / "releases" / "r1").iterdir()}
    _released_members, released_binding = _members(bench, "r1")

    _adopt(bench.monkeypatch, new=True)
    bench.reprocess(NAMED)
    result = bench.increment("s2")
    new = _named_members(bench, "s2")
    assert sorted(new) == ["gated", "hidden", "other", "plain_e", "plain_s"]           # brand left, hidden joined
    assert new["gated"] != old["gated"]                                                # other blocks: a new document version
    assert new["plain_e"] == old["plain_e"] and new["other"] == old["other"]           # the same text: the same version
    _documents, binding = _members(bench, "s2")
    other = old["other"]
    assert {k: v for k, v in binding.items() if k[2] == other} == {k: v for k, v in _members(bench, "s1")[1].items() if k[2] == other}
    assert result["cursor"]["lines"] == len(SP.ledger_rows(bench.workspace))
    # the release froze before is what it was, and still verifies
    assert released == {p.name: sha256_bytes(p.read_bytes()) for p in (bench.store / "releases" / "r1").iterdir()}
    assert _members(bench, "r1")[1] == released_binding
    checked = verify.verify_state(Store(bench.store), "r1", full=True)
    assert checked["ok"], checked
    second = verify.verify_state(Store(bench.store), "s2", full=True)
    assert second["ok"], second
    # both extractors are replayed by one export, and a later document is taken in by the next increment
    found = list(SP.export_candidates(bench.workspace, bench.scope, store_root=bench.layers))
    assert {f["row"]["extractor"] for f in found} == {OLD_EXTRACTOR, NEW_EXTRACTOR}
    assert _deliver_late(bench)["extractor"] == NEW_EXTRACTOR
    bench.increment("s3")
    assert "late" in _named_members(bench, "s3")


def _deliver_late(bench) -> dict:
    """One more document, acquired and processed after what the test did so far: its ledger row."""
    bench.monkeypatch.setitem(PAGES, "late", (ESPECTADOR, "https://www.elespectador.com/bogota/una-nota-posterior/",
                                              _page(_paragraphs([2, 4, 6, 8, 10, 12, 14, 0, 1, 3, 5, 7]))))
    bench.deliver(["late"], minute=30)
    assert bench.process()["processed"] == 1
    return bench.rows()["late"][-1]


def _former_spec():
    """The press specification as frozen before the versions of the extraction and block layers became per document."""
    from coprepan.csd import press, spec as S

    raw = press.spec_json()
    for layer in ("extraction", "block"):
        raw["layers"][layer]["version"] = {"constant": OLD_EXTRACTOR}
    raw["meta"] = [c for c in raw["meta"] if c != "extractor"]
    return S.load(raw)


def test_a_store_frozen_under_the_constant_is_restated_without_a_new_part_and_the_increment_continues(bench):
    pytest.importorskip("pyarrow")
    pytest.importorskip("duckdb")
    from coprepan.csd import press, release as R, restate, verify
    from coprepan.csd.store import Store

    current = press.load_spec
    bench.monkeypatch.setattr(press, "load_spec", _former_spec)
    bench.increment("s1")
    bench.monkeypatch.setattr(press, "load_spec", current)
    _documents, binding_before = _members(bench, "s1")
    objects = {p.name for p in (bench.store / "objects").rglob("*.parquet")}
    with pytest.raises(R.FreezeRefused):
        bench.increment("s-refused")                                  # a changed specification is never a side effect of an intake
    arguments = dict(store_root=bench.store, index_path=bench.index, state_id="s1-r", layers=["extraction", "block"],
                     expected_spec=press.load_spec())
    with pytest.raises(restate.RestateRefused, match="decision"):
        restate.restate_versions(**arguments, decision="")
    with pytest.raises(restate.RestateRefused):
        restate.restate_versions(**{**arguments, "layers": ["extraction"]}, decision="CPD-TEST")   # one layer alone is not the spec
    with pytest.raises(RuntimeError, match="injected"):
        restate.restate_versions(**arguments, decision="CPD-TEST", fail_at="before_freeze")
    out = restate.restate_versions(**arguments, decision="CPD-TEST")
    members = len(_documents)
    assert out["parts_rebound"] == 0 and out["layers"]["extraction"]["parts"] == members == out["layers"]["block"]["parts"]
    assert _members(bench, "s1-r")[1] == binding_before
    assert {p.name for p in (bench.store / "objects").rglob("*.parquet")} == objects
    assert verify.verify_state(Store(bench.store), "s1-r", full=True)["ok"] and verify.verify_state(Store(bench.store), "s1", full=True)["ok"]
    with pytest.raises(restate.RestateRefused):
        restate.restate_versions(**{**arguments, "state_id": "s1-rr"}, decision="CPD-TEST")

    # the next increment continues from the restated head, carrying its proven entries
    _deliver_late(bench)
    result = bench.increment("s2")
    assert result["previous"] == "s1-r" and result["freeze_validation"]["mode"] == "incremental", result["freeze_validation"]
    _adopt(bench.monkeypatch, new=True)
    bench.reprocess(NAMED)
    assert bench.increment("s3")["previous"] == "s2"
    assert sorted(_named_members(bench, "s3")) == ["gated", "hidden", "late", "other", "plain_e", "plain_s"]
    assert verify.verify_state(Store(bench.store), "s3", full=True)["ok"]
