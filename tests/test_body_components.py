"""``article_html/0.4.3`` (a candidate, not adopted; Session E source requalification, 2026-12-19): an article whose text sits in
several repeated components of one article -- each under its own parent, as a Drupal paragraph field does -- is read whole; the
other component types stay out. Synthetic pages modelled on ``co_el_nuevo_siglo``; 0.4.2 runs beside it and stays what it was.
"""

import hashlib

from coprepan import extraction as E
from coprepan import extraction_body as B
from test_body_final_candidate import PARAS, article, body, run

COMPONENT = "paragraph paragraph--type--free-text paragraph--view-mode--default"
RELATED = "paragraph paragraph--type--nota-relacionada paragraph--view-mode--default"


def component(paragraphs, kind=COMPONENT):
    inner = "".join(f"<p>{p}</p>" for p in paragraphs)
    return f'<div class="field field--name-field-components"><div class="{kind}"><div class="clearfix text-formatted">{inner}</div></div></div>'


def related(text):
    return f'<div class="field field--name-field-components"><div class="{RELATED}"><div class="clearfix"><p>{text}</p></div></div></div>'


SEPARATE = "Mientras tanto, la oposición pidió una sesión extraordinaria del concejo para discutir el presupuesto de obras del año."
RELATED_TEXT = "Nota relacionada: el concejo aprueba otro presupuesto para obras en los barrios del sur de la ciudad"


def page():
    # a long component, then a related-note component, then two short free-text components, each under its own parent
    return article(component(PARAS) + related(RELATED_TEXT) + component([SEPARATE]) + component([PARAS[0] + " Además, hubo más."]))


def test_the_repeated_components_of_the_article_are_read_whole_by_0_4_3_and_not_by_0_4_2():
    html = page()
    old, new = body(run(html, B.ARTICLE_4_2)), body(run(html, B.ARTICLE_4_3))
    assert SEPARATE not in old and SEPARATE in new
    assert set(old) <= set(new) and len(new) > len(old)
    assert new == [p for p in new if p != RELATED_TEXT]                    # the other component type stays out
    assert not any(t.startswith("Nota relacionada") for t in new)


def test_a_page_with_a_single_component_is_read_the_same_by_both_versions():
    html = article(component(PARAS))
    assert body(run(html, B.ARTICLE_4_2)) == body(run(html, B.ARTICLE_4_3))
    plain = article('<div class="cuerpo">' + "".join(f"<p>{p}</p>" for p in PARAS) + "</div>")
    assert body(run(plain, B.ARTICLE_4_2)) == body(run(plain, B.ARTICLE_4_3))


def test_a_component_outside_the_article_is_not_taken():
    html = page()
    outside = f'<aside>{component(["Un texto de otra sección de la página que no pertenece al artículo, con varias palabras."])}</aside>'
    html = html.replace("</main>", outside + "</main>")
    assert not any("otra sección" in t for t in body(run(html, B.ARTICLE_4_3)))


def test_repeated_elements_that_are_not_drupal_paragraph_components_are_not_taken():
    one = '<div class="field"><div class="cuerpo texto"><p>{}</p></div></div>'
    html = article(one.format(" ".join(PARAS)) + one.format(SEPARATE))
    assert body(run(html, B.ARTICLE_4_2)) == body(run(html, B.ARTICLE_4_3))
    assert B.COMPONENT_CLASS_PREFIX == "paragraph--type--"


def test_the_third_revision_names_its_template_table_and_leaves_the_second_alone():
    assert B.TEMPLATE_RULE_3 == "body-templates/2" and B.TEMPLATE_RULE == "body-templates/1"
    two, one = B.body_templates(B.TEMPLATES_PATH_3), B.body_templates(B.TEMPLATES_PATH)
    assert one < two and len(B.body_templates_sha256(B.TEMPLATES_PATH_3)) == 64
    assert B.PREFERRED is B.ARTICLE_4_2 and B.ARTICLE_4_3.lifecycle == E.LIFECYCLE_CANDIDATE
    footer = "Para enviar un artículo de opinión a la sección Foro, el texto debe enviarse al correo del periódico en un documento editable."
    digest = B.template_digest(footer)
    data = article(f"<p>{PARAS[0]}</p><p>{footer}</p>" + "".join(f"<p>{p}</p>" for p in PARAS[1:])).encode("utf-8")
    kwargs = dict(body_sha256=hashlib.sha256(data).hexdigest(), content_type="text/html")
    plain = B.ARTICLE_4_3.function(data, templates=frozenset(), **kwargs)
    marked = B.ARTICLE_4_3.function(data, templates=frozenset({digest}), **kwargs)
    assert footer in [b["text"] for b in plain.record["blocks"] if b["role"] == E.ROLE_BODY]
    cut = [b for b in marked.record["blocks"] if b["text"] == footer][0]
    assert cut["role"] == E.ROLE_NON_BODY and cut["selection"]["rule"] == "body-templates/2"
