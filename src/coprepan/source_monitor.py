"""Source quality profiles and drift detection (CPD-0045; ``source-profile/1``, ``drift-check/1``).

**Profile.** For each source -- an outlet, and within it every section (the first path segment of the address) with enough pages
-- and each time window, the distribution of page metrics measured on the stored pages with the preferred candidates: BODY words
(running text, ``text-types/1``), the presence of title, subtitle, subheadings and captions, the CORE decision, the BODY status,
the share of pages whose BODY falls short of the stated articleBody, the share of excluded template blocks, the share of
time-led blocks. A profile is versioned and derived; it decides nothing.

**Drift.** Two windows of one source are compared metric by metric: a share by a two-proportion z statistic, a median by a robust
z (median shift over 1.4826 x the earlier window's MAD). A metric beyond ``Z_TRIGGER`` with at least ``MIN_PAGES`` pages in both
windows is an **anomaly**: a trigger for diagnosis, not a verdict -- a legitimate editorial change (a new section, a redesign that
keeps the text) looks the same at first. Anomalies feed the maintenance workflow: diagnosis -> repair as a new version ->
regression on stored pages -> requalification -> an adoption decision. Nothing here changes an extractor or a record.

**Holds.** ``config/monitoring/source_holds.json`` lists sources whose documents of a period are held from a release while a
diagnosis runs -- a label read at selection time, never a deletion; independent sources are not affected.
"""

from __future__ import annotations

import json
import math
import re
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping
from urllib.parse import urlsplit

PROFILE_VERSION = "source-profile/1"
DRIFT_VERSION = "drift-check/1"
HOLDS_SCHEMA = "coprepan-source-holds/v1"
HOLDS_PATH = "config/monitoring/source_holds.json"
Z_TRIGGER = 3.0
MIN_PAGES = 8
MIN_SECTION_PAGES = 10
SHARES = ("title", "subtitle", "subheading", "caption", "core_accept", "bq_clean", "bq_incomplete", "bq_not_article",
          "bq_residual_suspect", "stated_shortfall", "template_hit", "time_led")
MEDIANS = ("body_words",)
_REPOSITORY = Path(__file__).resolve().parents[2]


def section_of(url: str) -> str:
    path = [p for p in urlsplit(url).path.split("/") if p]
    first = path[0].lower() if path else ""
    return first if re.fullmatch(r"[a-z][a-z\-]{1,40}", first) else "_other"


def page_metrics(record: Mapping[str, Any], typed: Mapping[str, Any], features: Mapping[str, Any] | None, core: str | None,
                 body_quality: str | None) -> dict[str, Any]:
    """One page's metrics from its record, its typed units, its content features and decisions (all derived elsewhere)."""
    kinds = {u["text_type"] for u in typed["units"]}
    body_words = sum(u["words"] for u in typed["units"] if u["text_type"] == "body")
    stated = (features or {}).get("stated_body_text_characters") or 0
    blocks = record["blocks"]
    body = [b for b in blocks if b["role"] == "body"]
    return {"body_words": body_words, "title": "title" in kinds, "subtitle": "subtitle" in kinds, "subheading": "subheading" in kinds,
            "caption": "caption" in kinds, "core_accept": core == "ACCEPT", "bq_clean": body_quality == "clean",
            "bq_incomplete": body_quality == "incomplete", "bq_not_article": body_quality == "not_article",
            "bq_residual_suspect": body_quality == "residual_suspect",
            "stated_shortfall": stated >= 1000 and (features or {}).get("body_characters", 0) < 0.8 * stated,
            "template_hit": any((b.get("selection") or {}).get("reason") == "outlet_template" for b in blocks),
            "time_led": bool(body) and (features or {}).get("timestamp_led_share", 0) > 0.2}


def profile(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """The profile of a set of pages: shares and the median / MAD of the BODY words."""
    rows = list(rows)
    out: dict[str, Any] = {"version": PROFILE_VERSION, "pages": len(rows)}
    for k in SHARES:
        out[k] = round(sum(1 for r in rows if r[k]) / len(rows), 4) if rows else None
    for k in MEDIANS:
        v = [r[k] for r in rows]
        if v:
            med = statistics.median(v)
            out[k] = {"median": med, "mad": statistics.median(abs(x - med) for x in v), "p25": sorted(v)[len(v) // 4],
                      "p75": sorted(v)[3 * len(v) // 4]}
    return out


def profiles(rows: Iterable[Mapping[str, Any]], window_of) -> dict[str, dict[str, Any]]:
    """Profiles per source key (``outlet`` and ``outlet/section`` with enough pages) and window (``window_of(row)``)."""
    groups: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    rows = list(rows)
    for r in rows:
        w = window_of(r)
        groups[(r["outlet_id"], w)].append(r)
        groups[(f"{r['outlet_id']}/{r['section']}", w)].append(r)
    out: dict[str, dict[str, Any]] = defaultdict(dict)
    for (key, w), members in sorted(groups.items()):
        if "/" in key and len(members) < MIN_SECTION_PAGES:
            continue
        out[key][w] = profile(members)
    return dict(out)


def drift(earlier: Mapping[str, Any], later: Mapping[str, Any]) -> dict[str, Any]:
    """The anomalies between two profiles of one source (``INSUFFICIENT_DATA`` under ``MIN_PAGES`` in either)."""
    n1, n2 = earlier["pages"], later["pages"]
    if n1 < MIN_PAGES or n2 < MIN_PAGES:
        return {"version": DRIFT_VERSION, "state": "INSUFFICIENT_DATA", "pages": [n1, n2], "anomalies": []}
    anomalies = []
    for k in SHARES:
        p1, p2 = earlier[k], later[k]
        pooled = (p1 * n1 + p2 * n2) / (n1 + n2)
        se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
        z = (p2 - p1) / se if se > 0 else (0.0 if p1 == p2 else math.inf)
        if abs(z) >= Z_TRIGGER:
            anomalies.append({"metric": k, "earlier": p1, "later": p2, "z": round(z, 2) if math.isfinite(z) else "inf"})
    for k in MEDIANS:
        a, b = earlier[k], later[k]
        scale = 1.4826 * a["mad"]
        z = (b["median"] - a["median"]) / scale if scale > 0 else 0.0
        if abs(z) >= Z_TRIGGER:
            anomalies.append({"metric": k, "earlier": a["median"], "later": b["median"], "z": round(z, 2)})
    return {"version": DRIFT_VERSION, "state": "ANOMALY" if anomalies else "OK", "pages": [n1, n2], "anomalies": anomalies}


def holds(root: Path = _REPOSITORY) -> list[dict[str, Any]]:
    """The held sources (an empty list is valid; a missing or foreign file is a refusal)."""
    path = root / HOLDS_PATH
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != HOLDS_SCHEMA or not isinstance(data.get("holds"), list):
        raise ValueError(f"{HOLDS_PATH}: not a {HOLDS_SCHEMA} register")
    return data["holds"]


def is_held(outlet_id: str, fetched_at: str, register: Iterable[Mapping[str, Any]]) -> dict[str, Any] | None:
    """The hold that covers a document (outlet and fetch time inside ``[from, to)``; ``to`` open while unset), or None."""
    for h in register:
        if h["outlet_id"] == outlet_id and h["from"] <= fetched_at and (not h.get("to") or fetched_at < h["to"]):
            return dict(h)
    return None


__all__ = ["page_metrics", "profile", "profiles", "drift", "holds", "is_held", "section_of", "PROFILE_VERSION", "DRIFT_VERSION",
           "Z_TRIGGER", "MIN_PAGES"]
