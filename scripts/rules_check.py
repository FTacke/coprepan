"""The human check of the rules of 2026-12-25/26 (``coprepan.rules_check``): the sampling frame, the two review packages and the
scoring of a person's answers. Offline; no publisher request; no model. The review itself is served by ``body_review.py``.

    python scripts/rules_check.py frame   --runtime <workspace> --out <frame.jsonl> [--cutoff 2026-12-27T00:00:00Z]
    python scripts/rules_check.py prepare --runtime <workspace> --frame <frame.jsonl> --out-dir <check dir> --record <design.json>
                                          [--seed 20261227]
    python scripts/body_review.py serve   --package <check dir>/core          (and, on port 8767, <check dir>/body)
    python scripts/rules_check.py status  --check <check dir>
    python scripts/rules_check.py score   --check <check dir> --reviewer "<name>" --out <result.json> [--include-not-blind]

``frame`` reads the processing ledger up to the cut-off and the stored pages it has to decide again (under the earlier rules
``content-quality/5`` and the adopted ones); the runtime workspace is read only and its writer lock is never taken. ``prepare``
draws the cases and writes the packages outside the repository (they hold publisher text); the tracked record holds counts,
probabilities and digests only. ``score`` refuses while any case is open.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import adoption, body_review as R, content_quality as Q, core_pipeline, docview, extraction as E, pack  # noqa: E402
from coprepan import pipeline_versions as V, reservations, rules_check as C  # noqa: E402
from coprepan.validation_holdout import holdout_runs  # noqa: E402

FINDINGS = "docs/crosscorpus/CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-26.001_documents.csv"
NEWER = ("content-quality/9", "content-quality/10", "content-quality/11")
FIRST_CHANGE = "content-quality/9"      # the rules of 25 December, between the earlier /5 and the adopted rule set
BODY_OUTLET, BODY_NEW, BODY_OLD = "co_el_espectador", "article_html/0.4.4", "article_html/0.4.2"
LABEL = "rules of 2026-12-25/26"
# The rule set under review, fixed with the check: a later adoption does not change what this check is about.
CHECKED_CORE = "content-quality/11"

# how many cases each family gets (chosen so that one person can finish; see docs/intake/validation/README.md section 5)
PLAN = {
    (C.REMOVED, "service_page"): 14, (C.REMOVED, "paid_section"): 14, (C.REMOVED, "paid_label"): 18,
    (C.REMOVED, "semana_support_line"): 6, (C.REMOVED, "paid_notice"): 5, (C.REMOVED, "reader_contribution"): 18,
    (C.REMOVED, "company_release"): 10, (C.REMOVED, "commercial_content"): 10,
    (C.ADMITTED, "access_relaxation"): 18, (C.ADMITTED, "false_exclusion_corrected"): 10,
    (C.MARKED, "archive_material"): 6,
    (C.SHORT, "too_short"): 10,
}
DOUBTFUL_PER_RULE, DOUBTFUL_BRAND = 3, 5
# the control of what was kept: an outlet at which the changes removed this many documents is a stratum of its own
KEPT_OWN_OUTLET_FROM, KEPT_PER_RULE_OUTLET, KEPT_OTHER = 30, 3, 16
BODY_PLAN = {"changed": 12, "unchanged": 6}


def _write_json(path: Path, value) -> str:
    data = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


class Pages:
    """Stored pages by fetch id, read through the packs' own indexes (no pack is read end to end; nothing is written)."""

    def __init__(self, runtime: Path, outlets_of: dict[str, str]) -> None:
        self.directory = core_pipeline.Workspace(runtime).packs
        wanted: dict[str, set[str]] = defaultdict(set)
        for fetch_id, outlet in outlets_of.items():
            wanted[outlet].add(fetch_id)
        self.where: dict[str, tuple[Path, object]] = {}
        for manifest in sorted(self.directory.glob("*.pack.json")):
            identifier = manifest.name[: -len(".pack.json")]
            ids = wanted.get(pack.pack_outlet(identifier))
            if not ids:
                continue
            for entry in pack.read_index(self.directory, identifier):
                if entry.fetch_id in ids:
                    self.where[entry.fetch_id] = (self.directory / f"{identifier}.warc.gz", entry)

    def read(self, fetch_id: str) -> tuple[dict, bytes]:
        if fetch_id not in self.where:
            raise C.CheckError(f"{fetch_id}: in no sealed pack")
        path, entry = self.where[fetch_id]
        return pack.read_fetch_record(path, entry), pack.read_body(path, entry)


def _decoded(stored, body) -> str | None:
    try:
        html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                            E.declared_charset_of(stored["response"]["headers"]))
    except E.ContentDecodingError:
        return None
    return html


def _decide(stored, body, extractor_name: str) -> dict:
    """The page as ``scientific_processing.process_document`` decides it, under the earlier and under the adopted rules."""
    record = V.extractor(extractor_name).run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
    url = stored["request"]["requested_url"]
    out = {"record": record, "url": url, "html": _decoded(stored, body)}
    if record["outcome"] != E.OUTCOME_EXTRACTED:
        nothing = {"decision": "REJECT", "reasons": [], "evidence": {}}
        return {**out, "earlier": nothing, "first": nothing, "now": nothing, "words": 0}
    features = Q.features(record, http_status=stored["response"]["status"], html=out["html"])
    for key, name in (("earlier", Q.RULESET_5), ("first", FIRST_CHANGE), ("now", CHECKED_CORE)):
        rules = V.ruleset(name)
        access = rules.access_features(out["html"], record, url) if out["html"] is not None else None
        out[key] = rules.assess(features, url=url, access=access)
    return {**out, "words": features["words"]}


def _body_texts(record) -> list[str]:
    return [b["text"] for b in record["blocks"] if b["role"] == E.ROLE_BODY]


def read_ledger(runtime: Path, cutoff: str) -> tuple[dict[str, dict], dict]:
    """The standing row per document as of the cut-off, and what was read (bytes and digest of the ledger's prefix)."""
    path = runtime / "scientific" / "processing.jsonl"
    identity = {}
    identity_path = runtime / "scientific" / "identity.jsonl"
    if identity_path.exists():
        for line in identity_path.read_bytes().splitlines():
            if line.strip():
                row = json.loads(line)
                identity[row["fetch_id"]] = row["document_id"]
    listed = frozenset(holdout_runs())
    standing: dict[str, dict] = {}
    digest, size, rows = hashlib.sha256(), 0, 0
    with path.open("rb") as handle:
        for line in handle:
            if not line.endswith(b"\n"):
                break
            row = json.loads(line)
            if row["processed_at"] > cutoff:
                break                                   # append-only and in time order: the frame ends here
            digest.update(line)
            size, rows = size + len(line), rows + 1
            core = row.get("core") or {}
            standing[row["fetch_id"]] = {
                "fetch_id": row["fetch_id"], "outlet_id": row["outlet_id"], "state": row["state"], "run_id": row["run_id"],
                "ruleset": core.get("ruleset"), "reasons": core.get("reasons") or [], "extractor": row.get("extractor"),
                "unit": row.get("document_id") or (standing.get(row["fetch_id"]) or {}).get("unit")
                        or identity.get(row["fetch_id"]) or row["fetch_id"],
                "fetched": row.get("fetch_started_at") or ""}
    by_document: dict[str, dict] = {}
    for row in sorted(standing.values(), key=lambda r: (r["fetched"], r["fetch_id"])):
        by_document[row["unit"]] = row                  # one unit per document: its latest fetch
    documents = {k: v for k, v in by_document.items()
                 if v["state"] in ("DONE_ANNOTATED", "DONE_NOT_CORE") and v["run_id"] not in listed}
    return documents, {"cutoff": cutoff, "rows": rows, "bytes": size, "prefix_sha256": digest.hexdigest()}


def findings() -> dict[str, str]:
    with (REPOSITORY / FINDINGS).open(encoding="utf-8", newline="") as handle:
        return {row["document_id"].split(":v:")[0]: row["finding"] for row in csv.DictReader(handle)}


def frame(arguments) -> int:
    documents, ledger = read_ledger(arguments.runtime, arguments.cutoff)
    again = {r["fetch_id"]: r["outlet_id"] for r in documents.values()
             if r["ruleset"] in NEWER or (r["outlet_id"] == BODY_OUTLET and r["state"] == "DONE_ANNOTATED")}
    print(f"ledger: {ledger['rows']} rows, {len(documents)} documents decided; {len(again)} pages to decide again", flush=True)
    pages = Pages(arguments.runtime, again)
    listed, out, counts, mismatches = findings(), [], Counter(), []
    for n, row in enumerate(sorted(documents.values(), key=lambda r: r["fetch_id"]), 1):
        item = {"unit": row["unit"], "fetch_id": row["fetch_id"], "outlet_id": row["outlet_id"], "extractor": row["extractor"],
                "state": row["state"], "ruleset": row["ruleset"], "domain": None, "family": None, "body": None}
        accepted = row["state"] == "DONE_ANNOTATED"
        if row["fetch_id"] in again:
            stored, body = pages.read(row["fetch_id"])
            decided = _decide(stored, body, row["extractor"])
            if row["ruleset"] in NEWER and (decided["now"]["decision"] == C.ACCEPT) != accepted:
                mismatches.append(row["fetch_id"])      # the page is not decided as its row says: in no domain
                counts["mismatch_with_ledger"] += 1
                out.append(item)
                continue
            if row["ruleset"] in NEWER:
                found = C.classify(decided["earlier"], decided["first"], decided["now"])
                if found:
                    item["domain"], item["family"] = found
                else:
                    counts["rejected_by_both_rule_sets"] += 1
            elif accepted:
                item["domain"] = item["family"] = C.KEPT
            if row["outlet_id"] == BODY_OUTLET and accepted:
                records = {name: V.extractor(name).run(body, body_sha256=stored["body_sha256"],
                                                       **core_pipeline._extraction_arguments(stored)).record
                           for name in (BODY_OLD, BODY_NEW)}
                item["body"] = "changed" if _body_texts(records[BODY_OLD]) != _body_texts(records[BODY_NEW]) else "unchanged"
        elif accepted:
            item["domain"] = item["family"] = C.KEPT
        if item["domain"] is None and row["state"] == "DONE_NOT_CORE" and row["reasons"] == ["too_short"]:
            item["domain"], item["family"] = C.SHORT, "too_short"
        finding = listed.get(row["unit"])
        if finding and item["domain"] == C.KEPT:
            if finding == "archive_material":
                item["domain"], item["family"] = C.MARKED, "archive_material"
            elif finding.startswith("candidate_"):
                item["domain"], item["family"] = C.DOUBTFUL, finding
            elif finding.startswith("brand_mark_"):
                item["domain"], item["family"] = C.DOUBTFUL, "brand_mark"
        counts[f"{item['domain']}:{item['family']}"] += 1
        if item["body"]:
            counts[f"body:{item['body']}"] += 1
        out.append(item)
        if n % 10000 == 0:
            print(f"{n} documents", flush=True)
    header = {"schema": C.FRAME_SCHEMA, "ledger": ledger, "adopted_core": CHECKED_CORE, "earlier_core": Q.RULESET_5,
              "documents": len(out), "counts": dict(sorted(counts.items())), "mismatches": mismatches}
    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    with arguments.out.open("w", encoding="utf-8", newline="\n") as handle:
        for value in (header, *out):
            handle.write(json.dumps(value, ensure_ascii=False) + "\n")
    print(json.dumps(header["counts"], indent=1))
    print(json.dumps({"mismatches": len(mismatches), "frame": str(arguments.out)}))
    return 0


def draw_population(rows: list[dict], seed: int) -> tuple[list[dict], dict]:
    units: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        if r["domain"]:
            units[(r["domain"], r["family"])].append(r)
    cases, strata = [], {}

    def take(domain, family, members, n, **kwargs):
        got, record = C.draw_family(members, n, label=family, domain=domain, family=family, seed=seed, **kwargs)
        cases.extend(got)
        strata.update(record)

    for (domain, family), n in PLAN.items():
        take(domain, family, units.get((domain, family), []), n)
    for (domain, family), members in sorted(units.items()):
        if domain == C.DOUBTFUL:
            take(domain, family, members, DOUBTFUL_BRAND if family == "brand_mark" else DOUBTFUL_PER_RULE,
                 strata={family: members}, per_stratum={family: min(len(members),
                                                                    DOUBTFUL_BRAND if family == "brand_mark" else DOUBTFUL_PER_RULE)})
    unplanned = sorted(f"{d}:{f}" for d, f in units if d in (C.REMOVED, C.ADMITTED) and (d, f) not in PLAN)
    if unplanned:
        raise C.CheckError(f"families of the frame without a plan: {unplanned}")
    removed = Counter(r["outlet_id"] for (d, _), members in units.items() if d == C.REMOVED for r in members)
    rule_outlets = {outlet for outlet, count in removed.items() if count >= KEPT_OWN_OUTLET_FROM}
    kept = units.get((C.KEPT, C.KEPT), [])
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in kept:
        groups[f"kept|{r['outlet_id'] if r['outlet_id'] in rule_outlets else C.OTHER_OUTLETS}"].append(r)
    quota = {name: min(len(m), KEPT_OTHER if name.endswith("|" + C.OTHER_OUTLETS) else KEPT_PER_RULE_OUTLET)
             for name, m in groups.items()}
    if kept:
        take(C.KEPT, C.KEPT, kept, sum(quota.values()), strata=dict(groups), per_stratum=quota)
    cases.sort(key=lambda c: C.digest_order(seed, "order", c["unit"]))
    for k, case in enumerate(cases, 1):
        case["case_id"] = f"P{k:03d}"
    return cases, strata


def draw_body(rows: list[dict], seed: int) -> tuple[list[dict], dict]:
    cases, strata = [], {}
    for family, n in BODY_PLAN.items():
        members = [r for r in rows if r["body"] == family]
        got, record = C.draw_family(members, n, label=family, domain="body", family=family, seed=seed,
                                    strata={family: members}, per_stratum={family: min(n, len(members))})
        cases.extend(got)
        strata.update(record)
    cases.sort(key=lambda c: C.digest_order(seed, "body-order", c["unit"]))
    for k, case in enumerate(cases, 1):
        case["case_id"] = f"B{k:02d}"
    return cases, strata


def _sealed(case: dict) -> dict:
    return {"case_id": case["case_id"], "fetch_id": case["fetch_id"], "component": case["domain"], "stratum": case["stratum"],
            "inclusion_probability": case["inclusion_probability"], "stratum_size": case["N"]}


def population_material(case: dict, stored: dict, body: bytes, country: str) -> tuple[dict, dict, str]:
    """What the reviewer sees -- the inert page and its model-independent text view, the address cut to its host -- and, sealed,
    what the rules decided."""
    decided = _decide(stored, body, case["extractor"])
    url, html = decided["url"], decided["html"] or ""
    page = {"fetch_id": case["fetch_id"], "body_sha256": stored["body_sha256"], "outlet_id": case["outlet_id"], "url": url,
            "fetched_at": stored["fetch_started_at"]}
    seen, _ = R.case_material("", page, decided["record"], country_id=country, extractor=case["extractor"])
    seen.update({"url": f"{urlsplit(url).scheme}://{urlsplit(url).netloc}/ … (Pfad ausgeblendet)", "title_blocks": [], "blocks": [],
                 "questions": ["category"],
                 "page_text": [{"index": s["i"], "kind": s["tag"], "text": s["text"]} for s in docview.segments(html)]})
    machine = {"blocks": {}, "title_blocks": [], "body_text": "", "words": decided["words"], "body_quality": None,
               "domain": case["domain"], "family": case["family"],
               "core": {"ruleset": CHECKED_CORE, "decision": decided["now"]["decision"], "reasons": decided["now"]["reasons"]},
               "earlier": {"ruleset": Q.RULESET_5, "decision": decided["earlier"]["decision"], "reasons": decided["earlier"]["reasons"]}}
    return seen, machine, R.sanitize(html)


def body_material(case: dict, stored: dict, body: bytes, country: str) -> tuple[dict, dict, str]:
    """A BODY review case of the changed extractor: the blocks without roles; sealed, which of them 0.4.4 and 0.4.2 keep."""
    decided = _decide(stored, body, BODY_NEW)
    old = V.extractor(BODY_OLD).run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
    page = {"fetch_id": case["fetch_id"], "body_sha256": stored["body_sha256"], "outlet_id": case["outlet_id"],
            "url": decided["url"], "fetched_at": stored["fetch_started_at"]}
    seen, machine = R.case_material("", page, decided["record"], country_id=country, extractor=BODY_NEW)
    before = Counter(_body_texts(old))
    shown = {b["text"] for b in seen["blocks"]}
    lost = [t for t in before if t not in shown]
    if lost:
        raise C.CheckError(f"{case['fetch_id']}: {len(lost)} block(s) of the 0.4.2 BODY are not among the shown blocks")
    machine.update({"body_quality": None, "words": decided["words"], "domain": case["domain"], "family": case["family"],
                    "body_0_4_2": sorted(b["index"] for b in seen["blocks"] if before[b["text"]]),
                    "core": {"ruleset": CHECKED_CORE, "decision": decided["now"]["decision"], "reasons": decided["now"]["reasons"]}})
    return seen, machine, R.sanitize(decided["html"] or "")


def prepare(arguments) -> int:
    data = arguments.frame.read_bytes()
    lines = data.decode("utf-8").splitlines()
    header, rows = json.loads(lines[0]), [json.loads(x) for x in lines[1:]]
    if header.get("schema") != C.FRAME_SCHEMA:
        raise C.CheckError(f"{arguments.frame}: not a {C.FRAME_SCHEMA} file")
    registry = json.loads((REPOSITORY / "config" / "outlet_registry.json").read_text(encoding="utf-8"))
    country = {o["outlet_id"]: o["country_id"] for o in registry["outlets"]}
    drawn = {"core": draw_population(rows, arguments.seed), "body": draw_body(rows, arguments.seed)}
    everything = [c for cases, _ in drawn.values() for c in cases]
    pages = Pages(arguments.runtime, {c["fetch_id"]: c["outlet_id"] for c in everything})
    register = reservations.load()
    record = {"schema": C.DESIGN_SCHEMA, "label": LABEL, "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "seed": arguments.seed, "frame_sha256": hashlib.sha256(data).hexdigest(), "ledger": header["ledger"],
              "adopted_core": header["adopted_core"], "earlier_core": header["earlier_core"],
              "frame_documents": header["documents"], "frame_counts": header["counts"],
              "documents_not_decided_as_their_row_says": len(header["mismatches"]),
              "selection": "within a stratum, the n units with the smallest SHA-256 of 'seed|stratum|document'; inclusion "
                           "probability n/N", "packages": {}}
    disagreements = []
    for part, (cases, strata) in drawn.items():
        materials, sealed = {}, []
        for case in cases:
            stored, body = pages.read(case["fetch_id"])
            if reservations.reserved(stored, register):
                raise C.CheckError(f"{case['fetch_id']}: a reserved document is in the frame")
            build = population_material if part == "core" else body_material
            materials[case["fetch_id"]] = build(case, stored, body, country.get(case["outlet_id"], "unknown"))
            expected = case["domain"] not in (C.REMOVED, C.SHORT)
            if (materials[case["fetch_id"]][1]["core"]["decision"] == C.ACCEPT) != expected:
                disagreements.append({"case_id": case["case_id"], "stratum": case["stratum"]})
            sealed.append(_sealed(case))
        task = C.TASK_POPULATION if part == "core" else C.TASK_BODY
        meta = {"label": f"{LABEL}: {part}", "task": task, "reveal": R.REVEAL_AFTER_ALL, "strata": strata,
                "versions": {"extractor": "per case" if part == "core" else BODY_NEW, "quality": CHECKED_CORE,
                             "codebook": adoption.CODEBOOK},
                "sampling": {"seed": arguments.seed, "frame_sha256": record["frame_sha256"]}}
        manifest = R.write_package(arguments.out_dir / part, cases=sealed, materials=materials, meta=meta, repository=REPOSITORY)
        record["packages"][part] = {"package_id": manifest["package_id"], "cases": len(sealed),
                                    "case_listing_sha256": manifest["case_listing_sha256"], "strata": strata}
    record["sampled_cases_the_rules_decide_differently_from_their_domain"] = len(disagreements)
    _write_json(arguments.record, record)
    (arguments.out_dir / "frame.jsonl").write_bytes(data)
    print(json.dumps({part: {"package_id": p["package_id"], "cases": p["cases"],
                             "by_family": dict(Counter(c["family"] for c in drawn[part][0]))}
                      for part, p in record["packages"].items()}, indent=1))
    print(json.dumps({"disagreements": disagreements, "out": str(arguments.out_dir), "record": str(arguments.record)}))
    return 0


def _answers(directory: Path, *, include_not_blind: bool) -> tuple[R.Package, dict]:
    package = R.Package(directory)
    export = R.export(package, R.Journal(package))
    C.require_complete(package.case_ids, export, include_not_blind=include_not_blind)
    return package, export


def rows_of(package: R.Package, export: dict) -> list[dict]:
    """One scoring row per case: the person's answers beside the sealed stratum."""
    key, strata = package.key(), package.manifest["strata"]
    rows = []
    for c in export["cases"]:
        sealed = key[c["case_id"]]
        stratum = strata[sealed["stratum"]]
        row = {"case_id": c["case_id"], "domain": stratum["domain"], "family": stratum["family"], "stratum": sealed["stratum"],
               "N": stratum["N"], "n": stratum["n"], "core": c["core"]["value"], "complete": c["completeness"] == ["complete"],
               "category": c.get("category"), "blind": c["blind"]}
        if package.manifest["task"] == C.TASK_BODY:
            machine = sealed["machine"]
            text = {b["index"]: b["text"] for b in package.cases[c["case_id"]]["blocks"]}
            row["blocks"] = [{"human": b["label"], "new": machine["blocks"][str(b["index"])]["role"] == E.ROLE_BODY,
                              "old": b["index"] in machine["body_0_4_2"], "words": len(text[b["index"]].split())}
                             for b in c["blocks"]]
        rows.append(row)
    return rows


def score(arguments) -> int:
    if not arguments.reviewer.strip():
        raise C.CheckError("--reviewer: name the person who judged")
    # every package is checked for completeness before anything is computed or written
    loaded = {part: _answers(arguments.check / part, include_not_blind=arguments.include_not_blind) for part in ("core", "body")}
    result = {"schema": C.RESULT_SCHEMA, "reviewer_as_stated": arguments.reviewer.strip(),
              "scored_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "codebook": adoption.CODEBOOK, "include_not_blind": arguments.include_not_blind,
              "note": "design-weighted estimates for the frame of the package's record; one reviewer; the adopted rules and the "
                      "release are not changed by this result",
              "packages": {part: {"package_id": p.package_id, "events_sha256": x["events_sha256"], "cases": len(x["cases"]),
                                  "not_blind": sum(1 for c in x["cases"] if not c["blind"])} for part, (p, x) in loaded.items()}}
    result["rules"] = C.score_population(rows_of(*loaded["core"]))
    result["extraction_change"] = C.score_body(rows_of(*loaded["body"]))
    if arguments.out.exists():
        raise C.CheckError(f"{arguments.out}: exists -- a result is written once")
    _write_json(arguments.out, result)
    for domain, entry in result["rules"]["domains"].items():
        for name, e in entry["all"].items():
            print(f"{domain:15s} {name:36s} {e['sample_yes']:3d}/{e['sample_n']:<3d} estimate {e['estimate']:.3f} "
                  f"95% {e['interval_95']} of {e['frame_documents']} documents")
    print(json.dumps({"out": str(arguments.out)}))
    return 0


def status(arguments) -> int:
    for part in ("core", "body"):
        package = R.Package(arguments.check / part)
        journal = R.Journal(package)
        closed = sum(1 for c in package.case_ids if journal.state[c]["finalized"])
        print(json.dumps({"package": part, "package_id": package.package_id, "cases": len(package.case_ids), "closed": closed,
                          "events": len(journal.events), "torn_lines_left_out": journal.torn}))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("frame")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cutoff", default="2026-12-27T00:00:00Z")
    p = sub.add_parser("prepare")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--frame", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--record", type=Path, required=True)
    p.add_argument("--seed", type=int, default=20261227)
    p = sub.add_parser("status")
    p.add_argument("--check", type=Path, required=True)
    p = sub.add_parser("score")
    p.add_argument("--check", type=Path, required=True)
    p.add_argument("--reviewer", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--include-not-blind", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        return {"frame": frame, "prepare": prepare, "status": status, "score": score}[arguments.command](arguments)
    except (C.CheckError, R.ReviewError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
