"""The page signals of CPD-0067: pure functions on synthetic text, never on a stored page, never the network."""

from __future__ import annotations

from coprepan import page_signals as S


def _sentences(n: int, prefix: str = "w") -> str:
    return " ".join(f"{prefix}{i}" for i in range(n))


def test_a_body_with_glued_blurbs_that_reaches_the_stated_end_is_not_truncated() -> None:
    article = _sentences(300, "a")
    stated = article + " " + _sentences(40, "blurb") + " " + _sentences(30, "end")
    body = article + " " + _sentences(30, "end")
    assert S.reaches_stated_end(body, stated)
    assert not S.short_is_truncation(len(stated), int(len(stated) * 0.8), body, stated)


def test_a_body_that_stops_early_is_a_truncation_whatever_the_stated_text_holds() -> None:
    stated = _sentences(400, "s")
    for share in (0.3, 0.6, 0.85):
        cut = " ".join(stated.split()[: int(400 * share)])
        assert not S.reaches_stated_end(cut, stated)
        assert S.short_is_truncation(len(stated), len(cut), cut, stated)


def test_the_short_test_needs_the_stated_length_and_the_shortfall_of_slash_five() -> None:
    stated = _sentences(400, "s")
    assert not S.short_is_truncation(999, 100, "x", stated)           # stated text under the minimum
    assert not S.short_is_truncation(2000, 1900, "x", stated)         # BODY at 0.95 of stated


def test_betting_is_a_density_and_a_count_not_a_word() -> None:
    editorial = "El torneo terminó con una cuota de asistencia récord. " * 3 + _sentences(200)
    assert not S.unlabelled_betting(editorial)
    promo = ("Las mejores casas de apuestas ofrecen un bono de bienvenida y cuotas en el casino con tragamonedas. " * 6)
    assert S.unlabelled_betting(promo)
    measured = S.gambling_density(promo)
    assert measured["hits"] >= 8 and measured["density_per_100_words"] >= 1.5


def test_a_tail_that_breaks_off_inside_a_clause_is_flagged_and_a_full_stop_is_not() -> None:
    assert S.truncated_tail(["Primero.", "El gobierno anunció que los derechos políticos de los afectados"])["flag"]
    assert not S.truncated_tail(["Primero.", "El gobierno anunció que los derechos políticos serán restituidos."])["flag"]
    assert not S.truncated_tail(["Texto largo de la nota que termina bien aquí.", "Nueva York / Colprensa"])["flag"]
    assert S.truncated_tail([])["reason"] == "no_paragraph"


def test_the_brand_disclosure_sentence() -> None:
    assert S.brand_disclosure("Este contenido fue producido para un anunciante y publicado por Brand Voice.")
    assert not S.brand_disclosure("Un anunciante publicó una nota.")


def test_ladiaria_libre_needs_all_three_statements() -> None:
    full = ('<html><body class="a is-public b"><script type="application/ld+json">{"isAccessibleForFree": "True"}</script>'
            '<section class="ld-is-public"><span class="ld-public-pill" aria-label="Artículo libre"></span></section></body></html>')
    assert S.ladiaria_libre(full)["libre"]
    no_pill = full.replace('class="ld-public-pill" aria-label="Artículo libre"', 'class="x"')
    result = S.ladiaria_libre(no_pill)
    assert not result["libre"] and result["json_ld_true"] and result["body_is_public"] and not result["pill"]
    not_free = full.replace("True", "False")
    assert not S.ladiaria_libre(not_free)["libre"]


def test_the_elmundo_class_is_premium_when_any_statement_departs_and_open_is_no_free_evidence() -> None:
    html = ('<script>ueDataLayer.be_content_premium="0"; ueDataLayer.be_content_premium_detail="abierto";</script>'
            '<meta name="cXenseParse:une-premiumDetail" content="abierto">')
    markers = S.elmundo_premium_markers(html)
    assert markers == {"be_content_premium": "0", "be_content_premium_detail": "abierto", "meta_premium_detail": "abierto"}
    assert S.elmundo_premium_class(markers) == "open_stated"
    assert S.elmundo_premium_class({**markers, "be_content_premium_detail": "premium"}) == "premium"
    assert S.elmundo_premium_class({"be_content_premium": None, "be_content_premium_detail": None, "meta_premium_detail": None}) == "unstated"
    assert S.elmundo_premium_class({"be_content_premium": "0", "be_content_premium_detail": None, "meta_premium_detail": None}) == "unstated"
