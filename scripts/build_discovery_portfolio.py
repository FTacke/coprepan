#!/usr/bin/env python
"""Offline builder of the source discovery portfolio (Session_Discovery, 2026-12-17; delivery of 2026-12-27).

Joins the pinned research files (2026-12-17 and the converted delivery of 2026-12-27; RESEARCH_ONLY) with the repository's own
evidence (registry, dispositions, October readiness, IN5 plan, scientific stock, holds) and writes

* ``config/source_discovery/portfolio/portfolio_inventory_<version>.json``  -- the deduplicated, prioritised
  candidate inventory: the known hypotheses (ledger), the research records and their routes, each with
  a finding class, a qualification state, a decision, the next step and the approvals it needs;
* ``config/source_discovery/portfolio/qualification_program_<version>.json`` -- the ordered live-qualification
  program (tranches, stage ladder, gates, request caps taken from a precedent);
* ``docs/corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_<version>.md`` -- a generated reading aid.

It makes **no network access** and activates nothing. Nothing it writes is a registration, an
authorization or a measurement of an outlet: a research route stays ``NOT_PROBED``. Every entry carries a
stable ``entry_key`` and an ``entry_hash``, so a later research file is joined by key and only changed
entries need a new review (``--delta``).

Rules ``discovery-portfolio-rules/3`` follow CPD-0080: a population profile (exile, state, business, university, weekly,
investigative, regional, low volume) is recorded metadata and no reason to hold a candidate back; news agencies are not
collected; holds and open preconditions stay. The builder also derives the qualification plan (tier and reason per
candidate, waves with the precedent request caps) and checks every planned address against the recorded access holds and
the registry. Nothing in that plan is authorised.

Usage::

    python scripts/build_discovery_portfolio.py --write
    python scripts/build_discovery_portfolio.py --check
    python scripts/build_discovery_portfolio.py --delta <older portfolio_inventory file>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PORTFOLIO_DIR = "config/source_discovery/portfolio"
INPUTS = f"{PORTFOLIO_DIR}/inputs.json"
VERSION = "2026-12-17.1"
SCHEMA_INVENTORY = "coprepan-discovery-portfolio/v1"
SCHEMA_PROGRAM = "coprepan-discovery-qualification-program/v1"
RULES_VERSION = "discovery-portfolio-rules/3"
BALANCE_RULE = "balance-ordinal/2"
UNASSIGNED_TRANCHE = "U_NEW_RESEARCH_UNASSIGNED"
REGIONAL_SCOPES = ("REGIONAL", "NATIONAL", "NOT_ESTABLISHED")

# --- closed vocabularies --------------------------------------------------------------------------------
FINDING_CLASSES = ("NEW_SOURCE", "REDISCOVERY", "CHANNEL_ADDITION", "SCIENTIFIC_PROBLEM", "ACCESS_HOLD")
STATES = (
    "SCIENTIFIC_HOLD_ACTIVE", "ACCESS_HOLD_OCTOBER", "ACCESS_HOLD_WAVE", "POLICY_LIMIT_UNRESOLVED",
    "SCIENTIFIC_USABILITY_OPEN", "PRODUCTIVE_IN_STOCK", "REGISTERED_NOT_YET_YIELDING",
    "PROPOSED_IDENTITY_OR_CHANNEL_OPEN", "HYPOTHESIS_NOT_IN_REGISTRY", "NEW_UNREGISTERED", "DEFERRED",
    "PRODUCTIVE_SINCE_BASELINE", "ACCESS_HOLD_SINCE_BASELINE",
)
DECISIONS = (
    "SCIENTIFIC_REVIEW_ON_EXISTING_BYTES", "HOLD_RESPECTED_NO_PROBE", "DEFERRED_NO_ACQUISITION",
    "QUALIFY_CHANNELS_OF_REGISTERED_OUTLET", "RESOLVE_IDENTITY_THEN_QUALIFY",
    "PROPOSE_REGISTRATION_THEN_QUALIFY", "ADD_ROUTES_TO_PRODUCTIVE_OUTLET",
    "ADD_ROUTES_CONCENTRATION_LIMITED", "ACTIVE_NO_NEW_QUALIFICATION", "ADMITTED_AWAITS_COLLECTION_PLAN",
    "NOT_COLLECTED_NEWS_AGENCY",
)
# one per record of a delivery; assigned by the review layer, checked by the builder
PORTFOLIO_STATUSES = ("ACTIVE", "ADMITTED_NOT_YET_COLLECTED", "REGISTERED_TECHNICAL_PROBLEM", "KNOWN_UNQUALIFIED", "NEW",
                      "HELD_OR_EXCLUDED", "NEWS_AGENCY_NOT_COLLECTED")
HOLD_REASON_KINDS = (
    "ACCESS_HOLD", "SCIENTIFIC_HOLD", "ACCESS_RESTRICTION", "SUBSCRIPTION_OR_ACCESS_UNCLEAR", "RESEARCH_OBSERVED_BLOCK",
    "IDENTITY_OPEN", "DEFERRED_IDENTITY", "CLOSED_OR_NO_CHANNEL", "ACTIVITY_NOT_EVIDENCED",
    "WRITTEN_ARTICLES_NOT_EVIDENCED", "INDEPENDENCE_AND_WRITTEN_TEXT_OPEN", "OWN_PRODUCTION_NOT_PROFESSIONAL",
)
NOT_LIVE = ("SCIENTIFIC_REVIEW_ON_EXISTING_BYTES", "HOLD_RESPECTED_NO_PROBE", "DEFERRED_NO_ACQUISITION",
            "ACTIVE_NO_NEW_QUALIFICATION", "ADMITTED_AWAITS_COLLECTION_PLAN", "NOT_COLLECTED_NEWS_AGENCY")
LEDGER_STATUSES = (
    "SCIENTIFIC_HOLD", "ACCESS_HOLD", "CLOSED_UNSUITABLE", "LEGAL_HOLD", "NO_ORIGIN",
    "PRODUCTIVE_WITH_SCIENTIFIC_USABILITY_PROBLEM", "QUALIFIED_PRODUCTIVE", "REGISTERED_IN_PLAN_NO_ITEMS",
    "REGISTERED_NOT_IN_LAST_PLAN", "PROPOSED_OPEN", "HYPOTHESIS_NO_EVIDENCED_CHANNEL", "OTHER",
)
APPROVALS = {
    "G_REG": "registration of the outlet by an applied, operator-reviewed registration proposal (precedent: gate O-11, scripts/apply_registration_proposal.py)",
    "G_LIVE": "an operator authorization for a named, capped live qualification (precedent: config/operator_authorizations/, config/access_checks/)",
    "G_BACKFILL": "a separate authorization for archive or backfill acquisition of October and November 2026",
    "G_HOLD": "a decision of the hold owner; a research hit never lifts a hold",
    "G_SCI": "Session_E scientific requalification (a hold stays until a documented requalification)",
    "G_RULE": "a reviewed candidate rule written from preserved listing bytes (config/candidate_rules.json)",
    "G_IDENT": "identity, origin and publisher imprint documented against the publisher's own pages (offline desk work)",
    "G_INTAKE": "a wave plan and an intake authorisation for a collection window; a qualification or an admission authorises no collection",
}

# --- recorded properties (CPD-0080; the registry's vocabulary) ------------------------------------------------
PROPERTIES = {
    "exile_press": ("yes", "no", "unverified"),
    "institutional_control": ("commercial", "nonprofit", "cooperative", "university", "religious", "party", "trade_union", "state", "unverified"),
    "editorial_control": ("government_directed", "state_aligned", "not_government_directed", "unverified"),
    "media_type": ("newspaper", "news_magazine", "digital_native", "broadcaster", "news_agency", "unverified"),
    "publication_rhythm": ("continuous", "daily", "weekly", "periodical", "unverified"),
    "thematic_profile": ("general", "business_economy", "investigative", "other_specialised", "unverified"),
}
PROPERTY_STATUSES = ("documented", "claimed_unverified", "not_established")

# --- qualification plan ----------------------------------------------------------------------------------------
PRIORITY_COUNTRIES = ("ni", "mx")
COUNTRY_ORDER = ("ni", "mx", "cl", "uy", "sv", "bo", "cr")
WAVE_SIZE = 24
TIERS = {
    "T1_PRIORITY_COUNTRY": "Mexico and Nicaragua with an evidenced route and no open precondition (CPD-0080: these two first)",
    "T2_HIGHEST_STATED_VALUE": "other countries: general or business news newsroom with an evidenced route that the delivery ranks A",
    "T3_FURTHER_NEWSROOMS": "other countries: general or business news newsroom with an evidenced route, ranked below A by the delivery",
    "T4_LOWER_EXPECTED_TEXT": "other countries with an evidenced route: broadcaster, weekly or periodical, investigative or specialised title (less written text or a text-type check is expected; admitted like the others)",
    "T5_CLEAR_FIRST": "no evidenced route, an open precondition or an address on a held origin: not in a wave until that is cleared",
}
TIER_CRITERIA = [
    "scientific value: priority country first; within Mexico a region not yet covered by an earlier candidate or an already collected outlet; then the delivery's priority class",
    "expected yield: an ordinal expectation from the claimed media type, rhythm and thematic profile, never a number and never a reason for exclusion",
    "effort: the best evidenced route (feed, sitemap or date archive; then listing page; then homepage only; then none) and open preconditions",
]
STAGE_LADDER = [
    {"stage": "S0", "name": "offline desk", "network": False,
     "content": "identity, origin and publisher imprint; publisher group and independence; hold cross-check against config/monitoring/source_holds.json, the October access holds and the readiness file; registration or channel proposal drafted; URL classes hub, service and video excluded; candidate-rule request written",
     "gate_to_enter": None},
    {"stage": "S1", "name": "authorization and policy state", "network": False,
     "content": "an operator authorization record names the outlets, request caps, window and quiet windows; the acquisition policy state is read (external_acquisition is enabled only inside an armed, authorized run); unregistered outlets are registered first",
     "gate_to_enter": ["G_REG", "G_LIVE"]},
    {"stage": "S2", "name": "live channel qualification", "network": True,
     "content": "robots evidence and the channel documents of the named routes; items with usable addresses and their dates are counted from preserved bytes; a technical access control stops that path and is recorded as a hold",
     "gate_to_enter": ["G_LIVE"]},
    {"stage": "S3", "name": "live item sample", "network": True,
     "content": "a small item-page sample per outlet, preserved raw with verified fixity; archive routes only under G_BACKFILL",
     "gate_to_enter": ["G_LIVE", "G_BACKFILL (archive routes only)"]},
    {"stage": "S4", "name": "offline evaluation", "network": False,
     "content": "extraction replay without network; Session_E CORE and BODY sample; reuse and syndication check; qualified BODY words per request; October, November and December coverage; hold reasons and errors",
     "gate_to_enter": ["G_SCI"]},
    {"stage": "S5", "name": "decision", "network": False,
     "content": "operator decision on registration, wave-plan inclusion and any backfill; nothing is inferred from a technical 2xx",
     "gate_to_enter": ["operator"]},
]
REQUEST_CAP_PRECEDENT = {
    "requests_per_outlet_incl_robots_and_redirects": 18,
    "article_requests_per_outlet": 8,
    "source": "config/operator_authorizations/2026-11-14_weekend-qualification.json (DOA-2026-11-14-2), 'normale Live-Stichproben'",
    "status": "sourced precedent, proposed for reuse; the cap of a new authorization is the operator's decision",
}

# --- route kinds ----------------------------------------------------------------------------------------
STANDARD = {"rss", "news_sitemap", "sitemap", "sitemap_index"}
DATE_ADDRESSABLE = {"date_archive", "daily_archive", "month_archive", "monthly_archive", "dated_daily_listing",
                    "date_filter_archive", "paginated_monthly_archive"}
PAGINATED = {"paginated_listing", "paginated_section", "paginated_author_listing"}
SECTION = {"section_page", "section_listing", "homepage_listing"}
SELECTIVE = {"author_listing", "paginated_author_listing", "tag_listing", "topic_listing"}
ARCHIVE_OTHER = {"archive", "archive_index", "section_archive", "edition_listing"}
EVIDENCE_ONLY = {"rss_directory", "print_archive_reference", "dated_listing_snapshot"}

DATE_IN_URL = re.compile(r"(?:19|20)\d\d[-/]\d\d")
OPEN_PATTERN = re.compile(
    r"offen|nicht (?:gekl|gesichert|erhoben|weiter|vollst|belegt)|steht aus|ausstehend|verifizier|abgleich|"
    r"vor (?:Aufnahme|Registrierung|Gewichtung)|im Review|zu prüfen|prüfen|klären|erfassen|dokumentieren",
    re.IGNORECASE)
SELF_INDEPENDENT = re.compile(r"unabhängig", re.IGNORECASE)


# --- small helpers --------------------------------------------------------------------------------------
def read_bytes(rel: str) -> bytes:
    return (ROOT / rel).read_bytes()


def read_json(rel: str) -> Any:
    return json.loads(read_bytes(rel).decode("utf-8"))


def sha256_file(rel: str) -> str:
    return hashlib.sha256(read_bytes(rel)).hexdigest()


def git_blob_sha1(rel: str) -> str:
    data = read_bytes(rel)
    return hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()


def host_of(url: str) -> str:
    h = urlsplit(url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def form_key(url: str) -> str:
    parts = urlsplit(url)
    path = re.sub(r"\d+", "#", parts.path)
    query = ",".join(sorted(k.split("=")[0] for k in parts.query.split("&") if k))
    return f"{host_of(url)}{path}?{query}" if query else f"{host_of(url)}{path}"


def canon(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def entry_hash(obj: Any) -> str:
    # provenance (which files carried the record) is not content: a record re-issued unchanged keeps its hash and its review
    # the qualification plan is excluded as well: its order moves when another record changes
    body = {k: v for k, v in obj.items() if k not in ("entry_hash", "research_revisions", "qualification_plan")}
    return hashlib.sha256(canon(body).encode("utf-8")).hexdigest()[:16]


def dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


# --- load -----------------------------------------------------------------------------------------------
def load_research(inputs: dict) -> dict:
    records: dict[str, dict] = {}
    hypotheses: dict[str, dict] = {}
    countries: dict[str, dict] = {}
    revisions: dict[str, list[str]] = defaultdict(list)
    meta: list[dict] = []
    by_file: dict[str, dict] = {}
    for spec in inputs["research_files"]:
        rel = spec["file"]
        digest = sha256_file(rel)
        if digest != spec["sha256"]:
            raise SystemExit(f"research file {rel} does not match its pinned sha256 ({digest})")
        doc = read_json(rel)
        meta.append({"file": rel, "sha256": digest, "date": doc.get("date"), "status": doc.get("status"),
                     "baseline_commit": doc["baseline"]["commit"], "stock_snapshot_id": doc["baseline"]["stock_snapshot_id"],
                     "wave": doc["baseline"]["wave"], "research_summary_declared": doc["research_summary"]})
        f_hyp: dict[str, dict] = {}
        f_rec: dict[str, dict] = {}
        for c in doc["countries"]:
            cid = c["country_id"]
            countries.setdefault(cid, {}).update({k: v for k, v in c.items() if k not in ("baseline_outlets", "research_candidates")})
            for b in c["baseline_outlets"]:
                hypotheses[b["outlet_id"]] = dict(b, country_id=cid)
                f_hyp[b["outlet_id"]] = dict(b, country_id=cid)
            for r in c["research_candidates"]:
                # a later file supersedes an earlier one only for the record it carries (same research_id)
                records[r["research_id"]] = r
                f_rec[r["research_id"]] = r
                revisions[r["research_id"]].append(rel)
        by_file[rel] = {"hypotheses": f_hyp, "records": f_rec, "declared": doc["research_summary"],
                        "baseline": doc["baseline"], "n_countries": len(doc["countries"])}
        meta[-1]["recommended_review_batches"] = doc.get("recommended_review_batches", [])
    return {"records": records, "hypotheses": hypotheses, "countries": countries, "meta": meta, "by_file": by_file,
            "revisions": dict(revisions), "baseline": read_json(inputs["research_files"][-1]["file"])["baseline"]}


def load_repo(inputs: dict) -> dict:
    ev = inputs["repository_evidence"]
    reg = read_json(ev["registry"])
    outlets = {o["outlet_id"]: o for o in reg["outlets"]}
    disp = {d["outlet_id"]: d for d in read_json(ev["dispositions"])["dispositions"]}
    plan = read_json(ev["wave_plan"])
    stock = read_json(ev["stock"])
    holds = read_json(ev["scientific_holds"])["holds"]
    ready = read_json(ev["october_readiness"])
    return {"registry": outlets, "dispositions": disp, "plan": {o["outlet_id"]: o for o in plan["outlets"]},
            "stock": stock, "holds": holds, "readiness": ready, "paths": ev,
            "access_holds_now": read_json(ev["access_holds_current"]),
            "evidence_sha": {k: sha256_file(v) for k, v in ev.items()}}


# --- reconciliation -------------------------------------------------------------------------------------
def reconcile(res: dict, repo: dict, inputs: dict) -> dict:
    """Checks in four groups; only a MISMATCH fails the build.

    * FILE_INTERNAL  -- each research file against its own declared summary (counts are measured, never typed in here);
    * FROZEN_BASELINE -- claims about the repository at the time of a research file (expected numbers live in
      inputs.json ``frozen_baselines``). If the pinned evidence file has legitimately changed since, a difference
      is reported as DRIFT, not as an error;
    * INVARIANT -- always true: nothing is authorized for requests;
    * OBSERVED_NOW -- what the repository says today (no expectation); ATTENTION marks a finding to review.
    """
    checks: list[dict] = []
    sha_now = repo["evidence_sha"]

    def add(cid: str, group: str, claim: str, expected: Any, observed: Any, depends: tuple = (), pins: dict | None = None,
            source: str | None = None) -> None:
        if expected is None and group == "OBSERVED_NOW":
            result = "OBSERVED"
        elif expected == observed:
            result = "PASS"
        elif group == "FROZEN_BASELINE" and pins is not None and any(pins.get(k) != sha_now.get(k) for k in depends):
            result = "DRIFT"
        elif group == "OBSERVED_NOW":
            result = "ATTENTION"
        else:
            result = "MISMATCH"
        checks.append({"id": cid, "group": group, "claim": claim, "expected": expected, "observed": observed,
                       "result": result, "source": source})

    reg = repo["registry"]
    # --- FILE_INTERNAL: every research file against its own declared summary
    hyp: dict[str, dict] = {}
    for n, (rel, f) in enumerate(res["by_file"].items(), 1):
        d, rec = f["declared"], f["records"]
        hyp.update(f["hypotheses"])
        routes_f = [t for r in rec.values() for t in r["route_candidates"]]
        counted = {
            "research_records": len(rec),
            "new_outlet_hypotheses": sum(1 for r in rec.values() if r["disposition"] == "new_outlet"),
            "distinct_countries": f["n_countries"],
            "by_disposition": dict(Counter(r["disposition"] for r in rec.values())),
            "by_priority": dict(Counter(r["priority"] for r in rec.values())),
            "route_objects_by_confidence": dict(Counter(t["confidence"] for t in routes_f)),
            "distinct_exact_route_urls": len({t["url"] for t in routes_f}),
            "candidates_with_route_objects": sum(1 for r in rec.values() if r["route_candidates"]),
            "previously_known_hypotheses_in_research_records": sum(1 for r in rec.values() if r.get("baseline_ref")),
        }
        for k, v in counted.items():
            if k in d:
                add(f"I{n}:{k}", "FILE_INTERNAL", f"{rel}: declared '{k}' equals the records it carries", d[k], v, source=rel)
        bad_known = []
        for r in rec.values():
            ref, ks = r.get("baseline_ref"), r.get("known_status")
            if ref is None:
                if ks is not None:
                    bad_known.append(r["research_id"])
                continue
            h = hyp.get(ref)
            if h is None or ks is None or ks["registration"] != h["registration"] or ks["disposition"] != h["disposition"]:
                bad_known.append(r["research_id"])
        add(f"I{n}:known_status", "FILE_INTERNAL", f"{rel}: known_status of each record equals its baseline hypothesis in the same or an earlier file",
            [], sorted(bad_known), source=rel)
        names = {re.sub(r"\W+", "", h["name"].lower()): i for i, h in hyp.items()}
        dup_names = sorted(f"{r['research_id']}:{r['name']}" for r in rec.values()
                           if r.get("existing_outlet_id") is None and re.sub(r"\W+", "", r["name"].lower()) in names
                           and names[re.sub(r"\W+", "", r["name"].lower())].split("_")[0] == r["country_id"])
        add(f"I{n}:new_names", "FILE_INTERNAL", f"{rel}: no 'new' source has the name of a known hypothesis of its own country",
            [], dup_names, source=rel)

    # --- FROZEN_BASELINE: claims about the repository at the time of a research file
    for spec in inputs.get("frozen_baselines", []):
        rel = spec["research_file"]
        f = res["by_file"].get(rel)
        if f is None:
            continue
        pins, exp = spec["evidence_pins"], spec["expected"]
        hyp, rec, base = f["hypotheses"], f["records"], f["baseline"]

        def fadd(cid, claim, expected, observed, depends=()):
            add(cid, "FROZEN_BASELINE", claim, expected, observed, tuple(depends), pins, source=rel)

        fadd("R01", "known hypotheses of the file", exp["hypotheses"], len(hyp))
        fadd("R02", "registry outlets at the baseline", exp["registry_outlets"], len(reg), ["registry"])
        fadd("R03", "registered registry outlets at the baseline", exp["registered_outlets"],
             sum(1 for o in reg.values() if o.get("registration_status") == "registered"), ["registry"])
        fadd("R04", "the dispositions file has one entry per known hypothesis", sorted(hyp), sorted(repo["dispositions"]), ["dispositions"])
        bad_disp = sorted(i for i, h in hyp.items() if repo["dispositions"].get(i, {}).get("disposition") != h["disposition"])
        fadd("R05", "baseline disposition of each hypothesis equals the dispositions file", [], bad_disp, ["dispositions"])
        in_reg = {i for i in hyp if i in reg}
        bad_reg = sorted(i for i, h in hyp.items()
                         if (h["registration"] == "not_in_registry") != (i not in reg)
                         or (i in reg and h["registration"] != reg[i].get("registration_status")))
        fadd("R06", "baseline registration state equals the registry", [], bad_reg, ["registry"])
        fadd("R07", "hypotheses not in the registry", exp["hypotheses_not_in_registry"], len(hyp) - len(in_reg), ["registry"])
        fadd("R08", "outlets in the IN5 plan", exp["wave_plan_outlets"], len(repo["plan"]), ["wave_plan"])
        bad_plan = sorted(i for i, h in hyp.items() if bool(h["in_wave_plan"]) != (i in repo["plan"]))
        fadd("R09", "in_wave_plan equals membership in the IN5 plan", [], bad_plan, ["wave_plan"])
        fadd("R10", "registered hypotheses absent from the IN5 plan (absence in that plan only; earlier plans are not examined)",
             exp["registered_not_in_wave_plan"],
             sum(1 for i, h in hyp.items() if h["registration"] == "registered" and i not in repo["plan"]), ["wave_plan", "registry"])
        st = repo["stock"]
        fadd("R11", "stock: counted BODY words", base["observed_totals"]["stock_body_words"], st["total_body_words"], ["stock"])
        fadd("R12", "stock: documents", base["observed_totals"]["stock_documents"], st["total_documents"], ["stock"])
        fadd("R13", "stock: outlets with words", base["observed_totals"]["stock_outlets_positive"], st["outlets_with_words"], ["stock"])
        fadd("R14", "stock: months", base["observed_totals"]["stock_months"], st["month_words_total"], ["stock"])
        bad_stock = sorted(i for i, h in hyp.items()
                           if (h["stock"] or {}).get("body_words", 0) != st["outlets"].get(i, {}).get("body_words", 0))
        fadd("R15", "per-outlet counted BODY words equal the stock result", [], bad_stock, ["stock"])
        hold_ids = sorted(h["outlet_id"] for h in repo["holds"])
        seen_holds = sorted(i for i, h in hyp.items() if h["scientific_hold"])
        fadd("R16", "scientific holds of the baseline equal config/monitoring/source_holds.json", hold_ids, seen_holds, ["scientific_holds"])
        held_hosts = ({host_of(u) for u in repo["readiness"]["held_origins"]}
                      | {host_of(u) for u in repo["readiness"]["held_urls"]})
        held_ids = set(repo["readiness"]["holds"])
        bad_held = sorted(i for i, h in hyp.items()
                          if bool(h["oct_held"]) != (i in held_ids)
                          or (h["oct_held"] and not ({host_of(o) for o in h["origins"]} & held_hosts)))
        fadd("R17", "October access-hold flags equal the hold list of the readiness file, and each held outlet's origin host is a held origin or carries a held URL",
             [], bad_held, ["october_readiness"])
        fadd("R18", "outlets with an October access hold", exp["october_held_outlets"], sum(1 for h in hyp.values() if h["oct_held"]), ["october_readiness"])
        reg_urls = defaultdict(set)
        for o in reg.values():
            for ch in o.get("channels", []):
                for u in ch.get("url_history", []):
                    reg_urls[u["url"]].add(o["outlet_id"])
        bad_match = sorted(f"{rid}:{t['url']}" for rid, r in rec.items() for t in r["route_candidates"]
                           if bool(t.get("registry_url_match")) != (t["url"] in reg_urls))
        fadd("R23", "registry_url_match of each route equals presence of the url in a registry channel", [], bad_match, ["registry"])
        known_hosts = defaultdict(set)
        for i, h in hyp.items():
            for o in h["origins"]:
                known_hosts[host_of(o)].add(i)
        for i, o in reg.items():
            for origin in o.get("web_origins", []) or []:
                known_hosts[host_of(origin)].add(i)
        collisions = sorted(f"{rid}:{host_of(r['origin'])}" for rid, r in rec.items()
                            if r.get("existing_outlet_id") is None and host_of(r["origin"]) in known_hosts)
        fadd("R24", "no 'new' source shares an origin host with a known hypothesis or registry outlet", [], collisions, ["registry"])

    # --- INVARIANT: nothing is authorized, in any file, merged state
    add("V01", "INVARIANT", "no research record is authorized for requests", 0,
        sum(1 for r in res["records"].values() if r["request_authorized"]))
    add("V02", "INVARIANT", "no route is authorized for requests", 0,
        sum(1 for r in res["records"].values() for t in r["route_candidates"] if t["request_authorized"]))

    # --- OBSERVED_NOW: the repository today, no expectation
    st = repo["stock"]
    add("D01", "OBSERVED_NOW", "registry outlets now", None, len(reg))
    add("D02", "OBSERVED_NOW", "registered registry outlets now", None,
        sum(1 for o in reg.values() if o.get("registration_status") == "registered"))
    add("D03", "OBSERVED_NOW", "outlets in the IN5 plan now", None, len(repo["plan"]))
    add("D04", "OBSERVED_NOW", "stock now: counted BODY words / documents / outlets with words", None,
        [st["total_body_words"], st["total_documents"], st["outlets_with_words"]])
    add("D05", "OBSERVED_NOW", "scientific holds now", None, len(repo["holds"]))
    hyp_all = res["hypotheses"]
    new_hosts = {r["research_id"]: host_of(r["origin"]) for r in res["records"].values() if r.get("existing_outlet_id") is None}
    reg_hosts = defaultdict(set)
    for i, o in reg.items():
        for origin in o.get("web_origins", []) or []:
            reg_hosts[host_of(origin)].add(i)
    add("D06", "OBSERVED_NOW", "a research record without an outlet id now shares its origin host with a registry outlet (reclassify it)", [],
        sorted(f"{rid}:{h}" for rid, h in new_hosts.items() if h in reg_hosts))
    # drift since the research baseline (information: legitimate changes after the research file)
    drift = {
        "registration_changed": sorted(i for i, h in hyp_all.items()
                                       if (reg[i].get("registration_status") if i in reg else "not_in_registry") != h["registration"]),
        "plan_membership_changed": sorted(i for i, h in hyp_all.items() if bool(h["in_wave_plan"]) != (i in repo["plan"])),
        "scientific_hold_changed": sorted(set(i for i, h in hyp_all.items() if h["scientific_hold"])
                                          ^ {h["outlet_id"] for h in repo["holds"]}),
        "registry_outlets_unknown_to_the_research": sorted(set(reg) - set(hyp_all)),
    }
    return {"checks": checks, "mismatches": [c["id"] for c in checks if c["result"] == "MISMATCH"],
            "drift": [c["id"] for c in checks if c["result"] == "DRIFT"],
            "attention": [c["id"] for c in checks if c["result"] == "ATTENTION"],
            "drift_since_baseline": drift}


def status_checks(inv: dict, review: dict, plan: dict) -> list[dict]:
    """Checks on the records of a delivery, which need the built records: the review layer gives each reviewed one
    exactly one portfolio status; nothing held, excluded, undecided or already collected is queued for a new
    qualification (a collected outlet may only get added routes)."""
    records = inv["research_records"]
    delivered = [x for x in records if "delivery" in x]
    statuses = review.get("portfolio_status", {}).get("records", {})
    missing = sorted(x["research_id"] for x in delivered
                     if x["tranche"] != UNASSIGNED_TRANCHE and x["portfolio_status"] not in PORTFOLIO_STATUSES)
    stray = sorted(set(statuses) - {x["research_id"] for x in delivered})
    queued = sorted(x["research_id"] for x in delivered if x["decision"] not in NOT_LIVE and (
        x["portfolio_status"] in ("HELD_OR_EXCLUDED", "NEWS_AGENCY_NOT_COLLECTED", "ADMITTED_NOT_YET_COLLECTED")
        or (x["portfolio_status"] == "ACTIVE" and not x["decision"].startswith("ADD_ROUTES"))))
    unkinded = sorted(x["research_id"] for x in delivered if x["portfolio_status"] == "HELD_OR_EXCLUDED"
                      and x["portfolio_status_reason_kind"] not in HOLD_REASON_KINDS)
    planned = {e["research_id"] for w in plan["waves"] for e in w["outlets"]}
    by_id = {x["research_id"]: x for x in records}
    agencies = sorted(i for i in planned if by_id[i]["recorded_properties"]["media_type"]["value"] == "news_agency")
    on_hold = sorted(e["research_id"] for w in plan["waves"] for e in w["outlets"] if e["hold_check"]["blocked_by"])
    doubled = sorted(e["research_id"] for w in plan["waves"] for e in w["outlets"] if e["identity_check"]["host_collisions"])
    same_name = sorted(f"{e['research_id']}:{o}" for w in plan["waves"] for e in w["outlets"] for o in e["identity_check"]["name_matches"])
    contradicted = sorted(f"{x['research_id']}:{k}" for x in delivered for k, v in x["recorded_properties"].items() if v.get("contradicts_review"))
    unfit = sorted(x["research_id"] for x in delivered if (
        x["portfolio_status"] in ("ACTIVE", "ADMITTED_NOT_YET_COLLECTED", "REGISTERED_TECHNICAL_PROBLEM")
        and x["registry_status_now"] != "registered")
        or (x["portfolio_status"] == "NEW" and x["registry_status_now"] != "not_in_registry"))

    def check(cid: str, group: str, claim: str, expected: Any, observed: Any) -> dict:
        result = "OBSERVED" if expected is None else "PASS" if expected == observed else "MISMATCH"
        return {"id": cid, "group": group, "claim": claim, "expected": expected, "observed": observed,
                "result": result, "source": None}

    return [
        check("V03", "INVARIANT", "every reviewed record of a delivery has exactly one portfolio status", [], missing),
        check("V04", "INVARIANT", "every portfolio status belongs to a record of a delivery", [], stray),
        check("V05", "INVARIANT", "nothing held, excluded, admitted or already collected and no news agency is queued for a new qualification", [], queued),
        check("V06", "INVARIANT", "no outlet of a wave has its origin or a named route on a held origin or a held address", [], on_hold),
        check("V07", "INVARIANT", "no outlet of a wave shares a host with another registry outlet or another candidate", [], doubled),
        check("V08", "INVARIANT", "every held record of a delivery carries a reason kind of the closed vocabulary", [], unkinded),
        check("V09", "INVARIANT", "no news agency is in a wave", [], agencies),
        check("D08", "OBSERVED_NOW", "a name of a planned outlet equals a registry outlet's name in the same country (check the identity)", None, same_name),
        check("D09", "OBSERVED_NOW", "a property of the review layer differs from the registry (the registry value is shown)", None, contradicted),
        check("D07", "OBSERVED_NOW", "delivery records whose portfolio status does not fit the registry of today (review them)", None, unfit),
    ]


# --- classification -------------------------------------------------------------------------------------
def classify_route(t: dict, decision: str) -> tuple[str, list[str]]:
    kind, conf = t["kind"], t["confidence"]
    if decision == "HOLD_RESPECTED_NO_PROBE":
        return "BLOCKED_BY_ACCESS_HOLD", ["G_HOLD"]
    if decision == "SCIENTIFIC_REVIEW_ON_EXISTING_BYTES":
        return "NOT_USEFUL_UNTIL_SCIENTIFIC_REQUALIFICATION", ["G_SCI"]
    if decision == "DEFERRED_NO_ACQUISITION":
        return "DEFERRED", []
    if decision == "NOT_COLLECTED_NEWS_AGENCY":
        return "NOT_COLLECTED", []
    if decision == "ADMITTED_AWAITS_COLLECTION_PLAN":
        return "EXISTING_QUALIFICATION_NO_RETEST", ["G_INTAKE"]
    if decision == "ACTIVE_NO_NEW_QUALIFICATION":
        return "ACTIVE_OUTLET_NO_NEW_ROUTE_WORK", []
    needs = ["G_LIVE"]
    if conf == "third_party_evidenced":
        return "CONFIRM_FIRST_PARTY_ROUTE_FIRST", ["G_IDENT"] + needs
    if kind in EVIDENCE_ONLY:
        return "EVIDENCE_ONLY", []
    if t.get("registry_url_match") and conf == "registry_only":
        return "EXISTING_REGISTERED_CHANNEL", needs
    if kind in STANDARD:
        return "CHANNEL_QUALIFICATION_CANDIDATE", needs
    if kind in DATE_ADDRESSABLE:
        if not DATE_IN_URL.search(t["url"]):
            # labelled date-addressable by the research, but the address carries no date: a listing, not an archive by date
            return "LISTING_RULE_CANDIDATE", needs + ["G_RULE"]
        return "ARCHIVE_CANDIDATE_Q4", needs + ["G_BACKFILL", "G_RULE"]
    if kind in SELECTIVE:
        return "SELECTIVE_SECONDARY_ROUTE", needs + ["G_RULE"]
    if kind in PAGINATED or kind in SECTION or kind in ARCHIVE_OTHER:
        return "LISTING_RULE_CANDIDATE", needs + ["G_RULE"]
    return "UNCLASSIFIED", needs


def build(res: dict, repo: dict, review: dict) -> tuple[dict, dict]:
    rec, hyp, countries = res["records"], res["hypotheses"], res["countries"]
    stock = repo["stock"]
    plan_ids = set(repo["plan"])
    tags = review["special_profiles"]
    groups = review["publisher_groups"]

    # country ranks
    attain = {cid: c["coverage"]["words"] / 2_000_000 for cid, c in countries.items()}
    country_rank = {cid: n + 1 for n, cid in enumerate(sorted(attain, key=lambda k: (attain[k], k)))}
    month_share = {cid: stock["month_share_by_country"].get(cid) for cid in countries}
    oct_nov = {cid: (round(m["2026-10"] + m["2026-11"], 4) if m else None) for cid, m in month_share.items()}
    nov_rank_order = sorted((c for c in countries if oct_nov[c] is not None), key=lambda k: (oct_nov[k], k))
    oct_nov_rank = {c: n + 1 for n, c in enumerate(nov_rank_order)}

    # tranche membership: every record exactly once
    tranche_of: dict[str, str] = {}
    for tr in review["tranches"]:
        for rid in tr["research_ids"]:
            if rid in tranche_of:
                raise SystemExit(f"{rid} appears in two tranches: {tranche_of[rid]} and {tr['id']}")
            tranche_of[rid] = tr["id"]
    unknown = sorted(set(tranche_of) - set(rec))
    if unknown:
        raise SystemExit(f"the review layer assigns research ids the research files do not carry: {unknown}")
    # a record of a later research file that the review layer does not assign yet is carried, unreviewed, in a visible tranche
    unassigned = sorted(set(rec) - set(tranche_of))
    for rid in unassigned:
        tranche_of[rid] = UNASSIGNED_TRANCHE
    also = review.get("also_in_tranches", {})

    # group lookup by research id and outlet id
    group_of: dict[str, str] = {}
    for g in groups:
        for m in g["members"]:
            group_of[m] = g["group_id"]
    outlet_of_rid = {rid: (r.get("existing_outlet_id") or None) for rid, r in rec.items()}
    group_by_outlet = {outlet_of_rid[m]: g["group_id"] for g in groups for m in g["members"] if outlet_of_rid.get(m)}

    def stock_words(outlet_id: str | None) -> int:
        return stock["outlets"].get(outlet_id, {}).get("body_words", 0) if outlet_id else 0

    top_of = {cid: c["coverage"]["top"] for cid, c in countries.items()}
    top_pct = {cid: c["coverage"]["top_pct"] for cid, c in countries.items()}

    # portfolio status and decision overrides of the review layer (records of a delivery only)
    statuses = review.get("portfolio_status", {}).get("records", {})
    overrides = review.get("decision_overrides", {})
    bad = sorted(rid for rid, d in overrides.items() if rid not in rec or d not in DECISIONS)
    if bad:
        raise SystemExit(f"decision overrides of the review layer name an unknown record or decision: {bad}")

    out_records: list[dict] = []
    out_routes: list[dict] = []
    route_keys_seen: set[str] = set()
    for rid in sorted(rec, key=lambda k: (k[:2], int(k.split("-R")[1]))):
        r = rec[rid]
        cid = r["country_id"]
        bl = hyp.get(r["baseline_ref"]) if r.get("baseline_ref") else None
        flags = set((bl or {}).get("diagnostic_flags") or [])
        disposition = r["disposition"]
        tranche = tranche_of[rid]
        # finding class
        if r.get("existing_outlet_id") is None:
            finding = "NEW_SOURCE"
        elif disposition in ("rediscovery", "defer"):
            finding = "REDISCOVERY"
        elif disposition == "route_expansion":
            finding = "CHANNEL_ADDITION"
        elif disposition == "scientific_review":
            finding = "SCIENTIFIC_PROBLEM"
        elif disposition == "hold_review":
            finding = "ACCESS_HOLD"
        else:
            raise SystemExit(f"unclassified disposition {disposition} of {rid}")
        # qualification state
        delivered = r.get("delivery")
        status = statuses.get(rid) if delivered else None
        portfolio_status = (status or {}).get("status")
        reg_state = (bl or {}).get("registration")
        registered_now = repo["registry"].get(r.get("existing_outlet_id"), {}).get("registration_status")
        if delivered and registered_now:
            reg_state = registered_now   # the registry of today, not the state at the earlier research file
        words = stock_words(r.get("existing_outlet_id"))
        if disposition == "defer":
            state = "DEFERRED"
        elif bl and bl["scientific_hold"]:
            state = "SCIENTIFIC_HOLD_ACTIVE"
        elif bl and bl["oct_held"]:
            state = "ACCESS_HOLD_OCTOBER"
        elif "WAVE_ACCESS_HOLD_CHECK_RUNTIME" in flags:
            state = "ACCESS_HOLD_WAVE"
        elif disposition == "hold_review":
            state = "POLICY_LIMIT_UNRESOLVED"
        elif flags & {"HIGH_OBSERVED_NON_CORE_SHARE_GE50_PERCENT", "ZERO_COUNTED_BODY_WORDS_EXPLICIT_ROW"}:
            state = "SCIENTIFIC_USABILITY_OPEN"
        elif reg_state == "registered" and words > 0:
            state = "PRODUCTIVE_IN_STOCK"
        elif reg_state == "registered":
            state = "REGISTERED_NOT_YET_YIELDING"
        elif reg_state == "proposed":
            state = "PROPOSED_IDENTITY_OR_CHANNEL_OPEN"
        elif reg_state == "not_in_registry":
            state = "HYPOTHESIS_NOT_IN_REGISTRY"
        else:
            state = "NEW_UNREGISTERED"
        if portfolio_status == "ACTIVE" and state in ("REGISTERED_NOT_YET_YIELDING", "PROPOSED_IDENTITY_OR_CHANNEL_OPEN",
                                                      "HYPOTHESIS_NOT_IN_REGISTRY", "NEW_UNREGISTERED"):
            state = "PRODUCTIVE_SINCE_BASELINE"   # the pinned stock is older than the outlet's collection
        elif delivered and tranche == "H_HOLD_RESPECT" and state not in (
                "SCIENTIFIC_HOLD_ACTIVE", "ACCESS_HOLD_OCTOBER", "ACCESS_HOLD_WAVE", "POLICY_LIMIT_UNRESOLVED"):
            state = "ACCESS_HOLD_SINCE_BASELINE"
        # decision
        top_here = bool(r.get("existing_outlet_id")) and r["existing_outlet_id"] == top_of[cid]
        conc = (top_pct[cid] or 0) > 50
        if rid in overrides:
            decision = overrides[rid]
        elif tranche == "E0_EXISTING_BYTES":
            decision = "SCIENTIFIC_REVIEW_ON_EXISTING_BYTES"
        elif tranche == "H_HOLD_RESPECT":
            decision = "HOLD_RESPECTED_NO_PROBE"
        elif tranche == "X_DEFER":
            decision = "DEFERRED_NO_ACQUISITION"
        elif tranche == "NA_NEWS_AGENCY":
            decision = "NOT_COLLECTED_NEWS_AGENCY"
        elif tranche == "ADM_ADMITTED":
            decision = "ADMITTED_AWAITS_COLLECTION_PLAN"
        elif tranche == "A_ACTIVE" or (portfolio_status == "ACTIVE" and finding != "CHANNEL_ADDITION"):
            decision = "ACTIVE_NO_NEW_QUALIFICATION"
        elif finding == "CHANNEL_ADDITION":
            decision = "ADD_ROUTES_CONCENTRATION_LIMITED" if (top_here and conc) else "ADD_ROUTES_TO_PRODUCTIVE_OUTLET"
        elif state == "REGISTERED_NOT_YET_YIELDING":
            decision = "QUALIFY_CHANNELS_OF_REGISTERED_OUTLET"
        elif state == "PROPOSED_IDENTITY_OR_CHANNEL_OPEN":
            decision = "RESOLVE_IDENTITY_THEN_QUALIFY"
        else:
            decision = "PROPOSE_REGISTRATION_THEN_QUALIFY"
        # routes
        route_keys = []
        kinds = []
        for t in r["route_candidates"]:
            use, needs = classify_route(t, decision)
            rk = "route:" + hashlib.sha1(t["url"].encode("utf-8")).hexdigest()[:12]
            if rk in route_keys_seen:
                # the same address under a second research record: the key then carries the record id
                rk = "route:" + hashlib.sha1((rid + "|" + t["url"]).encode("utf-8")).hexdigest()[:12]
            if rk in route_keys_seen:
                raise SystemExit(f"duplicate route key {rk} for {t['url']}")
            route_keys_seen.add(rk)
            h = host_of(t["url"])
            oh = host_of(r["origin"])
            origin_relation = ("SAME_HOST" if h == oh else "SUBDOMAIN_OR_PARENT" if (h.endswith("." + oh) or oh.endswith("." + h))
                               else "THIRD_PARTY" if t["confidence"] == "third_party_evidenced" else "OTHER_HOST")
            if origin_relation == "OTHER_HOST" and "G_IDENT" not in needs and needs and use != "EVIDENCE_ONLY":
                needs = ["G_IDENT"] + needs  # a host other than the outlet's origin: relation to the outlet is documented first
            route = {
                "entry_key": rk, "research_id": rid, "country_id": cid, "url": t["url"], "kind": t["kind"],
                "confidence": t["confidence"], "registry_url_match": bool(t.get("registry_url_match")),
                "origin_relation": origin_relation, "form_key": form_key(t["url"]), "use": use,
                "approvals_needed": needs, "probe_status": "NOT_PROBED", "request_authorized": False,
                "evidence_note_de": t["evidence_note"], "evidence_url": t["evidence_url"],
            }
            route["entry_hash"] = entry_hash(route)
            out_routes.append(route)
            route_keys.append(rk)
            kinds.append(t["kind"])
        date_route = any(x["use"] == "ARCHIVE_CANDIDATE_Q4" for x in out_routes if x["research_id"] == rid)
        needs_rule = any(x["use"] in ("LISTING_RULE_CANDIDATE", "ARCHIVE_CANDIDATE_Q4", "SELECTIVE_SECONDARY_ROUTE")
                         for x in out_routes if x["research_id"] == rid) or (bl or {}).get("oct_not_ready") == "LISTING_NEEDS_RULE"
        # approvals of the record
        approvals: list[str] = []
        if decision in ("PROPOSE_REGISTRATION_THEN_QUALIFY", "RESOLVE_IDENTITY_THEN_QUALIFY"):
            approvals += ["G_IDENT", "G_REG"]
        if decision in ("PROPOSE_REGISTRATION_THEN_QUALIFY", "RESOLVE_IDENTITY_THEN_QUALIFY", "QUALIFY_CHANNELS_OF_REGISTERED_OUTLET",
                        "ADD_ROUTES_TO_PRODUCTIVE_OUTLET", "ADD_ROUTES_CONCENTRATION_LIMITED"):
            approvals += ["G_LIVE"]
        if date_route:
            approvals += ["G_BACKFILL"]
        if needs_rule and decision not in NOT_LIVE:
            approvals += ["G_RULE"]
        if decision == "HOLD_RESPECTED_NO_PROBE":
            approvals = ["G_HOLD"]
        if decision == "SCIENTIFIC_REVIEW_ON_EXISTING_BYTES":
            approvals = ["G_SCI"]
        if decision in ("ACTIVE_NO_NEW_QUALIFICATION", "NOT_COLLECTED_NEWS_AGENCY"):
            approvals = []
        if decision == "ADMITTED_AWAITS_COLLECTION_PLAN":
            approvals = ["G_INTAKE"]
        approvals = list(dict.fromkeys(approvals))
        # independence
        grp = group_of.get(rid)
        own = r["ownership_note"]
        if grp:
            indep = "GROUP_EVIDENCED_COUNT_ONCE"
        elif words > 0 and finding in ("CHANNEL_ADDITION",):
            indep = "SAME_BRAND_ALREADY_IN_STOCK"
        elif OPEN_PATTERN.search(own):
            indep = "OPEN_PER_RESEARCH"
        elif SELF_INDEPENDENT.search(own):
            indep = "SELF_DECLARED_UNVERIFIED"
        else:
            indep = "NO_STATEMENT"
        peers_with_stock = [m for g in groups if g["group_id"] == grp for m in g["members"]
                            if m != rid and stock_words(outlet_of_rid.get(m)) > 0]
        # balance
        sp = tags.get(rid, [])
        # CPD-0080: a profile is metadata; it lowers no balance value (balance-ordinal/2)
        # regional orientation is a filterable attribute, never a supplementary stratum and never a reason for a lower balance value
        ro = review.get("regional_orientation", {}).get(rid)
        regional = {"scope": ro["scope"] if ro else "NOT_ESTABLISHED",
                    "geographic_base": ro["geographic_base"] if ro else None,
                    "basis": ro["basis"] if ro else "the research text does not say",
                    "proposed_registry_attributes": {"scope": {"REGIONAL": "regional", "NATIONAL": "national"}.get(ro["scope"]) if ro else None,
                                                     "region": ro["geographic_base"] if ro else None},
                    "separate_stratum": False, "status": "PROPOSAL_FROM_RESEARCH_TEXT_TO_CONFIRM_AT_S0"}
        adds_outlet = state in ("PROPOSED_IDENTITY_OR_CHANNEL_OPEN", "HYPOTHESIS_NOT_IN_REGISTRY", "NEW_UNREGISTERED",
                                "REGISTERED_NOT_YET_YIELDING")
        comp = {"country_class": r["country_research_intensity"], "adds_outlet_to_country_stock": adds_outlet,
                "top_outlet_of_country": top_here, "country_top_share_over_50_percent": conc,
                "date_addressable_route": date_route, "group_overlap_with_outlet_in_stock": bool(peers_with_stock)}
        if decision in ("HOLD_RESPECTED_NO_PROBE", "DEFERRED_NO_ACQUISITION", "NOT_COLLECTED_NEWS_AGENCY"):
            value = "NONE_WHILE_BLOCKED"
        elif decision == "SCIENTIFIC_REVIEW_ON_EXISTING_BYTES":
            value = "RECOVERY_OF_BYTES_ALREADY_HELD"
        else:
            pts = {"A": 2, "B": 1, "C": 0}[comp["country_class"]]
            pts += 1 if adds_outlet else 0
            pts += 1 if (conc and not top_here and adds_outlet) else 0
            pts += 1 if date_route else 0
            pts -= 2 if top_here else 0
            pts -= 1 if peers_with_stock else 0
            value = "HIGH" if pts >= 4 else "MEDIUM" if pts >= 2 else "LOW"
            comp["points"] = pts
        # sequence key and feasibility
        feas = {"QUALIFY_CHANNELS_OF_REGISTERED_OUTLET": 1, "ADD_ROUTES_TO_PRODUCTIVE_OUTLET": 1,
                "ADD_ROUTES_CONCENTRATION_LIMITED": 4, "RESOLVE_IDENTITY_THEN_QUALIFY": 2,
                "PROPOSE_REGISTRATION_THEN_QUALIFY": 3}.get(decision, 9)
        # next step
        next_step = {
            "SCIENTIFIC_REVIEW_ON_EXISTING_BYTES": "Session_E: review the preserved pages; the hold or the usability finding stays until a documented, independent requalification; no new publisher request",
            "HOLD_RESPECTED_NO_PROBE": "ask the hold owner for the regular status check; no probe, no alternative path; research evidence does not change the hold",
            "DEFERRED_NO_ACQUISITION": "no acquisition; reopen only on new evidence on identity, continuity or channel",
            "QUALIFY_CHANNELS_OF_REGISTERED_OUTLET": "S0 attribute the earlier channel error or missing rule to the concrete channel; S2 qualify the registered channels first, listing alternatives after",
            "RESOLVE_IDENTITY_THEN_QUALIFY": "S0 document origin and identity continuity (same outlet id, new origin recorded, no new id); then S2",
            "PROPOSE_REGISTRATION_THEN_QUALIFY": "S0 imprint, group and independence; registration proposal with unknown attributes left unknown; S2 only after registration and an operator authorization",
            "ADD_ROUTES_TO_PRODUCTIVE_OUTLET": "S0 channel proposal for the registered outlet; S2 qualify the added routes; the added yield is counted separately from the existing channel",
            "ADD_ROUTES_CONCENTRATION_LIMITED": "route work only if it adds documents of the under-served months; no volume expansion of the dominant outlet",
            "ADMITTED_AWAITS_COLLECTION_PLAN": "admitted under its condition: make the condition effective, then a wave plan under its own intake authorisation; no retest",
            "NOT_COLLECTED_NEWS_AGENCY": "news agency: no registration, request or plan (CPD-0080 point 7)",
            "ACTIVE_NO_NEW_QUALIFICATION": "already collected: nothing to qualify; monitor temporal coverage and concentration",
        }[decision]
        manual = review["manual_notes"].get(rid)
        record = {
            "entry_key": f"research:{rid}", "research_id": rid, "country_id": cid, "name": r["name"],
            "baseline_ref": r.get("baseline_ref"), "existing_outlet_id": r.get("existing_outlet_id"),
            "origin": r["origin"], "research_disposition": disposition, "research_priority": r["priority"],
            "research_gate": r["execution_gate"], "country_class": r["country_research_intensity"],
            "finding_class": finding, "qualification_state": state, "decision": decision,
            "tranche": tranche, "also_in_tranches": [t for t, ids in also.items() if rid in ids],
            "next_step": next_step, "approvals_needed": approvals,
            "blocking": ([f"scientific hold {h['hold_id']}" for h in repo["holds"] if h["outlet_id"] == r.get("existing_outlet_id")]
                         + (["October access hold on the origin"] if (bl or {}).get("oct_held") else [])
                         + (["wave-observed access hold, runtime state unverified offline"] if state == "ACCESS_HOLD_WAVE" else [])),
            "october_not_ready_reason": (bl or {}).get("oct_not_ready"),
            "diagnostic_flags": sorted(flags),
            "stock_body_words": words if r.get("existing_outlet_id") else None,
            "profile_proposal": {
                "profile_text_de": r["profile"], "special_profile": sp, "publisher_group": grp,
                "regional_orientation": regional,
                "independence_status": indep, "group_peers_with_stock": peers_with_stock,
                "ownership_note_de": own, "scope_check_de": r["editorial_scope_note"],
                "registry_attributes_to_leave_unknown": [a for a in ("access_model", "city", "medium", "outlet_group", "outlet_type", "region", "scope", "timezone")
                                                         if not (ro and a in ("region", "scope") and regional["proposed_registry_attributes"][a])]
                if not r.get("existing_outlet_id") or reg_state == "proposed" else [],
                "status": "PROPOSAL_FROM_RESEARCH_NOT_A_REGISTRY_RECORD",
            },
            "balance": {"rule": BALANCE_RULE, "value": value, "components": comp,
                        "words_expected": "NOT_YET_MEASURABLE",
                        "note": "ordinal reading of the components, not a measurement and not a forecast"},
            "candidate_rule_needed": bool(needs_rule and decision not in NOT_LIVE),
            "route_keys": route_keys,
            "review_state": ("NEEDS_TRANCHE_REVIEW" if tranche == UNASSIGNED_TRANCHE
                             else "REVIEWED_RULES_PLUS_MANUAL_NOTE" if manual else "REVIEWED_RULE_DERIVED"),
            "manual_note": manual,
            "research_reason_de": r["reason"], "research_next_step_de": r["qualification_next"],
            "research_limitations_de": r["limitations"], "research_oct_nov_de": r["oct_nov_evidence"],
            "research_revisions": res["revisions"][rid],
            "_sort": (country_rank[cid], feas, r["priority"], rid),
        }
        if delivered:
            record["recorded_properties"] = recorded_properties(rid, r.get("existing_outlet_id"), repo, review)
            record["candidate_note"] = review.get("candidate_notes", {}).get(rid)
            record["portfolio_status"] = portfolio_status
            record["portfolio_status_reason"] = (status or {}).get("reason")
            record["portfolio_status_reason_kind"] = (status or {}).get("reason_kind")
            record["registry_status_now"] = registered_now or "not_in_registry"
            record["delivery"] = {k: delivered[k] for k in ("delivery_outlet_id", "priority_class", "discovery_status",
                                                            "existing_registry_status", "evidence_level")}
        out_records.append(record)
    for x in out_records:
        x["sequence_in_tranche"] = None
    by_tranche: dict[str, list[dict]] = defaultdict(list)
    for x in out_records:
        by_tranche[x["tranche"]].append(x)
    for tid, lst in by_tranche.items():
        lst.sort(key=lambda x: x["_sort"])
        for n, x in enumerate(lst, 1):
            x["sequence_in_tranche"] = n
    plan = build_qualification_plan(out_records, out_routes, repo, review)
    for x in out_records:
        x["country_rank_by_attainment"] = x["_sort"][0]
        del x["_sort"]
        x["entry_hash"] = entry_hash(x)

    # route consistency: every route of a held / deferred / scientific record is blocked
    researched_by: dict[str, list[str]] = defaultdict(list)
    for x in out_records:
        if x["baseline_ref"]:
            researched_by[x["baseline_ref"]].append(x["research_id"])

    # ledger of the 145 known hypotheses
    ledger: list[dict] = []
    for oid in sorted(hyp, key=lambda k: (hyp[k]["country_id"], k)):
        h = hyp[oid]
        fl = set(h["diagnostic_flags"] or [])
        cid = h["country_id"]
        words = stock_words(oid)
        if h["scientific_hold"]:
            ls = "SCIENTIFIC_HOLD"
        elif h["disposition"] == "CLOSED":
            ls = "CLOSED_UNSUITABLE"
        elif h["disposition"] == "LEGAL_HOLD":
            ls = "LEGAL_HOLD"
        elif h["disposition"] == "NO_ORIGIN":
            ls = "NO_ORIGIN"
        elif h["oct_held"] or "WAVE_ACCESS_HOLD_CHECK_RUNTIME" in fl:
            ls = "ACCESS_HOLD"
        elif fl & {"HIGH_OBSERVED_NON_CORE_SHARE_GE50_PERCENT"} and words > 0:
            ls = "PRODUCTIVE_WITH_SCIENTIFIC_USABILITY_PROBLEM"
        elif words > 0:
            ls = "QUALIFIED_PRODUCTIVE"
        elif h["registration"] == "registered" and h["in_wave_plan"]:
            ls = "REGISTERED_IN_PLAN_NO_ITEMS"
        elif h["registration"] == "registered":
            ls = "REGISTERED_NOT_IN_LAST_PLAN"
        elif h["registration"] == "proposed":
            ls = "PROPOSED_OPEN"
        elif h["disposition"] == "NO_EVIDENCED_CHANNEL":
            ls = "HYPOTHESIS_NO_EVIDENCED_CHANNEL"
        else:
            ls = "OTHER"
        rids = researched_by.get(oid, [])
        dominant = bool(words) and top_of.get(cid) == oid and (top_pct.get(cid) or 0) > 50
        if rids:
            next_in = "see research record " + ", ".join(rids)
            program = tranche_of[rids[0]]
        elif ls == "REGISTERED_NOT_IN_LAST_PLAN":
            next_in = ("registered and not in the last plan, not researched in the 2026-12-17 file: S0 offline desk and channel/readiness review "
                       f"(October state: {h['oct_not_ready'] or 'ready or not examined'}), then S2 under an authorization")
            program = "Q6_REGISTERED_NOT_RESEARCHED"
        elif ls == "PRODUCTIVE_WITH_SCIENTIFIC_USABILITY_PROBLEM":
            next_in = "Session_E: scientific usability (high observed share of documents that are not CORE); not a discovery question"
            program = "E_INTERFACE"
        elif ls in ("ACCESS_HOLD", "SCIENTIFIC_HOLD", "LEGAL_HOLD"):
            next_in = "no probe; hold owner decides; research evidence never lifts a hold"
            program = "H_HOLD_RESPECT"
        elif ls in ("CLOSED_UNSUITABLE", "NO_ORIGIN"):
            next_in = "not pursued: " + ("documented as closed" if ls == "CLOSED_UNSUITABLE" else "no origin known; no discovery without an origin")
            program = "X_NOT_PURSUED"
        elif ls == "HYPOTHESIS_NO_EVIDENCED_CHANNEL":
            next_in = "known hypothesis without an evidenced channel and not researched in this file: stays a hypothesis until a research increment"
            program = "R_RESEARCH_INCREMENT"
        elif ls == "PROPOSED_OPEN":
            next_in = "proposed entry not researched in this file: identity or channel evidence still open"
            program = "R_RESEARCH_INCREMENT"
        elif ls == "REGISTERED_IN_PLAN_NO_ITEMS":
            next_in = "registered and planned but no items selected: diagnosis belongs to acquisition (Session_D), not to discovery"
            program = "D_INTERFACE"
        else:
            next_in = "retain; monitor temporal coverage" + (" and concentration" if dominant else "")
            program = "NO_ACTION_RETAIN"
        entry = {
            "entry_key": f"hypothesis:{oid}", "outlet_id": oid, "country_id": cid, "name": h["name"],
            "registration": h["registration"], "baseline_disposition": h["disposition"],
            "ledger_status": ls, "in_last_wave_plan": bool(h["in_wave_plan"]),
            "stock_body_words": words, "october_not_ready_reason": h["oct_not_ready"],
            "scientific_hold": (h["scientific_hold"] or {}).get("hold_id") if isinstance(h["scientific_hold"], dict) else h["scientific_hold"],
            "october_access_hold": bool(h["oct_held"]), "diagnostic_flags": sorted(fl),
            "concentration_dominant_in_country": dominant, "research_ids": rids,
            "researched_in_file": bool(rids), "program_ref": program, "next": next_in,
            "baseline_diagnostic_next_step": h["diagnostic_next_step"],
        }
        entry["entry_hash"] = entry_hash(entry)
        ledger.append(entry)

    # country balance
    cb = []
    by_country_records: dict[str, list[dict]] = defaultdict(list)
    for x in out_records:
        by_country_records[x["country_id"]].append(x)
    for cid in sorted(countries, key=lambda k: country_rank[k]):
        c = countries[cid]
        cov = c["coverage"]
        ms = month_share[cid]
        recs = by_country_records[cid]
        cb.append({
            "country_id": cid, "name_de": c["country_name_de"], "research_class": c["research_intensity"],
            "body_words": cov["words"], "documents": cov["docs"], "attainment_of_target": round(attain[cid], 4),
            "rank_by_attainment_weakest_first": country_rank[cid],
            "month_share": ms, "october_plus_november_share": oct_nov[cid],
            "rank_by_october_november_share_lowest_first": oct_nov_rank.get(cid),
            "top_outlet": cov["top"], "top_outlet_share_percent": cov["top_pct"],
            "registered_outlets": cov["registered"], "planned_outlets": cov["plan"],
            "outlets_with_2xx": cov["observed_2xx"], "outlets_with_body_words": cov["positive"],
            "research_records": len(recs),
            "routes_with_a_date_in_the_address_evidenced": sum(1 for r in out_routes if r["country_id"] == cid and r["use"] == "ARCHIVE_CANDIDATE_Q4"),
            "records_by_finding_class": dict(Counter(x["finding_class"] for x in recs)),
            "records_by_tranche": dict(Counter(x["tranche"] for x in recs)),
            "records_by_balance_value": dict(Counter(x["balance"]["value"] for x in recs)),
            "new_sources": sum(1 for x in recs if x["finding_class"] == "NEW_SOURCE"),
        })

    inventory_meta = {
        "schema": SCHEMA_INVENTORY, "version": VERSION, "rules_version": RULES_VERSION,
        "status": "RESEARCH_ONLY / NOT_REGISTERED / NOT_ACTIVATED / NOT_LIVE_VALIDATED: a prepared candidate inventory, not a registry, an authorization or a measurement of any outlet",
        "built_by": "scripts/build_discovery_portfolio.py (offline; no network)",
        "inputs": {"inputs_file": INPUTS, "inputs_sha256": sha256_file(INPUTS),
                   "research": res["meta"], "review_layers": [{"file": f, "sha256": sha256_file(f)} for f in
                                                              read_json(INPUTS)["review_layers"]],
                   "repository_evidence": {k: {"file": v, "sha256": sha256_file(v)} for k, v in repo["paths"].items()}},
        "vocabularies": {"finding_class": FINDING_CLASSES, "qualification_state": STATES, "decision": DECISIONS,
                         "ledger_status": LEDGER_STATUSES, "approvals": APPROVALS,
                         "special_profile": review["special_profile_vocabulary"],
                         "recorded_properties": {"values": PROPERTIES, "statuses": PROPERTY_STATUSES,
                                                 "rule": review.get("recorded_properties", {}).get("rule")},
                         "portfolio_status": review.get("portfolio_status", {}).get("vocabulary"),
                         "regional_orientation": {"values": list(REGIONAL_SCOPES), "rule": review["regional_orientation_note"]}},
        "incremental_use": "A later research file is appended to inputs.json; entries are joined by entry_key. "
                           "An entry whose entry_hash is unchanged needs no new review; --delta lists added, changed and removed entries.",
    }
    return {"meta": inventory_meta, "country_balance": cb, "publisher_groups": groups,
            "relations_open": review["relations_open"], "hypotheses": ledger, "research_records": out_records,
            "routes": out_routes, "country_rank": country_rank, "oct_nov_rank": oct_nov_rank,
            "tranche_of": tranche_of, "by_tranche": {k: [x["research_id"] for x in v] for k, v in by_tranche.items()}}, plan


# --- recorded properties ----------------------------------------------------------------------------------
def recorded_properties(rid: str, outlet_id: str | None, repo: dict, review: dict) -> dict:
    """every dimension with value, status and basis; a registry value of the outlet overrides an unverified one.

    Nothing is inferred here: the review layer states the claims of the research material, the registry states its own.
    """
    given = review.get("recorded_properties", {}).get("records", {}).get(rid, {})
    held = (repo["registry"].get(outlet_id) or {}).get("editorial_profile") or {}
    unknown = sorted(set(given) - set(PROPERTIES))
    if unknown:
        raise SystemExit(f"recorded properties of {rid} name unknown dimensions: {unknown}")
    out = {}
    for key, allowed in PROPERTIES.items():
        value, basis = given.get(key, ["unverified", "no statement in the research material"])
        if value not in allowed:
            raise SystemExit(f"recorded property {key} of {rid}: {value!r} is not in {allowed}")
        status = "not_established" if value == "unverified" else "claimed_unverified"
        entry = {"value": value, "status": status, "basis": basis}
        reg_value = held.get(key, "unverified")
        if reg_value != "unverified":
            if value not in ("unverified", reg_value):
                entry["contradicts_review"] = value
            entry.update({"value": reg_value, "status": "claimed_unverified",
                          "basis": "outlet registry, editorial_profile (its assignment records carry the evidence)"})
        out[key] = entry
    return out


# --- qualification plan ------------------------------------------------------------------------------------
def build_qualification_plan(records: list[dict], routes: list[dict], repo: dict, review: dict) -> dict:
    """tier and reason per candidate of a delivery, and waves of at most WAVE_SIZE outlets.

    Sets ``qualification_plan`` on every delivery record. Authorises nothing. A candidate whose origin or route lies on a
    held origin or a held address, or whose host another outlet already has, is never put into a wave.
    """
    holds = repo["access_holds_now"]
    held_origins = {host_of(u) for u in holds["held_origins"]}
    held_urls = set(holds["held_urls"])
    held_url_hosts = {host_of(u) for u in held_urls}
    reg_hosts: dict[str, set[str]] = defaultdict(set)
    reg_names: dict[tuple[str, str], set[str]] = defaultdict(set)

    def name_key(name: str) -> str:
        return re.sub(r"\W+", "", name.lower())

    for oid, o in repo["registry"].items():
        urls = list(o.get("web_origins") or []) + [u["url"] for ch in o.get("channels", []) for u in ch.get("url_history", [])]
        for u in urls:
            reg_hosts[host_of(u)].add(oid)
        for n in o.get("display_names", []):
            reg_names[(o["country_id"], name_key(n["name"]))].add(oid)
    routes_of: dict[str, list[dict]] = defaultdict(list)
    for t in routes:
        routes_of[t["research_id"]].append(t)
    delivered = [x for x in records if "delivery" in x]
    candidate_hosts: dict[str, set[str]] = defaultdict(set)
    for x in delivered:
        if x["origin"]:
            candidate_hosts[host_of(x["origin"])].add(x["research_id"])
    preconditions = review.get("qualification_preconditions", {})
    regions = review.get("regional_orientation", {})

    def region_of(rid: str) -> str:
        base = (regions.get(rid) or {}).get("geographic_base")
        return re.split(r" \(| /|,", base)[0] if base else "national"

    def strength(rid: str, broken: bool) -> tuple[int, str]:
        ranks = []
        for t in routes_of[rid]:
            if broken and t["confidence"] == "registry_only":
                ranks.append((1, "registered channel with a recorded problem"))
                continue
            if t["confidence"] == "third_party_evidenced":
                ranks.append((1, "third-party evidenced route, to be confirmed"))
            elif t["kind"] in STANDARD or t["kind"] in DATE_ADDRESSABLE:
                ranks.append((0, "feed, sitemap or date archive"))
            elif t["kind"] == "homepage_listing" or t["kind"] in EVIDENCE_ONLY:
                ranks.append((2, "homepage or directory page only"))
            else:
                ranks.append((1, "listing page"))
        return min(ranks) if ranks else (3, "no evidenced route")

    entries: dict[str, dict] = {}
    for x in delivered:
        rid, cid = x["research_id"], x["country_id"]
        status = x["portfolio_status"]
        props = x["recorded_properties"]
        hosts = {host_of(u) for u in [x["origin"], *[t["url"] for t in routes_of[rid]]] if u}
        blocked = sorted({f"held origin {h}" for h in hosts & held_origins}
                         | {f"held address {t['url']}" for t in routes_of[rid] if t["url"] in held_urls})
        own = x.get("existing_outlet_id")
        collisions = sorted({f"{h}:{o}" for h in hosts for o in reg_hosts.get(h, ()) if o != own}
                            | {f"{host_of(x['origin'])}:{o}" for o in candidate_hosts.get(host_of(x["origin"]), ()) if o != rid and x["origin"]})
        names = sorted(o for o in reg_names.get((cid, name_key(x["name"])), ()) if o != own)
        note = x.get("candidate_note") or {}
        rank, route_text = strength(rid, status == "REGISTERED_TECHNICAL_PROBLEM")
        cls = x["delivery"]["priority_class"]
        entry = {
            "research_id": rid, "name": x["name"], "country_id": cid, "origin": x["origin"], "existing_outlet_id": own,
            "registration_needed": x["registry_status_now"] != "registered", "delivery_class": cls,
            "routes": [{"url": t["url"], "kind": t["kind"], "confidence": t["confidence"]} for t in routes_of[rid]],
            "first_step": note.get("first_step"), "known": note.get("known"), "risks": note.get("risks"),
            "project_evidence": x["portfolio_status_reason"],
            "hold_check": {"blocked_by": blocked, "same_host_as_a_held_address": sorted(hosts & held_url_hosts)},
            "identity_check": {"host_collisions": collisions, "name_matches": names},
            "request_authorized": False,
        }
        live = (x["decision"] not in NOT_LIVE and x["tranche"] != UNASSIGNED_TRANCHE
                and status in ("NEW", "KNOWN_UNQUALIFIED", "REGISTERED_TECHNICAL_PROBLEM"))
        if not live:
            why = {"ACTIVE": "already collected", "ADMITTED_NOT_YET_COLLECTED": "qualified and admitted: needs a wave plan, no new qualification",
                   "NEWS_AGENCY_NOT_COLLECTED": "news agency: not collected (CPD-0080 point 7)"}.get(status)
            why = why or (f"held: {x['portfolio_status_reason_kind']}" if status == "HELD_OR_EXCLUDED"
                          else "deferred: " + (x["portfolio_status_reason"] or "no tranche assigned yet"))
            x["qualification_plan"] = {"tier": None, "reason": why, "wave": None}
            continue
        supplementary = (props["media_type"]["value"] == "broadcaster" or props["publication_rhythm"]["value"] in ("weekly", "periodical")
                         or props["thematic_profile"]["value"] in ("investigative", "other_specialised"))
        clear = preconditions.get(rid)
        if blocked:
            clear = "; ".join(blocked)
        elif collisions:
            clear = "host shared with another outlet or candidate: " + ", ".join(collisions)
        elif clear is None and rank == 3:
            clear = "no evidenced route: a route has to be established first"
        if clear:
            tier, reason = "T5_CLEAR_FIRST", clear
        elif cid in PRIORITY_COUNTRIES:
            tier, reason = "T1_PRIORITY_COUNTRY", f"priority country; {route_text}; delivery class {cls}"
        elif supplementary:
            tier, reason = "T4_LOWER_EXPECTED_TEXT", (f"{props['media_type']['value']}, rhythm {props['publication_rhythm']['value']}, "
                                                     f"profile {props['thematic_profile']['value']} (claimed): less written text or a "
                                                     f"text-type check expected; {route_text}")
        elif cls == "A":
            tier, reason = "T2_HIGHEST_STATED_VALUE", f"delivery class A; {route_text}"
        else:
            tier, reason = "T3_FURTHER_NEWSROOMS", f"delivery class {cls}; {route_text}"
        entry.update({"tier": tier, "tier_reason": reason, "_key": (cls, rank, int(rid.split("-R")[1])), "_region": region_of(rid)})
        entries[rid] = entry

    def plain_order(e: dict) -> tuple:
        return (COUNTRY_ORDER.index(e["country_id"]), e["_key"])

    sequence: list[dict] = []
    t1 = [e for e in entries.values() if e["tier"] == "T1_PRIORITY_COUNTRY"]
    sequence += sorted((e for e in t1 if e["country_id"] == "ni"), key=plain_order)
    # Mexico: a region not yet covered first (collected outlets count as covering), then delivery class and effort
    covered = {region_of(x["research_id"]) for x in delivered if x["country_id"] == "mx" and x["portfolio_status"] == "ACTIVE"}
    covered.add("national")
    rest = [e for e in t1 if e["country_id"] == "mx"]
    while rest:
        best = min(rest, key=lambda e: (e["_region"] in covered, e["_key"]))
        rest.remove(best)
        if best["_region"] not in covered:
            best["tier_reason"] += f"; adds the region {best['_region']}"
        covered.add(best["_region"])
        sequence.append(best)
    for tier in ("T2_HIGHEST_STATED_VALUE", "T3_FURTHER_NEWSROOMS", "T4_LOWER_EXPECTED_TEXT"):
        sequence += sorted((e for e in entries.values() if e["tier"] == tier), key=plain_order)
    waiting = sorted((e for e in entries.values() if e["tier"] == "T5_CLEAR_FIRST"), key=plain_order)
    # wave 1 is Mexico and Nicaragua only; later waves take the rest in sequence
    first = [e for e in sequence if e["tier"] == "T1_PRIORITY_COUNTRY"][:WAVE_SIZE]
    later = sequence[len(first):]
    chunks = ([first] if first else []) + [later[i:i + WAVE_SIZE] for i in range(0, len(later), WAVE_SIZE)]
    cap = REQUEST_CAP_PRECEDENT["requests_per_outlet_incl_robots_and_redirects"]
    articles = REQUEST_CAP_PRECEDENT["article_requests_per_outlet"]
    for e in [*sequence, *waiting]:
        del e["_key"], e["_region"]
    waves = []
    order = 0
    for n, chunk in enumerate(chunks, 1):
        for e in chunk:
            order += 1
            e["order"] = order
        waves.append({"wave": n, "outlets": chunk, "outlet_count": len(chunk), "by_country": dict(Counter(e["country_id"] for e in chunk)),
                      "transport_request_cap": cap * len(chunk), "article_request_cap": articles * len(chunk)})
    wave_of = {e["research_id"]: w["wave"] for w in waves for e in w["outlets"]}
    for x in delivered:
        e = entries.get(x["research_id"])
        if e:
            x["qualification_plan"] = {"tier": e["tier"], "reason": e["tier_reason"], "wave": wave_of.get(x["research_id"])}
    return {
        "status": "PROPOSAL: nothing is authorised, registered or requested; an upper bound of requests is not a forecast",
        "not_before": review.get("qualification_not_before"),
        "criteria": TIER_CRITERIA, "tiers": TIERS, "wave_size_at_most": WAVE_SIZE,
        "transport_requests_per_outlet_at_most": cap, "article_requests_per_outlet_at_most": articles,
        "needs": ["G_IDENT", "G_REG (unregistered outlets)", "G_LIVE", "G_RULE (listing pages)", "a fresh derivation of the access holds at the start of every wave"],
        "holds_checked_against": {"file": repo["paths"]["access_holds_current"], "prepared_on": holds["prepared_on"],
                                  "held_origins": len(held_origins), "held_addresses": len(held_urls)},
        "waves": waves, "waiting": waiting,
    }


# --- program --------------------------------------------------------------------------------------------
def build_program(inv: dict, review: dict, plan: dict) -> dict:
    recs = {x["research_id"]: x for x in inv["research_records"]}
    ledger = {x["outlet_id"]: x for x in inv["hypotheses"]}
    cap = REQUEST_CAP_PRECEDENT["requests_per_outlet_incl_robots_and_redirects"]
    tranches = []
    seq = 0
    for tr in sorted(review["tranches"], key=lambda t: t["order"]):
        ids = inv["by_tranche"][tr["id"]]
        entries = []
        for rid in ids:
            x = recs[rid]
            seq += 1
            live = x["decision"] not in NOT_LIVE
            entries.append({
                "program_seq": seq, "sequence_in_tranche": x["sequence_in_tranche"], "entry_key": x["entry_key"],
                "research_id": rid, "country_id": x["country_id"], "name": x["name"],
                "decision": x["decision"], "finding_class": x["finding_class"], "state": x["qualification_state"],
                "balance_value": x["balance"]["value"], "approvals_needed": x["approvals_needed"],
                "special_profile": x["profile_proposal"]["special_profile"],
                "regional_scope": x["profile_proposal"]["regional_orientation"]["scope"],
                "independence_status": x["profile_proposal"]["independence_status"],
                "live_candidate": live, "route_count": len(x["route_keys"]),
                "request_cap_proposed": cap if live else 0,
            })
        tranches.append({
            "tranche": tr["id"], "order": tr["order"], "owner": tr["owner"], "title": tr["title"], "rule": tr["rule"],
            "entries": entries, "entry_count": len(entries),
            "live_candidates": sum(1 for e in entries if e["live_candidate"]),
            "request_cap_total_proposed": sum(e["request_cap_proposed"] for e in entries),
        })
    # Q6: registered, not in last plan, not researched, not held
    q6 = [e for e in inv["hypotheses"] if e["program_ref"] == "Q6_REGISTERED_NOT_RESEARCHED"]
    q6.sort(key=lambda e: (inv["country_rank"][e["country_id"]], e["outlet_id"]))
    q6_entries = []
    for n, e in enumerate(q6, 1):
        seq += 1
        q6_entries.append({"program_seq": seq, "sequence_in_tranche": n, "entry_key": e["entry_key"],
                           "outlet_id": e["outlet_id"], "country_id": e["country_id"], "name": e["name"],
                           "state": e["ledger_status"], "october_not_ready_reason": e["october_not_ready_reason"],
                           "approvals_needed": ["G_IDENT", "G_LIVE"] + (["G_RULE"] if e["october_not_ready_reason"] == "LISTING_NEEDS_RULE" else []),
                           "live_candidate": True, "request_cap_proposed": cap})
    tranches.append({"tranche": "Q6_REGISTERED_NOT_RESEARCHED", "order": max(t["order"] for t in review["tranches"]) + 1, "owner": "Session_D",
                     "title": "Registered outlets absent from the IN5 plan (earlier plans were not examined) and not in the research records",
                     "rule": "already registered, no access hold, no scientific hold: the cheapest additions to the outlet base; ordered by country attainment; they need an offline desk review (their research gap) before any live step",
                     "entries": q6_entries, "entry_count": len(q6_entries), "live_candidates": len(q6_entries),
                     "request_cap_total_proposed": cap * len(q6_entries)})
    unassigned_ids = inv["by_tranche"].get(UNASSIGNED_TRANCHE, [])
    if unassigned_ids:
        entries = []
        for n, rid in enumerate(unassigned_ids, 1):
            x = recs[rid]
            seq += 1
            entries.append({"program_seq": seq, "sequence_in_tranche": n, "entry_key": x["entry_key"], "research_id": rid,
                            "country_id": x["country_id"], "name": x["name"], "decision": x["decision"],
                            "finding_class": x["finding_class"], "state": x["qualification_state"],
                            "balance_value": x["balance"]["value"], "approvals_needed": x["approvals_needed"],
                            "special_profile": x["profile_proposal"]["special_profile"],
                "regional_scope": x["profile_proposal"]["regional_orientation"]["scope"],
                            "independence_status": x["profile_proposal"]["independence_status"],
                            "live_candidate": False, "route_count": len(x["route_keys"]), "request_cap_proposed": 0})
        tranches.append({"tranche": UNASSIGNED_TRANCHE, "order": 99, "owner": "Session_Discovery",
                         "title": "Records of a later research file that the review layer has not assigned to a tranche",
                         "rule": "derived by rule only; no live candidate and no cap until a reviewer assigns a tranche in a review layer",
                         "entries": entries, "entry_count": len(entries), "live_candidates": 0, "request_cap_total_proposed": 0})
    first = plan["waves"][0] if plan["waves"] else {"outlet_count": 0, "transport_request_cap": 0}
    return {
        "schema": SCHEMA_PROGRAM, "version": VERSION, "rules_version": RULES_VERSION,
        "status": "PROPOSAL: a prepared, ordered qualification program. No stage is authorized; every live stage needs the gates named; nothing here lifts a hold",
        "date": review.get("review_date", "2026-12-17"), "stage_ladder": STAGE_LADDER, "gates": APPROVALS,
        "request_cap_precedent": REQUEST_CAP_PRECEDENT,
        "request_cap_note": "request_cap_proposed is the precedent's per-outlet cap applied to each live candidate: an upper bound for authorization drafting, not a forecast of requests, words or documents",
        "stop_rules": [
            "a 401, 403, 429, CAPTCHA, bot challenge, firewall block page, login or paywall stops that path and is recorded as an access hold; no alternative path is tried",
            "a direct opt-out or legal review hold stops every request to that source until a person decides",
            "robots evidence is read first; a Disallow that applies is recorded and handled by the acquisition policy, not by the program",
            "no retry only to use a budget; no request to a third-party host to obtain a substitute",
        ],
        "success_measure": "qualified BODY words and the number of independent publisher groups per country cell, with October, November and December coverage; per outlet the qualified BODY words per request, reuse and syndication share, error and hold reasons. Request or candidate counts are diagnostics, not targets. No threshold is invented here: the existing flags QUALIFIED and ACQUISITION_VERIFIED (docs/corpus_supply/SOURCE_DISCOVERY_INVENTORY.md) keep their definitions.",
        "tranches": tranches,
        "known_gaps": {
            "october_november_deficit_without_date_route": [
                {"country_id": c["country_id"], "october_plus_november_share": c["october_plus_november_share"]}
                for c in sorted(inv["country_balance"], key=lambda c: c["rank_by_october_november_share_lowest_first"] or 99)
                if c["rank_by_october_november_share_lowest_first"] and c["rank_by_october_november_share_lowest_first"] <= 8
                and c["routes_with_a_date_in_the_address_evidenced"] == 0],
            "note": "the eight countries with the lowest October plus November share of their counted BODY words that have no route with a date in its address in the research evidence: October and November can only be reached there through listings or feeds, or need a research increment; Costa Rica has no stock and no share",
            "research_increment_hypotheses": sorted(e["outlet_id"] for e in inv["hypotheses"] if e["program_ref"] == "R_RESEARCH_INCREMENT"),
        },
        "qualification_plan": plan,
        "first_live_authorization_draft": {
            "scope": "wave 1 of the qualification plan (Mexico and Nicaragua), only outlets that pass S0, are registered and carry no hold",
            "outlets_at_most": first["outlet_count"],
            "request_cap_total_upper_bound": first["transport_request_cap"],
            "caps_basis": "per-outlet precedent cap times the number of outlets; the total is an upper bound",
            "not_included": ["archive or backfill acquisition (separate G_BACKFILL)", "any outlet under a hold", "entries needing a registration that has not been applied"],
        },
        "interfaces": {
            "Session_E": [e["research_id"] for e in next(t for t in tranches if t["tranche"] == "E0_EXISTING_BYTES")["entries"]]
            + ["co_el_nuevo_siglo (scientific hold SH-2026-12-04-1; not a research record)"],
            "Session_E_additional_usability_cases": sorted(e["outlet_id"] for e in inv["hypotheses"]
                                                           if e["program_ref"] == "E_INTERFACE" and not e["researched_in_file"]),
            "Session_D": "the waves of the qualification plan; N1 to N4, Q1, Q2, Q3, Q3B, Q4, Q5, Q6; H_HOLD_RESPECT questions to the hold owner",
        },
    }


# --- markdown -------------------------------------------------------------------------------------------
def md_table(headers: list[str], rows: list[list[Any]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in row) + " |")
    return "\n".join(out)


def build_markdown(inv: dict, prog: dict, recon: dict) -> str:
    recs = inv["research_records"]
    lines = [f"# Source discovery portfolio and qualification program {VERSION}", "",
             "**Generated** by `scripts/build_discovery_portfolio.py`; do not edit. Status: **RESEARCH_ONLY, NOT_REGISTERED, NOT_ACTIVATED, NOT_LIVE_VALIDATED**. "
             "A reading aid over `config/source_discovery/portfolio/`; the JSON files are the records. Nothing here is a registration, an authorization or a measurement of an outlet. "
             "Source of the entries: the research files pinned in `config/source_discovery/portfolio/inputs.json` (`docs/corpus_supply/research/`), whose routes are hypotheses taken from passive research. "
             "`scope` is the regional orientation (regional, national, not_established): a filterable attribute, not a stratum and not a priority factor; `special profile` lists the other editorial particularities.", "",
             "## 1. Reconciliation with the repository", "",
             f"{len(recon['checks'])} checks in four groups. Mismatches: {recon['mismatches'] or 'none'}; drift (a pinned evidence file legitimately changed since the research baseline): "
             f"{recon['drift'] or 'none'}; attention: {recon['attention'] or 'none'}. Only a mismatch fails the build. "
             "FROZEN_BASELINE checks compare a research file's claims with the repository evidence pinned at its baseline; FILE_INTERNAL checks compare each research file with its own declared summary; "
             "INVARIANT checks are always true; OBSERVED_NOW lines record what the repository says today.", "",
             md_table(["id", "group", "claim", "expected", "observed", "result"],
                      [[c["id"], c["group"], c["claim"], c["expected"] if c["expected"] is not None else "-",
                        c["observed"] if len(json.dumps(c["observed"])) < 60 else f"({len(c['observed'])} items)" if isinstance(c["observed"], list) else "...",
                        c["result"]] for c in recon["checks"]]), "",
             "Changes since the research baseline (information, not errors): "
             + "; ".join(f"{k} {len(v)}" for k, v in recon["drift_since_baseline"].items()) + ". The lists are in the inventory JSON.", "",
             "## 2. Counts", ""]
    fc = Counter(x["finding_class"] for x in recs)
    dc = Counter(x["decision"] for x in recs)
    st = Counter(x["qualification_state"] for x in recs)
    lc = Counter(x["ledger_status"] for x in inv["hypotheses"])
    uc = Counter(x["use"] for x in inv["routes"])
    lines += [f"- research records {len(recs)}: " + ", ".join(f"{k} {v}" for k, v in sorted(fc.items())),
              "- qualification state: " + ", ".join(f"{k} {v}" for k, v in sorted(st.items())),
              "- decision: " + ", ".join(f"{k} {v}" for k, v in sorted(dc.items())),
              f"- known hypotheses {len(inv['hypotheses'])}: " + ", ".join(f"{k} {v}" for k, v in sorted(lc.items())),
              f"- routes {len(inv['routes'])} in {len({r['form_key'] for r in inv['routes']})} distinct url forms: " + ", ".join(f"{k} {v}" for k, v in sorted(uc.items())),
              "", "## 3. Countries, weakest first", "",
              md_table(["#", "country", "class", "BODY words", "attainment", "Oct+Nov share", "top outlet (share %)", "records", "new", "tranches"],
                       [[c["rank_by_attainment_weakest_first"], c["country_id"], c["research_class"], f"{c['body_words']:,}",
                         f"{c['attainment_of_target']:.1%}", "-" if c["october_plus_november_share"] is None else f"{c['october_plus_november_share']:.1%}",
                         f"{c['top_outlet'] or '-'} ({c['top_outlet_share_percent'] if c['top_outlet_share_percent'] is not None else '-'})",
                         c["research_records"], c["new_sources"], ", ".join(f"{k.split('_')[0]}:{v}" for k, v in sorted(c["records_by_tranche"].items()))]
                        for c in inv["country_balance"]]), "",
              "## 4. Qualification program", "",
              f"Precedent cap per outlet: {REQUEST_CAP_PRECEDENT['requests_per_outlet_incl_robots_and_redirects']} requests, {REQUEST_CAP_PRECEDENT['article_requests_per_outlet']} article requests ({REQUEST_CAP_PRECEDENT['source']}). Stages and gates: see the program JSON.", ""]
    for t in prog["tranches"]:
        lines += [f"### {t['tranche']} - {t['title']}", "", f"Owner: {t['owner']}. Rule: {t['rule']}. Entries {t['entry_count']}, live candidates {t['live_candidates']}, proposed cap total {t['request_cap_total_proposed']}.", ""]
        if t["tranche"].startswith("Q6"):
            lines += [md_table(["seq", "outlet", "country", "October reason", "approvals"],
                               [[e["sequence_in_tranche"], e["outlet_id"], e["country_id"], e["october_not_ready_reason"] or "-", ", ".join(e["approvals_needed"])] for e in t["entries"]]), ""]
        else:
            lines += [md_table(["seq", "id", "name", "cc", "decision", "state", "balance", "scope", "special profile", "approvals"],
                               [[e["sequence_in_tranche"], e["research_id"], e["name"], e["country_id"], e["decision"], e["state"],
                                 e["balance_value"], e["regional_scope"].lower(), ", ".join(e["special_profile"]) or "-",
                                 ", ".join(e["approvals_needed"])] for e in t["entries"]]), ""]
    lines += ["## 5. Gates", "", md_table(["gate", "meaning"], [[k, v] for k, v in APPROVALS.items()]), "",
              "## 6. Continuing without repeating the research", "",
              "Append a new research file to `config/source_discovery/portfolio/inputs.json` (sha256 pinned), run `python scripts/build_discovery_portfolio.py --write`, "
              "and `--delta <previous inventory>` to list added, changed and removed entries by `entry_key`. Entries with an unchanged `entry_hash` keep their review; "
              "changed ones are reviewed again; hand-written judgements live in the review layer, keyed by research id.", ""]
    delivered = [x for x in recs if x.get("portfolio_status")]
    if delivered:
        ccs = sorted({x["country_id"] for x in delivered})
        table = Counter((x["portfolio_status"], x["country_id"]) for x in delivered)
        lines += ["## 7. The delivery of 2026-12-27 against the repository", "",
                  f"{len(delivered)} candidates, each with one portfolio status.", "",
                  md_table(["status", *ccs, "total"],
                           [[s, *[table[(s, c)] for c in ccs], sum(table[(s, c)] for c in ccs)] for s in PORTFOLIO_STATUSES]
                           + [["total", *[sum(1 for x in delivered if x["country_id"] == c) for c in ccs], len(delivered)]]), "",
                  md_table(["id", "name", "cc", "status", "registry", "tranche", "why", "tier", "wave", *PROPERTIES],
                           [[x["research_id"], x["name"], x["country_id"], x["portfolio_status"], x["registry_status_now"],
                             x["tranche"].split("_")[0], x["portfolio_status_reason"],
                             (x["qualification_plan"]["tier"] or "-").split("_")[0], x["qualification_plan"]["wave"] or "-",
                             *[x["recorded_properties"][k]["value"] if x["recorded_properties"][k]["value"] != "unverified" else "?"
                               for k in PROPERTIES]]
                            for x in sorted(delivered, key=lambda x: (x["country_id"], PORTFOLIO_STATUSES.index(x["portfolio_status"]),
                                                                      x["name"]))]), ""]
    plan = prog["qualification_plan"]
    lines += ["## 8. Qualification plan", "", f"{plan['status']}. Not before: {plan['not_before']}. Properties in section 7 are claims "
              "of the research material (`?` = unverified) unless the registry states them; none is documented against a publisher's page.", "",
              "Criteria:", "", *[f"- {c}" for c in plan["criteria"]], "",
              md_table(["tier", "meaning"], [[k, v] for k, v in plan["tiers"].items()]), "",
              f"Caps per outlet: {plan['transport_requests_per_outlet_at_most']} transport requests, {plan['article_requests_per_outlet_at_most']} "
              f"articles; at most {plan['wave_size_at_most']} outlets per wave. Holds checked: {plan['holds_checked_against']['held_origins']} "
              f"origins and {plan['holds_checked_against']['held_addresses']} addresses of {plan['holds_checked_against']['prepared_on']}.", ""]
    for w in plan["waves"]:
        lines += [f"### Wave {w['wave']}: {w['outlet_count']} outlets ({', '.join(f'{k} {v}' for k, v in w['by_country'].items())}); "
                  f"at most {w['transport_request_cap']} requests, {w['article_request_cap']} articles", "",
                  md_table(["#", "id", "name", "cc", "tier", "reason", "routes", "first step", "known", "risks"],
                           [[e["order"], e["research_id"], e["name"], e["country_id"], e["tier"].split("_")[0], e["tier_reason"],
                             " ".join(f"{t['url']} ({t['kind']})" for t in e["routes"]), e["first_step"] or "-", e["known"] or "-",
                             e["risks"] or "-"] for e in w["outlets"]]), ""]
    lines += ["### Waiting: something is cleared first", "",
              md_table(["id", "name", "cc", "what is missing", "known"],
                       [[e["research_id"], e["name"], e["country_id"], e["tier_reason"], e["known"] or "-"] for e in plan["waiting"]]), ""]
    return "\n".join(lines)


# --- main -----------------------------------------------------------------------------------------------
def produce(inputs_path: str | None = None) -> dict[str, str]:
    global VERSION
    inputs = read_json(inputs_path or INPUTS)
    VERSION = inputs.get("output_version", VERSION)
    res = load_research(inputs)
    repo = load_repo(inputs)
    review = read_json(inputs["review_layers"][-1])
    recon = reconcile(res, repo, inputs)
    inv, plan = build(res, repo, review)
    recon["checks"] += status_checks(inv, review, plan)
    recon["mismatches"] = [c["id"] for c in recon["checks"] if c["result"] == "MISMATCH"]
    inv["reconciliation"] = recon
    prog = build_program(inv, review, plan)
    for k in ("country_rank", "oct_nov_rank", "tranche_of", "by_tranche"):
        pass
    inv_out = {k: v for k, v in inv.items() if k not in ("country_rank", "oct_nov_rank", "tranche_of")}
    inv["by_tranche"] = inv["by_tranche"]
    md = build_markdown(inv, prog, recon)
    return {
        f"{PORTFOLIO_DIR}/portfolio_inventory_{VERSION}.json": dump(inv_out),
        f"{PORTFOLIO_DIR}/qualification_program_{VERSION}.json": dump(prog),
        f"docs/corpus_supply/research/PORTFOLIO_AND_QUALIFICATION_PLAN_{VERSION}.md": md + "\n",
    }


def delta(old_path: str, new_text: str) -> int:
    old = json.loads(Path(old_path).read_text(encoding="utf-8"))
    new = json.loads(new_text)

    def index(doc: dict) -> dict[str, str]:
        return {e["entry_key"]: e["entry_hash"] for sec in ("hypotheses", "research_records", "routes") for e in doc[sec]}
    a, b = index(old), index(new)
    added = sorted(set(b) - set(a))
    removed = sorted(set(a) - set(b))
    changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    print(f"added {len(added)}, changed {len(changed)}, removed {len(removed)}, unchanged {len(set(a) & set(b)) - len(changed)}")
    for label, keys in (("added", added), ("changed", changed), ("removed", removed)):
        for k in keys:
            print(f"  {label}: {k}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true", help="write the three outputs")
    g.add_argument("--check", action="store_true", help="fail if the committed outputs differ from a rebuild")
    g.add_argument("--delta", metavar="OLD_INVENTORY", help="list added, changed and removed entries against an older inventory")
    ap.add_argument("--inputs", default=None, help="an inputs manifest other than the committed one (tests, dry runs)")
    args = ap.parse_args(argv)
    out = produce(args.inputs)
    if args.write:
        for rel, text in out.items():
            p = ROOT / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            print("wrote", rel)
        return 0
    if args.check:
        bad = [rel for rel, text in out.items() if not (ROOT / rel).exists() or (ROOT / rel).read_bytes() != text.encode("utf-8")]
        if bad:
            print("DIFFERS:", *bad, sep="\n  ")
            return 1
        print("portfolio outputs are what the builder gives")
        return 0
    return delta(args.delta, out[f"{PORTFOLIO_DIR}/portfolio_inventory_{VERSION}.json"])


if __name__ == "__main__":
    sys.exit(main())
