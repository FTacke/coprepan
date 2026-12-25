"""``content-quality/9`` -- composed for one independent qualification (CPD-0073), reduced to what passed it. Pure.

``/8`` (``/5`` with two brand sections; its hidden-element rule **failed** and is switched off) plus, from the quality screen of release
``coprepan-csd-2026-12-22.001``:

* **paid content** the publisher itself marks, by the address of a section (:data:`PAID_PATHS`) or by a label of the page
  (:func:`paid_labels`) -- ``/5``'s reason ``sponsored``; two address families are not editorial pages (:data:`NOTICE_PATHS`);
* **service pages** that are not articles of running prose (:data:`SERVICE_PATHS`) -- reason ``service_page``;
* **three false exclusions** of ``/5`` undone: an address word such as ``/acuerdo-comercial-...`` is not a paid section, a slug
  that begins ``vivo-`` or ``directo-`` is not a live page, and the article list a diariocorreo.pe article carries does not make
  it an index page;
* **the declaration alone** of a host in :data:`ACCESS_HOSTS` no longer holds a page back (the mechanism of ``/6``). A host stays
  in the set only if the live observation of the qualification shows its pages complete.

Every rule family can be switched off by the qualification's outcome: :data:`DROPPED_FAMILIES` names those that failed (the
hidden-element rule of ``/8``: undeclared advertorials on El Observador; the ``Comercial`` content type of El Espectador: half of
the judged pages were not paid content). The frozen ``/5`` (``content_quality.py``) and the candidate ``/8`` are not edited.
"""

from __future__ import annotations

import html as _html
import re
from typing import Any, Mapping
from urllib.parse import urlsplit

from coprepan import content_quality as Q
from coprepan import content_quality_8 as Q8

RULESET_9 = "content-quality/9"
ACCESS_FEATURES_VERSION_3 = "access-features/3"

#: hosts whose "not free" declaration alone no longer makes a page UNSURE (mechanism of ``/6``). Perfil and La Nacion AR were
#: candidates and showed a metered wall (at the 15th and 13th load of one sequence)
ACCESS_HOSTS: frozenset[str] = frozenset({"www.semana.com"})
#: rule families removed after the qualification
DROPPED_FAMILIES: frozenset[str] = frozenset({"hidden", "espectador_commercial_type"})


def _rx(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


#: (family, host or None for every host, expression on the address path)
PAID_PATHS: tuple[tuple[str, str | None, re.Pattern[str]], ...] = (
    ("paid_section", None, _rx(r"^/brandstudio(-publishing-partner)?/")),
    ("paid_section", "www.eldiario.es", _rx(r"^/edcreativo/")),
    ("paid_section", "www.elheraldo.hn", _rx(r"^/brandedcontent/")),
    ("paid_section", "hoy.com.do", _rx(r"/espacio-pagado/")),
    ("paid_section", "www.primicias.ec", _rx(r"^/nota_comercial/")),
    ("paid_section", "crhoy.com", _rx(r"^/enterese/")),
    ("paid_section", "www.rionegro.com.ar", _rx(r"^/contenido-institucional/")),
    ("gambling_promotion", "www.14ymedio.com", _rx(r"^/blogs/juegos/")),
    ("gambling_promotion", None, _rx(r"mejores-casinos-online|casino-online-[^/]*top-10|-casino-en-linea|casinos-en-vivo|pin-up-casino")),
)
NOTICE_PATHS: tuple[tuple[str, str | None, re.Pattern[str]], ...] = (
    ("paid_notice", "www.lanacion.com.ar", _rx(r"^/avisos/funebres/")),
    ("paid_notice", "correodelcaroni.com", _rx(r"^/anuncios/publicidad/")),
)
SERVICE_PATHS: tuple[tuple[str, str | None, re.Pattern[str]], ...] = (
    ("lottery", "www.clarin.com", _rx(r"/loterias(-y-quinielas)?/")),
    ("lottery", "www.semana.com", _rx(r"/loterias(-y-quinielas)?/")),
    ("horoscope", None, _rx(r"/(horoscopos?|horoscopo-[a-z]+)/|/horoscopo-(de-)?(hoy|diario|semanal)")),
    ("exchange_rate_template", "www.clarin.com", _rx(r"/(dolar|euro)-(blue-)?hoy[^/]*(precio|cotiza)|/(dolar|euro)[^/]*-precio-(y-)?cotizacion")),
    ("weather_template", "www.clarin.com", _rx(r"/clima-hoy-[^/]*pronostico")),
    # round 2 (design amendment of 2026-12-25): the daily templates of La Nacion AR
    ("weather_template_ln", "www.lanacion.com.ar", _rx(r"/clima-en-[^/]*-hoy-cual-es-el-pronostico")),
    ("exchange_rate_template_ln", "www.lanacion.com.ar",
     _rx(r"^/economia/.*(dolar[^/]*-hoy-a-cuanto-cotiza|-hoy-precio-cotizacion)")),
)
#: ``/5``'s address rules without the two false matches
SPONSORED_URL_9 = _rx(r"(/(?:[a-z]+-)?(comercial|marcas)/|/(?:[a-z]+-)?(patrocinado|patrocinados|publirreportajes?|branded)(/|-)|"
                      r"contenido-patrocinado|contenido-de-marca|publirreportaje|branded-content|informacion-comercial)")
LIVE_URL_9 = _rx(r"(/minuto-a-minuto[/-]|/(?:en-?vivo|en-directo)(?:[/-]|$)|/(?:vivo|directo)(?:/|$)|/live/)")

_HIDDEN_BLOCKS = re.compile(r"<(script|style|noscript|template)\b.*?</\1\s*>", re.S | re.I)
_META = re.compile(r"<meta\b[^>]*>", re.I)
_ATTRIBUTE = re.compile(r"([\w:-]+)\s*=\s*(\"([^\"]*)\"|'([^']*)')")


def _meta(html: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for tag in _META.findall(html):
        attributes = {m.group(1).lower(): (m.group(3) if m.group(3) is not None else m.group(4)) for m in _ATTRIBUTE.finditer(tag)}
        name = attributes.get("name") or attributes.get("property")
        if name and "content" in attributes:
            out.setdefault(name.lower(), _html.unescape(attributes["content"]).strip())
    return out


def _lines(html: str) -> list[str]:
    """The texts between tags, scripts and styles removed."""
    return [line for line in (_html.unescape(part).strip() for part in re.split(r"<[^>]*>", _HIDDEN_BLOCKS.sub(" ", html))) if line]


def _nodes(data: Any):
    if isinstance(data, list):
        for item in data:
            yield from _nodes(item)
    elif isinstance(data, dict):
        yield data
        for value in data.values():
            yield from _nodes(value)


def paid_labels(html: str, url: str | None) -> list[str]:
    """The labels by which the page itself says it is paid content. Each is one publisher's own wording or markup."""
    host = (urlsplit(url).hostname or "") if url else ""
    found: set[str] = set()
    meta = _meta(html)
    for data in Q._json_ld(html):
        for node in _nodes(data):
            types = Q._types_of(node)
            if "AdvertiserContentArticle" in types:
                found.add("ld_advertiser_article")
            if types & Q.ARTICLE_TYPES:
                authors = node.get("author")
                for author in authors if isinstance(authors, list) else [authors]:
                    name = author.get("name") if isinstance(author, dict) else author
                    if isinstance(name, str) and re.fullmatch(r"brand ?studio|redacción comercial|metro content lab", name.strip(), re.I):
                        found.add("ld_brand_author")
                section = node.get("articleSection")
                for value in section if isinstance(section, list) else [section]:
                    if isinstance(value, str) and value.strip().lower() == "contenido patrocinado":
                        found.add("ld_sponsored_section")
    if host == "www.elespectador.com" and meta.get("cxenseparse:esp-tipo_de_contenido", "").lower() == "comercial":
        found.add("espectador_commercial_type")
    if host == "www.primicias.ec" and meta.get("article:section") == "Patrocinado":
        found.add("primicias_sponsored_section")
    if host == "www.rionegro.com.ar" and re.search(r"<body\b[^>]*class=[\"'][^\"']*contenido-patrocinado", html, re.I):
        found.add("rionegro_sponsored_template")
    lines = _lines(html)
    if host == "www.eluniversal.com.mx" and any(re.fullmatch(r"(Redactora?|Editora?)( de)? Branded Content", x, re.I) for x in lines):
        found.add("universal_branded_byline")
    if host == "www.lavanguardia.com" and any(x.startswith("Ofrecido por") for x in lines):
        found.add("vanguardia_offered_by")
    if host == "www.elnuevodia.com" and "PRESENTADO POR" in lines:
        found.add("endi_presented_by")
    if host == "www.lanacion.com.py" and "Patrocinado" in lines:
        found.add("lanacion_py_sponsored_line")
    if host == "crhoy.com" and any(x.upper() == "CONTENIDO PATROCINADO" for x in lines):
        found.add("crhoy_sponsored_line")
    return sorted(found)


def _family(table: tuple[tuple[str, str | None, re.Pattern[str]], ...], url: str | None) -> str | None:
    if url is None:
        return None
    parts = urlsplit(url)
    for family, host, pattern in table:
        if family not in DROPPED_FAMILIES and (host is None or parts.hostname == host) and pattern.search(parts.path):
            return family
    return None


def paid_family(url: str | None) -> str | None:
    return _family(PAID_PATHS, url)


def notice_family(url: str | None) -> str | None:
    return _family(NOTICE_PATHS, url)


def service_family(url: str | None) -> str | None:
    return _family(SERVICE_PATHS, url)


def access_features(html: str, record: Mapping[str, Any] | None = None, url: str | None = None) -> dict[str, Any]:
    """``access-features/3``: ``/2`` plus what the page says about payment (``paid_labels``) and its ``og:type``. ``url`` is the
    requested address; without it no host-bound label is read."""
    two = Q8.access_features(html, record)
    if "hidden" in DROPPED_FAMILIES:
        # every wall prompt of the page counts again, shown or not, as under ``/5``
        two = {**two, "paywall_prompt_hits": Q.access_features(html, record)["paywall_prompt_hits"], "hidden_paywall_prompt_hits": 0}
    return {**two, "version": ACCESS_FEATURES_VERSION_3, "paid_labels": paid_labels(html, url), "og_type": _meta(html).get("og:type")}


def _as_two(access: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if access is None:
        return None
    if access.get("version") != ACCESS_FEATURES_VERSION_3:
        raise ValueError(f"{RULESET_9} reads {ACCESS_FEATURES_VERSION_3}, not {access.get('version')!r}")
    return {**access, "version": Q8.ACCESS_FEATURES_VERSION_2}


def _apply(decision: dict[str, Any], f: Mapping[str, Any], url: str | None, access: Mapping[str, Any] | None) -> dict[str, Any]:
    decision = dict(decision, ruleset=RULESET_9)
    reasons, unsure = list(decision["reasons"]), list(decision.get("unsure", []))
    host = (urlsplit(url).hostname or "") if url else ""
    found: dict[str, Any] = {}
    # --- false exclusions of /5 ---
    if url is not None and "false_exclusions" not in DROPPED_FAMILIES:
        if "sponsored" in reasons and not f.get("sponsored_hits") and not Q8.branded_content(url) and not SPONSORED_URL_9.search(url):
            reasons = [x for x in reasons if x != "sponsored"]
        if ("live_coverage" in reasons and Q.LIVE_URL.search(url) and not LIVE_URL_9.search(url)
                and not Q.LIVE_TITLE.search(f.get("title_text") or "") and not f.get("declares_live_blog")
                and f.get("timestamp_led_share", 0) <= Q.THRESHOLDS["max_timestamp_led_share"]):
            reasons = [x for x in reasons if x != "live_coverage"]
        if ("index_page" in reasons and host == "diariocorreo.pe" and urlsplit(url).path.rstrip("/").endswith("-noticia")
                and set((access or {}).get("page_types", ())) & Q.INDEX_TYPES == {"ItemList"}):
            reasons = [x for x in reasons if x != "index_page"]
    # --- paid content, notices, service pages ---
    family = paid_family(url)
    labels = [] if "paid_label" in DROPPED_FAMILIES else list((access or {}).get("paid_labels", ()))
    labels = [label for label in labels if label not in DROPPED_FAMILIES]
    if (family or labels) and "sponsored" not in reasons:
        reasons.append("sponsored")
    if family or labels:
        found.update({"paid_family": family, "paid_labels": labels})
    for name, reason in ((notice_family(url), "not_editorial_page"), (service_family(url), "service_page")):
        if name:
            found[reason] = name
            if reason not in reasons:
                reasons.append(reason)
    # --- the declaration alone, on a verified host ---
    if ("access_unclear" in unsure and host in ACCESS_HOSTS and access is not None
            and (access["declared_not_free"] or access["paywalled_parts"] > 0) and access["paywall_prompt_hits"] == 0):
        unsure = [x for x in unsure if x != "access_unclear"]
        found["declaration_not_a_restriction"] = host
    decision["reasons"], decision["unsure"] = reasons, unsure
    decision["evidence"] = dict(decision["evidence"], access=dict(access) if access is not None else None, **found)
    decision["decision"] = Q.REJECT if reasons else (Q.UNSURE if unsure else Q.ACCEPT)
    return decision


def assess(f: Mapping[str, Any], *, extracted: bool = True, url: str | None = None,
           access: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One page, as :func:`coprepan.content_quality.assess`; ``access`` comes from this module's :func:`access_features`."""
    return _apply(Q8.assess(f, extracted=extracted, url=url, access=_as_two(access)), f, url, access)


def assess_corpus(pages: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """A set of pages, as :func:`coprepan.content_quality.assess_corpus` (templates and duplicates are ``/5``'s)."""
    eight = Q8.assess_corpus([{**page, "access": _as_two(page.get("access"))} for page in pages])
    out = {}
    for page in pages:
        out[page["fetch_id"]] = _apply(eight[page["fetch_id"]], page["features"] or {"words": 0}, page.get("url"), page.get("access"))
    return out


__all__ = ["RULESET_9", "ACCESS_FEATURES_VERSION_3", "ACCESS_HOSTS", "DROPPED_FAMILIES", "PAID_PATHS", "NOTICE_PATHS",
           "SERVICE_PATHS", "SPONSORED_URL_9", "LIVE_URL_9", "paid_labels", "paid_family", "notice_family", "service_family",
           "access_features", "assess", "assess_corpus"]
