"""``article_html/0.4.5`` (a candidate, not adopted): ``body-templates/3``, the machine-summary widget and the channel
invitation. Synthetic pages modelled on the markup found in the stored pages; every sentence is invented. 0.4.2 runs beside it
and stays what it was."""

import hashlib
import json
import sys
from pathlib import Path

from coprepan import adoption
from coprepan import extraction as E
from coprepan import extraction_body as B
from coprepan import extraction_widgets as W
from coprepan import pipeline_versions as V
from test_body_quality import HEADLINE, checked
from test_phase3_metadata import ld

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_body_templates as T  # noqa: E402

PROSE = [f"En el punto número {n} del plan se explica que la alcaldía revisará cada contrato con los vecinos de la zona, que podrán "
         f"seguir las obras en las reuniones mensuales y presentar sus reclamos ante la oficina encargada del programa de la ciudad."
         for n in ("uno", "dos", "tres", "cuatro", "cinco", "seis")]
DECLARATION = ("Este resumen y los análisis automáticos fueron generados por inteligencia artificial, por lo que podrían contener "
               "imprecisiones.")
ASK = "¿Quieres resumir esta noticia en pocas líneas ahora mismo?"
INVITE = "¡Sigue nuestro canal para más noticias de la ciudad! Únete"
CHANNEL = "https://whatsapp.com/channel/0029VaExample"
REPORTED = ("El ministerio publicó la lista de los barrios afectados en su cuenta oficial y pidió a las familias que la consulten "
            "antes de viajar, porque la información cambia cada pocas horas durante la temporada de lluvias en toda la región "
            "del sur, según explicó la portavoz en la conferencia de la mañana ante los medios.")


def p(texts):
    return "".join(f"<p>{t}</p>" for t in texts)


def widget(declaration=DECLARATION):
    return f'<div class="opacity-0"><div><span>{ASK}</span></div><div class="resume_footer"><p>{declaration}</p></div></div>'


def page(inner):
    return (f'<html lang="es"><head>{ld(headline=HEADLINE)}</head><body><main><article><h1>{HEADLINE}</h1>'
            f'<div class="post-text">{inner}</div></article></main></body></html>')


def run(html, extractor=W.ARTICLE_4_5, templates=frozenset()):
    data = html.encode("utf-8")
    return checked(extractor.function(data, body_sha256=hashlib.sha256(data).hexdigest(), content_type="text/html",
                                      templates=templates))


def body(x):
    return [b["text"] for b in x.record["blocks"] if b["role"] == E.ROLE_BODY]


def test_the_widget_that_declares_itself_a_summary_leaves_the_body():
    x = run(page(widget() + p(PROSE)))
    assert body(run(page(widget() + p(PROSE)), B.ARTICLE_4_2))[:2] == [ASK, DECLARATION]          # what 0.4.2 takes
    assert body(x) == PROSE
    assert [b.get("module") for b in x.record["blocks"] if b["text"] in (ASK, DECLARATION)] == [E.MODULE_AI_SUMMARY] * 2


def test_a_declaration_without_a_widget_of_its_own_takes_only_itself():
    assert body(run(page(p([DECLARATION, *PROSE])))) == PROSE


def test_reporting_about_ai_summaries_stays():
    sentence = ("El diario explicó que un resumen generado por inteligencia artificial puede omitir datos, y por eso lo revisa "
                "una persona.")
    assert body(run(page(widget(sentence) + p(PROSE))))[:2] == [ASK, sentence]


def test_a_channel_invitation_is_known_by_the_target_of_its_link():
    invite = f'<p>{INVITE} <a href="{CHANNEL}">aquí</a></p>'
    x = run(page(p(PROSE[:3]) + invite + p(PROSE[3:])))
    assert body(x) == PROSE
    removed = [b for b in x.record["blocks"] if (b.get("selection") or {}).get("reason") == "module_channel_promo"]
    assert [b["selection"]["rule"] for b in removed] == [W.WIDGET_RULE]
    # the same words linking to an article, and a long paragraph of reporting that links a channel, stay
    other = f'<p>{INVITE} <a href="https://www.example.org/nota">aquí</a></p>'
    assert len(body(run(page(p(PROSE[:3]) + other + p(PROSE[3:]))))) == len(PROSE) + 1
    cited = f'<p>{REPORTED} <a href="{CHANNEL}">aquí</a></p>'
    assert len(body(run(page(p(PROSE[:3]) + cited + p(PROSE[3:]))))) == len(PROSE) + 1


def test_an_item_of_a_list_whose_other_items_stay_is_not_an_invitation():
    item = f'<li>Comedor del barrio: recibe donaciones de alimentos. Contacto: <a href="{CHANNEL}">grupo de WhatsApp</a></li>'
    others = ["<li>Casa parroquial: recibe ropa de abrigo y mantas para las familias.</li>",
              "<li>Cruz local: recibe agua potable y productos de limpieza en su sede.</li>"]
    x = run(page(p(PROSE[:3]) + f"<ul>{others[0]}{item}{others[1]}</ul>" + p(PROSE[3:])))
    assert any(t.startswith("Comedor del barrio") for t in body(x))
    # alone in its list, or among other invitations only, it is one
    for listed in (f"<ul>{item}</ul>", f"<ul>{item}{item.replace('Comedor', 'Ropero')}</ul>"):
        assert not any("Contacto:" in t for t in body(run(page(p(PROSE[:3]) + listed + p(PROSE[3:])))))


def test_a_newer_digest_never_takes_a_figure_a_table_cell_or_a_label_over_its_value():
    cell, label, figure, furniture = "Santa Rosa", "Admisión", "500.000 €", "Boletín de la tarde"
    html = page(p(PROSE[:2]) + f"<p>{figure}</p>"
                + f"<table><tr><td><p>{cell}</p></td><td><p>41 puntos</p></td></tr></table>"
                + f"<h2>{label}</h2><p>Libre</p>" + f"<p>{furniture}</p>" + p(PROSE[2:]))
    table = frozenset(B.template_digest(t) for t in (cell, label, figure, furniture))
    x = run(html, templates=table)
    assert {cell, label, figure} <= set(body(x)) and furniture not in body(x)
    assert [b["selection"] for b in x.record["blocks"] if b["text"] == furniture] == [
        {"rule": W.TEMPLATE_RULE_4, "decision": E.SELECTION_EXCLUDED, "reason": "outlet_template"}]
    # the same label before running text, and the same cell outside a table, are taken
    plain = run(page(p(PROSE[:3]) + f"<p>{label}</p><p>{cell}</p>" + p(PROSE[3:])), templates=table)
    assert body(plain) == PROSE


def test_a_block_the_table_takes_from_an_included_lead_says_so():
    lead = ("Nota de la redacción: parte de este archivo fue recuperado y ordenado por el equipo de la hemeroteca del diario, "
            "que revisa cada texto antes de publicarlo de nuevo.")
    html = page(p(PROSE)).replace('<div class="post-text">', f'<p>{lead}</p><div class="post-text">')
    assert lead in body(run(html, B.ARTICLE_4_2))                                                  # brought in as the lead
    taken = [b for b in run(html, templates=frozenset({B.template_digest(lead)})).record["blocks"] if b["text"] == lead]
    assert taken[0]["role"] == E.ROLE_NON_BODY and taken[0]["selection"]["reason"] == "outlet_template"


def test_a_bare_amount_number_or_date_is_known_by_its_form():
    for text in ("500.000€", "Gs. 200.000", "30 de diciembre de 2026", "12 - 45 - 77", "US$ 3,5 millones", "3º"):
        assert W.is_bare_figure(text), text
    for text in ("4 Patas", "3º Premio", "Admisión", "Fuente: EFE.", "Temporada 2026"):
        assert not W.is_bare_figure(text), text


def test_on_an_ordinary_page_the_body_is_0_4_2s():
    x, old = run(page(p(PROSE))), run(page(p(PROSE)), B.ARTICLE_4_2)
    assert x.record["extractor"] == {"name": "article_html", "version": "0.4.5"}
    assert x.record["blocks"] == old.record["blocks"] and x.record["metadata"] == old.record["metadata"]
    assert x.record["body_text_sha256"] == old.record["body_text_sha256"]


def test_the_template_table_extends_body_templates_2_and_is_registered_not_adopted():
    table = B.body_templates(W.TEMPLATES_PATH_4)
    assert B.body_templates(B.TEMPLATES_PATH_3) <= table
    data = json.loads((T.REPOSITORY / W.TEMPLATES_PATH_4).read_text(encoding="utf-8"))
    assert data["rule"] == W.TEMPLATE_RULE_4 and data["digests"] == sorted(set(data["digests"]))
    assert all(len(d) == 24 for d in data["digests"])                                    # digests, never texts
    assert V.extractor("article_html/0.4.5") is W.ARTICLE_4_5
    assert adoption.EXTRACTOR == "article_html/0.4.2" and "article_html/0.4.5" not in adoption.EXTRACTOR_BY_OUTLET.values()


def test_a_template_needs_five_stories_and_a_share_and_a_short_shared_label_is_left_out():
    def made(outlet, number, *extra):
        own = " ".join(f"{outlet}{number}palabra{i}" for i in range(20))
        texts = [own, *extra]
        return {"outlet": outlet, "url": f"u{outlet}{number}", "at": "2026-12-01", "body": f"{outlet}{number}",
                "blocks": [(B.template_digest(t), len(t.split()), "paragraph", t) for t in texts]}

    price = "$ 200.000"
    promo = "Reciba cada mañana las noticias de la ciudad en su correo electrónico"
    rare = "Un párrafo que solo se repite en unas pocas notas de un medio grande"
    wall, stamp = "¿Ya eres suscriptor? Inicia sesión", "12:05 am"
    pages = [made("a", n, promo, "Sucesos", wall, stamp, price) for n in range(6)] + [made("b", 1, "Sucesos")]
    pages += [made("c", n, *([rare] if n < 5 else [])) for n in range(600)]
    found, _, _ = T.table_of(pages)
    assert B.template_digest(promo) in found
    # what CORE reads as evidence about the page is never removed from the BODY
    assert not {B.template_digest(wall), B.template_digest(stamp)} & set(found)
    assert B.template_digest("Sucesos") not in found          # a short label another outlet prints too
    assert B.template_digest(rare) not in found               # five stories, but under one per cent of the outlet
    assert B.template_digest(price) not in found              # a bare amount is never a template
