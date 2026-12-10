"""Typed written text in ``crosscorpus-analysis/v1`` (amendments A1–A6) and its export (CPD-0047).

The text types, their surfaces, ``crosscorpus-token-denominator/v2``, text populations and the
sentence neighbours are defined by ``crosscorpus-release/v1`` draft revision 3 §8.1; the analysis
contract refers to it. One synthetic press page goes through the real extractor, CO.PRE.PAN's
``text-types/2`` and the adapter into a **typed** bundle; the annotation is written by hand. What
passes here is the mapping and the checks — nothing linguistic, and no instrument was run.

Two counts are kept apart on purpose: ``tokens_words`` and ``text_type_tokens`` are **parser** word
tokens (``token_kind = word``, the denominator's word rule); ``text_types.words`` counts *letter
words* (the CORE gate's definition) and stays an internal measure. A numeral is a parser word and
no letter word, so the two differ on the caption below.
"""

from __future__ import annotations

import copy
import hashlib
import json

import pytest

from coprepan import analysis_contract as A
from coprepan import analysis_export as X
from coprepan import extraction, identity, text_types
from coprepan import release_contract as R
from support_crosscorpus import S1, S2, S3, TITLE, anchored, broken, parse, press_inputs
from support_release import TYPED

PAGE = """<!doctype html><html lang="es"><head><title>El puerto crece | Diario Ejemplo</title></head><body><article>
<h1>El puerto crece</h1>
<p>El puerto creció un doce por ciento. La carga ha aumentado.</p>
<h2>Las obras</h2>
<figure><figcaption>La grúa nueva del puerto en 2026</figcaption></figure>
<p>Los vecinos esperan obras.</p>
<nav><a href="/x">Más noticias de economía y del puerto</a></nav>
</article></body></html>""".encode("utf-8")
HEADING = parse("""
Las|el|DET|2|det|Definite=Def,Gender=Fem,Number=Plur,PronType=Art
obras|obra|NOUN|0|ROOT|Gender=Fem,Number=Plur
""")
CAPTION = parse("""
La|el|DET|2|det|Definite=Def,Gender=Fem,Number=Sing,PronType=Art
grúa|grúa|NOUN|0|ROOT|Gender=Fem,Number=Sing
nueva|nuevo|ADJ|2|amod|Gender=Fem,Number=Sing
del|del|ADP|5|case|
puerto|puerto|NOUN|2|nmod|Gender=Masc,Number=Sing
en|en|ADP|7|case|
2026|2026|NUM|2|nmod|NumType=Card
""")
BY_TEXT = {"El puerto crece": [TITLE], "El puerto creció un doce por ciento. La carga ha aumentado.": [S1, S2],
           "Las obras": [HEADING], "La grúa nueva del puerto en 2026": [CAPTION], "Los vecinos esperan obras.": [S3]}


def inputs(with_caption: bool = True) -> dict:
    base = press_inputs()
    record = extraction.extract(PAGE, body_sha256=hashlib.sha256(PAGE).hexdigest(), content_type="text/html").record
    document = identity.document_id("uy_diario_ejemplo", "https://www.diario-ejemplo.test/economia/obras")
    texts = {text: sentences for text, sentences in BY_TEXT.items() if with_caption or text != "La grúa nueva del puerto en 2026"}
    annotation = {block["index"]: anchored(block["text"], texts[block["text"]]) for block in record["blocks"] if block["text"] in texts}
    return {"release": base["release"], "outlets": base["outlets"][:1],
            "documents": [{"outlet_id": "uy_diario_ejemplo", "document_id": document, "record": record, "annotation": annotation,
                           "document_version_id": identity.document_version_id(document, record["extracted_text_sha256"])}]}


@pytest.fixture(scope="module")
def typed():
    return X.export_bundle(**inputs(), typed=True)


def rows(bundle, name):
    return bundle["tables"][name]


def test_a_typed_bundle_puts_every_typed_unit_on_its_surface_and_annotates_it(typed):
    assert A.validate(typed) == []
    release = typed["release"]
    assert release["token_denominator"] == "crosscorpus-token-denominator/v2" and release["anchors"]["text_types"] == list(R.TEXT_TYPES)
    units = [(u["unit_kind"], u["text_type"], u["surface"], u["scope_status"], u["tokens_words"], u["tokens_counted"]) for u in rows(typed, "units")]
    assert units == [("title", "title", "title", "in_scope", 3, 0), ("paragraph", "body", "primary", "in_scope", 11, 11),
                     ("heading", "subheading", "secondary", "in_scope", 2, 0), ("caption", "caption", "secondary", "in_scope", 7, 0),
                     ("paragraph", "body", "primary", "in_scope", 4, 4),
                     ("unstructured_text", None, "auxiliary", "out_of_scope", 0, 0)]
    document = rows(typed, "documents")[0]
    assert document["text_type_tokens"] == {"title": 3, "subtitle": 0, "subheading": 2, "body": 15, "caption": 7}
    assert document["tokens_counted"] == document["text_type_tokens"]["body"] == 15    # v2: the running text alone


def test_neighbours_never_leave_a_title_or_secondary_unit_and_run_across_on_primary(typed):
    surface_of = {u["unit_id"]: u["surface"] for u in rows(typed, "units")}
    chain = [(surface_of[s["unit_id"]], s["previous_sentence_id"] is None, s["next_sentence_id"] is None) for s in rows(typed, "sentences")]
    assert chain == [("title", True, True), ("primary", True, False), ("primary", False, False), ("secondary", True, True),
                     ("secondary", True, True), ("primary", False, True)]
    body = [s for s in rows(typed, "sentences") if s["surface"] == "primary"]
    assert body[1]["next_sentence_id"] == body[2]["sentence_id"]      # across the subheading and the caption, which are skipped
    assert A.sentence_context(typed, body[0]["sentence_id"])["previous"] is None   # the title is never "the sentence before"


def test_the_same_page_untyped_keeps_v1_and_counts_the_heading_as_running_text():
    untyped = X.export_bundle(**inputs(with_caption=False))
    assert A.validate(untyped) == [] and untyped["release"]["token_denominator"] == "crosscorpus-token-denominator/v1"
    assert "text_types" not in untyped["release"]["anchors"] and "text_type_tokens" not in rows(untyped, "documents")[0]
    assert rows(untyped, "documents")[0]["tokens_counted"] == 17          # v1: body and heading
    assert {u["text_type_state"] for u in rows(untyped, "units")} == {"not_applicable"}
    with pytest.raises(X.ExportRefused, match="auxiliary block is not annotated"):   # untyped, the caption stays auxiliary
        X.export_bundle(**inputs())


def test_parser_word_tokens_are_not_letter_words_and_are_never_taken_from_text_types_words(typed, monkeypatch):
    """`tokens_words` / `text_type_tokens` follow the denominator's word rule; `text_types.words` counts letter words."""
    record = inputs()["documents"][0]["record"]
    letter_words = text_types.words(text_types.units(record)["units"], ["caption"])
    caption = next(u for u in rows(typed, "units") if u["text_type"] == "caption")
    assert (letter_words, caption["tokens_words"]) == (6, 7)               # "2026" is a parser word and no letter word

    def refuse(*_arguments, **_keywords):
        raise AssertionError("text_types.words is an internal measure and is not a count of the contract")
    monkeypatch.setattr(text_types, "words", refuse)
    assert X.export_bundle(**inputs(), typed=True) == typed               # the export never calls it


def _module_caption_paragraph(given):
    record = copy.deepcopy(given["documents"][0]["record"])
    caption = next(block for block in record["blocks"] if block["kind"] == "caption")
    assert caption["role"] == "non_body"
    caption.update(kind="paragraph", selection={"rule": "body-select/1", "decision": "excluded", "reason": "module_caption"})
    given["documents"][0]["record"] = record
    return caption["index"]


def test_a_module_caption_of_another_kind_is_left_out_of_the_typed_bundle_and_the_document_stays(typed):
    """typed-projection/2 (CPD-0060): §8.1.2 fixes the type by the unit kind; a `module_caption` paragraph has no caption kind, so
    it is not a caption unit -- it stays what it is, a non-body block on the auxiliary surface, its annotation unused. The
    document and its BODY are exported unchanged."""
    given = inputs()
    index = _module_caption_paragraph(given)
    version = given["documents"][0]["document_version_id"]
    units, left_out = X.typed_projection(version, given["documents"][0]["record"])
    assert left_out == {index: "module_caption_of_another_kind"} and index not in units
    bundle = X.export_bundle(**given, typed=True)
    assert A.validate(bundle) == []
    unit = next(u for u in rows(bundle, "units") if u["order_index"] == index)
    assert (unit["unit_kind"], unit["surface"], unit["text_type"], unit["tokens_words"]) == ("paragraph", "auxiliary", None, 0)
    assert not [s for s in rows(bundle, "sentences") if s["unit_id"] == unit["unit_id"]]
    document, before = rows(bundle, "documents")[0], rows(typed, "documents")[0]
    assert document["text_type_tokens"] == {**before["text_type_tokens"], "caption": 0}
    assert document["tokens_counted"] == before["tokens_counted"] == 15


def test_a_body_block_of_kind_caption_is_still_refused_and_a_caller_can_ask_why():
    given = inputs()
    record = copy.deepcopy(given["documents"][0]["record"])
    version = given["documents"][0]["document_version_id"]
    assert X.typed_refusal(version, record) is None
    body = next(block for block in record["blocks"] if block["role"] == "body" and block["kind"] == "paragraph")
    body["kind"] = "caption"
    assert "has no unit kind of that type" in X.typed_refusal(version, record)
    given["documents"][0]["record"] = record
    with pytest.raises(X.ExportRefused, match="has no unit kind of that type"):
        X.export_bundle(**given, typed=True)


def _unit(bundle, text_type):
    return next(u for u in bundle["tables"]["units"] if u["text_type"] == text_type)


@pytest.mark.parametrize("change, expected", [
    (lambda b: _unit(b, "subheading").update(surface="primary"), "TEXT_TYPE_INCONSISTENT"),
    (lambda b: _unit(b, "subheading").update(text_type="body"), "TEXT_TYPE_INCONSISTENT"),
    (lambda b: _unit(b, "caption").update(scope_status="out_of_scope", scope_reason="non_body_block", scope_reason_state="known"),
     "text_type_tokens is"),
    (lambda b: b["tables"]["documents"][0]["text_type_tokens"].update(caption=6), "text_type_tokens is"),
    (lambda b: b["tables"]["units"][-1].update(text_type="body", text_type_state="known"), "TEXT_TYPE_INCONSISTENT"),
    (lambda b: b["tables"]["units"][-1].update(scope_status="in_scope", scope_reason=None, scope_reason_state="not_applicable"),
     "TEXT_TYPE_INCONSISTENT"),
    (lambda b: _unit(b, "title").update(order_index=9), "UNIT_ORDER_INVALID"),
    (lambda b: b["release"].update(token_denominator="crosscorpus-token-denominator/v1"), "counts under crosscorpus-token-denominator/v2"),
    (lambda b: b["release"]["anchors"].update(text_types=["body", "title"]), "canonical order"),
    (lambda b: b["tables"]["units"][1].update(tokens_words=10), "tokens_words is 10"),
])
def test_the_validator_refuses_what_release_8_1_does_not_allow(typed, change, expected):
    assert any(expected in objection for objection in broken(typed, change)), broken(typed, change)


def test_a_title_sentence_as_the_neighbour_of_the_body_is_refused(typed):
    def link(bundle):
        sentences = bundle["tables"]["sentences"]
        sentences[0].update(next_sentence_id=sentences[1]["sentence_id"], next_sentence_id_state="known")
        sentences[1].update(previous_sentence_id=sentences[0]["sentence_id"], previous_sentence_id_state="known")
    assert any("neighbours do not follow release §8.1.6" in objection for objection in broken(typed, link))


def test_secondary_and_text_types_exist_in_a_typed_written_bundle_only(typed):
    untyped = X.export_bundle(**inputs(with_caption=False))
    assert any("TEXT_TYPE_INCONSISTENT" in o for o in broken(untyped, lambda b: b["tables"]["units"][2].update(surface="secondary")))
    assert any("counts under crosscorpus-token-denominator/v1" in o
               for o in broken(untyped, lambda b: b["release"].update(token_denominator="crosscorpus-token-denominator/v2")))
    assert any("no text type" in o for o in broken(untyped, lambda b: b["tables"]["units"][0].update(text_type="title", text_type_state="known")))


def test_a_bundle_written_before_the_amendment_stays_valid():
    """What is not changed (amendment): an untyped bundle without the new unit fields is valid as it is."""
    untyped = X.export_bundle(**inputs(with_caption=False))

    def strip(bundle):
        for unit in bundle["tables"]["units"]:
            for name in ("tokens_words", "text_type", "text_type_state"):
                del unit[name]
    assert broken(untyped, strip) == []


def test_the_analysis_validator_uses_the_typed_document_function_of_the_release_contract(typed):
    """A6.5: the same verdicts, counts and neighbours as `typed_documents` — the validator calls the
    function that passes those vectors; the table it reads is the release contract's."""
    assert A.TEXT_TYPES is R.TEXT_TYPES and A.TOKEN_DENOMINATORS == R.TOKEN_DENOMINATORS
    assert len(TYPED) == 23
    document = rows(typed, "documents")[0]
    units = rows(typed, "units")
    within = {}
    for sentence in rows(typed, "sentences"):
        within[sentence["sentence_id"]] = sum(1 for other in rows(typed, "sentences")
                                               if other["unit_id"] == sentence["unit_id"] and other["order_index"] < sentence["order_index"])
    outcome = R.typed_document("written", typed["release"]["token_denominator"], typed["release"]["anchors"]["text_types"],
                               [{key: u[key] for key in ("unit_id", "unit_kind", "surface", "text_type", "scope_status", "order_index",
                                                         "tokens_words")} for u in units],
                               [{"sentence_id": s["sentence_id"], "unit_id": s["unit_id"], "order_index": within[s["sentence_id"]]}
                                for s in rows(typed, "sentences")])
    assert outcome.codes == [] and outcome.result["text_type_tokens"] == document["text_type_tokens"]
    assert outcome.result["tokens_counted"] == document["tokens_counted"]
    assert outcome.result["annotated_words"] == sum(u["tokens_words"] for u in units)
    assert {s["sentence_id"]: [s["previous_sentence_id"], s["next_sentence_id"]] for s in rows(typed, "sentences")} == outcome.result["neighbours"]
    json.dumps(typed)   # a bundle is plain JSON
