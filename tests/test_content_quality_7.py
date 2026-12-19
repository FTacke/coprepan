"""``content-quality/7`` (source requalification 2026-12-19): ``/5`` except where the page states its own platform access class."""

from __future__ import annotations

from coprepan import content_quality as Q, content_quality_7 as Q7
from test_content_quality_6 import access, good

NACION = "https://www.nacion.com/el-pais/una-nota-de-prueba/ABC123/"
OTHER = "https://www.elmundo.es/seccion/2026/12/01/una-nota-de-prueba.html"


def page(kind, *, visibility=True, code=True, tag=True):
    parts = []
    if visibility:
        parts.append(f'dataLayer.push({{"Visibility":"{kind}","Section":"x"}});')
    if code:
        parts.append(f'var m={{"content_restrictions":{{"content_code":"{kind}"}}}};')
    if tag:
        parts.append(f'_articleTags.push("article_{kind}");')
    return "<html><script>" + "".join(parts) + "</script></html>"


def decide(kind, **switches):
    return Q7.assess(good(), url=NACION, access=access(), platform=kind, **switches)


def test_the_class_is_read_from_three_agreeing_markers_on_a_known_host_only():
    for kind in Q7.PLATFORM_CLASSES:
        assert Q7.platform_access_class(page(kind), NACION) == kind
    assert Q7.platform_access_class(page("premium"), OTHER) is None and Q7.platform_access_class(page("premium"), None) is None
    assert Q7.platform_access_class(page("premium", tag=False), NACION) is None             # a marker missing
    assert Q7.platform_access_class(page("premium").replace('"Visibility":"premium"', '"Visibility":"free"'), NACION) is None
    assert Q7.platform_access_class(page("other_class"), NACION) is None


def test_premium_and_register_are_rejected_metered_stays_unsure_free_is_the_fifth_sets():
    assert Q.assess(good(), url=NACION, ruleset=Q.RULESET_5, access=access())["decision"] == Q.UNSURE
    assert decide("premium")["decision"] == Q.REJECT and Q7.REASON_PREMIUM in decide("premium")["reasons"]
    assert decide("register")["decision"] == Q.REJECT and Q7.REASON_REGISTER in decide("register")["reasons"]
    assert decide("metered")["decision"] == Q.UNSURE and "access_unclear" in decide("metered")["unsure"]
    free = Q7.assess(good(), url=NACION, access=access(declared_not_free=None, paywalled_parts=0), platform="free")
    assert free["decision"] == Q.ACCEPT and free["ruleset"] == "content-quality/7"


def test_the_metered_policy_is_a_switch_that_is_off():
    assert decide("metered", metered_counts_as_free=True)["decision"] == Q.ACCEPT
    assert decide("metered", metered_counts_as_free=True)["metered_counted_as_free"] is True
    assert decide("premium", metered_counts_as_free=True)["decision"] == Q.REJECT              # the switch never reaches premium
    wall = Q7.assess(good(), url=NACION, access=access(paywall_prompt_hits=1), platform="metered", metered_counts_as_free=True)
    assert wall["decision"] == Q.REJECT                                                       # a shown wall still rejects


def test_a_brandvoice_address_of_the_known_host_is_sponsored_whatever_its_class():
    brand = "https://www.nacion.com/brandvoice/un-banco-presenta/ABC123/story/"
    free = access(declared_not_free=None, paywalled_parts=0)
    assert Q.assess(good(), url=brand, ruleset=Q.RULESET_5, access=free)["decision"] == Q.ACCEPT       # /5 accepts it
    seven = Q7.assess(good(), url=brand, access=free, platform="free")
    assert seven["decision"] == Q.REJECT and "sponsored" in seven["reasons"]
    other = "https://www.elmundo.es/brandvoice/un-banco-presenta/"
    assert Q7.assess(good(), url=other, access=free)["decision"] == Q.ACCEPT                           # a table, not a word list
    assert Q7.branded_content(None) is False and Q7.branded_content("https://www.nacion.com/el-pais/brandvoice-a-medias/") is False


def test_without_a_class_the_decision_is_the_fifth_sets_and_the_candidate_is_in_no_default():
    for url in (NACION, OTHER):
        five = Q.assess(good(), url=url, ruleset=Q.RULESET_5, access=access())
        seven = Q7.assess(good(), url=url, access=access())
        assert (seven["decision"], seven["reasons"], seven["unsure"]) == (five["decision"], five["reasons"], five["unsure"])
    assert "content-quality/7" not in Q.RULESETS
