"""``article_html/0.4.4`` (a candidate, not adopted): the two parts of a reading gate read together; hidden and paywalled text
never added. Synthetic pages modelled on the gate markup of ``co_el_espectador``; every sentence is invented. 0.4.2 runs beside
it and stays what it was."""

import hashlib
import json

from coprepan import adoption
from coprepan import extraction as E
from coprepan import extraction_body as B
from coprepan import extraction_gate as G
from test_body_quality import HEADLINE, checked
from test_phase3_metadata import ld

OPENING = ["El concejo de la ciudad aprobó anoche el presupuesto de las obras que se harán en los barrios del sur durante el año.",
           "La votación terminó con nueve apoyos y cuatro rechazos después de una discusión que duró varias horas en el recinto."]
REST = [f"En el punto número {n} del plan se explica que la alcaldía revisará cada contrato con los vecinos de la zona, que podrán "
        f"seguir las obras en las reuniones mensuales y presentar sus reclamos ante la oficina encargada del programa de la ciudad."
        for n in ("uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho")]
TEASER = "El concejo de la ciudad aprobó anoche el presupuesto…"
CONCEALED = "Este aviso reservado solo aparece cuando el programa de la página decide mostrarlo a una persona que ya pagó."
COMMENT = ("Yo creo que esta decisión llega muy tarde para quienes vivimos en esa parte de la ciudad y esperamos las obras hace "
           "mucho tiempo, porque nadie nos ha explicado nada de lo que van a hacer con nuestras calles ni cuándo van a empezar.")


def p(texts):
    return "".join(f"<p>{t}</p>" for t in texts)


def gate(visible=None, metered=None, extra=""):
    visible = p(OPENING) if visible is None else visible
    metered = p(REST) if metered is None else metered
    return (f'<div class="entry-content"><div class="ee-gated-content"><div class="ee-gated-content__visible">{visible}'
            f'<p class="ee-gated-content__teaser" hidden>{TEASER}</p></div>'
            f'<div class="ee-gated-content__metered">{metered}</div></div></div>{extra}')


def page(inner, free=True, footer=""):
    head = ld(headline=HEADLINE) if free is None else ld(headline=HEADLINE, isAccessibleForFree=free)
    return (f'<html lang="es"><head>{head}</head><body><main><article><h1>{HEADLINE}</h1>{inner}</article></main>{footer}'
            f"</body></html>")


def run(html, extractor=G.ARTICLE_4_4):
    data = html.encode("utf-8")
    return checked(extractor.function(data, body_sha256=hashlib.sha256(data).hexdigest(), content_type="text/html",
                                      templates=frozenset()))


def body(x):
    return [b["text"] for b in x.record["blocks"] if b["role"] == E.ROLE_BODY]


def both(html):
    return body(run(html, B.ARTICLE_4_2)), body(run(html))


def comments(n=12):
    return ('<div class="Comments"><ul class="Comments-List">' + "".join(f"<li><p>{COMMENT} {i}.</p></li>" for i in range(n))
            + "</ul></div>")


# --- the shown part beside the metered one -----------------------------------------------------------------------------------


def test_the_shown_part_comes_into_the_body_before_the_metered_part():
    for free in (True, False, None):                          # the shown part is shown to everybody
        old, new = both(page(gate(), free))
        assert old == REST
        assert new == OPENING + REST                          # the hidden teaser is not there


def test_the_record_names_the_candidate_and_keeps_the_blocks():
    x, old = run(page(gate())), run(page(gate()), B.ARTICLE_4_2)
    assert x.record["extractor"] == {"name": "article_html", "version": "0.4.4"}
    assert [b["text"] for b in x.record["blocks"]] == [b["text"] for b in old.record["blocks"]]
    assert x.record["metadata"] == old.record["metadata"]
    assert x.record["body_text_sha256"] != old.record["body_text_sha256"]


# --- hidden text is never added ----------------------------------------------------------------------------------------------


def test_hidden_blocks_and_blocks_holding_hidden_text_are_not_added():
    for hidden in (f"<div hidden><p>{CONCEALED}</p></div>", f'<p style="display:none">{CONCEALED}</p>',
                   f'<p>Se supo anoche. <span style="visibility:hidden">{CONCEALED}</span></p>'):
        _, new = both(page(gate(visible=p(OPENING[:1]) + hidden)))
        assert not any(CONCEALED in text for text in new)
        assert new[0] == OPENING[0]


def test_a_hidden_gate_part_leaves_the_page_as_0_4_2_reads_it():
    html = page(gate().replace('class="ee-gated-content__metered"', 'class="ee-gated-content__metered" hidden'))
    old, new = both(html)
    assert old == new


# --- comments and footer chosen as the article -------------------------------------------------------------------------------


def test_a_comment_list_gives_way_to_the_gate_on_a_page_declared_free():
    html = page(gate(metered=p(REST[:2]), extra=comments()), free=True)
    old, new = both(html)
    assert sum(text.startswith(COMMENT) for text in old) == 12        # the defect: the comments are the body
    assert not any(t in old for t in OPENING)
    assert new == OPENING + REST[:2]


def test_the_footer_gives_way_to_the_gate_on_a_page_declared_free():
    terms = " ".join(REST)
    html = page(gate(metered=p(REST[:1])), footer=f'<footer><div class="footer-terms"><p>{terms} {terms}</p></div></footer>')
    old, new = both(html)
    assert old == [f"{terms} {terms}"]
    assert new == OPENING + REST[:1]


def test_the_metered_text_of_a_page_not_declared_free_is_never_added():
    for free in (False, None):
        html = page(gate(metered=p(REST[:2]), extra=comments()), free=free)
        assert run(html).record["blocks"] == run(html, B.ARTICLE_4_2).record["blocks"]


# --- every other page is 0.4.2's ---------------------------------------------------------------------------------------------


def test_a_locked_gate_without_a_metered_part_is_not_touched():
    html = page(f'<div class="ee-gated-content"><div class="ee-gated-content__visible">{p(OPENING)}</div></div>{comments()}', False)
    assert run(html).record["blocks"] == run(html, B.ARTICLE_4_2).record["blocks"]


def test_a_page_without_the_gate_is_read_block_for_block_as_0_4_2_reads_it():
    for inner in ('<div class="cuerpo">' + p(OPENING + REST) + "</div>", p(OPENING) + '<div class="cuerpo">' + p(REST) + "</div>",
                  '<div class="cuerpo">' + p(REST[:2]) + "</div>" + comments()):
        html = page(inner)
        assert run(html).record["blocks"] == run(html, B.ARTICLE_4_2).record["blocks"]


# --- versions ----------------------------------------------------------------------------------------------------------------


def test_the_revision_is_adopted_for_one_outlet_only_and_0_4_2_is_untouched():
    assert G.ARTICLE_4_4.lifecycle == E.LIFECYCLE_CANDIDATE and G.ARTICLE_4_4.stage_version not in E.EXTRACTORS
    assert adoption.EXTRACTOR == "article_html/0.4.2" and B.PREFERRED is B.ARTICLE_4_2
    assert adoption.EXTRACTOR_BY_OUTLET == {"co_el_espectador": "article_html/0.4.4"}                    # CPD-0073
    assert G.BASE_REVISION == B.REVISIONS["0.4.2"] and "0.4.4" not in B.REVISIONS
    assert json.dumps(body(run(page(gate()), B.ARTICLE_4_2))) == json.dumps(REST)
