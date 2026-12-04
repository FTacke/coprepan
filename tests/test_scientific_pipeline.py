"""The scientific processing path (CPD-0048 to CPD-0050): ``text-normalization/1``, CO.RA.PAN's NLP instrument over the typed
stock, the export of a normalised typed bundle, ``content-quality/5`` and the scientific deferrals.

Synthetic pages only; no network, no storage root. One test loads the real models when they are installed (the instrument is
shared with the CO.RA.PAN environment and is not installed by this repository); it is skipped otherwise.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import unicodedata

import pytest

from coprepan import analysis_contract as A
from coprepan import analysis_export as X
from coprepan import content_quality as Q
from coprepan import extraction, identity, nlp_annotation as NLP, source_monitor, text_normalization as N, text_types
from test_crosscorpus_text_types import PAGE, inputs

# --- text-normalization/1 ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["Texto sin cambios, «comillas», 10.000 €… —dice—. ¿Qué? ¡Ya!", "Mañana a las 9.30 h, 1º y ½."])
def test_published_wording_and_punctuation_are_never_changed(text):
    result = N.normalize(text)
    assert result.text == text and result.edits == () and not any(result.counts.values())


def test_each_technical_operation_is_applied_counted_and_mapped_back():
    source = "  El puerto&amp;quot; cre­ció​  un 12 %\u0007 y café. "
    result = N.normalize(source)
    assert result.text == "El puerto&quot; creció un 12 % y café."
    assert result.counts == {"entity_residue": 1, "invisible_removed": 2, "control_removed": 1, "space_mapped": 2,
                             "whitespace_collapsed": 4, "nfc": 1}
    assert unicodedata.is_normalized("NFC", result.text)
    for start, end in ((0, 2), (3, 9), (len(result.text) - 5, len(result.text))):
        assert N.normalize(source[slice(*result.source_span(start, end))]).text == result.text[start:end]


def test_normalisation_is_idempotent_and_keeps_what_it_cannot_repair():
    once = N.normalize("a  &nope; b &#0; c &#x41; � d")
    assert once.text == "a &nope; b &#0; c A � d" and once.replacement_characters == 1
    assert N.normalize(once.text).text == once.text and N.normalize(once.text).edits == ()


def test_every_normalised_offset_maps_into_the_source():
    source = "  Hola​ mundo&#x21;  "
    result = N.normalize(source)
    assert result.text == "Hola mundo!"
    positions = [result.to_source(i) for i in range(len(result.text) + 1)]
    # the end of the text maps to the end of what was removed behind it (the trailing spaces)
    assert positions == sorted(positions) and positions[0] == 2 and positions[-1] == len(source)
    with pytest.raises(ValueError):
        result.to_source(len(result.text) + 1)


# --- the NLP instrument ---------------------------------------------------------------------------------------------


def test_the_instrument_is_corapans_canonical_layer3_and_refuses_drift(monkeypatch):
    identity_ = NLP.instrument_identity()
    assert (identity_["parser"]["model"], identity_["parser"]["model_version"]) == ("es_dep_news_trf", "3.8.0")
    assert identity_["ner"] == {"model": "es_core_news_lg", "model_version": "3.8.0", "role": "NER_SUBLAYER_ONLY", "fields": ["ent_type", "ent_iob"]}
    assert identity_["runtime_pins"]["spacy"] == "3.8.15" and identity_["runtime_pins"]["torch"] == "2.13.0"
    assert identity_["corapan_reference"]["annotator_version"] == "corapan-spacy-annotator/v2"
    monkeypatch.setattr(NLP, "installed_versions", lambda: {**NLP.RUNTIME_PINS, "spacy": "3.8.16"})
    with pytest.raises(NLP.InstrumentDrift, match="spacy pinned 3.8.15, found 3.8.16"):
        NLP.verify_instrument()
    monkeypatch.setattr(NLP, "installed_versions", lambda: {**NLP.RUNTIME_PINS, "es_dep_news_trf": None})
    with pytest.raises(NLP.InstrumentDrift):
        NLP.verify_instrument()


def _record():
    return extraction.extract(PAGE, body_sha256=hashlib.sha256(PAGE).hexdigest(), content_type="text/html").record


def test_only_typed_units_are_prepared_for_nlp_and_auxiliary_material_never_is():
    record = _record()
    prepared = NLP.prepare(record)
    assert [u["text_type"] for u in prepared["units"]] == ["title", "body", "subheading", "caption", "body"]
    typed_blocks = {u["block_index"] for u in prepared["units"]}
    assert prepared["auxiliary"] and all(a["block_index"] not in typed_blocks for a in prepared["auxiliary"])
    assert all(u["normalization"]["version"] == N.VERSION for u in prepared["units"])


class _StubAnnotator:
    """Stands in for the models: one sentence per unit, whitespace tokens, a word or PUNCT by the token's first character."""

    threads, batch_size = 1, 1

    def annotate(self, texts):
        out = []
        for text in texts:
            tokens, cursor = [], 0
            for form in text.split(" "):
                start = text.index(form, cursor)
                cursor = start + len(form)
                tokens.append({"form": form, "lemma": form.lower(), "upos": "PUNCT" if not form[0].isalnum() else "NOUN", "xpos": "X",
                               "morph": {}, "deprel": "dep", "head": 0 if tokens else None, "char_start": start, "char_end": cursor,
                               "ent_type": "", "ent_iob": "O"})
            out.append([tokens] if text else [])
        return out


def test_parser_words_are_the_contract_count_and_are_kept_apart_from_letter_words():
    record = _record()
    payload = NLP.annotate_record(record, _StubAnnotator())["payload"]
    by_type = payload["parser_words_by_text_type"]
    assert set(by_type) == set(text_types.TEXT_TYPES) and by_type["body"] > 0
    caption = next(u for u in payload["units"] if u["text_type"] == "caption")
    letter = next(u for u in text_types.units(record)["units"] if u["text_type"] == "caption")["words"]
    assert caption["parser_words"] == 7 and letter == 6       # "2026" is a parser word, not a letter word


def _normalised_inputs(supplied_text: str | None = None):
    base = inputs()
    document = base["documents"][0]
    payload = NLP.annotate_record(document["record"], _StubAnnotator())["payload"]
    sentences, texts = NLP.export_annotation(payload)
    if supplied_text is not None:
        texts[next(iter(texts))] = supplied_text
    base["documents"] = [{**document, "annotation": sentences, "unit_texts": texts, "normalized": True}]
    return base


def test_a_normalised_typed_bundle_validates_with_body_alone_in_the_default_denominator():
    bundle = X.export_bundle(**_normalised_inputs(), typed=True)
    assert A.validate(bundle) == []
    document = bundle["tables"]["documents"][0]
    assert document["tokens_counted"] == document["text_type_tokens"]["body"]
    assert bundle["release"]["anchors"]["normalization"] == N.VERSION
    chains = {}
    for sentence in bundle["tables"]["sentences"]:
        chains.setdefault(sentence["surface"], []).append(sentence)
    assert all(s["previous_sentence_id"] is None and s["next_sentence_id"] is None for s in chains["secondary"])


def test_a_supplied_unit_text_that_is_not_the_normalisation_is_refused():
    with pytest.raises(X.ExportRefused, match="not text-normalization/1"):
        X.export_bundle(**_normalised_inputs("Otro texto"), typed=True)


def test_one_bundle_never_mixes_normalised_and_unnormalised_documents():
    base = _normalised_inputs()
    other = copy.deepcopy(inputs()["documents"][0])
    other["document_id"] = identity.document_id("uy_diario_ejemplo", "https://www.diario-ejemplo.test/economia/otra")
    other["document_version_id"] = identity.document_version_id(other["document_id"], other["record"]["extracted_text_sha256"])
    base["documents"].append(other)
    with pytest.raises(X.ExportRefused, match="mixes"):
        X.export_bundle(**base, typed=True)


@pytest.mark.skipif(importlib.util.find_spec("es_dep_news_trf") is None or importlib.util.find_spec("es_core_news_lg") is None,
                    reason="the shared NLP instrument is not installed in this environment")
def test_the_real_instrument_annotates_units_within_their_own_boundaries():
    annotator = NLP.Annotator(threads=2)
    texts = ["El puerto creció un doce por ciento. La carga ha aumentado.", "La grúa nueva del puerto en 2026", ""]
    first = annotator.annotate(texts)
    assert first == annotator.annotate(texts)                             # deterministic in one process
    assert len(first[0]) == 2 and len(first[1]) == 1 and first[2] == []    # segmentation inside a unit, nothing for an empty one
    for text, sentences in zip(texts, first):
        for sentence in sentences:
            roots = [t for t in sentence if t["head"] is None]
            assert len(roots) == 1 and all(t["head"] is None or 0 <= t["head"] < len(sentence) for t in sentence)
            assert all(text[t["char_start"]:t["char_end"]] == t["form"] and t["form"].strip() == t["form"] for t in sentence)
    assert {t["upos"] for t in first[0][0]} >= {"NOUN", "VERB", "PUNCT"}


# --- content-quality/5 ----------------------------------------------------------------------------------------------

PROSE = (
    "El concejo municipal aprobó ayer el presupuesto para el próximo año después de una sesión que se prolongó hasta la "
    "madrugada. Los representantes de los barrios del norte presentaron sus propuestas sobre la reparación de calles y la "
    "iluminación de las plazas. La alcaldesa defendió el aumento del gasto social y recordó que la inflación golpeó con fuerza "
    "a las familias durante el invierno. Varios vecinos se quejaron porque la escuela nueva todavía no tiene fecha de apertura, "
    "aunque las obras comenzaron hace dos años. El secretario de hacienda explicó que una parte de los fondos llegará desde el "
    "gobierno nacional cuando se firme el convenio con el ministerio. La oposición votó en contra y anunció que pedirá una "
    "auditoría de los contratos de recolección de residuos firmados en marzo. En el mercado central, los comerciantes celebraron "
    "la rebaja de las tasas, mientras los taxistas reclamaron más paradas en la avenida principal. Según el calendario oficial, "
    "la primera revisión del gasto se hará en abril, con una audiencia pública abierta a toda la ciudadanía en el teatro.")


def _page(ld: str = "", visible: str = "", outside: str = "") -> str:
    """``visible``: inside the article; ``outside``: a page element after it (where a wall overlay sits, outside the BODY)."""
    return (f"<html><head>{ld}</head><body><article><h1>Presupuesto</h1><p>{PROSE}</p>{visible}</article>{outside}</body></html>")


def _ld(node: str) -> str:
    return f'<script type="application/ld+json">{node}</script>'


def _decide(html: str, url: str = "https://diario.test/politica/presupuesto"):
    record = extraction.extract(html.encode("utf-8"), body_sha256=hashlib.sha256(html.encode("utf-8")).hexdigest(),
                                content_type="text/html").record
    f = Q.features(record, http_status=200, html=html)
    return (Q.assess(f, url=url, ruleset=Q.RULESET_4)["decision"],
            Q.assess(f, url=url, ruleset=Q.RULESET_5, access=Q.access_features(html, record)))


def test_a_free_complete_article_stays_core_and_a_subscription_advert_restricts_nothing():
    for html in (_page(), _page(visible="<p>Suscríbete a nuestro boletín y hazte socio del diario.</p>"),
                 _page(_ld('{"@type": "NewsArticle", "isAccessibleForFree": true}'))):
        four, five = _decide(html)
        assert (four, five["decision"]) == ("ACCEPT", "ACCEPT"), five


def test_markup_alone_is_no_proof_of_a_paywall_but_gives_no_positive_core():
    four, five = _decide(_page(_ld('{"@type": "NewsArticle", "isAccessibleForFree": "False"}')))
    assert (four, five["decision"], five["unsure"]) == ("ACCEPT", "UNSURE", ["access_unclear"])


def test_a_declared_paid_article_that_shows_its_wall_is_a_teaser():
    html = _page(_ld('{"@type": "NewsArticle", "isAccessibleForFree": false}'),
                 outside='<div class="muro">Para seguir leyendo, suscríbete.</div>')
    four, five = _decide(html)
    assert (four, five["decision"]) == ("ACCEPT", "REJECT") and "paid_teaser" in five["reasons"]
    parts = _page(_ld('{"@type": "NewsArticle", "isAccessibleForFree": false, "hasPart": {"@type": "WebPageElement", '
                      '"isAccessibleForFree": false, "cssSelector": ".premium"}}'))
    assert _decide(parts)[1]["decision"] == "UNSURE"         # hasPart paywall markup is a declaration, not a shown wall
    chrome = _page(outside='<nav><a href="/premium">Contenido Premium</a> <a>Suscríbete para leer los comentarios</a></nav>')
    assert _decide(chrome)[1]["decision"] == "ACCEPT"        # a menu label and a comments prompt restrict nothing


def test_a_wall_prompt_without_any_declaration_is_unsure():
    four, five = _decide(_page(visible="<p>Este contenido es exclusivo para suscriptores.</p>"))
    assert five["decision"] in ("UNSURE", "REJECT") and "access_unclear" in five["unsure"]


def test_galleries_and_index_pages_by_their_own_declared_type_are_not_core():
    assert "gallery_page" in _decide(_page(_ld('{"@type": "ImageGallery"}')))[1]["reasons"]
    assert "index_page" in _decide(_page(_ld('{"@type": "CollectionPage"}')))[1]["reasons"]
    article_with_list = _page(_ld('[{"@type": "NewsArticle"}, {"@type": "ItemList"}]'))
    assert _decide(article_with_list)[1]["decision"] == "ACCEPT"
    assert "gallery_page" in _decide(_page(), url="https://diario.test/fotogalerias/carnaval-2026")[1]["reasons"]


def test_content_quality_4_is_unchanged_by_the_new_rule_set():
    html = _page(_ld('{"@type": "NewsArticle", "isAccessibleForFree": false}'), outside="<div>Para seguir leyendo, suscríbete.</div>")
    four, five = _decide(html)
    # /4 sees no wall inside the BODY and accepts, as it did in the qualification; /5 rejects the teaser
    assert (four, five["decision"]) == ("ACCEPT", "REJECT") and Q.PREFERRED == Q.RULESET_4
    inside = _page(visible="<p>Para seguir leyendo, suscríbete.</p>")
    assert _decide(inside)[0] == "REJECT"    # a wall inside the BODY was already /4's paywall_text


# --- reading an intake after the holdout's protection start -------------------------------------------------------------


def test_a_protected_intake_is_read_only_by_explicit_allow_list_and_a_listed_holdout_run_never():
    import sys
    from datetime import datetime, timezone
    from pathlib import Path
    from coprepan.validation_holdout import HoldoutRuns

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from scientific_pipeline import readable

    register = HoldoutRuns({"acq1-20261128T171316359582Z-52bb5dcb0ce4"})
    register.protected_from = datetime(2026, 11, 28, 11, tzinfo=timezone.utc)
    listed, canary, old = "acq1-20261128T171316359582Z-52bb5dcb0ce4", "acq1-20261204T150000000000Z-aaaaaaaaaaaa", "acq1-20261110T090000000000Z-bbbbbbbbbbbb"
    assert readable(old, register) and not readable(canary, register)
    assert readable(canary, register, frozenset({canary}))
    assert not readable(listed, register, frozenset({listed}))   # a listed holdout run is never read, whatever the allow-list


# --- scientific deferrals ---------------------------------------------------------------------------------------------


def test_the_deferred_outlets_are_held_from_a_release_and_only_they():
    register = source_monitor.holds()
    held = {h["outlet_id"] for h in register if h.get("kind") == "scientific_deferral"}
    assert held == {"co_el_nuevo_siglo", "cr_la_nacion"}
    assert source_monitor.is_held("cr_la_nacion", "2026-11-28T10:00:00Z", register)["decision"] == "CPD-0048"
    assert source_monitor.is_held("uy_el_observador", "2026-11-28T10:00:00Z", register) is None
