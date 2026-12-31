"""``article_html/0.4.6`` (a candidate, not adopted): a footer is not the article; the declared article body; the text widgets of
a page builder; reader exercises; a lead set as a heading. Every page here is synthetic."""
import pytest

from coprepan import adoption, extraction as E, extraction_parts as P, extraction_widgets as W, pipeline_versions as V
from coprepan.canonical import sha256_bytes


def words(stem, count=30):
    return " ".join(f"{stem}{i}" for i in range(count)) + "."


def page(body, head=""):
    return ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Titular de la nota de prueba</title>'
            f'{head}</head><body>{body}</body></html>')


def run(html, extractor=P.ARTICLE_4_6):
    body = html.encode("utf-8")
    return extractor.function(body, body_sha256=sha256_bytes(body), content_type="text/html", templates=frozenset())


def body_of(x):
    return [b["text"] for b in x.record["blocks"] if b["role"] == E.ROLE_BODY]


def same_as_0_4_5(html):
    old, new = run(html, W.ARTICLE_4_5), run(html)
    assert new.record["blocks"] == old.record["blocks"]
    return new


H1 = "<h1>Titular de la nota de prueba</h1>"

# --- 1. a footer is not the article ---------------------------------------------------------------------------------------

SHORT = [words("corto", 20), words("breve", 20)]
ABOUT = words("fundacion", 130)


def footed(footer_tag="footer", short=SHORT):
    return page(f'<div id="wrap"><article>{H1}<div class="entry">' + "".join(f"<p>{t}</p>" for t in short) + "</div></article>"
                f'<{footer_tag} class="pie"><div class="columns"><div class="textwidget"><p>{ABOUT}</p></div></div></{footer_tag}></div>')


def test_the_about_text_of_a_footer_does_not_replace_a_short_article():
    assert body_of(run(footed(), W.ARTICLE_4_5)) == [ABOUT]                     # the defect
    x = run(footed())
    assert body_of(x) == SHORT
    assert x.record["extractor"] == {"name": "article_html", "version": "0.4.6"}


def test_the_rule_needs_a_footer_element_and_something_else_to_choose():
    assert body_of(same_as_0_4_5(footed(footer_tag="div"))) == [ABOUT]          # a structural rule, not a guess from a class
    assert body_of(same_as_0_4_5(footed(short=[]))) == [ABOUT]


def test_the_footer_is_not_exchanged_for_text_outside_the_pages_article():
    menu = f'<div class="caja"><p>{words("registro", 20)}</p></div>'
    html = page(f'<div id="wrap"><article>{H1}</article>{menu}<footer><div><p>{ABOUT}</p></div></footer></div>')
    assert body_of(same_as_0_4_5(html)) == [ABOUT]


def test_a_footer_that_holds_the_headline_is_broken_markup_and_stays():
    html = page(f'<footer><article>{H1}<div class="entry"><p>{words("largo", 60)}</p></div></article></footer>'
                f'<div class="side"><p>{words("lado", 20)}</p></div>')
    assert body_of(same_as_0_4_5(html)) == [words("largo", 60)]


def test_the_footer_is_not_exchanged_for_a_wrapper_that_holds_the_headline():
    """A short article whose standfirst stands beside the headline: the second choice would be the whole wrapper."""
    html = page(f'<div id="wrap"><article>{H1}<p class="entradilla">{words("entradilla", 25)}</p>'
                f'<div class="entry"><p>{words("corto", 20)}</p></div></article>'
                f'<footer><div><p>{ABOUT}</p></div></footer></div>')
    assert body_of(same_as_0_4_5(html)) == [ABOUT]


def test_the_footer_is_not_exchanged_for_a_few_words():
    assert body_of(same_as_0_4_5(footed(short=[words("pie", 12)]))) == [ABOUT]


# --- 2. the declared article body -----------------------------------------------------------------------------------------

TEASERS = "".join(f'<li><h3><a href="/{i}">OTRA NOTA {i}</a></h3><p>{words(f"adelanto{i}x", 45)}</p></li>' for i in range(4))
STORY = [words("hecho", 25), words("dato", 25)]


def declared(mark='property="schema:text"', story=STORY, extra="", article="article"):
    return page(f'<div class="main"><{article}>{H1}<div class="node"><div {mark}>' + "".join(f"<p>{t}</p>" for t in story)
                + f'</div></div></{article}>{extra}<div class="bottom"><ul>{TEASERS}</ul></div></div>')


@pytest.mark.parametrize("mark", ['property="schema:text"', 'property="schema:articleBody"', 'itemprop="articleBody"'])
def test_the_declared_article_body_is_taken_instead_of_a_teaser_list_outside_the_article(mark):
    assert "adelanto0x0" in E.body_text(run(declared(mark), W.ARTICLE_4_5).record["blocks"])      # the defect
    assert body_of(run(declared(mark))) == STORY


def test_the_declaration_is_not_followed_where_it_is_not_certain():
    two = f'<div property="schema:text"><p>{words("comentario", 40)}</p></div>'
    for html in (declared(extra=two),                              # two declarations
                 declared(story=[words("poco", 10)]),              # too little running text
                 declared(article="section"),                      # no <article> around it
                 declared(mark='class="articlebody"')):            # a class name is no declaration
        same_as_0_4_5(html)


def test_a_container_inside_the_article_is_left_to_the_density_rule():
    html = page(f'<article>{H1}<div itemprop="articleBody"><p>{words("entradilla", 30)}</p></div>'
                f'<div class="resto"><p>{words("cuerpo", 90)}</p><p>{words("mas", 90)}</p></div></article>')
    same_as_0_4_5(html)


# --- 3. the text widgets of a page builder --------------------------------------------------------------------------------

def widget(stem, count=40, classes="elementor-widget elementor-widget-text-editor"):
    return (f'<div class="elementor-column"><div class="elementor-element {classes}">'
            f'<div class="elementor-widget-container"><p>{words(stem, count)}</p></div></div></div>')


def built(document, footer_document=""):
    return page(f'<div class="elementor elementor-10">{document}</div><footer><div class="elementor elementor-77">'
                f'{footer_document}{widget("derechos", 12)}</div></footer>')


def test_an_article_written_as_one_widget_per_section_is_read_whole():
    heading = f'<div class="elementor-widget elementor-widget-heading">{H1}</div>'
    html = built(heading + widget("inicio", 30) + widget("medio", 90) + widget("fin", 40))
    assert body_of(run(html, W.ARTICLE_4_5)) == [words("medio", 90)]              # the defect: the densest section only
    assert body_of(run(html)) == [words("inicio", 30), words("medio", 90), words("fin", 40)]


def test_widgets_of_another_document_another_article_or_an_aside_stay_out():
    heading = f'<div class="elementor-widget">{H1}</div>'
    other = f'<div class="elementor elementor-99">{widget("plantilla")}</div>'
    card = f'<article class="elementor-post">{widget("tarjeta")}</article>'
    side = f'<aside>{widget("lateral")}</aside>'
    icon = widget("icono", classes="elementor-widget elementor-widget-icon-box")
    html = built(heading + widget("medio", 90) + other + card + side + icon)
    assert body_of(run(html)) == [words("medio", 90)]


def test_a_container_outside_any_text_widget_is_left_as_it_is():
    html = built(f'<div class="elementor-widget-theme-post-content"><div>{H1}<p>{words("texto", 90)}</p></div></div>'
                 + widget("caja", 30))
    same_as_0_4_5(html)


# --- 4. reader exercises --------------------------------------------------------------------------------------------------

ARTICLE = [words("noticia", 80), words("detalle", 80)]


def quiz(attribute='data-correct-answer="0"'):
    return ('<div class="juego"><h2>Despues de leer</h2><p>' + words("instruccion", 20) + '</p>'
            f'<div {attribute}><h4>{words("pregunta", 15)}</h4><ul><li>{words("cierta", 12)}</li>'
            f'<li>{words("falsa", 12)}</li></ul></div></div>')


def with_quiz(block, article=ARTICLE):
    return page(f'<article>{H1}<div class="entry">' + "".join(f"<p>{t}</p>" for t in article) + block + "</div></article>")


def test_a_reader_quiz_with_its_wrong_answers_is_not_the_article():
    html = with_quiz(quiz())
    assert words("falsa", 12) in body_of(run(html, W.ARTICLE_4_5))                # the defect
    x = run(html)
    assert body_of(x) == ARTICLE
    out = [b["selection"] for b in x.record["blocks"] if (b.get("selection") or {}).get("reason") == P.QUIZ_REASON]
    assert out and all(s == {"rule": P.PARTS_RULE, "decision": "excluded", "reason": "module_quiz"} for s in out)
    assert not E.record_problems(x.record, E.EXTRACTION_SCHEMA_3)


def test_a_quiz_that_is_most_of_the_container_loses_its_questions_only():
    x = run(with_quiz(quiz(), article=[words("corto", 12)]))
    body = body_of(x)
    assert words("corto", 12) in body and words("instruccion", 20) in body and words("falsa", 12) not in body


def test_without_a_declared_answer_nothing_is_taken():
    same_as_0_4_5(with_quiz(quiz(attribute='data-question="1"')))
    same_as_0_4_5(with_quiz(quiz(attribute='data-autocorrect="off"')))


def test_a_radio_button_that_declares_its_answer_marks_the_element_around_it():
    block = (f'<ul class="test"><li><input type="radio" data-correct="false"> {words("opcion", 12)}</li></ul>')
    assert body_of(run(with_quiz(block))) == ARTICLE


# --- 5. a lead set as a heading -------------------------------------------------------------------------------------------

LEAD = "La estacion " + words("apertura", 30)
HEAD = f'<meta property="og:description" content="{LEAD[:80]}">'
NEXT = [words("segundo", 30), words("tercero", 30)]


def led(inner, attributes=""):
    return page(f'<article>{H1}<div class="entry"><h4{attributes}>{inner}</h4>' + "".join(f"<p>{t}</p>" for t in NEXT)
                + "</div></article>", head=HEAD)


LINKED = LEAD.replace("apertura3 ", '<a href="/x">apertura3</a> ')


def test_a_long_linked_heading_at_the_start_stays_running_text():
    assert LEAD not in body_of(run(led(LINKED), W.ARTICLE_4_5))                   # the defect: on the title surface
    x = run(led(LINKED))
    assert body_of(x) == [LEAD, *NEXT]
    assert next(b for b in x.record["blocks"] if b["text"] == LEAD)["kind"] == "heading"


def test_a_marked_subtitle_a_plain_heading_and_a_short_one_stay_on_the_title_surface():
    assert LEAD not in body_of(same_as_0_4_5(led(LINKED, ' class="bajada"')))
    assert LEAD not in body_of(same_as_0_4_5(led(LEAD)))                          # no link: as before
    short = LEAD[:90]
    assert short not in body_of(same_as_0_4_5(led(f'<a href="/x">{short[:11]}</a>{short[11:]}')))


# --- everywhere else --------------------------------------------------------------------------------------------------------

def test_a_page_that_meets_no_condition_has_the_blocks_of_0_4_5_and_the_candidate_is_not_adopted():
    same_as_0_4_5(page(f'<article>{H1}<div><p>{words("uno", 60)}</p><p>{words("dos", 60)}</p></div></article>'))
    assert V.extractor("article_html/0.4.6") is P.ARTICLE_4_6 and P.ARTICLE_4_6.lifecycle == E.LIFECYCLE_CANDIDATE
    assert adoption.EXTRACTOR == "article_html/0.4.2" and "article_html/0.4.6" not in adoption.EXTRACTOR_BY_OUTLET.values()
