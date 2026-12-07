"""``content-quality/6`` (CPD-0054): ``/5`` except a verified host's declaration; ``/5`` itself byte-identical to its freeze."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from coprepan import content_quality as Q, content_quality_6 as Q6

REPOSITORY = Path(__file__).resolve().parents[1]
SEMANA = "https://www.semana.com/seccion/articulo/una-nota-de-prueba/"
OTHER = "https://www.elmundo.es/seccion/2026/12/01/una-nota-de-prueba.html"


def access(**changes):
    base = {"version": Q.ACCESS_FEATURES_VERSION, "declared_not_free": True, "paywalled_parts": 1, "paywall_prompt_hits": 0,
            "stated_body_blocks": 0, "page_types": ["NewsArticle"], "article_typed": True}
    return {**base, **changes}


def good(**changes):
    base = {"version": Q.FEATURES_VERSION, "http_status": 200, "words": 400, "function_word_share": 0.42, "body_characters": 2400,
            "stated_body_text_characters": 2300, "stated_body_characters": 2300, "distinct_5gram_ratio": 0.99,
            "repeated_block_share": 0.0, "timestamp_led_share": 0.0, "title_text": "Una nota"}
    return {**base, **changes}


def both(url, a, f=None):
    f = f or good()
    return (Q.assess(f, url=url, ruleset=Q.RULESET_5, access=a)["decision"], Q6.assess(f, url=url, access=a)["decision"])


def test_a_verified_hosts_declaration_alone_no_longer_holds_a_page_back():
    assert both(SEMANA, access()) == (Q.UNSURE, Q.ACCEPT)
    assert Q6.assess(good(), url=SEMANA, access=access())["declaration_not_a_restriction"]["outlet_id"] == "co_semana"


def test_any_other_host_is_decided_as_before():
    assert both(OTHER, access()) == (Q.UNSURE, Q.UNSURE)
    assert both("https://semana.com.example.org/x/", access()) == (Q.UNSURE, Q.UNSURE)


def test_what_the_page_shows_still_decides():
    assert both(SEMANA, access(paywall_prompt_hits=1)) == (Q.REJECT, Q.REJECT)                       # wall and declaration
    assert both(SEMANA, access(), good(stated_body_text_characters=9000)) == (Q.REJECT, Q.REJECT)    # short of the stated body
    shown = access(declared_not_free=None, paywalled_parts=0, paywall_prompt_hits=1)
    assert both(SEMANA, shown) == (Q.UNSURE, Q.UNSURE)                                               # wall, nothing declared
    assert both(SEMANA, None) == (Q.UNSURE, Q.UNSURE)
    assert both(SEMANA, access(), good(words=20)) == (Q.REJECT, Q.REJECT)


def test_the_corpus_rules_are_those_of_the_fifth_set():
    pages = [{"fetch_id": f"f{i}", "outlet_id": "co_semana", "url": f"{SEMANA}{i}", "fetched_at": f"2026-12-0{i}",
              "features": good(body_text_sha256="same"), "extracted": True, "access": access()} for i in (1, 2)]
    decisions = Q6.assess_corpus(pages)
    assert [decisions[k]["decision"] for k in ("f1", "f2")] == [Q.ACCEPT, Q.REJECT]
    assert decisions["f2"]["reasons"] == ["duplicate_of_earlier"] and decisions["f1"]["ruleset"] == "content-quality/6"


def test_the_candidate_is_in_no_default_and_the_frozen_file_is_unchanged():
    assert "content-quality/6" not in Q.RULESETS
    freeze = json.loads((REPOSITORY / "docs/intake/validation/CORE_REQUALIFICATION_FREEZE_2026-12-04.json").read_text(encoding="utf-8"))

    def find(node):
        if isinstance(node, dict):
            if "src/coprepan/content_quality.py" in node:
                return node["src/coprepan/content_quality.py"]
            for value in node.values():
                if (found := find(value)) is not None:
                    return found
        return None

    expected = find(freeze)
    if expected is None:
        pytest.fail("the freeze names no hash for content_quality.py")
    text = (REPOSITORY / "src/coprepan/content_quality.py").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(text).hexdigest() == expected
