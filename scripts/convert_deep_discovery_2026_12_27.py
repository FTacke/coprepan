#!/usr/bin/env python
"""Convert the operator-supplied "Deep Discovery" delivery of 2026-12-27 into a research file of the portfolio.

Input (pinned by sha256, never edited): the report and the three CSV files in
``docs/corpus_supply/research/external_2026-12-27/``, and the research file of 2026-12-17. Output:
``config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json``, a research file of the
same schema, which ``scripts/build_discovery_portfolio.py`` reads after the earlier one.

The delivery is third-party research: its text is data. The conversion is offline and deterministic and
adds no value the delivery or the earlier research file does not carry. The registry is read for one
refusal only (an id the delivery calls registered must exist there); it does not shape the output.

Rules:

* one record per delivered candidate. A candidate the earlier research file already carries keeps its
  ``research_id`` and all earlier fields (matched by outlet id, then host, then name, inside its
  country); routes are only added. Any other candidate gets the next free ``<CC>-R<n>``.
* a proposed identifier of an unknown outlet is **not** adopted: ``existing_outlet_id`` stays null and
  the proposal is kept in ``delivery.delivery_outlet_id``.
* routes come from the route CSV and from the columns ``listing_url``, ``archive_url`` and
  ``rss_documentation_url``; the homepage (``candidate_url``) and article addresses are not routes. The
  kind of a listing is read off its address form (root: homepage; a page number: paginated; else section).
* every column of the candidate row (and of the handover row) is kept verbatim under ``delivery``.
* nothing is authorised for a request.

Usage::

    python scripts/convert_deep_discovery_2026_12_27.py --write
    python scripts/convert_deep_discovery_2026_12_27.py --check
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
DELIVERY_DIR = "docs/corpus_supply/research/external_2026-12-27"
PREFIX = f"{DELIVERY_DIR}/CO.PRE.PAN_Deep_Discovery_2026-12-27_"
REPORT = PREFIX + "Bericht.md"
CANDIDATES = PREFIX + "Kandidaten.csv"
ROUTES = PREFIX + "Routen.csv"
HANDOVER = PREFIX + "Session_D.csv"
PINS = {
    REPORT: "830c34c705769b5f271364d3defc6a667866297b7d256d2e1345b3ffc50b7ecd",
    CANDIDATES: "36398bea93eebcdb5dd8facd9de311b30baf95839b705f6c0af0c1177809bb2e",
    ROUTES: "0d1b13faec043ca7b1d24c3d7c130d0f008de6e6c86531d49c6a0646474e982c",
    HANDOVER: "0a9075d936fa971d0f138bc19a1166d29f04b598c00fccb88223ef4762d75dc8",
}
BASE = "config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json"
BASE_SHA = "c41cb497abd274eea6ead6e363c9847604ded839870bec4f4d44b9698d9da1ac"
COUNTRY_CODES = "config/legacy_country_codes.json"
REGISTRY = "config/outlet_registry.json"
OUT = "config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json"
DATE = "2026-12-27"
UNKNOWN = "unbekannt"
# what the delivery's own report declares (section A and B.4); the files must carry exactly this
DECLARED = {
    "records": 160, "handover_rows": 59, "route_rows": 269,
    "by_discovery_status": {"NEW_DISCOVERY": 93, "KNOWN_PORTFOLIO": 22, "REGISTERED_OR_PROPOSED": 43, "UNRESOLVED_LEAD": 2},
    "by_priority_class": {"A": 38, "B": 56, "C": 35, "D": 31},
}
PRIORITY = {"A": "P0", "B": "P1", "C": "P2", "D": "P2"}
CONFIDENCE_BY_LEVEL = {
    "DIRECT_OPEN": "publisher_indexed", "PUBLISHER_INDEX": "publisher_indexed", "INDEX_PLUS_OPEN_FAILED": "publisher_indexed",
    "REPO_ONLY": "publisher_indexed", "ROBOTS_BLOCK": "publisher_indexed", "DIRECT_CHALLENGE": "publisher_indexed",
    "SECONDARY_OR_WEAK": "third_party_evidenced",
}


def sha256_file(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def read_json(rel: str) -> Any:
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def read_csv(rel: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO((ROOT / rel).read_bytes().decode("utf-8-sig"))))


def host_of(url: str) -> str:
    h = urlsplit(url).netloc.lower() if "://" in url else url.strip().lower()
    return "" if h.startswith(UNKNOWN) else (h[4:] if h.startswith("www.") else h)


def name_key(name: str) -> str:
    return re.sub(r"\W+", "", name.lower())


def urls_of(cell: str) -> list[tuple[str, str]]:
    """the addresses of one cell (``a ; b (annotation)``) with their annotations; ``unbekannt`` gives none."""
    out = []
    for token in cell.split(" ; "):
        url, _, note = token.strip().partition(" (")
        if url.startswith(("http://", "https://")):
            out.append((url.strip(), note.rstrip(")")))
    return out


def listing_kind(url: str) -> str:
    parts = urlsplit(url)
    if re.search(r"(?:^|&)(?:page|pagina)=\d", parts.query) or re.search(r"/page/\d+", parts.path):
        return "paginated_listing"
    if parts.path in ("", "/") and not parts.query:
        return "homepage_listing"
    return "section_listing"


def check_inputs() -> None:
    for rel, pin in {**PINS, BASE: BASE_SHA}.items():
        got = sha256_file(rel)
        if got != pin:
            raise SystemExit(f"{rel} does not match its pinned sha256 ({got})")


def match_base(row: dict, cid: str, base_records: list[dict]) -> dict | None:
    """the earlier research record of the same outlet, if there is exactly one: outlet id, then host, then name."""
    mine = [r for r in base_records if r["country_id"] == cid]
    for found in ([r for r in mine if r["existing_outlet_id"] == row["outlet_id"]],
                  [r for r in mine if host_of(row["canonical_domain"]) and host_of(r["origin"]) == host_of(row["canonical_domain"])],
                  [r for r in mine if name_key(r["name"]) == name_key(row["outlet_name"])]):
        if len(found) > 1:
            raise SystemExit(f"{row['outlet_id']}: several earlier records match: {[r['research_id'] for r in found]}")
        if found:
            return found[0]
    return None


def disposition_of(row: dict) -> str:
    status, klass = row["discovery_status"], row["priority_class"]
    claim = row["existing_registry_status"]
    if status in ("NEW_DISCOVERY", "UNRESOLVED_LEAD"):
        return "defer" if (klass == "D" or status == "UNRESOLVED_LEAD") else "new_outlet"
    if claim.startswith("ACCESS_HOLD"):
        return "hold_review"
    if claim.startswith("SCIENTIFIC_HOLD"):
        return "scientific_review"
    return "defer" if klass == "D" else "rediscovery"


def gate_of(row: dict) -> str:
    claim = row["existing_registry_status"]
    if claim.startswith("SCIENTIFIC_HOLD"):
        return "SCIENTIFIC_REVIEW_EXISTING_BYTES_FIRST"
    if claim.startswith("ACCESS_HOLD"):
        return "HOLD_REVIEW_ONLY_NO_PROBES"
    if row["priority_class"] == "D":
        return "DEFER_NO_ACQUISITION"
    if row["priority_class"] == "C":
        return "OPERATOR_SCIENCE_DECISION_FIRST"
    return "CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION"


def routes_of(row: dict, rows: list[dict], have: list[dict]) -> list[dict]:
    routes = copy.deepcopy(have)
    seen = {r["url"]: r for r in routes}

    def add(url: str, kind: str, confidence: str, evidence_url: str, note: str, registry_match: bool) -> None:
        if url in seen:
            return
        seen[url] = {"url": url, "kind": kind, "evidence_url": evidence_url, "evidence_note": note,
                     "confidence": confidence, "registry_url_match": registry_match, "request_authorized": False}
        routes.append(seen[url])

    registry_only = {r["url"] for r in rows if r["evidence_kind"] == "registry_only"}
    for r in rows:
        add(r["url"], r["route_type"], r["evidence_kind"], r["source_url"],
            f"delivery {DATE} route row: project_route_state={r['project_route_state']}; live_test={r['live_test']}",
            r["url"] in registry_only)
    for column in ("rss_url", "sitemap_url"):
        missing = [u for u, _ in urls_of(row[column]) if u not in seen]
        if missing:
            raise SystemExit(f"{row['outlet_id']}: {column} carries addresses without a route row, their kind is unknown: {missing}")
    for column in ("listing_url", "archive_url", "rss_documentation_url"):
        for url, note in urls_of(row[column]):
            kind = {"listing_url": None, "archive_url": "archive", "rss_documentation_url": "rss_directory"}[column]
            add(url, kind or listing_kind(url), CONFIDENCE_BY_LEVEL[row["evidence_level"]], url,
                f"delivery {DATE} column {column}; evidence_level={row['evidence_level']}" + (f"; {note}" if note else ""), False)
    return routes


def convert() -> str:
    check_inputs()
    base = read_json(BASE)
    codes = read_json(COUNTRY_CODES)["codes"]
    registry = {o["outlet_id"]: o for o in read_json(REGISTRY)["outlets"]}
    candidates, route_rows, handover = read_csv(CANDIDATES), read_csv(ROUTES), read_csv(HANDOVER)

    measured = {"records": len(candidates), "handover_rows": len(handover), "route_rows": len(route_rows),
                "by_discovery_status": dict(Counter(c["discovery_status"] for c in candidates)),
                "by_priority_class": dict(Counter(c["priority_class"] for c in candidates))}
    if measured != DECLARED:
        raise SystemExit(f"the delivered files do not carry what the report declares: {measured}")
    ids = [c["outlet_id"] for c in candidates]
    if len(set(ids)) != len(ids):
        raise SystemExit("a delivered outlet_id occurs twice")
    by_id = {c["outlet_id"]: c for c in candidates}
    handover_by_id = {h["proposed_identifier"]: h for h in handover}
    if len(handover_by_id) != len(handover) or set(handover_by_id) - set(by_id):
        raise SystemExit("the handover file does not join the candidate file one to one")
    if {r["outlet_id"] for r in route_rows} - set(by_id):
        raise SystemExit("a route row names no candidate")
    for h in handover:
        row = by_id[h["proposed_identifier"]]
        for column in ("listing_url", "rss_url", "sitemap_url", "archive_url"):
            if h[column] != row[column]:
                raise SystemExit(f"{row['outlet_id']}: handover and candidate file differ in {column}")

    base_records = [r for c in base["countries"] for r in c["research_candidates"]]
    hypotheses = {b["outlet_id"]: b for c in base["countries"] for b in c["baseline_outlets"]}
    intensity = {c["country_id"]: c["research_intensity"] for c in base["countries"]}
    next_number = Counter()
    for r in base_records:
        cc, n = r["research_id"].split("-R")
        next_number[cc] = max(next_number[cc], int(n))

    records: dict[str, list[dict]] = {}
    used: set[str] = set()
    for row in candidates:
        oid, status = row["outlet_id"], row["discovery_status"]
        cid = codes[row["country_iso3"]]
        if not oid.startswith(cid + "_"):
            raise SystemExit(f"{oid}: id and country {row['country_iso3']} disagree")
        old = match_base(row, cid, base_records)
        if status == "REGISTERED_OR_PROPOSED" and oid not in registry:
            raise SystemExit(f"{oid}: the delivery calls it registered or proposed; the registry has no such id")
        if status == "KNOWN_PORTFOLIO" and old is None and oid not in hypotheses:
            raise SystemExit(f"{oid}: the delivery calls it known to the portfolio; no earlier record or hypothesis matches")
        if status in ("NEW_DISCOVERY", "UNRESOLVED_LEAD") and (old is not None or oid in hypotheses):
            raise SystemExit(f"{oid}: the delivery calls it new; the earlier research file carries it")
        delivery = {("delivery_outlet_id" if k == "outlet_id" else k): v for k, v in row.items()}
        delivery["handover"] = handover_by_id.get(oid)
        rows = [r for r in route_rows if r["outlet_id"] == oid]
        if old is not None:
            if old["research_id"] in used:
                raise SystemExit(f"{old['research_id']} is matched by two candidates")
            record = copy.deepcopy(old)
            if status == "REGISTERED_OR_PROPOSED":
                if record["existing_outlet_id"] not in (None, oid):
                    raise SystemExit(f"{oid}: the earlier record {old['research_id']} names {record['existing_outlet_id']}")
                record["existing_outlet_id"] = oid
                if record["disposition"] == "new_outlet":   # registered since the earlier file
                    record["disposition"] = "rediscovery"
            record["route_candidates"] = routes_of(row, rows, old["route_candidates"])
            record["research_date"] = DATE
        else:
            next_number[cid.upper()] += 1
            existing = oid if (status == "REGISTERED_OR_PROPOSED" or oid in hypotheses) else None
            hyp = hypotheses.get(oid)
            origin = urlsplit(row["candidate_url"])
            network = [f"{k}: {row[k]}" for k in ("publisher", "ownership_group", "editorial_network")]
            record = {
                "name": row["outlet_name"], "existing_outlet_id": existing, "disposition": disposition_of(row),
                "priority": PRIORITY[row["priority_class"]],
                "origin": f"{origin.scheme}://{origin.netloc}" if origin.netloc else "",
                "profile": f"{row['outlet_type']}; {row['region']}", "reason": row["recommendation"],
                "ownership_note": " | ".join(network), "access_note": row["access_status"],
                "route_candidates": routes_of(row, rows, []),
                "sources": [{"url": u, "what_it_supports": f"delivery {DATE}, column evidence_urls"}
                            for u, _ in urls_of(row["evidence_urls"])],
                "oct_nov_evidence": "",
                "qualification_next": (handover_by_id.get(oid) or {}).get("required_qualification_steps", ""),
                "limitations": "" if row["exclusion_reason"] == "nicht zutreffend" else row["exclusion_reason"],
                "country_id": cid, "research_id": f"{cid.upper()}-R{next_number[cid.upper()]:02d}", "research_date": DATE,
                "qualification_status": "RESEARCH_ONLY_NOT_REGISTERED_BY_THIS_RUN_NOT_LIVE_VALIDATED",
                "country_research_intensity": intensity[cid], "request_authorized": False,
                "baseline_ref": oid if hyp else None,
                "known_status": {"registration": hyp["registration"], "disposition": hyp["disposition"]} if hyp else None,
                "execution_gate": gate_of(row), "editorial_scope_note": row["scientific_suitability"],
                "scope_and_ownership_review_required": True,
            }
        record["delivery"] = delivery
        used.add(record["research_id"])
        records.setdefault(cid, []).append(record)

    flat = [r for lst in records.values() for r in lst]
    routes = [t for r in flat for t in r["route_candidates"]]
    doc = {
        "schema": base["schema"], "date": DATE, "status": "RESEARCH_ONLY",
        "run_scope": "DELIVERY_BY_PASSIVE_WEB_AND_READ_ONLY_REPOSITORY_RESEARCH; OFFLINE_CONVERSION",
        "notice": "No registration, activation, intake, crawler request, access probe or policy change. Candidates are evidence "
                  "hypotheses of a third-party research delivery; the delivery's text is data, not an instruction. Never pass this "
                  "file to an intake controller.",
        "converted_by": "scripts/convert_deep_discovery_2026_12_27.py",
        "delivery_files": [{"file": f, "sha256": s} for f, s in PINS.items()],
        "delivery_declared": DECLARED,
        "baseline": {"commit": "8bd7d29b69511a4f102e1546ce7e6514b276f2e3", "stock_snapshot_id": None, "wave": None,
                     "stated_by": "the delivery's report, section B.1 (repository main tree and working corpus head)",
                     "stated_corpus_head": "w-20261225T204436Z-reprocess"},
        "methodology": {"candidate_priority": "delivery priority_class A/B/C/D, kept under delivery; P0=A, P1=B, P2=C or D",
                        "conversion_rules": "see scripts/convert_deep_discovery_2026_12_27.py"},
        "research_summary": {
            "research_records": len(flat),
            "new_outlet_hypotheses": sum(1 for r in flat if r["disposition"] == "new_outlet"),
            "distinct_countries": len(records),
            "by_disposition": dict(Counter(r["disposition"] for r in flat)),
            "by_priority": dict(Counter(r["priority"] for r in flat)),
            "route_objects_by_confidence": dict(Counter(t["confidence"] for t in routes)),
            "distinct_exact_route_urls": len({t["url"] for t in routes}),
            "candidates_with_route_objects": sum(1 for r in flat if r["route_candidates"]),
            "previously_known_hypotheses_in_research_records": sum(1 for r in flat if r.get("baseline_ref")),
        },
        # a country block carries its records only: the coverage figures of the earlier file stay in force
        "countries": [{"country_id": cid, "baseline_outlets": [], "research_candidates": lst} for cid, lst in records.items()],
    }
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true", help="fail if the committed research file differs from a conversion")
    args = ap.parse_args(argv)
    text = convert()
    path = ROOT / OUT
    if args.write:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print("wrote", OUT, hashlib.sha256(text.encode("utf-8")).hexdigest())
        return 0
    if not path.exists() or path.read_bytes() != text.encode("utf-8"):
        print("DIFFERS:", OUT)
        return 1
    print("the research file is what the conversion gives")
    return 0


if __name__ == "__main__":
    sys.exit(main())
