"""``content-quality/11`` (CPD-0076, amendment 1): ``/10`` with the two paid labels of ``/9`` on again."""

from __future__ import annotations

from coprepan import content_quality as Q
from coprepan import content_quality_10 as Q10
from coprepan import content_quality_11 as Q11
from coprepan import pipeline_versions as V

FEATURES = {"version": Q.FEATURES_VERSION, "http_status": 200, "words": 400, "function_word_share": 0.4, "frame_hits": 0,
            "paywall_hits": 0, "machine_text_hits": 0, "sponsored_hits": 0, "timestamp_led_share": 0.0, "title_text": "Un título",
            "declares_live_blog": False, "body_characters": 2400, "stated_body_characters": 0, "stated_body_text_characters": 0,
            "distinct_5gram_ratio": 0.99, "repeated_block_share": 0.0, "body_text_sha256": "a"}
PAGE = ('<html><head><script type="application/ld+json">{"@type":"NewsArticle","isAccessibleForFree":true}</script></head>'
        "<body><p>PRESENTADO POR</p><p>Texto.</p></body></html>")
URL = "https://www.elnuevodia.com/suplementos/x/notas/y/"


def decide(module, url: str = URL, html: str = PAGE):
    return module.assess(dict(FEATURES), url=url, access=module.access_features(html, url=url))


def test_the_paid_label_that_ten_switched_off_excludes_again() -> None:
    assert decide(Q10)["decision"] == Q.ACCEPT                                  # what the rows naming /10 were made with
    eleven = decide(Q11)
    assert eleven["decision"] == Q.REJECT and eleven["reasons"] == ["sponsored"] and eleven["ruleset"] == Q11.RULESET_11


def test_the_rules_of_ten_stay() -> None:
    url = "https://www.latercera.com/cartas-al-director/noticia/una-carta/"
    assert decide(Q11, url, "<html><body><p>Texto.</p></body></html>")["reasons"] == ["reader_contribution"]


def test_both_versions_are_registered() -> None:
    assert V.ruleset("content-quality/10").name == Q10.RULESET_10 and V.ruleset("content-quality/11").name == Q11.RULESET_11
