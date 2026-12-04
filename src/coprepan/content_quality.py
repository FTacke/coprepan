"""Content quality of an extracted press text (CPD-0038): deterministic features, and the candidate gate that decides from them.

Three states are kept apart and none implies another:

* **raw archiving** -- whether the received bytes are preserved (the ledger, ``RAW_PRESERVED``);
* **technical usability** -- whether an extracted text exists (``admission-technical/1``, ``coprepan.admission``);
* **content quality** -- whether the extracted body is a coherent editorial text fit for linguistic analysis (this module).

A rejection here deletes nothing and labels nothing as bad evidence: it says that this extraction of this page is not taken
into the analysis corpus under this rule set. Whether a rule set is binding for corpus admission or a release is the
operator's decision (CPD-0038 §5); until then the gate is ``CANDIDATE`` and changes no existing admission or release gate.

Precision before recall: a doubtful page is rejected. The features are simple text measures; none of them is a linguistic
category. Every decision carries machine-readable reasons and the measured values it rests on, and the rule set is versioned:
a changed threshold is a new rule set whose decisions are written beside the old ones.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Mapping

from . import extraction as E
from .canonical import sha256_bytes

FEATURES_VERSION_1 = "content-features/1"
# /2 (CPD-0042): /1's features unchanged, and two more -- ``stated_body_text_characters`` (the stated articleBody as text:
# markup and embedded social posts out; /1's ``stated_body_characters`` counts a body some publishers state as HTML -- tags,
# attributes, addresses -- against an extracted body of plain text) and ``declares_live_blog`` (the page's own JSON-LD says it
# is a schema.org LiveBlogPosting).
FEATURES_VERSION = "content-features/2"

_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
_SENTENCE_END = re.compile(r"[.!?…:;»\"”’)\]]\s*$")
# The commonest Spanish function words (closed classes: articles, prepositions, conjunctions, pronouns, auxiliaries). Their
# share separates running prose from lists of names, menus and teaser headlines; it is not a language identifier.
FUNCTION_WORDS = frozenset("""
de la que el en y a los se del las un por con no una su para es al lo como más o pero sus le ha me si sin sobre este ya entre
cuando todo esta ser son dos también fue había era muy hasta desde está mi porque qué sólo solo han yo hay vez puede todos así
nos ni parte tiene él uno donde bien mismo ese ahora cada e otro después te otros aunque esa eso hace otra tan durante siempre
tanto ella sí sido según menos les fueron estos estas cual quien ante tras hacia contra mientras pues u ya que sea será
""".split())
# Text of a page frame that is not the article: consent, subscription and login walls, sharing and reading prompts.
BOILERPLATE = re.compile(
    r"\b(cookies?|suscr[ií]bete|suscribirse|suscripci[oó]n|suscriptor(?:es|a)?|inicia(?:r)? sesi[oó]n|reg[ií]strate|newsletter|"
    r"todos los derechos reservados|derechos reservados|habilita(?:r)? (?:el )?javascript|javascript|"
    r"lee tambi[eé]n|te puede interesar|tambi[eé]n te puede|m[aá]s noticias|noticias relacionadas|comparte? (?:en|esta)|"
    r"s[ií]guenos|whatsapp|telegram|haz clic|clic aqu[ií]|ver m[aá]s|leer m[aá]s|contenido exclusivo|ya eres suscriptor|"
    r"pol[ií]tica de privacidad|t[eé]rminos y condiciones|publicidad)\b", re.IGNORECASE)
PAYWALL = re.compile(r"\b(contenido exclusivo para suscriptores|ya eres suscriptor|para seguir leyendo|"
                     r"suscr[ií]bete para (?:leer|continuar|seguir)|inicia sesi[oó]n para (?:leer|continuar|seguir)|"
                     r"este contenido es exclusivo|art[ií]culo exclusivo para)\b", re.IGNORECASE)
# A page frame that speaks to the reader instead of an article: ad-blocker, JavaScript, browser and consent walls.
FRAME = re.compile(r"\b(bloqueador(?:es)? de anuncios|adblock\w*|desactiva(?:r)? (?:tu|el) bloqueador|"
                   r"habilita(?:r)? (?:el )?javascript|activa(?:r)? (?:el )?javascript|tu navegador no|actualiza(?:r)? (?:tu|el) navegador|"
                   r"acepta(?:r)? (?:las )?cookies|uso de cookies|verifica(?:r)? que eres (?:un )?humano|no eres un robot)\b", re.IGNORECASE)


# Text that a machine wrote about the article and the page shows beside it (a generated summary): not the newspaper's text.
# /2: also a summary or text "generated / written / produced with a tool of" AI, and the disclosure of an editorial team working
# with AI tools (both seen in the control of /1). A text *about* AI is not matched: the pattern needs the disclosure's form.
MACHINE = re.compile(r"(\b(?:resumen|texto|contenido|nota|art[ií]culo)\s+(?:fue\s+|ha sido\s+)?(?:generad|elaborad|cread|redactad|"
                     r"producid|asistid)[oa]s?\s+(?:con|por|mediante|a partir de|en colaboraci[oó]n con)\b[^.]{0,60}"
                     r"(?:inteligencia artificial|\bIA\b)|equipo editorial y (?:las |nuestras )?herramientas de inteligencia artificial|"
                     r"\bgenerado (?:con|por) inteligencia artificial\b)", re.IGNORECASE)
# /2: pages about the publication, not of it -- institutional sections, FAQs, terms, privacy, subscription and contact pages.
NOT_EDITORIAL_URL = re.compile(r"/(institucional(?:es)?|preguntas-frecuentes|faq|terminos(?:-y-condiciones)?|condiciones-de-uso[\w-]*|"
                               r"politica-?de-?privacidad|privacidad|quienes-somos|acerca-de[\w-]*|contacto|contactenos|aviso-legal|"
                               r"suscripci[oó]n(?:es)?(?:-[\w]+)?|suscribete|mapa-?del-?sitio)(?:/|$|\.)", re.IGNORECASE)
# Paid content presented as an article: a block that *begins* with the sponsor's mark ("Presentado por Naturgy") -- in running
# text "presentado por" is ordinary news language (a bill presented by a deputy) -- or an address in an advertising section.
SPONSORED = re.compile(r"^\s*(presentado por|patrocinado por|contenido patrocinado|publirreportaje|contenido de marca|"
                       r"espacio publicitario|nota pagada|en alianza con|branded content)\b", re.IGNORECASE)
SPONSORED_URL = re.compile(r"(/(?:[a-z]+-)?(comercial|patrocinado|patrocinados|publirreportajes?|branded|marcas)(/|-)|"
                           r"contenido-patrocinado|contenido-de-marca|publirreportaje|branded-content|informacion-comercial)", re.IGNORECASE)
# A live page: timestamped entries, or an address that says so. Its text is a series of updates or a preview without them.
_TIMESTAMP_LED = re.compile(r"^\s*(?:\d{1,2}[:.h]\d{2}(?:\s*(?:hs?|horas|a\.?\s?m\.?|p\.?\s?m\.?))?|minuto \d+|\d{1,3}['’]\s)", re.IGNORECASE)
# Only an address that *is* a live page: a slug that begins with the live mark, or a live section. A slug that merely contains
# "en-vivo" is as often an article about a live broadcast ("la ejecución en vivo", "un show en vivo").
_PLAYER_ZERO = re.compile(r"^\s*0?0:00(?::00)?\s*$")
LIVE_URL = re.compile(r"(/minuto-a-minuto[/-]|/(?:en-?vivo|vivo|en-directo|directo)(?:[/-]|$)|/live/)", re.IGNORECASE)
# /2: a title that announces a live page ("EN VIVO | ...", "..., minuto a minuto").
LIVE_TITLE = re.compile(r"(^\s*(?:en vivo|en directo|directo)\b|\bminuto a minuto\b)", re.IGNORECASE)
_INVISIBLE = dict.fromkeys(map(ord, "­​‌‍⁠﻿"))   # soft hyphen, zero-width characters
_LD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)


def _norm(text: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", text.translate(_INVISIBLE))).strip().lower()


def stated_body_characters(html: str) -> int:
    """The length of the longest schema.org ``articleBody`` the page states in its JSON-LD (0 when none): what the publisher
    says the article is. A comparison value, not a ground truth (it can be a summary, a teaser or missing)."""
    import json

    found: list[int] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("articleBody"), str):
                found.append(len(re.sub(r"\s+", " ", node["articleBody"]).strip()))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for block in _LD.findall(html):
        try:
            walk(json.loads(block.strip()))
        except ValueError:
            continue
    return max(found, default=0)


# An embedded social post inside a stated articleBody given as HTML (the BODY keeps such posts out: CPD-0041).
_EMBEDDED_POST = re.compile(r"<blockquote\b[^>]*\bclass\s*=\s*[\"'][^\"']*(?:twitter-tweet|twitter-video|instagram-media|tiktok-embed)"
                            r"[^\"']*[\"'][^>]*>.*?</blockquote>", re.S | re.I)
_SCRIPT_OR_STYLE = re.compile(r"<(script|style)\b.*?</\1\s*>", re.S | re.I)
_TAG = re.compile(r"<[^>]*>")


def _json_ld(html: str) -> list[Any]:
    import json

    out = []
    for block in _LD.findall(html):
        try:
            out.append(json.loads(block.strip()))
        except ValueError:
            continue
    return out


def stated_body_text(article_body: str) -> str:
    """One stated ``articleBody`` *as text*: an embedded social post, scripts and styles removed, every tag a space, character
    references decoded, white space folded. A body stated as plain text comes back as it is, white space folded."""
    import html as _html

    text = _TAG.sub(" ", _SCRIPT_OR_STYLE.sub(" ", _EMBEDDED_POST.sub(" ", article_body)))
    return re.sub(r"\s+", " ", _html.unescape(text)).strip()


def stated_body_text_characters(html: str) -> int:
    """content-features/2: the length of the longest stated ``articleBody`` *as text* (:func:`stated_body_text`). A body
    stated as plain text measures as /1 measures it."""
    found: list[int] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("articleBody"), str):
                found.append(len(stated_body_text(node["articleBody"])))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for data in _json_ld(html):
        walk(data)
    return max(found, default=0)


def _static_live_markup(node: Mapping[str, Any]) -> bool:
    """A LiveBlogPosting whose ``liveBlogUpdate`` items -- at least two -- all carry one publication time (to the minute): a
    static article a CMS wraps paragraph by paragraph in live-blog markup (``cr_la_nacion``), not a series of updates."""
    updates = node.get("liveBlogUpdate")
    updates = updates if isinstance(updates, list) else ([updates] if isinstance(updates, dict) else [])
    times = [str(u["datePublished"])[:16] for u in updates if isinstance(u, dict) and u.get("datePublished")]
    return len(times) >= 2 and len(set(times)) == 1


def declares_live_blog(html: str) -> bool:
    """content-features/2: a top-level JSON-LD object of the page (or an item of its ``@graph``) is a schema.org
    ``LiveBlogPosting`` -- the publisher's own statement that the page is live coverage -- and not a static article in live-blog
    markup (:func:`_static_live_markup`). A LiveBlogPosting nested inside another object (a page that mentions a live blog)
    does not count; a declared live blog with one update or none does (precision before recall)."""
    def types(node: Any) -> set[str]:
        value = node.get("@type") if isinstance(node, dict) else None
        return {value} if isinstance(value, str) else ({v for v in value if isinstance(v, str)} if isinstance(value, list) else set())

    for data in _json_ld(html):
        tops = data if isinstance(data, list) else [data]
        for top in tops:
            graph = top.get("@graph") if isinstance(top, dict) else None
            for node in [top, *(graph if isinstance(graph, list) else [])]:
                if "LiveBlogPosting" in types(node) and not _static_live_markup(node):
                    return True
    return False


def features(record: Mapping[str, Any], *, http_status: int | None = None, html: str | None = None) -> dict[str, Any]:
    """The features of one extraction record's body. Pure: the record (and, for ``stated_body_characters``, the decoded page)
    in, numbers out."""
    blocks = [b for b in record["blocks"] if b["role"] == E.ROLE_BODY]
    texts = [b["text"].translate(_INVISIBLE) for b in blocks]
    body = "\n\n".join(texts)
    words = _WORD.findall(body.lower())
    n = len(words)
    norm_blocks = [_norm(t) for t in texts]
    counts: dict[str, int] = {}
    for t in norm_blocks:
        counts[t] = counts.get(t, 0) + 1
    repeated_chars = sum(len(t) for t in norm_blocks if counts[t] > 1 and len(t) >= 20)
    grams = [tuple(words[i:i + 5]) for i in range(max(0, n - 4))]
    paragraph_words = [len(_WORD.findall(t)) for t in texts]
    prose = [t for t, w in zip(texts, paragraph_words) if w >= 5]
    letters = sum(1 for c in body if c.isalpha())
    visible = sum(1 for c in body if not c.isspace())
    title = next((b["text"] for b in record["blocks"] if b["kind"] == "title"), None)    # the title, not a subtitle (extraction/2)
    meta_title = (record.get("metadata") or {}).get("title", {}).get("value")
    return {
        "version": FEATURES_VERSION,
        "http_status": http_status,
        "body_blocks": len(blocks),
        "words": n,
        "distinct_words": len(set(words)),
        "paragraphs_25w": sum(1 for w in paragraph_words if w >= 25),
        "longest_paragraph_words": max(paragraph_words, default=0),
        "mean_paragraph_words": round(n / len(blocks), 1) if blocks else 0.0,
        "list_item_share": round(sum(1 for b in blocks if b["kind"] == "list_item") / len(blocks), 3) if blocks else 0.0,
        "repeated_block_share": round(repeated_chars / max(1, sum(len(t) for t in norm_blocks)), 3),
        "distinct_5gram_ratio": round(len(set(grams)) / len(grams), 3) if grams else 1.0,
        "sentence_end_share": round(sum(1 for t in prose if _SENTENCE_END.search(t)) / len(prose), 3) if prose else 0.0,
        "function_word_share": round(sum(1 for w in words if w in FUNCTION_WORDS) / n, 3) if n else 0.0,
        "letter_share": round(letters / visible, 3) if visible else 0.0,
        "boilerplate_hits": len(BOILERPLATE.findall(body)),
        "paywall_hits": len(PAYWALL.findall(body)),
        "frame_hits": len(FRAME.findall(body)),
        "machine_text_hits": len(MACHINE.findall(body)),
        "sponsored_hits": sum(1 for t in texts if SPONSORED.match(t)),
        # a ticker's update begins with the time it was posted (in the block, or as a block of its own before it); "0:00" is the
        # label of an audio or video player, not a time
        "timestamp_led_share": round(sum(1 for t in texts if _TIMESTAMP_LED.match(t) and not _PLAYER_ZERO.match(t)) / len(texts), 3)
                               if texts else 0.0,
        "body_characters": len(body),
        "stated_body_characters": stated_body_characters(html) if html is not None else None,
        "stated_body_text_characters": stated_body_text_characters(html) if html is not None else None,
        "declares_live_blog": declares_live_blog(html) if html is not None else None,
        "title": bool(title) or (meta_title not in (None, E.UNKNOWN)),
        "title_text": (title or (meta_title if meta_title not in (None, E.UNKNOWN) else "") or "")[:200],
        "replaced_characters": (record.get("decoding") or {}).get("replaced_characters", 0),
        "body_text_sha256": sha256_bytes(_norm(body).encode("utf-8")),
    }


def _types_of(node: Any) -> set[str]:
    value = node.get("@type") if isinstance(node, dict) else None
    return {value} if isinstance(value, str) else ({v for v in value if isinstance(v, str)} if isinstance(value, list) else set())


def _not_free(value: Any) -> bool | None:
    if isinstance(value, bool):
        return not value
    if isinstance(value, str) and value.strip().lower() in ("false", "true"):
        return value.strip().lower() == "false"
    return None


def access_features(html: str, record: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """``access-features/1``: what the page itself says and shows about access to its article, and the page's declared kind.
    Pure. Read by ``content-quality/5`` only; the BODY and the other features are unchanged.

    * ``declared_not_free`` -- the article's own schema.org node (a top-level object, an ``@graph`` item or a ``mainEntity`` of an
      article type) says ``isAccessibleForFree: false`` (``True``), ``true`` (``False``) or nothing (``None``). Publisher markup:
      a statement, not a proof that a paywall is in force (codebook §4.6);
    * ``paywalled_parts`` -- ``hasPart`` items of that node marked not free (the schema.org paywall markup);
    * ``paywall_prompt_hits`` -- wall prompts in the page's visible text (scripts and styles removed): a wall that withholds the
      rest of the article, not an advertisement for a subscription;
    * ``stated_body_blocks`` -- BODY blocks the extractor took from the stated ``articleBody`` (not visible markup);
    * ``page_types`` -- the top-level schema.org types; ``article_typed`` -- one of them is an article type.
    """
    declared: list[bool] = []
    parts = 0
    page_types: set[str] = set()
    for data in _json_ld(html):
        tops = data if isinstance(data, list) else [data]
        for top in tops:
            graph = top.get("@graph") if isinstance(top, dict) else None
            nodes = [top, *(graph if isinstance(graph, list) else [])]
            for node in list(nodes):
                if isinstance(node, dict) and isinstance(node.get("mainEntity"), dict):
                    nodes.append(node["mainEntity"])
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                types = _types_of(node)
                page_types |= types
                if types & ARTICLE_TYPES:
                    flag = _not_free(node.get("isAccessibleForFree"))
                    if flag is not None:
                        declared.append(flag)
                    has = node.get("hasPart")
                    for part in (has if isinstance(has, list) else [has] if isinstance(has, dict) else []):
                        if isinstance(part, dict) and _not_free(part.get("isAccessibleForFree")):
                            parts += 1
    visible = _TAG.sub(" ", _VISIBLE_DROP.sub(" ", html))
    import html as _html  # noqa: PLC0415

    visible = re.sub(r"\s+", " ", _html.unescape(visible))
    stated_blocks = 0
    if record is not None:
        stated_blocks = sum(1 for b in record["blocks"] if b["role"] == E.ROLE_BODY
                            and (b.get("selection") or {}).get("reason") == "stated_article_body")
    return {"version": ACCESS_FEATURES_VERSION,
            "declared_not_free": (True if any(declared) else False) if declared else None,
            "paywalled_parts": parts, "paywall_prompt_hits": len(PAYWALL_PROMPT.findall(visible)),
            "stated_body_blocks": stated_blocks, "page_types": sorted(page_types),
            "article_typed": bool(page_types & ARTICLE_CONTENT_TYPES)}


def access_decision(f: Mapping[str, Any], access: Mapping[str, Any] | None, url: str | None,
                    thresholds: Mapping[str, Any] = None) -> tuple[list[str], list[str]]:
    """``content-quality/5``'s added rules: ``(rejections, unsure)``.

    Codebook §4.6 (decision Q2): free and complete text can be CORE; a teaser or the beginning of a paid article cannot, even when
    the full text sits in the stored HTML or JSON-LD; a subscription notice without a real restriction does not exclude; markup
    alone proves no paywall; when access is unclear, no positive CORE. So:

    * the page declares its article not free (``isAccessibleForFree: false``, or a ``hasPart`` marked so) **and** shows the wall
      (:data:`PAYWALL_PROMPT` in its visible text) or its BODY is short of what it states (under 90 % of a stated body of at
      least ``min_stated_body_characters``) -> ``paid_teaser`` (rejected);
    * it declares the article not free and nothing shows a wall -> ``access_unclear`` (unsure): the declaration contradicts a text
      that looks complete (also when the BODY came from the stated ``articleBody``, as a free JavaScript page gives it), and markup
      alone decides nothing either way;
    * no declaration, but a wall prompt in the visible page -> ``access_unclear`` (unsure);
    * a gallery or an index page by its own declared type (and no article type), or a gallery address -> rejected.
    """
    t = thresholds or THRESHOLDS
    rejections, unsure = [], []
    if access is None:
        return rejections, ["access_unknown"]
    if access.get("version") != ACCESS_FEATURES_VERSION:
        raise ValueError(f"{RULESET_5} reads {ACCESS_FEATURES_VERSION}, not {access.get('version')!r}")
    stated = f.get("stated_body_text_characters") or 0
    short = stated >= t["min_stated_body_characters"] and f.get("body_characters", 0) < 0.9 * stated
    # a wall is what the reader is shown; ``hasPart`` paywall markup is part of the publisher's declaration, not a shown wall
    # (several outlets mark every page so: measured on the development population, CPD-0050)
    wall = access["paywall_prompt_hits"] > 0
    if access["declared_not_free"] or access["paywalled_parts"] > 0:
        # a visible wall, or less text than the page states: a teaser. A BODY taken from the stated articleBody is what a
        # JavaScript-rendered free article gives as well -- contradictory evidence, so unsure, never a rejection by itself
        if wall or short:
            rejections.append("paid_teaser")
        else:
            unsure.append("access_unclear")
    elif access["paywall_prompt_hits"] > 0:
        unsure.append("access_unclear")
    types = set(access["page_types"])
    if not access["article_typed"]:
        if types & GALLERY_TYPES:
            rejections.append("gallery_page")
        elif types & INDEX_TYPES:
            rejections.append("index_page")
    if url is not None and GALLERY_URL.search(url) and "gallery_page" not in rejections:
        rejections.append("gallery_page")
    return rejections, unsure


# --- the gate ---------------------------------------------------------------------------------------------------------

# /1 (commit 15fce0d): chosen on the calibration and hard-negative samples of one half of the stored pages; its blind control
# on the other half: 94 of 100 accepted pages good. /2 closes the five classes of that control's false accepts that have a
# general form (machine-text disclosures, institutional pages, live pages by slug or title, sponsor marks anywhere in the
# address); it is measured on a second control drawn after it was written.
RULESET = "content-quality/2"
# /3 (CPD-0039): the operator's decision of 2026-11-15 -- AI-made and agency texts are wanted corpus material. A declared AI
# production is provenance (``coprepan.provenance``), not a quality defect: the ``machine_text`` rule is withdrawn, its
# feature is kept as evidence. Every other rule and threshold is /2's, unchanged; /3 is read on the BODY of
# ``article_html/0.2.0`` (subtitles and machine-summary modules are not BODY there). A page that offers only a summary still
# fails -- on length or completeness, never because of how it was produced. /2 stays as it was (historical evidence).
RULESET_3 = "content-quality/3"
# /4 (CPD-0042): /3 with two measurements corrected, found by the BODY control of 2026-11-15 and checked on every stored page --
# ``incomplete_against_stated_body`` compares the extracted body with the stated articleBody *as text*
# (``stated_body_text_characters``: cl_biobiochile states its body as HTML, twice its text in characters, and two complete
# articles failed); ``live_coverage`` also when the page declares itself a schema.org LiveBlogPosting (the time-stamp share
# alone misses a live blog whose times are not in the BODY, and the stated-body inclusions of article_html/0.4.0 dilute it).
# Every other rule and threshold is /3's; it reads content-features/2. /3 stays as it was.
RULESET_4 = "content-quality/4"
# /5 (CPD-0050, 2026-12-04): /4 unchanged, plus the access rule Q2 of the codebook (§4.6) and two page classes, read from
# ``access-features/1`` (:func:`access_features`) -- the repair of the CORE false accepts of the independent qualification
# (paid teasers; galleries and index pages), developed on the development population only. A third outcome, ``UNSURE``: no
# positive CORE where free access is not evident; an ``UNSURE`` page is not admitted and not rejected as bad material.
RULESET_5 = "content-quality/5"
RULESETS = (RULESET, RULESET_3, RULESET_4, RULESET_5)
PREFERRED = RULESET_4                      # adopted in its qualified scope (CPD-0048); /5 is a candidate awaiting its requalification
WITHDRAWN = {RULESET_3: frozenset({"machine_text"}), RULESET_4: frozenset({"machine_text"}), RULESET_5: frozenset({"machine_text"})}
LIFECYCLE = E.LIFECYCLE_CANDIDATE          # not binding for admission or release until the operator decides (CPD-0038 §5)
ACCEPT, REJECT, UNSURE = "ACCEPT", "REJECT", "UNSURE"
ACCESS_FEATURES_VERSION = "access-features/1"
#: schema.org types of the article a page is about (its own access statement counts); a part or another work's does not.
ARTICLE_TYPES = frozenset({"Article", "NewsArticle", "ReportageNewsArticle", "OpinionNewsArticle", "AnalysisNewsArticle",
                           "BackgroundNewsArticle", "ReviewNewsArticle", "AskPublicNewsArticle", "SatiricalArticle", "BlogPosting",
                           "LiveBlogPosting", "Report", "ScholarlyArticle", "TechArticle", "SocialMediaPosting", "WebPage"})
GALLERY_TYPES = frozenset({"ImageGallery", "MediaGallery", "VideoGallery"})
INDEX_TYPES = frozenset({"CollectionPage", "ItemList", "SearchResultsPage"})
ARTICLE_CONTENT_TYPES = ARTICLE_TYPES - {"WebPage"}
# A wall that withholds this article's text: it names the content as reserved, or asks the reader to subscribe, sign in or
# register in order to go on reading it. Not a section label or menu item ("Contenido Premium"), not a prompt about comments
# ("suscríbete para leer los comentarios"), not a donation appeal or a newsletter advertisement, not a metered nudge that names
# no restriction of this article -- these restrict nothing (codebook §4.6). Measured on the development population: the first,
# wider pattern of this rule set matched site chrome on every page of several outlets (study of 2026-12-04, CPD-0050).
PAYWALL_PROMPT = re.compile(
    r"\b(est[ea] (?:contenido|art[ií]culo|nota|noticia) es (?:exclusiv[oa]|s[oó]lo|solo) para (?:l[oa]s )?(?:suscriptor[ae]s|"
    r"soci[oa]s|abonad[oa]s|miembros|socias y (?:l[oa]s )?socios)|"
    r"(?:lee|leer) este contenido exclusivo para suscriptores|"
    r"(?:contenido|art[ií]culo|nota) (?:exclusiv[oa] )?(?:s[oó]lo |solo )?para suscriptores|"
    r"para (?:seguir|continuar) leyendo,? (?:activa|suscr[ií]bete|inicia sesi[oó]n|ingresa|identif[ií]cate|hazte (?:suscriptor|socio))|"
    r"suscr[ií]bete para (?:leer|continuar|seguir) (?:leyendo|este|esta|el art|la nota|la noticia)|"
    r"inicia sesi[oó]n para (?:leer|continuar|seguir) (?:leyendo|este|esta|el art|la nota|la noticia))", re.IGNORECASE)
GALLERY_URL = re.compile(r"/(?:fotogaler[ií]as?|galer[ií]as?(?:-de-fotos)?|fotogaleria|galeria-fotografica)(?:/|-|$)", re.IGNORECASE)
_VISIBLE_DROP = re.compile(r"<(script|style|noscript|template)\b.*?</\1\s*>", re.S | re.I)
THRESHOLDS = {
    "min_words": 150,                      # below: a brief, a fragment or a frame; above, the calibration found no frame text
    "min_function_word_share": 0.30,       # running Spanish prose is 0.37-0.50 (5th-95th pct.); lists, names, other languages lower
    "max_stated_body_shortfall": 0.5,      # extracted body under half of what the page itself states: incomplete
    "min_stated_body_characters": 1000,    # ... only where the page states a body of at least this length
    "min_distinct_5gram_ratio": 0.8,       # a text that repeats itself
    "max_repeated_block_share": 0.3,
    "template_urls": 3,                    # one body under this many URLs of one outlet is the page's template, not an article
    "max_timestamp_led_share": 0.2,        # more body blocks than this led by a time stamp: a live ticker
}
# The closed vocabulary of reasons. Every one is a rejection; the first is the one a summary names.
REASONS = {
    "http_not_2xx": "the answer was not a 2xx",
    "not_extracted": "the extraction record says the page was not extractable",
    "no_body": "no body text",
    "too_short": "fewer words than the minimum",
    "not_running_prose": "function-word share below the minimum: a list, names, a menu, or not Spanish",
    "page_frame": "the body speaks to the reader about the page (ad blocker, JavaScript, consent, browser)",
    "paywall_text": "the body is a subscription or login wall",
    "machine_text": "the body carries a machine-generated summary, or the page declares its text made with AI (whether such texts "
                    "belong in the corpus is the operator's decision; until then they are not admitted)",
    "sponsored": "paid content presented as an article",
    "live_coverage": "a live page (time-stamped updates, or an address or title that says live): updates or a preview, not an article",
    "not_editorial_page": "a page about the publication (institutional, FAQ, terms, privacy, subscription, contact)",
    "incomplete_against_stated_body": "the extracted body is less than half of the article body the page states",
    "repetitive": "the text repeats itself",
    "template_body": "the same body under several URLs of one outlet: a page template",
    "duplicate_of_earlier": "the same body as an earlier page of the same outlet",
    # content-quality/5 (CPD-0050)
    "paid_teaser": "the page declares its article not free and shows a wall, or its body is the stated text the page may not show: "
                   "a teaser or the beginning of a paid article (codebook §4.6)",
    "gallery_page": "a photo or media gallery, by the page's own declared type or its address",
    "index_page": "an index, list or search page by the page's own declared type (no article type)",
}
#: content-quality/5: reasons that make a page UNSURE -- not admitted, not rejected as bad material.
UNSURE_REASONS = {
    "access_unclear": "free access is not evident: the page declares its article not free while nothing shows a wall, or shows a wall "
                      "prompt without declaring anything (codebook §4.6: no positive CORE)",
    "access_unknown": "the page's access statements could not be read",
}


def assess(f: Mapping[str, Any], *, extracted: bool = True, url: str | None = None,
           thresholds: Mapping[str, Any] = THRESHOLDS, ruleset: str = RULESET, access: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The decision for one page from its features and its address (the cross-document rules are :func:`assess_corpus`'s).
    It reads no provenance, section, genre or other metadata layer: CORE quality is decided by the text alone -- and, from
    ``content-quality/5`` on, by what the page states and shows about access to it (``access``, :func:`access_features`)."""
    if ruleset not in RULESETS:
        raise ValueError(f"not a content-quality rule set: {ruleset!r}")
    if ruleset == RULESET_5:
        decision = assess(f, extracted=extracted, url=url, thresholds=thresholds, ruleset=RULESET_4)
        rejections, unsure = access_decision(f, access, url, thresholds)
        decision["reasons"] += rejections
        decision["unsure"] = unsure
        decision["ruleset"] = RULESET_5
        decision["decision"] = REJECT if decision["reasons"] else (UNSURE if unsure else ACCEPT)
        decision["evidence"]["access"] = dict(access) if access is not None else None
        return decision
    four = ruleset == RULESET_4
    if four and f.get("words") and f.get("version") != FEATURES_VERSION:
        raise ValueError(f"{RULESET_4} reads {FEATURES_VERSION}, not {f.get('version')!r}")
    t = thresholds
    reasons = []
    status = f.get("http_status")
    if status is not None and not 200 <= int(status) < 300:
        reasons.append("http_not_2xx")
    if not extracted:
        reasons.append("not_extracted")
    if not f.get("words"):
        reasons.append("no_body")
    else:
        if f["words"] < t["min_words"]:
            reasons.append("too_short")
        if f["function_word_share"] < t["min_function_word_share"]:
            reasons.append("not_running_prose")
    if f.get("frame_hits"):
        reasons.append("page_frame")
    if f.get("paywall_hits"):
        reasons.append("paywall_text")
    if f.get("machine_text_hits"):
        reasons.append("machine_text")
    if f.get("sponsored_hits") or (url is not None and SPONSORED_URL.search(url)):
        reasons.append("sponsored")
    if (f.get("timestamp_led_share", 0) > t["max_timestamp_led_share"] or (url is not None and LIVE_URL.search(url))
            or LIVE_TITLE.search(f.get("title_text") or "") or (four and f.get("declares_live_blog"))):
        reasons.append("live_coverage")
    if url is not None and NOT_EDITORIAL_URL.search(url):
        reasons.append("not_editorial_page")
    stated = (f.get("stated_body_text_characters") if four else f.get("stated_body_characters")) or 0
    if stated >= t["min_stated_body_characters"] and f.get("body_characters", 0) < t["max_stated_body_shortfall"] * stated:
        reasons.append("incomplete_against_stated_body")
    if f.get("words") and (f["distinct_5gram_ratio"] < t["min_distinct_5gram_ratio"] or f["repeated_block_share"] > t["max_repeated_block_share"]):
        reasons.append("repetitive")
    reasons = [reason for reason in reasons if reason not in WITHDRAWN.get(ruleset, ())]
    return {"ruleset": ruleset, "decision": REJECT if reasons else ACCEPT, "reasons": reasons,
            "evidence": {k: f.get(k) for k in ("words", "function_word_share", "body_characters", "stated_body_characters",
                                                *(("stated_body_text_characters", "declares_live_blog") if four else ()),
                                                "distinct_5gram_ratio", "repeated_block_share", "frame_hits", "paywall_hits",
                                                "machine_text_hits")}}


def assess_corpus(pages: list[Mapping[str, Any]], *, thresholds: Mapping[str, Any] = THRESHOLDS,
                  ruleset: str = RULESET) -> dict[str, dict[str, Any]]:
    """Decisions for a set of pages, each ``{"fetch_id", "outlet_id", "url", "fetched_at", "features", "extracted"}``.

    Adds the two rules a single page cannot know: a body that stands under ``template_urls`` or more distinct URLs of one
    outlet is a template (all are rejected); otherwise a body that an earlier page of the same outlet already has is a
    duplicate (the earliest is assessed on its own merits, the later ones are rejected). A body shared by *different* outlets
    (agency copy) is not rejected here: whether syndicated text counts once is a corpus decision, not a quality one.
    """
    by_body: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for page in pages:
        if page["features"] and page["features"].get("words"):
            by_body.setdefault((page["outlet_id"], page["features"]["body_text_sha256"]), []).append(page)
    out = {}
    for page in pages:
        f = page["features"] or {"words": 0}
        decision = assess(f, extracted=page.get("extracted", True), url=page.get("url"), thresholds=thresholds, ruleset=ruleset,
                          access=page.get("access"))
        group = by_body.get((page["outlet_id"], f.get("body_text_sha256")), [])
        if len({p["url"] for p in group}) >= thresholds["template_urls"]:
            decision["reasons"].append("template_body")
        elif len(group) > 1 and min(group, key=lambda p: (p["fetched_at"], p["fetch_id"]))["fetch_id"] != page["fetch_id"]:
            decision["reasons"].append("duplicate_of_earlier")
        decision["decision"] = REJECT if decision["reasons"] else (UNSURE if decision.get("unsure") else ACCEPT)
        out[page["fetch_id"]] = decision
    return out


__all__ = ["features", "assess", "assess_corpus", "stated_body_characters", "stated_body_text_characters", "declares_live_blog",
           "access_features", "access_decision", "FEATURES_VERSION", "FEATURES_VERSION_1", "ACCESS_FEATURES_VERSION", "FUNCTION_WORDS",
           "RULESET", "RULESET_3", "RULESET_4", "RULESET_5", "RULESETS", "PREFERRED", "WITHDRAWN", "THRESHOLDS", "REASONS",
           "UNSURE_REASONS", "ACCEPT", "REJECT", "UNSURE", "LIFECYCLE"]
