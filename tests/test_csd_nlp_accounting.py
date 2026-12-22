"""The NLP totals of the CSD documents row and the rows of tokens / sentences (cross-corpus audit SCIENCE-12, closure 2026-12-22).

``documents.nlp_tokens`` / ``nlp_sentences`` / ``nlp_parser_words_by_text_type`` are totals of the annotation artifact: every annotated
unit. The typed projection leaves out a module caption of another block kind (``auxiliary``: no tokens, no sentences), so in coprepan-
csd-2026-12-17.001 395 documents show 19,259 tokens and 1,482 sentences more than their rows. The identity this module pins:

    nlp_tokens = token rows + tokens of the left-out units;  nlp_sentences = sentence rows + sentences of the left-out units

It holds for the annotation (:func:`press.nlp_accounting_problems`, checked when a document is built) and, on words, for a sealed
state (:data:`press.NLP_ACCOUNTING_SQL`). Everything is synthetic and in memory; no store and no release is read.
"""

from __future__ import annotations

import json

import pytest

from coprepan.csd import press as P


def _tok(form, upos="NOUN"):
    return {"form": form, "upos": upos}


def _annotation(typed_units, left_units):
    """Units as the NLP layer writes them: block_index, sentences (lists of tokens), parser_words (non-PUNCT tokens)."""
    units = []
    for block_index, sentences in {**typed_units, **left_units}.items():
        units.append({"block_index": block_index, "sentences": sentences,
                      "parser_words": sum(1 for s in sentences for t in s if t["upos"] != "PUNCT")})
    return {"units": units, "tokens": sum(len(s) for u in units for s in u["sentences"]),
            "sentences": sum(len(u["sentences"]) for u in units)}


TYPED = {0: [[_tok("El"), _tok("puerto"), _tok(".", "PUNCT")]], 1: [[_tok("Titulo")], [_tok("Dos"), _tok("frases"), _tok(".", "PUNCT")]]}
LEFT = {2: [[_tok("Foto"), _tok("de"), _tok("archivo"), _tok(".", "PUNCT")], [_tok("Reuters"), _tok(".", "PUNCT")]]}


def test_left_out_counts_follow_the_annotation():
    ann = _annotation(TYPED, LEFT)
    assert P.nlp_left_out(ann, {2: "module_caption_of_another_kind"}) == {"units": 1, "sentences": 2, "tokens": 6, "words": 4}
    assert P.nlp_left_out(ann, {}) == {"units": 0, "sentences": 0, "tokens": 0, "words": 0}


def test_identity_holds_for_the_projection_rows():
    ann = _annotation(TYPED, LEFT)
    left_out = {2: "module_caption_of_another_kind"}
    token_rows = sum(len(s) for sentences in TYPED.values() for s in sentences)
    sentence_rows = sum(len(sentences) for sentences in TYPED.values())
    assert (ann["tokens"], ann["sentences"]) == (token_rows + 6, sentence_rows + 2)
    assert P.nlp_accounting_problems(ann, left_out, token_rows, sentence_rows) == []


def test_a_row_that_goes_missing_or_appears_is_an_error_not_a_different_count():
    ann = _annotation(TYPED, LEFT)
    left_out = {2: "module_caption_of_another_kind"}
    token_rows = sum(len(s) for sentences in TYPED.values() for s in sentences)
    sentence_rows = sum(len(sentences) for sentences in TYPED.values())
    assert any("nlp_tokens" in p for p in P.nlp_accounting_problems(ann, left_out, token_rows - 1, sentence_rows))
    assert any("nlp_sentences" in p for p in P.nlp_accounting_problems(ann, left_out, token_rows, sentence_rows + 1))
    # a unit that is annotated but neither projected nor named as left out is exactly the discrepancy the audit found
    assert P.nlp_accounting_problems(ann, {}, token_rows, sentence_rows)


def test_an_annotation_without_totals_is_not_judged():
    assert P.nlp_accounting_problems({"units": []}, {}, 5, 1) == []


# --- the same identity on a sealed state ------------------------------------------------------------------------------------------


@pytest.fixture()
def state():
    duckdb = pytest.importorskip("duckdb")
    con = duckdb.connect()
    con.execute("create table documents(document_id varchar, nlp_tokens bigint, nlp_sentences bigint, nlp_parser_words_by_text_type varchar)")
    con.execute("create table tokens(document_id varchar, unit_id varchar, token_kind varchar)")
    con.execute("create table sentences(document_id varchar, sentence_id varchar)")
    con.execute("create table units(document_id varchar, unit_id varchar, surface varchar, nt_parser_words bigint)")

    def add(document_id, words_by_type, token_rows, sentence_rows, left_units):
        con.execute("insert into documents values (?, ?, ?, ?)",
                    [document_id, token_rows["word"] + token_rows["punct"] + left_units["tokens"], sentence_rows + left_units["sentences"],
                     json.dumps(words_by_type)])
        con.executemany("insert into tokens values (?, ?, ?)", [(document_id, "u0", "word")] * token_rows["word"]
                        + [(document_id, "u0", "punctuation")] * token_rows["punct"])
        con.executemany("insert into sentences values (?, ?)", [(document_id, f"s{i}") for i in range(sentence_rows)])
        con.execute("insert into units values (?, 'u0', 'primary', NULL)", [document_id])
        for n in range(left_units["units"]):                      # the annotated, left-out units are auxiliary rows with unit_text columns
            con.execute("insert into units values (?, ?, 'auxiliary', ?)", [document_id, f"aux{n}", left_units["words"] // left_units["units"]])
        con.execute("insert into units values (?, 'aux-plain', 'auxiliary', NULL)", [document_id])   # an ordinary non-body block

    def by_type(body, caption):
        return {"body": body, "caption": caption, "subheading": 0, "subtitle": 0, "title": 0}

    add("d-plain", by_type(10, 0), {"word": 10, "punct": 2}, 2, {"units": 0, "tokens": 0, "sentences": 0, "words": 0})
    add("d-left", by_type(10, 4), {"word": 10, "punct": 2}, 2, {"units": 2, "tokens": 6, "sentences": 2, "words": 4})
    return con, add, by_type


def test_state_check_is_silent_when_the_identity_holds(state):
    con, _add, _by_type = state
    assert con.execute(P.NLP_ACCOUNTING_SQL).fetchall() == []


def test_state_check_names_a_document_the_identity_does_not_explain(state):
    con, add, by_type = state
    # extra tokens and sentences without any left-out unit: an unexplained surplus
    con.execute("insert into documents values ('d-surplus', 14, 3, ?)", [json.dumps(by_type(10, 0))])
    con.executemany("insert into tokens values (?, ?, ?)", [("d-surplus", "u0", "word")] * 10 + [("d-surplus", "u0", "punctuation")] * 2)
    con.executemany("insert into sentences values (?, ?)", [("d-surplus", "s0"), ("d-surplus", "s1")])
    # left-out words that the document's by-type words do not carry
    add("d-words", by_type(10, 9), {"word": 10, "punct": 2}, 2, {"units": 1, "tokens": 6, "sentences": 2, "words": 4})
    rows = con.execute(P.NLP_ACCOUNTING_SQL).fetchall()
    assert sorted(r[0] for r in rows) == ["d-surplus", "d-words"]


def test_a_document_that_breaks_the_identity_is_refused_and_does_not_stop_the_cycle():
    """Both builders isolate a document only on ``ContractViolation``; any other error would fail every following cycle."""
    import inspect
    source = inspect.getsource(P.document_input)
    raised = source.split("if accounting:")[1].split("tables =")[0]
    assert "raise ContractViolation(" in raised and "raise ValueError(" not in raised
