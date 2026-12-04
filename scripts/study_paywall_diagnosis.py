"""Paywall and access diagnosis on development pages (CPD-0052, operator brief 2026-12-04 §4). Offline, development population only.

    python scripts/study_paywall_diagnosis.py run --runtime <workspace> --out <diagnosis.json> [--outlets a,b,c]

Per outlet: how its pages state access (``isAccessibleForFree`` per page: constant or varying -- site-wide policy or article-level
statement), what ``hasPart`` paywall markup marks (its selectors, and whether the marked element exists in the page and holds the
article text), whether the stated articleBody is visible in the page view or only in the markup, visible wall prompts, paywall
technology named in the page (by script or class names), and the BODY the qualified extractor gets compared with the stated body.
Counts and ratios per outlet and per access-statement group only -- no page text is written.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import content_quality as Q, core_pipeline, docview, extraction as E  # noqa: E402
from scientific_pipeline import development_ids, extract, pages  # noqa: E402

OUTLETS = ("es_el_mundo", "cr_la_nacion", "es_el_correo", "ar_perfil", "es_abc", "uy_ladiaria", "co_semana", "uy_el_observador")
TECH = {"piano/tinypass": r"tinypass|piano\.io|tp\.experience|cxense", "poool": r"poool", "zephr": r"zephr", "pelcro": r"pelcro",
        "evolok": r"evolok", "laterpay": r"laterpay", "arc subs": r"arcsubs|arc-subs|ArcP|arcxp.*paywall", "fusion paywall": r"paywall",
        "metered": r"meter(ed)?[-_ ]?(wall|count)|contador de art", "premium class": r"class=\"[^\"]*premium[^\"]*\"",
        "subscriber class": r"class=\"[^\"]*(suscriptor|subscriber|socio)[^\"]*\"", "locked class": r"class=\"[^\"]*(locked|bloquead|restrict)[^\"]*\""}
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


def _fold(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def statements(html: str) -> dict:
    flags, parts, selectors = [], 0, []
    for data in Q._json_ld(html):
        tops = data if isinstance(data, list) else [data]
        for top in tops:
            graph = top.get("@graph") if isinstance(top, dict) else None
            nodes = [top, *(graph if isinstance(graph, list) else [])]
            for node in list(nodes):
                if isinstance(node, dict) and isinstance(node.get("mainEntity"), dict):
                    nodes.append(node["mainEntity"])
            for node in nodes:
                if isinstance(node, dict) and Q._types_of(node) & Q.ARTICLE_TYPES:
                    v = Q._not_free(node.get("isAccessibleForFree"))
                    if v is not None:
                        flags.append(v)
                    has = node.get("hasPart")
                    for part in (has if isinstance(has, list) else [has] if isinstance(has, dict) else []):
                        if isinstance(part, dict) and Q._not_free(part.get("isAccessibleForFree")):
                            parts += 1
                            if isinstance(part.get("cssSelector"), str):
                                selectors.append(part["cssSelector"])
    return {"declared": "not_free" if any(flags) else "free" if flags else "none", "parts": parts, "selectors": selectors}


def selector_present(html: str, selector: str) -> bool:
    """Whether a simple CSS selector (.class or #id) names an element of the page."""
    selector = selector.strip()
    if selector.startswith("."):
        return re.search(r'class="[^"]*\b' + re.escape(selector[1:]) + r'\b', html) is not None
    if selector.startswith("#"):
        return re.search(r'id="' + re.escape(selector[1:]) + '"', html) is not None
    return False


def run(arguments) -> int:
    from coprepan import content_quality  # noqa: F401,PLC0415

    workspace = core_pipeline.Workspace(arguments.runtime)
    wanted_outlets = set(arguments.outlets.split(",")) if arguments.outlets else set(OUTLETS)
    ids = development_ids()
    rows = []
    for record, path, entry in pages(workspace, ids):
        if record["outlet_id"] not in wanted_outlets:
            continue
        rec, _, html = extract(path, entry)
        if html is None or rec["outcome"] != E.OUTCOME_EXTRACTED:
            continue
        st = statements(html)
        f = Q.features(rec, http_status=record["response"]["status"], html=html)
        stated_words = 0
        for data in Q._json_ld(html):
            stack = [data]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if isinstance(node.get("articleBody"), str):
                        stated_words = max(stated_words, len(_fold(Q.stated_body_text(node["articleBody"]))))
                    stack += list(node.values())
                elif isinstance(node, list):
                    stack += node
        # the page as a reader sees it (docview: hidden elements flagged); hidden segments do not count as visible
        visible = " " + " ".join(" ".join(_fold(s["text"])) for s in docview.segments(html) if "hidden" not in s["flags"]) + " "
        stated_text = ""
        for data in Q._json_ld(html):
            stack = [data]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if isinstance(node.get("articleBody"), str) and len(node["articleBody"]) > len(stated_text):
                        stated_text = Q.stated_body_text(node["articleBody"])
                    stack += list(node.values())
                elif isinstance(node, list):
                    stack += node
        # share of the stated body's 6-word runs that are visible in the page view (not only in the markup)
        sw = _fold(stated_text)
        grams = [" ".join(sw[i:i + 6]) for i in range(0, max(0, len(sw) - 5), 6)]
        visible_share = round(sum(1 for g in grams if g in visible) / len(grams), 3) if grams and visible else None
        rows.append({"outlet_id": record["outlet_id"], "declared": st["declared"], "parts": st["parts"],
                     "selectors": sorted(set(st["selectors"])), "selector_present": any(selector_present(html, s) for s in st["selectors"]),
                     "prompt": len(Q.PAYWALL_PROMPT.findall(Q._TAG.sub(" ", Q._VISIBLE_DROP.sub(" ", html)))),
                     "tech": sorted(k for k, p in TECH.items() if re.search(p, html, re.I)),
                     "body_words": f["words"], "stated_words": stated_words,
                     "body_vs_stated": round(f["words"] / stated_words, 3) if stated_words else None,
                     "stated_visible_share": visible_share,
                     "stated_body_blocks": sum(1 for b in rec["blocks"] if b["role"] == E.ROLE_BODY
                                               and (b.get("selection") or {}).get("reason") == "stated_article_body"),
                     "section": (re.search(r"https?://[^/]+/([^/]+)/", record["request"]["requested_url"]) or [None, "_"])[1]})
    out = {}
    for outlet in sorted({r["outlet_id"] for r in rows}):
        mine = [r for r in rows if r["outlet_id"] == outlet]
        groups = {}
        for declared in ("not_free", "free", "none"):
            g = [r for r in mine if r["declared"] == declared]
            if not g:
                continue
            ratios = [r["body_vs_stated"] for r in g if r["body_vs_stated"] is not None]
            vis = [r["stated_visible_share"] for r in g if r["stated_visible_share"] is not None]
            groups[declared] = {"pages": len(g), "with_paywall_parts": sum(r["parts"] > 0 for r in g),
                                "selector_in_page": sum(r["selector_present"] for r in g), "wall_prompt": sum(r["prompt"] > 0 for r in g),
                                "body_from_stated_markup": sum(r["stated_body_blocks"] > 0 for r in g),
                                "median_body_vs_stated": statistics.median(ratios) if ratios else None,
                                "pages_body_under_90pct_of_stated": sum(x < 0.9 for x in ratios),
                                "median_stated_visible_share": statistics.median(vis) if vis else None,
                                "pages_stated_mostly_invisible": sum(x < 0.5 for x in vis),
                                "median_body_words": statistics.median([r["body_words"] for r in g]),
                                "sections": dict(Counter(r["section"] for r in g).most_common(6))}
        out[outlet] = {"pages": len(mine), "declaration_varies_between_pages": len({r["declared"] for r in mine}) > 1,
                       "declared": dict(Counter(r["declared"] for r in mine)), "selectors": dict(Counter(s for r in mine for s in r["selectors"])),
                       "tech": dict(Counter(t for r in mine for t in r["tech"])), "groups": groups}
    Path(arguments.out).write_text(json.dumps({"schema": "coprepan-paywall-diagnosis/v1", "population": "development_population_2026-11-16",
                                               "outlets": out}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for outlet, o in out.items():
        print(outlet, o["pages"], o["declared"], "varies" if o["declaration_varies_between_pages"] else "constant", list(o["tech"])[:5])
        for k, g in o["groups"].items():
            print("   ", k, {x: g[x] for x in ("pages", "with_paywall_parts", "selector_in_page", "wall_prompt", "median_body_vs_stated",
                                               "pages_body_under_90pct_of_stated", "median_stated_visible_share", "pages_stated_mostly_invisible")})
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--outlets", default=None)
    arguments = parser.parse_args(argv)
    return run(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
