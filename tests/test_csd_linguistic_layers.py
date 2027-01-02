"""The linguistic layers in the Corpus Supply Database (LA-P2, prepared and INACTIVE; docs/nlp/MORPH_POST_LAYER.md).

What is checked: nothing is switched on as committed, and a switch needs a recorded decision for the pinned rule bytes; on a synthetic
store of 100 documents with tokens (and one without), under the press specification itself: the dry run writes nothing, a write without
the switches is refused, the backfill is resumable and idempotent, the layer conforms and is complete, the token and NER rows are the
same by digest, a release takes the layer only when switched on and complete, and the way back. On a real workspace with real packs
(synthetic pages, stand-in annotator): an intake with the switch off is the intake of today, and the intake path and the backfill path
give the same parts. Switches are injected; the committed configuration is never changed. Needs pyarrow and duckdb; everything is
written below ``tmp_path``.
"""

from __future__ import annotations

import csv
import dataclasses
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
duckdb = pytest.importorskip("duckdb")

from coprepan import analysis_export, linguistic_layers as LL, nlp_annotation, observatory_export, shared_annotation  # noqa: E402
from coprepan.csd import idle, linguistic as LI, press as P, press_incremental, release as R, restate, verify  # noqa: E402
from coprepan.csd.identity import sha256_file  # noqa: E402
from coprepan.csd.intake import Intake  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402
from coprepan.csd.work_index import WorkIndex  # noqa: E402

import test_targeted_reprocessing as targeted  # noqa: E402
from test_targeted_reprocessing import Bench, _adopt  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
ON = LL.Switches(on={("morph_post", use): "CPD-0094" for use in LL.USES})
NOT_FOR_RELEASE = LL.Switches(on={("morph_post", use): "CPD-0094" for use in ("new_documents", "backfill")})
OFF = LL.Switches()
LAYER_KEYS = {("tokens", "morph_post"), ("morph_post_documents", "morph_post_documents")}
COMPLEX_TABLES = ("verbal_complexes", "verbal_complex_members", "verbal_complex_documents")
BOTH = ["morph_post", "verbal_complexes"]
ON_BOTH = LL.Switches(on={(layer, use): "CPD-0094" for layer in BOTH for use in LL.USES})
#: what Studies reads of the complexes (panhispanic_studies R/complex_layer.R, phs_check_complex_layer): table -> columns
STUDIES_COMPLEX_COLUMNS = {
    "verbal_complexes": ["document_id", "complex_id", "paradigm", "finiteness", "mood", "tense", "perfect_scope", "default_reference",
                         "future_periphrasis", "aspectual", "predicate_lemma", "predicate_token_id", "finite_carrier_token_id", "unit_id"],
    "verbal_complex_members": ["document_id", "complex_id", "member_position", "token_id", "role"],
    "verbal_complex_documents": ["document_id", "rules_version", "rules_sha256", "correction_sha256", "input_sha256", "n_complexes",
                                 "annotation_identity"]}
TOKEN_LAYERS = ["token", "ner"]
#: what the Studies reader looks for (panhispanic_studies R/morph_layer.R, R/morph_layer_read.R): its names, its columns
STUDIES_COLUMNS = ["post_lemma", "post_mood", "post_tense", "post_person", "post_number", "rule_id", "analysis_state", "open_features",
                   "ambiguity_types"]
STUDIES_DOCUMENT_COLUMNS = ["document_id", "correction_id", "correction_version", "correction_sha256", "bundle_sha256", "input_sha256",
                            "n_rows", "annotation_identity"]
STUDIES_ADMITTED = ["PRODUCTION", "ACCEPTED", "ACCEPTED_WITH_LIMITATION"]


def _layer_part(binding) -> dict:
    return {k: pid for k, pid in binding.items() if k[:2] in LAYER_KEYS}


def _carries(release) -> bool:
    """Does a release manifest hold anything of the layer?"""
    return bool({"morph_post", "morph_post_documents"} & (set(release["tables"]) | set(release["layers"]))
                or "morph_post" in release["tables"]["tokens"]["layers"] or set(STUDIES_COLUMNS) & set(release["types"]["tokens"]))

WORDS = [("Ayer", "ADV", "ayer", {}), ("hablamos", "VERB", "hablar", {"Mood": "Ind", "Number": "Plur", "Person": "1", "Tense": "Pres"}),
         ("y", "CCONJ", "y", {}), ("acordás", "VERB", "acordás", {"Mood": "Ind", "Number": "Sing", "Person": "3", "Tense": "Past"}),
         ("la", "DET", "el", {"Gender": "Fem"}), ("casa", "NOUN", "casa", {"Gender": "Fem"}), (".", "PUNCT", ".", {})]


# --- the switch --------------------------------------------------------------------------------------------------------------------


def test_as_committed_nothing_is_switched_on():
    switches = LL.load_switches(REPO)
    assert switches.on == {} and switches.off == {}
    assert all(switches.layers(use) == () for use in LL.USES)
    written = json.loads((REPO / LL.SWITCHES_PATH).read_text(encoding="utf-8"))["layers"]
    assert written == {name: {use: None for use in LL.USES} for name in LL.LAYERS}


def test_without_a_layer_the_press_specification_is_the_one_of_today():
    plain = P.load_spec()
    assert plain.sha256() == P.load_spec(()).sha256() and plain.raw == json.loads(json.dumps(P.spec_json()))
    assert P.types_json() == P.types_json(()) and "morph_post_documents" not in P.types_json()
    assert not set(STUDIES_COLUMNS) & set(P.types_json()["tokens"])
    layered = P.load_spec(("morph_post",))
    assert [t.name for t in layered.tables if t.name not in {x.name for x in plain.tables}] == ["morph_post_documents"]
    assert set(layered.table("tokens").layers) == {"token", "ner", "morph_post"}
    assert layered.table("tokens").layer_columns("morph_post") == ["token_id", *STUDIES_COLUMNS]
    types = P.types_json(("morph_post",))["tokens"]
    assert {c: t for c, t in types.items() if c not in STUDIES_COLUMNS} == P.types_json()["tokens"] and set(STUDIES_COLUMNS) <= set(types)
    reduced = layered.without_layers(["morph_post"]).without_tables(["morph_post_documents"])
    assert reduced.raw["tables"] == plain.raw["tables"] and reduced.raw["layers"] == plain.raw["layers"]


def _checkout(folder: Path, entry, *, decision_file: str | None = "CPD-9999_switch.md") -> Path:
    (folder / "config" / "scientific").mkdir(parents=True)
    (folder / "docs" / "decisions").mkdir(parents=True)
    if decision_file:
        (folder / "docs" / "decisions" / decision_file).write_text("# synthetic\n", encoding="utf-8")
    (folder / LL.SWITCHES_PATH).write_text(json.dumps({"schema": LL.SWITCHES_SCHEMA, "layers": {"morph_post": {"new_documents": entry}}}),
                                           encoding="utf-8")
    return folder


def _components() -> dict:
    parts = shared_annotation.load().read_instrument()["components"]
    return {c: parts[c]["sha256"] for c in LL.MORPH_POST.components}


def test_a_switch_counts_only_with_a_recorded_decision_for_the_pinned_rule_bytes(tmp_path):
    entry = {"decision": "CPD-9999", "components": _components()}
    on = LL.load_switches(_checkout(tmp_path / "on", entry))
    assert on.layers("new_documents") == ("morph_post",) and on.layers("backfill") == () and on.layers("release") == ()
    other = LL.load_switches(_checkout(tmp_path / "other", {**entry, "components": {**_components(), "morphology": "0" * 64}}))
    assert other.on == {} and "other rule bytes" in other.refusal("morph_post", "new_documents")
    for name, bad, decision_file in (("no-record", entry, None), ("word", {"decision": "yes", "components": _components()}, "CPD-9999_x.md"),
                                     ("true", True, "CPD-9999_x.md"), ("extra", {**entry, "force": True}, "CPD-9999_x.md")):
        with pytest.raises(LL.SwitchRefused):
            LL.load_switches(_checkout(tmp_path / name, bad, decision_file=decision_file))
    assert LL.load_switches(tmp_path / "no-file").on == {}


def test_values_that_are_corrected_already_are_not_corrected_again():
    tokens = [{"token_id": "d:0", "form": "casa", "upos": "NOUN", "lemma": "casa", "morph": {}}]
    key = ("tokens", "token")
    stated = nlp_annotation.instrument_identity()
    doc = LL.DocumentInput("d", stated, {key: tokens}, {key: "a" * 64}, {key: ("token_id", "form", "upos", "lemma", "morph", "rule_id")})
    with pytest.raises(shared_annotation.load().morphology.DoubleCorrection):
        LL.compute(["morph_post"], doc)


# --- a synthetic store of 100 documents under the press specification ---------------------------------------------------------------


def _row(spec, table: str, layer: str, **values) -> dict:
    return {c: values.get(c) for c in spec.table(table).layer_columns(layer)}


def _document(spec, i: int, words=WORDS, case=None, title=None):
    dvid = f"ar_x:doc:{i:04d}:v:aaa"
    stated = {"fetch_id": f"f{i}", "nlp_fingerprint": f"fp{i}", "extraction_payload_sha256": f"{i:064d}", "extractor": "article_html/0.4.4",
              "scope_version": "scope/1", "metadata_fingerprint": f"m{i}"}
    meta = {"document": {"country_id": "ar", "outlet_id": "ar_x", "date": "2026-12-01"}, "provenance": stated, "core": {"core_ruleset": "content-quality/8"},
            "publication_date": {"pd_rule": "publication-date/1", "publication_month": "2026-12"},
            "metadata": {"m_version": "editorial-metadata/3"}, "extraction": {},
            "nlp": {"nlp_version": "nlp/1", "nlp_instrument": nlp_annotation.instrument_identity()}}
    documents = {layer: [_row(spec, "documents", layer, **meta[layer])] for layer in spec.table("documents").layers}
    tokens = [_row(spec, "tokens", "token", token_id=f"{dvid}:TOKEN:{n}", form=form, upos=upos, lemma=lemma, morph=morph, counted=True)
              for n, (form, upos, lemma, morph) in enumerate(words)] if case is None else \
        [_row(spec, "tokens", "token", **t, counted=True) for t in _stored_tokens(case, dvid)]
    tables = {"documents": documents}
    if title is not None:                        # with units: the words above are the BODY unit, the title's are another one
        for t in tokens:
            t["unit_id"] = f"{dvid}:UNIT:body"
        tokens += [_row(spec, "tokens", "token", token_id=f"{dvid}:TOKEN:title{n}", unit_id=f"{dvid}:UNIT:title", form=form, upos=upos,
                        lemma=lemma, morph=morph, counted=True) for n, (form, upos, lemma, morph) in enumerate(title)]
        tables["units"] = {"unit": [_row(spec, "units", "unit", unit_id=f"{dvid}:UNIT:{kind}", text_type=kind) for kind in ("body", "title")]}
    ner = [_row(spec, "tokens", "ner", token_id=t["token_id"], ent_iob="O") for t in tokens]
    return dvid, {**tables, "tokens": {"token": tokens, "ner": ner}}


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


class Stock:
    def __init__(self, tmp_path: Path, documents: int = 100, case=None, words=WORDS, title=None) -> None:
        self.root, self.index, self.workdir = tmp_path / "store", tmp_path / "index.sqlite", tmp_path / "work"
        store = Store(self.root, create=True)
        spec = P.load_spec()
        store.register_types(P.types_json(), source=P.SPEC_NAME)
        intake = Intake(store, spec, intake_id="in-s0", staging=True)
        made = [_document(spec, i, words=words, case=case, title=title) for i in range(documents)] \
            + [_document(spec, 9000, words=[])]                                          # one without tokens
        for dvid, tables in made:
            intake.add_document(dvid, tables)
        # the tables the specification declares references for
        reuse = _row(spec, "relations", "reuse", target_document_id=made[0][0])
        intake.add_table("relations", made[1][0], {"reuse": [reuse]}, cluster=intake.cluster_of[made[1][0]])
        intake.add_group("exclusions", "run-1", {"exclusion": [_row(spec, "exclusions", "exclusion", fetch_id="f-x", reason="held")]})
        intake.close()
        R.freeze(store, spec, state_id="s0", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=intake.binding, groups=intake.groups)
        _seed_index(store, "s0", self.index)
        self.documents, self.empty = [d for d, _t in made[:-1]], made[-1][0]

    def backfill(self, state: str, **kw):
        kw.setdefault("switches", ON)
        kw.setdefault("layers", ["morph_post"])
        return LI.backfill(store_root=self.root, index_path=self.index, state_id=state, workdir=self.workdir, **kw)

    def store(self) -> Store:
        return Store(self.root)

    def head(self) -> str:
        return LI.head_of_index(self.index)

    def data_files(self) -> dict[str, str]:
        """Every file of the store and the journal; the writer lock's own file says only that somebody looked."""
        found = [p for base in (self.root, self.workdir) if base.exists() for p in base.rglob("*") if p.is_file()]
        return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(found) if not p.name.startswith(".writer.lock")}


@pytest.fixture
def stock(tmp_path):
    return Stock(tmp_path)


def test_the_dry_run_writes_nothing_and_counts(stock):
    before = stock.data_files()
    out = LI.plan(store_root=stock.root, state_id="s0", layers=["morph_post"], compute=10)
    assert stock.data_files() == before and not stock.workdir.exists()
    assert (out["documents"], out["documents_with_tokens"], out["tokens"]) == (101, 100, 100 * len(WORDS))
    assert out["layers"]["morph_post"] == {"carried_by_the_state": False, "documents_done": 0, "documents_to_do": 100}
    assert out["sample"]["documents"] == 10 and out["sample"]["rows"]["morph_post"] > 0 and out["sample"]["failed"] == {}


def test_without_the_switches_every_write_is_refused_and_nothing_is_written(stock):
    before = stock.data_files()
    half = LL.Switches(on={("morph_post", "new_documents"): "CPD-0094"})
    for switches in (OFF, half, None):                              # None: the committed configuration
        with pytest.raises(LI.LinguisticRefused):
            stock.backfill("s1", switches=switches)
    for switches in (OFF, None):
        with pytest.raises(LI.LinguisticRefused):
            LI.introduce(store_root=stock.root, index_path=stock.index, state_id="s1", layers=["morph_post"], switches=switches)
    assert stock.data_files() == before and stock.head() == "s0"


def test_the_script_plans_by_default_and_refuses_to_write_as_committed(stock, capsys):
    spec = importlib.util.spec_from_file_location("linguistic_backfill", REPO / "scripts" / "linguistic_backfill.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    before = stock.data_files()
    store, index = ["--store", str(stock.root)], ["--index", str(stock.index)]
    assert script.main([]) == 2
    capsys.readouterr()
    assert script.main(["plan", *store, *index, "--compute", "3"]) == 0
    assert json.loads(capsys.readouterr().out)["dry_run"] is True
    for step in (["introduce"], ["backfill", "--workdir", str(stock.workdir)]):
        assert script.main([*step, *store, *index, "--state", "s1"]) == 3
        assert json.loads(capsys.readouterr().out)["outcome"] == "REFUSED"
    assert stock.data_files() == before and stock.head() == "s0"


def test_a_hundred_documents_resumable_conforming_idempotent_tokens_unchanged(stock):
    tokens_before = restate.layer_rows_digest(stock.root, "s0", TOKEN_LAYERS)
    with pytest.raises(RuntimeError, match="injected interruption"):
        stock.backfill("s1", batch_documents=30, fail_after_batches=2)
    assert stock.head() == "s0" and "s1" not in stock.store().states()
    done = stock.backfill("s1", batch_documents=30)
    assert (done["written"], done["documents_processed"], done["remaining"]["morph_post"], done["failed"]) == (True, 40, 0, {})
    assert done["token_parts_unchanged"] and done["spec_changed"] and stock.head() == "s1"

    store = stock.store()
    spec = LI.spec_for_state(store, "s1")
    documents, _clusters, binding, _groups = R.binding_of(store, "s1")
    bundle = shared_annotation.load()
    assert bundle.conformance() == []
    assert LI.layer_problems(store, spec, binding, documents, "morph_post") == []
    assert verify.verify_state(store, "s1", full=True)["ok"]
    assert restate.rows_identical(tokens_before, restate.layer_rows_digest(stock.root, "s1", TOKEN_LAYERS))

    rows = LI.document_rows(store, spec, binding, "morph_post")
    assert sorted(rows) == sorted(stock.documents) and stock.empty not in rows
    sample = rows[stock.documents[7]]
    tokens = [{"token_id": f"{stock.documents[7]}:TOKEN:{n}", "form": f, "upos": u, "lemma": le, "morph": json.dumps(m)}
              for n, (f, u, le, m) in enumerate(WORDS)]
    expected_rows, expected = shared_annotation.morph_post(nlp_annotation.instrument_identity(), tokens,
                                                           input_sha256=sample["input_sha256"])
    assert {**sample} == {**expected, "document_id": stock.documents[7]} and expected["n_rows"] == len(expected_rows) > 0
    bound = duckdb.connect()
    from coprepan.csd import views

    for statement in views.view_sql(store, "s1", allow_working_state=True):
        bound.execute(statement)
    layer = "layer_tokens__morph_post"
    assert bound.execute(f"select count(*), count(distinct document_id) from {layer}").fetchone() == (100 * expected["n_rows"], 100)
    assert bound.execute(f"select count(*) from {layer} p anti join tokens t using (document_id, token_id)").fetchone() == (0,)
    # the consumer table: one row per token still, the layer's columns beside the parser's, empty where the layer says nothing
    assert bound.execute("select count(*) from tokens").fetchone() == (100 * len(WORDS),)
    assert bound.execute("select count(*) from tokens where coalesce(rule_id, analysis_state, open_features) is not null").fetchone() \
        == (100 * expected["n_rows"],)

    before = stock.data_files()
    again = stock.backfill("s2")
    assert again["written"] is False and stock.data_files() == before and stock.head() == "s1"


def test_a_release_takes_the_layer_only_when_switched_on_and_complete(stock):
    stock.backfill("s1", max_documents=60)                       # a slice: the layer is incomplete
    store = stock.store()
    decision = {"id": "test", "by": "test", "at": "2026-12-31T00:00:00Z"}
    documents, clusters, binding, groups = R.binding_of(store, "s1")

    def freeze_release(state, name, switches):
        with store.writer("test"):
            return R.freeze_release(store, LI.spec_for_state(store, state), from_state=state, release_id=name, decision=decision,
                                    linguistic_switches=switches)

    partial = freeze_release("s1", "r-partial", ON)
    assert not _carries(partial) and partial["readings"]["linguistic_layers"]["morph_post"]["included"] is False
    assert "40" in " ".join(partial["readings"]["linguistic_layers"]["morph_post"]["why"])
    with pytest.raises(R.FreezeRefused, match="morph_post"), store.writer("test"):      # nobody binds an incomplete layer into a release
        R.freeze(store, LI.spec_for_state(store, "s1"), state_id="r-forced", kind="release", documents=documents, cluster_of=clusters,
                 binding=binding, groups=groups, previous="s1", readings={"release_decision": decision})

    done = stock.backfill("s2")
    assert (done["documents_processed"], done["remaining"]["morph_post"], done["spec_changed"]) == (40, 0, False)
    store.refresh()
    switched_off = freeze_release("s2", "r-off", NOT_FOR_RELEASE)
    committed = freeze_release("s2", "r-committed", None)
    for release in (switched_off, committed):
        assert not _carries(release)
        assert release["readings"]["linguistic_layers"]["morph_post"]["included"] is False
    with_layer = freeze_release("s2", "r-on", ON)
    assert _carries(with_layer) and with_layer["readings"]["linguistic_layers"]["morph_post"]["included"]

    # the shape the Studies reader asks the manifest for, name by name
    tables, layers = with_layer["tables"], with_layer["layers"]
    assert [a for a in tables["tokens"]["anchor"] if a != "document_id"] == ["token_id"]
    assert set(STUDIES_COLUMNS) <= set(tables["tokens"]["layers"]["morph_post"])
    assert set(STUDIES_DOCUMENT_COLUMNS) - {"document_id"} <= set(tables["morph_post_documents"]["columns"])
    for name in ("morph_post", "morph_post_documents"):
        assert layers[name]["versions"] == ["morph-post/v1"] and layers[name]["admission_status"] in STUDIES_ADMITTED

    for name in ("r-partial", "r-off", "r-on"):
        assert verify.verify_state(Store(stock.root), name)["ok"], name
    assert restate.rows_identical(restate.layer_rows_digest(stock.root, "r-off", TOKEN_LAYERS),
                                  restate.layer_rows_digest(stock.root, "r-on", TOKEN_LAYERS))


def test_the_way_back_drops_the_layer_and_changes_nothing_else(stock):
    stock.backfill("s1")
    with pytest.raises(LI.LinguisticRefused):
        LI.remove(store_root=stock.root, index_path=stock.index, state_id="s2", layers=["morph_post"], decision="")
    out = LI.remove(store_root=stock.root, index_path=stock.index, state_id="s2", layers=["morph_post"], decision="CPD-0094")
    assert out["written"] and stock.head() == "s2"
    store = stock.store()
    assert LI.state_layers(store, "s2") == () and LI.spec_for_state(store, "s2").sha256() == P.load_spec().sha256()
    assert R.binding_of(store, "s2")[2] == R.binding_of(store, "s0")[2]
    again = stock.backfill("s3")                                 # and forward again: the parts are found, not written twice
    assert again["written"] and (again["parts_new"], again["rows_new"]) == (0, 0)


def test_a_state_frozen_but_not_committed_is_adopted(stock):
    with pytest.raises(RuntimeError, match="after the freeze"):
        stock.backfill("s1", fail_at="after_freeze")
    assert stock.head() == "s0" and "s1" in stock.store().states()
    out = stock.backfill("s1")
    assert out["adopted"] and stock.head() == "s1"


# --- the incremental intake ------------------------------------------------------------------------------------------------------


def _increment(bench: Bench, state: str, switches):
    return press_incremental.build_increment(runtime=bench.workspace.root, ledger=bench.ledger, store_root=bench.store,
                                             index_path=bench.index, state_id=state, linguistic_switches=switches)


class Verbs(targeted.Annotator):
    """The stand-in with every word read as a finite verb, so that the layer has something to say about it."""

    def annotate(self, texts):
        out = super().annotate(texts)
        for token in (t for text in out for sentence in text for t in sentence if t["upos"] == "NOUN"):
            token.update(upos="VERB", morph={"Mood": "Ind", "Number": "Sing", "Person": "3", "Tense": "Past"})
        return out


@pytest.fixture
def delivered(tmp_path, monkeypatch):
    monkeypatch.setattr(targeted, "Annotator", Verbs)
    bench = Bench(tmp_path, monkeypatch)
    bench.deliver(["gated", "plain_e", "hidden"])            # hidden: not CORE, so that there is an exclusion
    assert bench.process()["processed"] == 3
    return bench


def test_with_the_switch_off_the_intake_is_the_intake_of_today(delivered):
    out = _increment(delivered, "s1", None)                      # the committed configuration
    store = Store(delivered.store)
    assert "linguistic" not in out and "morph_post_documents" not in store.types()
    assert not set(STUDIES_COLUMNS) & set(store.types()["tokens"])
    assert json.loads((store.release_dir("s1") / "CORPUS_SPEC.json").read_text(encoding="utf-8")) == json.loads(
        json.dumps(P.load_spec().to_json()))
    assert not _layer_part(R.binding_of(store, "s1")[2])


class Lemmaless(Verbs):
    """The stand-in with one word the instrument's lemmatiser reduces to nothing (as it does a lone ``s``)."""

    def annotate(self, texts):
        out = super().annotate(texts)
        for token in (t for text in out for sentence in text for t in sentence if t["form"].lower() == "de"):
            token.update(lemma="")
        return out


def test_a_document_refused_for_an_empty_lemma_is_read_again_and_carries_the_form(delivered, monkeypatch):
    """CPD-0096: the incremental intake re-reads what it had refused for ``lemma=''``; any other refusal stays."""
    _increment(delivered, "s1", OFF)
    delivered.deliver(["brand"], minute=20)
    delivered.process(Lemmaless())
    rule, lemma_of = analysis_export.EMPTY_LEMMA_RULE, analysis_export.lemma_of
    monkeypatch.setattr(analysis_export, "EMPTY_LEMMA_RULE", None)              # the intake as it was before the rule
    monkeypatch.setattr(analysis_export, "lemma_of", lambda token: token["lemma"])
    before = _increment(delivered, "s2", OFF)
    index = WorkIndex(delivered.index)
    refused = index.db.execute("SELECT reason, detail FROM refused").fetchall()
    assert [reason for reason, _ in refused] == [press_incremental.VIOLATION] and "lemma=''" in refused[0][1]
    index.db.execute("INSERT INTO refused VALUES ('ft1:other', ?, 'tokens[0]: form='''' is not a valid value')",
                     (press_incremental.VIOLATION,))
    index.db.commit()
    index.close()

    monkeypatch.setattr(analysis_export, "EMPTY_LEMMA_RULE", rule)
    monkeypatch.setattr(analysis_export, "lemma_of", lemma_of)
    probe = idle.probe(runtime=delivered.workspace.root, ledger=delivered.ledger, store_root=delivered.store, index_path=delivered.index)
    assert not probe["idle"] and "empty lemma" in probe["why"], probe
    after = _increment(delivered, "s3", OFF)
    assert after["documents"] == before["documents"] + 1
    index = WorkIndex(delivered.index)
    assert index.db.execute("SELECT fetch_id FROM refused").fetchall() == [("ft1:other",)] and index.get("lemma_rule") == rule
    index.close()
    store = Store(delivered.store)
    assert verify.verify_state(store, "s3", full=True)["ok"]
    from coprepan.csd import views

    bound = duckdb.connect()
    for statement in views.view_sql(store, "s3", allow_working_state=True):
        bound.execute(statement)
    assert bound.execute("select count(*) from tokens where lemma = ''").fetchone() == (0,)
    assert bound.execute("select distinct lemma from tokens where lower(form) = 'de'").fetchall() == [("de",)]


def test_a_switch_that_is_on_changes_a_running_chain_only_by_the_declared_step(delivered):
    _increment(delivered, "s1", OFF)
    delivered.deliver(["plain_s"], minute=10)
    delivered.process()
    pending = _increment(delivered, "s2", ON)
    assert pending["linguistic"]["pending_introduction"] == ["morph_post"] and pending["linguistic"]["written_for_new_documents"] == []
    store = Store(delivered.store)
    assert LI.state_layers(store, "s2") == ()
    out = LI.introduce(store_root=delivered.store, index_path=delivered.index, state_id="s3", layers=["morph_post"], switches=ON)
    assert out["written"] and LI.state_layers(Store(delivered.store), "s3") == ("morph_post",)
    probe = idle.probe(runtime=delivered.workspace.root, ledger=delivered.ledger, store_root=delivered.store, index_path=delivered.index)
    assert probe["idle"], probe

    delivered.deliver(["brand"], minute=20)
    delivered.process()
    written = _increment(delivered, "s4", ON)
    assert written["linguistic"]["written_for_new_documents"] == ["morph_post"] and written["linguistic"]["failed"] == {}
    store = Store(delivered.store)
    documents, _c, binding, _g = R.binding_of(store, "s4")
    have = {k for t, _l, k in binding if t == "morph_post_documents"}
    assert len(have) == 1 and len(documents) == 4
    assert {k for t, l, k in binding if (t, l) == ("tokens", "morph_post")} == have
    checked = verify.verify_state(store, "s4", full=True)
    assert checked["ok"], {k: v for k, v in checked.items() if isinstance(v, dict) and not v.get("ok", True)}

    # switched off again: the chain keeps the tables and the rows it has, a new document gets none
    delivered.deliver(["other"], minute=30)
    delivered.process()
    _increment(delivered, "s5", OFF)
    store = Store(delivered.store)
    assert LI.state_layers(store, "s5") == ("morph_post",)
    assert {k for t, _l, k in R.binding_of(store, "s5")[2] if t == "morph_post_documents"} == have


def test_a_document_taken_in_again_never_keeps_the_layer_part_of_its_old_tokens(delivered):
    _increment(delivered, "s1", ON)
    before = _layer_part(R.binding_of(Store(delivered.store), "s1")[2])
    _adopt(delivered.monkeypatch, new=True)
    delivered.reprocess(["plain_e"])            # the same text under another extractor: the same document, its token part bound anew
    _increment(delivered, "s2", OFF)
    store = Store(delivered.store)
    _docs, _c, binding, _g = R.binding_of(store, "s2")
    old = R.binding_of(store, "s1")[2]
    retaken = {k for t, l, k in binding if (t, l) == ("tokens", "token") and old.get((t, l, k)) not in (None, binding[(t, l, k)])}
    assert len(retaken) == 1
    assert _layer_part(binding) == {key: pid for key, pid in before.items() if key[2] not in retaken}
    assert len(_layer_part(binding)) == len(before) - len(LAYER_KEYS)
    assert verify.verify_state(store, "s2", full=True)["ok"]


def test_the_intake_and_the_backfill_give_the_same_parts(delivered, tmp_path):
    out = _increment(delivered, "s1", ON)                        # a first state: the chain begins with the layer
    assert out["linguistic"]["written_for_new_documents"] == ["morph_post"] and out["linguistic"]["failed"] == {}
    store = Store(delivered.store)
    by_intake = _layer_part(R.binding_of(store, "s1")[2])
    assert {(t, l) for t, l, _k in by_intake} == LAYER_KEYS and len({k for _t, _l, k in by_intake}) == 2
    LI.remove(store_root=delivered.store, index_path=delivered.index, state_id="s2", layers=["morph_post"], decision="CPD-0094")
    done = LI.backfill(store_root=delivered.store, index_path=delivered.index, state_id="s3", layers=["morph_post"],
                       workdir=tmp_path / "work", switches=ON)
    assert (done["documents_processed"], done["parts_new"], done["failed"]) == (2, 0, {})
    by_backfill = _layer_part(R.binding_of(Store(delivered.store), "s3")[2])
    assert by_backfill == by_intake


# --- the verbal complexes: the second layer, switched on its own ----------------------------------------------------------------------


def _cases() -> list[dict]:
    path = REPO / "contracts" / "crosscorpus-linguistic-annotation-v1" / "conformance" / "texts.json"
    return json.loads(path.read_text(encoding="utf-8"))["texts"]


def _stored_tokens(case: dict, dvid: str) -> list[dict]:
    """A reference parse of the bundle as the press stores it: one unit, ids for indices, no is_punct."""
    ids = {t["index"]: f"{dvid}:TOKEN:{n:08d}" for n, t in enumerate(case["tokens"])}
    return [{"token_id": ids[t["index"]], "unit_id": f"{dvid}:UNIT:0", "sentence_id": f"{dvid}:SENT:{t['sentence_index']}",
             "form": t["text"], "upos": t["pos"], "xpos": t["tag"] or None, "lemma": t["lemma"], "morph": t["morph"], "deprel": t["dep"],
             "head_token_id": None if t["head_index"] == t["index"] else ids[t["head_index"]], "char_start": t["char_start"],
             "char_end": t["char_end"]} for t in case["tokens"]]


def _case() -> dict:
    """The first reference text with a chain of two words or more and a punctuation mark."""
    return next(c for c in _cases() if any(x["member_count"] > 1 for x in c["layer"][0]) and any(t["is_punct"] for t in c["tokens"]))


def test_the_press_translation_gives_the_reference_answers_of_the_bundle():
    assert shared_annotation.load().conformance() == []
    checked = 0
    for case in _cases():
        assert [t["is_punct"] for t in case["tokens"]] == [shared_annotation._is_punct_from_form(t["text"]) for t in case["tokens"]], case["name"]
        tokens = [{**t, "morph": json.dumps(t["morph"])} for t in _stored_tokens(case, "d")]
        post, _document_row = shared_annotation.morph_post(nlp_annotation.instrument_identity(), tokens, input_sha256="a" * 64)
        complexes, members = shared_annotation.verbal_complexes(tokens, post)
        theirs, their_members = case["layer"]
        at = {t["token_id"]: case["tokens"][n]["index"] for n, t in enumerate(tokens)}
        assert len(complexes) == len(theirs) and len(members) == len(their_members), case["name"]
        for have, want in zip(complexes, theirs):
            assert have["unit_id"] == "d:UNIT:0" and at.get(have["predicate_token_id"]) == want["predicate_index"]
            assert at.get(have["finite_carrier_token_id"]) == want["finite_carrier_index"]
            assert [at[i] for i in have["member_token_ids"]] == want["member_indices"], case["name"]
            assert (have["paradigm"], have["tense"], have["mood"], have["patterns"]) == (want["paradigm"], want["tense"], want["mood"],
                                                                                    want["patterns"]), case["name"]
            assert set(have) == set(LL._CX_TYPES), case["name"]
        for have, want in zip(members, their_members):
            assert at[have["token_id"]] == want["token_index"] and have["role"] == want["role"] and set(have) == set(LL._CX_MEMBER_TYPES)
        checked += len(complexes)
    assert checked > 50


def test_each_layer_has_its_own_switch_and_the_complexes_count_only_beside_morph_post(tmp_path, stock):
    assert LL.load_switches(REPO).layers("backfill") == ()
    only = LL.Switches(on={("verbal_complexes", use): "CPD-0094" for use in LL.USES})
    assert only.layers("new_documents") == () and "morph_post" in only.refusal("verbal_complexes", "backfill")
    assert ON.layers("backfill") == ("morph_post",) and ON_BOTH.layers("backfill") == tuple(BOTH)
    parts = shared_annotation.load().read_instrument()["components"]
    entry = {"decision": "CPD-9999", "components": {c: parts[c]["sha256"] for c in LL.VERBAL_COMPLEXES.components}}
    checkout = _checkout(tmp_path / "c", None)
    (checkout / LL.SWITCHES_PATH).write_text(json.dumps({"schema": LL.SWITCHES_SCHEMA, "layers": {
        "morph_post": {"new_documents": {"decision": "CPD-9999", "components": _components()}},
        "verbal_complexes": {"new_documents": entry, "backfill": entry}}}), encoding="utf-8")
    loaded = LL.load_switches(checkout)
    assert loaded.layers("new_documents") == tuple(BOTH) and loaded.layers("backfill") == ()
    before = stock.data_files()
    for names, switches in ((["verbal_complexes"], only), (["verbal_complexes"], ON_BOTH), (BOTH, ON)):
        with pytest.raises(LI.LinguisticRefused):               # not switched on, or morph_post neither carried nor named
            stock.backfill("s1", layers=names, switches=switches)
    with pytest.raises(LI.LinguisticRefused, match="reads morph_post"):
        LI.introduce(store_root=stock.root, index_path=stock.index, state_id="s1", layers=["verbal_complexes"], switches=ON_BOTH)
    assert stock.data_files() == before


def test_complexes_on_a_hundred_documents_resumable_idempotent_tokens_and_morph_post_unchanged(tmp_path):
    case = _case()
    stock = Stock(tmp_path, case=case)
    tokens_before = restate.layer_rows_digest(stock.root, "s0", TOKEN_LAYERS)
    stock.backfill("s1")                                                    # morph_post first, alone
    morph = _layer_part(R.binding_of(stock.store(), "s1")[2])
    with pytest.raises(RuntimeError, match="injected interruption"):
        stock.backfill("s2", layers=["verbal_complexes"], switches=ON_BOTH, batch_documents=30, fail_after_batches=2)
    assert stock.head() == "s1"
    done = stock.backfill("s2", layers=["verbal_complexes"], switches=ON_BOTH, batch_documents=30)
    assert (done["written"], done["documents_processed"], done["remaining"], done["failed"]) == (True, 40, {"verbal_complexes": 0}, {})
    assert done["token_parts_unchanged"] and done["spec_changed"]

    store = stock.store()
    spec = LI.spec_for_state(store, "s2")
    documents, clusters, binding, groups = R.binding_of(store, "s2")
    assert LI.state_layers(store, "s2") == tuple(BOTH)
    assert _layer_part(binding) == morph                                          # morph_post: not rebound
    assert restate.rows_identical(tokens_before, restate.layer_rows_digest(stock.root, "s2", TOKEN_LAYERS))
    assert LI.layer_problems(store, spec, binding, documents, "verbal_complexes") == []
    assert verify.verify_state(store, "s2", full=True)["ok"]
    rows = LI.document_rows(store, spec, binding, "verbal_complexes")
    expected = len(case["layer"][0])
    assert sorted(rows) == sorted(stock.documents) and {r["n_complexes"] for r in rows.values()} == {expected}
    from coprepan.csd import views

    bound = duckdb.connect()
    for statement in views.view_sql(store, "s2", allow_working_state=True):
        bound.execute(statement)
    assert bound.execute("select count(*), count(distinct document_id) from verbal_complexes").fetchone() == (100 * expected, 100)
    assert bound.execute("select count(*) from verbal_complex_members").fetchone() == (100 * len(case["layer"][1]),)
    assert bound.execute("select count(*) from verbal_complex_members m anti join tokens t using (document_id, token_id)").fetchone() == (0,)

    before = stock.data_files()
    assert stock.backfill("s3", layers=BOTH, switches=ON_BOTH)["written"] is False and stock.data_files() == before

    with pytest.raises(LI.LinguisticRefused, match="together with what it reads"):
        LI.remove(store_root=stock.root, index_path=stock.index, state_id="s3", layers=["morph_post"], decision="CPD-0094")
    LI.remove(store_root=stock.root, index_path=stock.index, state_id="s3", layers=["verbal_complexes"], decision="CPD-0094")
    assert _layer_part(R.binding_of(stock.store(), "s3")[2]) == morph


def test_approved_complexes_go_into_a_release_with_their_provenance(tmp_path):
    assert LL.VERBAL_COMPLEXES.refused() is None and LL.VERBAL_COMPLEXES.status == "ACCEPTED_WITH_LIMITATION"
    stock = Stock(tmp_path, documents=5, case=_case())
    stock.backfill("s1", layers=BOTH, switches=ON_BOTH)
    store = stock.store()
    spec = LI.spec_for_state(store, "s1")
    with store.writer("test"):
        release = R.freeze_release(store, spec, from_state="s1", release_id="r1", linguistic_switches=ON_BOTH,
                                   decision={"id": "test", "by": "test", "at": "2026-12-31T00:00:00Z"})
    assert _carries(release) and set(COMPLEX_TABLES) <= set(release["tables"])
    assert verify.verify_state(Store(stock.root), "r1", full=True)["ok"]
    row = LI.document_rows(store, spec, R.binding_of(store, "s1")[2], "verbal_complexes")[stock.documents[0]]
    part = shared_annotation.load().read_instrument()["components"]["verbal_complexes"]
    assert (row["rules_version"], row["rules_sha256"]) == (part["id"], part["sha256"]) and len(row["input_sha256"]) == 64
    assert part["sha256"] in row["annotation_identity"]

    # the shape the Studies reader asks the manifest for, name by name (PHS-D042)
    tables, layers = release["tables"], release["layers"]
    for table, columns in STUDIES_COMPLEX_COLUMNS.items():
        assert set(columns) - {"document_id"} <= set(tables[table]["columns"]), table
    for name in ("vc", "verbal_complex_documents"):
        assert layers[name]["versions"] == [part["id"]] and layers[name]["admission_status"] in STUDIES_ADMITTED
    assert set(tables["verbal_complexes"]["layers"]) == set(tables["verbal_complex_members"]["layers"]) == {"vc"}
    assert set(tables["verbal_complex_documents"]["layers"]) == {"verbal_complex_documents"}
    assert not {"verbal_complex", "verbal_complex_member", "verbal_complex_document"} & set(layers)


def _without_the_gerund_approval(bundle) -> dict:
    """A copy of the pinned instrument in which nobody approved the group that missed its review."""
    instrument = json.loads(json.dumps(bundle.read_instrument()))
    del instrument["approval"]["verbal_complexes"]["groups"]["gerunds"]["operator_approval"]
    return instrument


def _freeze_both(store, spec, state: str, release_id: str):
    with store.writer("test"):
        return R.freeze_release(store, spec, from_state=state, release_id=release_id, linguistic_switches=ON_BOTH,
                                decision={"id": "test", "by": "test", "at": "2026-12-31T00:00:00Z"})


def _left_out(store, spec, release) -> str:
    """The release took morph_post and nothing of the complexes; why. And nothing freezes the complexes past the check."""
    assert _carries(release) and not set(COMPLEX_TABLES) & set(release["tables"]) and "vc" not in release["layers"]
    documents, clusters, binding, groups = R.binding_of(store, "s1")
    store.refresh()
    with pytest.raises(R.FreezeRefused), store.writer("test"):
        R.freeze(store, spec, state_id="r-forced", kind="release", documents=documents, cluster_of=clusters, binding=binding,
                 groups=groups, previous="s1", readings={"release_decision": {"id": "t", "by": "t", "at": "2026-12-31T00:00:00Z"}})
    return " ".join(release["readings"]["linguistic_layers"]["verbal_complexes"]["why"])


def test_complexes_without_an_approval_go_into_no_release_and_no_switch_counts(tmp_path, monkeypatch):
    stock = Stock(tmp_path, documents=5, case=_case())
    stock.backfill("s1", layers=BOTH, switches=ON_BOTH)
    store = stock.store()
    spec = LI.spec_for_state(store, "s1")
    documents, _clusters, binding, _groups = R.binding_of(store, "s1")
    bundle = shared_annotation.load()
    unapproved = _without_the_gerund_approval(bundle)
    monkeypatch.setattr(bundle, "read_instrument", lambda *_: unapproved)
    refusal = "verbal_complexes: gerunds: criterion MISSED and no approval of the operator"
    assert LI.layer_problems(store, spec, binding, documents, "verbal_complexes") == [refusal]          # the bundle's own check
    assert refusal in _left_out(store, spec, _freeze_both(store, spec, "s1", "r1"))

    checkout = _checkout(tmp_path / "c", None)                # a switch written for exactly these rule bytes does not count either
    entry = {"decision": "CPD-9999", "components": {c: unapproved["components"][c]["sha256"] for c in LL.VERBAL_COMPLEXES.components}}
    (checkout / LL.SWITCHES_PATH).write_text(json.dumps({"schema": LL.SWITCHES_SCHEMA, "layers": {
        "morph_post": {"new_documents": {"decision": "CPD-9999", "components": _components()}},
        "verbal_complexes": {"new_documents": entry}}}), encoding="utf-8")
    loaded = LL.load_switches(checkout)
    assert loaded.layers("new_documents") == ("morph_post",) and refusal in loaded.refusal("verbal_complexes", "new_documents")


def test_a_provisional_layer_goes_into_no_release(tmp_path, monkeypatch):
    monkeypatch.setitem(LL.LAYERS, "verbal_complexes", dataclasses.replace(LL.VERBAL_COMPLEXES, status="PROVISIONAL"))
    stock = Stock(tmp_path, documents=5, case=_case())
    stock.backfill("s1", layers=BOTH, switches=ON_BOTH)
    store = stock.store()
    spec = LI.spec_for_state(store, "s1")
    assert "PROVISIONAL" in _left_out(store, spec, _freeze_both(store, spec, "s1", "r1"))


def _complex_part_of(binding) -> dict:
    return {k: pid for k, pid in binding.items() if k[:2] in LAYER_KEYS or k[0] in COMPLEX_TABLES}


def test_one_layer_lies_in_several_tables_only_as_their_base_layer():
    from coprepan.csd import spec as S

    layered = P.load_spec(tuple(BOTH))
    assert [t.name for t in layered.tables if "vc" in t.layers] == ["verbal_complexes", "verbal_complex_members"]
    raw = json.loads(json.dumps(layered.raw))
    next(t for t in raw["tables"] if t["name"] == "units")["layers"]["vc"] = ["complex_id"]           # beside another base
    with pytest.raises(S.SpecError, match="one layer, one table"):
        S.load(raw)
    one_gone = layered.without_tables(["verbal_complex_members"])                                     # the layer stays with the other
    assert "vc" in one_gone.layers and "vc" not in layered.without_tables(["verbal_complexes", "verbal_complex_members"]).layers
    with pytest.raises(restate.RestateRefused, match="several tables"):
        restate._check_layers(layered, ["vc"])


def test_complexes_from_the_intake_and_from_the_backfill_are_the_same_parts(delivered, tmp_path):
    out = _increment(delivered, "s1", ON_BOTH)
    assert out["linguistic"]["written_for_new_documents"] == BOTH and out["linguistic"]["failed"] == {}
    by_intake = _complex_part_of(R.binding_of(Store(delivered.store), "s1")[2])
    assert len({k for t, _l, k in by_intake if t == "verbal_complex_documents"}) == 2
    LI.remove(store_root=delivered.store, index_path=delivered.index, state_id="s2", layers=BOTH, decision="CPD-0094")
    done = LI.backfill(store_root=delivered.store, index_path=delivered.index, state_id="s3", layers=BOTH, workdir=tmp_path / "work",
                       switches=ON_BOTH)
    assert (done["documents_processed"], done["parts_new"], done["failed"]) == (2, 0, {})
    assert _complex_part_of(R.binding_of(Store(delivered.store), "s3")[2]) == by_intake


def test_complexes_that_fail_take_neither_the_document_nor_morph_post_with_them(delivered, monkeypatch):
    def broken(_doc):
        raise ValueError("synthetic")

    monkeypatch.setitem(LL.LAYERS, "verbal_complexes", dataclasses.replace(LL.VERBAL_COMPLEXES, compute=broken))
    out = _increment(delivered, "s1", ON_BOTH)
    assert len(out["linguistic"]["failed"]) == 2 and all("synthetic" in why for why in out["linguistic"]["failed"].values())
    _documents, _c, binding, _g = R.binding_of(Store(delivered.store), "s1")
    assert len({k for t, _l, k in binding if t == "morph_post_documents"}) == 2
    assert not {t for t, _l, _k in binding} & set(COMPLEX_TABLES)


# --- the lemma layer L1 ----------------------------------------------------------------------------------------------------------

#: beside WORDS: a noun the table knows and a verb whose pronouns the parser wrote into the lemma
LEMMA_WORDS = [*WORDS, ("abarrotes", "NOUN", "abarrot", {"Number": "Plur"}),
               ("cuéntenos", "VERB", "cuentar nosotros", {"Mood": "Imp", "Number": "Sing", "Person": "3"})]
WITH_LEMMAS = ["morph_post", "lemma_l1"]
ON_LEMMAS = LL.Switches(on={(layer, use): "CPD-0094" for layer in WITH_LEMMAS for use in LL.USES})


def test_the_lemmas_need_an_approval_and_their_own_switch_beside_morph_post(tmp_path, monkeypatch):
    assert LL.LEMMA_L1.refused() is None                                    # the sealed instrument, as pinned
    only = LL.Switches(on={("lemma_l1", use): "CPD-0094" for use in LL.USES})
    assert only.layers("backfill") == () and "morph_post" in only.refusal("lemma_l1", "backfill")
    entry = {"decision": "CPD-9999", "components": {c: shared_annotation.load().read_instrument()["components"][c]["sha256"]
                                                    for c in LL.LEMMA_L1.components}}
    checkout = _checkout(tmp_path / "c", None)
    (checkout / LL.SWITCHES_PATH).write_text(json.dumps({"schema": LL.SWITCHES_SCHEMA, "layers": {
        "morph_post": {"new_documents": {"decision": "CPD-9999", "components": _components()}},
        "lemma_l1": {"new_documents": entry}}}), encoding="utf-8")
    assert LL.load_switches(checkout).layers("new_documents") == ("morph_post", "lemma_l1")
    bundle = shared_annotation.load()                                       # a group no review covered, without the operator's approval
    unapproved = bundle.read_instrument()
    del unapproved["approval"]["lemmas"]["groups"]["clitic_host"]["operator_approval"]
    monkeypatch.setattr(bundle, "read_instrument", lambda *_: json.loads(json.dumps(unapproved)))
    assert "clitic_host" in LL.LEMMA_L1.refused()
    assert LL.load_switches(checkout).layers("new_documents") == ("morph_post",)


def test_the_lemmas_go_in_beside_the_parser_lemma_and_into_a_release(tmp_path):
    assert LL.LEMMA_L1.refused() is None
    stock = Stock(tmp_path, documents=5, words=LEMMA_WORDS)
    tokens_before = restate.layer_rows_digest(stock.root, "s0", TOKEN_LAYERS)
    done = stock.backfill("s1", layers=WITH_LEMMAS, switches=ON_LEMMAS)
    assert done["failed"] == {} and done["token_parts_unchanged"]
    assert restate.rows_identical(tokens_before, restate.layer_rows_digest(stock.root, "s1", TOKEN_LAYERS))
    store = stock.store()
    spec = LI.spec_for_state(store, "s1")
    documents, _clusters, binding, _groups = R.binding_of(store, "s1")
    assert LI.layer_problems(store, spec, binding, documents, "lemma_l1") == []
    assert verify.verify_state(store, "s1", full=True)["ok"]
    from coprepan.csd import views

    bound = duckdb.connect()
    for statement in views.view_sql(store, "s1", allow_working_state=True):
        bound.execute(statement)
    said = bound.execute("select lemma, l1_lemma, l1_rule, count(*) from tokens where l1_state = 'CHANGED' group by all order by 1").fetchall()
    assert said == [("abarrot", "abarrotes", "TABLE", 5), ("cuentar nosotros", "contar", "CLITIC_HOST", 5)]
    assert bound.execute("select count(*), sum(n_rows) from lemma_l1_documents").fetchone() == (5, 10)
    assert stock.backfill("s2", layers=WITH_LEMMAS, switches=ON_LEMMAS)["written"] is False
    with store.writer("test"):
        release = R.freeze_release(store, spec, from_state="s1", release_id="r1", linguistic_switches=ON_LEMMAS,
                                   decision={"id": "test", "by": "test", "at": "2026-12-31T00:00:00Z"})
    assert "lemma_l1" in release["tables"]["tokens"]["layers"] and "lemma_l1_documents" in release["tables"]
    assert release["layers"]["lemma_l1"]["versions"] == ["lemma-l1/v1"]
    # the release switch off: the release takes morph_post and nothing of the lemmas
    without = LL.Switches(on={k: v for k, v in ON_LEMMAS.on.items() if k != ("lemma_l1", "release")})
    with store.writer("test"):
        other = R.freeze_release(store, spec, from_state="s1", release_id="r2", linguistic_switches=without,
                                 decision={"id": "test", "by": "test", "at": "2026-12-31T00:00:00Z"})
    assert _carries(other) and "lemma_l1_documents" not in other["tables"] and "lemma_l1" not in other["tables"]["tokens"]["layers"]


# --- words_by_form: the second, named word count, a column of documents -------------------------------------------------------------

ON_WORDS = LL.Switches(on={("words_by_form", use): "CPD-0094" for use in LL.USES})
WORDS_KEY = ("documents", "words_by_form")
#: beside WORDS (six words and a point): a curly quotation mark the parser calls a symbol, a sign in one token with its digit, a sign alone
FORM_WORDS = [*WORDS, ("“", "SYM", "“", {}), ("5%", "NUM", "5%", {}), ("%", "SYM", "%", {})]
TITLE_WORDS = [("Obras", "NOUN", "obra", {}), ("nuevas", "ADJ", "nuevo", {})]
DECIDED = {"id": "test", "by": "test", "at": "2026-12-31T00:00:00Z"}


def _words_column(store: Store, state: str, *, working: bool = True) -> dict:
    from coprepan.csd import views

    bound = duckdb.connect()
    for statement in views.view_sql(store, state, allow_working_state=working):
        bound.execute(statement)
    return dict(bound.execute("select document_id, words_by_form from documents").fetchall())


def _freeze_words(store_root: Path, state: str, name: str, switches):
    store = Store(store_root)
    with store.writer("test"):
        return R.freeze_release(store, LI.spec_for_state(store, state), from_state=state, release_id=name, decision=DECIDED,
                                linguistic_switches=switches)


def test_the_count_by_form_is_the_rule_of_the_bundle_over_the_body_tokens():
    bundle = shared_annotation.load()
    vectors = REPO / "contracts" / "crosscorpus-linguistic-annotation-v1" / "conformance" / "word_count.csv"
    with vectors.open(encoding="utf-8", newline="") as handle:
        cases = list(csv.DictReader(handle))
    units = [{"unit_id": "b", "text_type": "body"}, {"unit_id": "t", "text_type": "title"}]
    for case in cases:                                              # every reference answer, through the press's own function
        token = {"unit_id": "b", "form": case["form"], "upos": "PUNCT"}              # whatever the parser calls it
        assert shared_annotation.words_by_form([token], units) == (case["counts"] == "yes"), case
        assert shared_annotation.words_by_form([{**token, "unit_id": "t"}], units) == 0
    assert len(cases) > 40 and shared_annotation.words_by_form([], []) == 0
    with pytest.raises(ValueError, match="unit the document does not list"):
        shared_annotation.words_by_form([{"unit_id": "x", "form": "casa"}], units)
    rule, sha = shared_annotation.word_count_definition()
    assert rule == bundle.word_count.WORD_COUNT == observatory_export.WORDS_BY_FORM_RULE and sha == sha256_file(vectors)
    assert LL.WORDS_BY_FORM.refused() is None


def test_the_words_column_says_in_its_metadata_what_it_is():
    spec = P.load_spec(("words_by_form",))
    assert spec.table("documents").layer_columns("words_by_form") == ["words_by_form"]
    assert P.types_json(("words_by_form",))["documents"]["words_by_form"] == "int"
    layer = spec.layers["words_by_form"]
    assert layer.version == {"constant": "phs-word-count/v1"} and layer.pins == ("nlp_fingerprint", "extraction_payload_sha256")
    assert layer.inputs == ("token", "unit") and shared_annotation.word_count_definition()[1] in layer.metadata["validation"]["basis"]
    plain = P.load_spec()
    assert spec.without_layers(["words_by_form"]).raw["tables"] == plain.raw["tables"] and "words_by_form" not in P.types_json()["documents"]


def test_words_for_every_document_in_the_backfill_and_in_a_release_or_not_at_all(tmp_path, monkeypatch):
    stock = Stock(tmp_path, documents=5, words=FORM_WORDS, title=TITLE_WORDS)
    tokens_before = restate.layer_rows_digest(stock.root, "s0", TOKEN_LAYERS)
    with pytest.raises(LI.LinguisticRefused):                              # the committed configuration switches nothing on
        stock.backfill("s1", layers=["words_by_form"], switches=None)
    stock.backfill("s1", layers=["words_by_form"], switches=ON_WORDS, max_documents=3)          # a slice: incomplete
    partial = _freeze_words(stock.root, "s1", "r-partial", ON_WORDS)
    assert "words_by_form" not in partial["tables"]["documents"]["columns"]
    assert "3 document(s) have no words_by_form" in partial["readings"]["linguistic_layers"]["words_by_form"]["why"]
    store = stock.store()
    documents, clusters, binding, groups = R.binding_of(store, "s1")
    with pytest.raises(R.FreezeRefused, match="words_by_form"), store.writer("test"):      # nobody binds it incomplete
        R.freeze(store, LI.spec_for_state(store, "s1"), state_id="r-forced", kind="release", documents=documents, cluster_of=clusters,
                 binding=binding, groups=groups, previous="s1", readings={"release_decision": DECIDED})

    done = stock.backfill("s2", layers=["words_by_form"], switches=ON_WORDS, batch_documents=2)
    assert (done["documents_processed"], done["remaining"]["words_by_form"], done["failed"]) == (3, 0, {})
    assert done["token_parts_unchanged"] and restate.rows_identical(tokens_before, restate.layer_rows_digest(stock.root, "s2", TOKEN_LAYERS))
    assert stock.backfill("s3", layers=["words_by_form"], switches=ON_WORDS)["written"] is False
    expected = {**{d: 7 for d in stock.documents}, stock.empty: 0}          # six words and 5%; the title's words are not BODY
    assert _words_column(stock.store(), "s2") == expected
    assert verify.verify_state(stock.store(), "s2", full=True)["ok"]

    release = _freeze_words(stock.root, "s2", "r-on", ON_WORDS)
    assert _words_column(Store(stock.root), "r-on", working=False) == expected
    assert release["layers"]["words_by_form"]["versions"] == ["phs-word-count/v1"]
    assert "word_count.csv sha256:" in release["layers"]["words_by_form"]["validation"]["basis"]
    assert verify.verify_state(Store(stock.root), "r-on", full=True)["ok"]
    off = _freeze_words(stock.root, "s2", "r-off", None)
    assert "words_by_form" not in off["tables"]["documents"]["columns"] and "words_by_form" not in off["layers"]
    assert off["readings"]["linguistic_layers"]["words_by_form"]["included"] is False

    # a stored value the bound tokens do not give is found: no release takes it
    store = stock.store()
    documents, _clusters, binding, _groups = R.binding_of(store, "s2")
    monkeypatch.setattr(shared_annotation.load().word_count, "counts_as_word", lambda form: True)
    assert LI.layer_problems(store, LI.spec_for_state(store, "s2"), binding, documents, "words_by_form") \
        == ["5 document(s) computed on other rows than the bound ones"]


def test_with_the_words_switch_off_the_intake_is_byte_identical_and_on_it_agrees_with_the_backfill(delivered, tmp_path, monkeypatch):
    def state(store_root: Path, index: Path, switches):
        press_incremental.build_increment(runtime=delivered.workspace.root, ledger=delivered.ledger, store_root=store_root,
                                          index_path=index, state_id="s1", linguistic_switches=switches)
        store = Store(store_root)
        folder = store.release_dir("s1")
        return R.binding_of(store, "s1")[2], (folder / "CORPUS_SPEC.json").read_bytes(), (folder / "TYPES.json").read_bytes(), store.types()

    today = state(delivered.store, delivered.index, None)                           # the committed configuration
    with monkeypatch.context() as without:                                           # the code as it was: no such layer at all
        without.delitem(LL.LAYERS, "words_by_form")
        assert state(tmp_path / "other", tmp_path / "other.sqlite", LL.Switches()) == today

    binding = state(tmp_path / "on", tmp_path / "on.sqlite", ON_WORDS)[0]
    store = Store(tmp_path / "on")
    by_intake = {k: pid for k, pid in binding.items() if k[:2] == WORDS_KEY}
    documents = R.binding_of(store, "s1")[0]
    assert {k for _t, _l, k in by_intake} == set(documents) and verify.verify_state(store, "s1", full=True)["ok"]
    from coprepan.csd import views

    bound = duckdb.connect()
    for statement in views.view_sql(store, "s1", allow_working_state=True):
        bound.execute(statement)
    got = bound.execute(r"""select d.words_by_form, count(*) filter (u.text_type = 'body' and regexp_matches(t.form, '[\p{L}\p{N}]'))
        from documents d join tokens t using (document_id) join units u on u.document_id = t.document_id and u.unit_id = t.unit_id
        group by d.document_id, d.words_by_form""").fetchall()
    assert got and all(stated == counted > 0 for stated, counted in got)
    LI.remove(store_root=tmp_path / "on", index_path=tmp_path / "on.sqlite", state_id="s2", layers=["words_by_form"], decision="CPD-0094")
    done = LI.backfill(store_root=tmp_path / "on", index_path=tmp_path / "on.sqlite", state_id="s3", layers=["words_by_form"],
                       workdir=tmp_path / "work", switches=ON_WORDS)
    assert (done["documents_processed"], done["parts_new"], done["failed"]) == (len(documents), 0, {})
    assert {k: pid for k, pid in R.binding_of(Store(tmp_path / "on"), "s3")[2].items() if k[:2] == WORDS_KEY} == by_intake


def test_a_document_taken_in_again_never_keeps_a_words_part_on_its_old_documents_row(delivered):
    """The column anchors on the documents base part and states no input: a new documents row with the same tokens drops it, and a
    reused document without it leaves a release without the column."""
    _increment(delivered, "s1", ON_WORDS)
    before = {k: pid for k, pid in R.binding_of(Store(delivered.store), "s1")[2].items() if k[:2] == WORDS_KEY}
    fetch = delivered.ids["plain_e"]
    row = [line for line in delivered.ledger.read_text(encoding="utf-8").splitlines() if fetch in line and "DONE_ANNOTATED" in line][-1]
    with open(delivered.ledger, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(row + "\n")
    original = P.document_input

    def restated(found, outlet):
        doc = original(found, outlet)
        doc.tables["documents"]["document"][0]["language"] = "es-CO"                  # the documents row changes, no token does
        return doc

    delivered.monkeypatch.setattr(P, "document_input", restated)
    _increment(delivered, "s2", OFF)
    store = Store(delivered.store)
    binding, old = R.binding_of(store, "s2")[2], R.binding_of(store, "s1")[2]
    retaken = {k for t, l, k in binding if (t, l) == ("documents", "document") and old[(t, l, k)] != binding[(t, l, k)]}
    assert len(retaken) == 1 and all(binding[key] == old[key] for key in old if key[0] == "tokens")
    assert {k: pid for k, pid in binding.items() if k[:2] == WORDS_KEY} == {k: pid for k, pid in before.items() if k[2] not in retaken}
    assert verify.verify_state(store, "s2", full=True)["ok"]
    release = _freeze_words(delivered.store, "s2", "r1", ON_WORDS)
    assert "words_by_form" not in release["layers"]
    assert "1 document(s) have no words_by_form" in release["readings"]["linguistic_layers"]["words_by_form"]["why"]
