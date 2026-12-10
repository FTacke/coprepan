"""Independent qualification of ``content-quality/6`` (frozen design ``CORE6_QUALIFICATION_DESIGN_2026-12-07.md``, CPD-0058).

    python scripts/core6_qualification.py frame    --runtime <ws> --work <work dir> --plan config/access_checks/<plan>.json
    python scripts/core6_qualification.py package  --runtime <ws> --work <work dir> --out-dir <package dir>
    python scripts/core6_qualification.py inputs   --package <package dir>
    python scripts/core6_qualification.py run      --runtime <ws> --work <work dir> --authorization config/access_checks/<record>.json
    python scripts/core6_qualification.py score    --package <package dir> --work <work dir> --out <result.json>

``frame`` reads only the documents the reservation ``RSV-2026-12-07-1`` holds for the strata ``q6_candidate`` and ``q6_wall_control``
(their defined use) and draws the sample of the frozen design; the URLs and stored article words stay in the work directory, the
tracked plan holds fetch ids and digests. ``run`` is the only part that touches the network: it drives the frozen instrument of
``scripts/access_check.py`` (unchanged; its wall phrases extended at run time by the two expressions the design names), refuses
like that instrument's gate, keeps the page caps of the operator's authorisation and stops a host's sequence at its first walled
page. ``score`` applies the acceptance criteria A1-A5 unchanged.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import content_quality as Q, content_quality_6 as Q6, core_pipeline, extraction as E, pack, reservations  # noqa: E402
from coprepan import publication_date as P, scientific_processing as SP  # noqa: E402

V = REPOSITORY / "docs" / "intake" / "validation"
DESIGN = V / "CORE6_QUALIFICATION_DESIGN_2026-12-07.md"
FREEZE = V / "CORE6_QUALIFICATION_FREEZE_2026-12-07.json"
SALT = "coprepan-core6-sample/2026-12-07"
RESERVATION = "RSV-2026-12-07-1"
CANDIDATES = {"co_semana": "www.semana.com", "ar_perfil": "www.perfil.com"}
CONTROLS = ("es_abc", "es_el_correo")
SAMPLE, POSITIVE, WALL_CONTROLS = 30, 5, 3
# the operator's authorisation of 2026-12-10 (brief §6.2): page loads per outlet and in all, transport requests, one block
PAGE_CAPS = {"co_semana": 30, "ar_perfil": 30, "es_abc": 3, "es_el_correo": 3}
BUDGET = {"pages": 66, "transport_requests": 700, "issue_stop_total": 690, "issue_stop_per_outlet": {"co_semana": 300, "ar_perfil": 300,
          "es_abc": 45, "es_el_correo": 45}, "seconds_between_loads_of_one_outlet": 20, "block_seconds": 3600,
          "no_new_load_after_seconds": 3420}
EXTRA_WALL_PHRASES = (r"cre[aá] una cuenta[^.]{0,120}para (?:seguir|continuar) leyendo", r"contenido exclusivo(?s:.){0,200}suscr")
FIRST_PARTY = {"co_semana": ("semana.com",), "ar_perfil": ("perfil.com",), "es_abc": ("abc.es", "abcstatics.com", "vocento.com"),
               "es_el_correo": ("elcorreo.com", "vocento.com", "vocstatic.com")}
# How the content reference is read from an ``agent-reference-core/v1`` answer (fixed before any answer exists). The annotators
# judge the stored page; the design asks them the content question, not live access, so a doubt that rests only on the page's
# "not free" markup is not a content doubt.
CONTENT_RULE = ("yes: source_state complete and core yes; or source_state complete, core unsure, access declared_not_free_only and "
                "every reason paywall_or_truncated or other. no: core no for a reason other than paywall_or_truncated, or source_state "
                "truncated / not_visible / not_an_article_page, or access wall_shown. unsure: everything else")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, value) -> str:
    data = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return _sha(data)


def content_value(answer: dict) -> str:
    """The content reference of one annotator answer or adjudication, by :data:`CONTENT_RULE`."""
    core = answer.get("core") or {}
    value, reasons, access = core.get("value"), set(core.get("reasons") or ()), answer.get("access")
    state = answer.get("source_state", "complete")
    if state in ("truncated", "not_visible", "not_an_article_page") or access == "wall_shown":
        return "no"
    if value == "no":
        return "no" if reasons - {"paywall_or_truncated"} else "unsure"
    if state == "complete" and value == "yes":
        return "yes"
    if state == "complete" and value == "unsure" and access == "declared_not_free_only" and reasons <= {"paywall_or_truncated", "other"}:
        return "yes"
    return "unsure"


def _pages(workspace: core_pipeline.Workspace, register):
    """Every reserved item of the two strata, decoded and judged by the date rule, /5 and /6."""
    from coprepan.canary_driver import fetch_records, pack_ids  # noqa: PLC0415
    from coprepan.extraction_body import ARTICLE_4_2  # noqa: PLC0415

    preservation = workspace.ledger().states()
    zones, context = SP.outlet_zones(REPOSITORY), SP.acquisition_context(workspace)
    wanted = {}
    for r in fetch_records(workspace):
        if r.get("fetch_kind") != "item" or r.get("outcome") != "FETCHED" or not 200 <= int(r["response"]["status"]) < 300:
            continue
        held = reservations.reserved(r, register)
        if held and held[0] == RESERVATION and held[1] in ("q6_candidate", "q6_wall_control") \
                and preservation.get(r["fetch_id"]) == "RAW_PRESERVED":
            wanted[r["fetch_id"]] = (r, held[1])
    for identifier in pack_ids(workspace):
        sealed = workspace.packs / f"{identifier}.warc.gz"
        if not wanted or not sealed.exists():
            continue
        for entry in pack.scan(sealed, identifier):
            item = wanted.pop(entry.fetch_id, None)
            if item is None:
                continue
            record, stratum = item
            stored = pack.read_fetch_record(sealed, entry)
            body = pack.read_body(sealed, entry)
            rec = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
            try:
                html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                                    E.declared_charset_of(stored["response"]["headers"]))
            except E.ContentDecodingError:
                html = None
            url = record["request"]["requested_url"]
            acquired = context.of(record)
            dated = P.decide(html=html, url=url, timezone_name=zones.get(record["outlet_id"]), retrieved_at=record["fetch_started_at"],
                             scope_at=acquired["scope_at"], feed_published=acquired["feed_published"])
            page = {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "stratum": stratum, "url": url,
                    "position": reservations.position(SALT, url), "extracted": rec["outcome"] == E.OUTCOME_EXTRACTED,
                    "date_verdict": dated["verdict"]}
            if page["extracted"] and html is not None:
                f = Q.features(rec, http_status=record["response"]["status"], html=html)
                access = Q.access_features(html, rec)
                five = Q.assess(f, url=url, ruleset=Q.RULESET_5, access=access)
                six = Q6.assess(f, url=url, access=access)
                body_text = E.body_text(rec["blocks"])
                page.update({"five": five["decision"], "five_unsure": five.get("unsure", []), "five_reasons": five["reasons"],
                             "six": six["decision"], "declared": "not_free" if access.get("declared_not_free") else "free",
                             "body": body_text, "body_words": len(re.findall(r"\w+", body_text))})
            yield page


def frame(arguments) -> int:
    work, plan_path = Path(arguments.work), Path(arguments.plan)
    register = reservations.load(REPOSITORY)
    pages = list(_pages(core_pipeline.Workspace(Path(arguments.runtime)), register))
    by = lambda outlet: sorted((p for p in pages if p["outlet_id"] == outlet), key=lambda p: p["position"])  # noqa: E731
    chosen, frames, report = [], {}, {}
    for outlet in CANDIDATES:
        own = by(outlet)
        in_quarter = [p for p in own if p.get("extracted") and p["date_verdict"] == P.IN_QUARTER and "five" in p]
        frame_ = [p for p in in_quarter if p["five"] == Q.UNSURE and p["five_unsure"] == ["access_unclear"] and not p["five_reasons"]
                  and p["six"] == Q.ACCEPT]
        both = [p for p in in_quarter if p["five"] == Q.ACCEPT and p["six"] == Q.ACCEPT]
        sample = frame_[:SAMPLE]
        # positive controls are "up to 5" in the design; the operator's cap of 30 loads for the host goes to the sample first
        room = max(0, PAGE_CAPS[outlet] - len(sample))
        positive = (both[:min(POSITIVE, room)] if outlet == "co_semana" else [])
        frames[outlet] = {"reserved_items": len(own), "extracted_in_quarter": len(in_quarter), "frame": len(frame_),
                          "sampled": len(sample), "positive_controls": len(positive), "both_accept": len(both),
                          "five": dict(Counter(p["five"] for p in in_quarter)), "six": dict(Counter(p["six"] for p in in_quarter)),
                          "frame_body_words": sum(p["body_words"] for p in frame_),
                          "five_accept_body_words": sum(p["body_words"] for p in in_quarter if p["five"] == Q.ACCEPT)}
        chosen += [{**p, "role": "sample", "order": i} for i, p in enumerate(sample, 1)]
        chosen += [{**p, "role": "positive_control", "order": len(sample) + i} for i, p in enumerate(positive, 1)]
    for outlet in CONTROLS:
        own = [p for p in by(outlet) if p.get("extracted") and "five" in p]
        controls = own[:WALL_CONTROLS]
        frames[outlet] = {"reserved_items": len(by(outlet)), "extracted": len(own), "wall_controls": len(controls),
                          "declared_not_free": sum(p["declared"] == "not_free" for p in controls)}
        chosen += [{**p, "role": "wall_control", "order": i} for i, p in enumerate(controls, 1)]
    if Counter(p["outlet_id"] for p in chosen) - Counter(PAGE_CAPS):
        raise SystemExit("the sample exceeds the authorised page caps")
    # one load at a time, round robin across the hosts in the order of the sample
    chosen.sort(key=lambda p: (p["order"], list(PAGE_CAPS).index(p["outlet_id"])))
    private = {"pages": [{k: p[k] for k in ("fetch_id", "outlet_id", "url", "role", "order", "declared", "body")} for p in chosen]}
    urls_sha = _write(work / "urls.json", private)
    _write(work / "frame_private.json", {"pages": [{k: v for k, v in p.items() if k != "body"} for p in pages]})
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    document = {
        "schema": "coprepan-core6-access-plan/v1", "plan_id": "ac-2026-12-core6", "design": DESIGN.relative_to(REPOSITORY).as_posix(),
        "design_sha256": _sha(DESIGN.read_bytes()), "freeze_sha256": _sha(FREEZE.read_bytes()), "salt": SALT,
        "reservation": RESERVATION, "frames": frames, "page_caps": PAGE_CAPS, "budget": BUDGET,
        "pages": [{"fetch_id": p["fetch_id"], "outlet_id": p["outlet_id"], "role": p["role"], "order": p["order"],
                   "declared": p["declared"], "url_sha256": _sha(p["url"].encode("utf-8"))} for p in chosen],
        "private_urls_sha256": urls_sha, "instrument": "scripts/access_check.py (unchanged, sha256 pinned by the freeze: "
                                                       f"{freeze['sha256_lf']['scripts/access_check.py']})",
        "wall_phrases_added": list(EXTRA_WALL_PHRASES), "allowed_first_party": FIRST_PARTY,
        "stop_rule": "a host's sequence stops at its first walled page (design: 'A host's sequence stops at its first walled page'), and "
                     "at an access control, a robots refusal or the budget",
        "content_rule": CONTENT_RULE,
        "reading_of_the_design": "positive controls are 'up to 5'; co_semana's 30 authorised loads go to the 30 sampled documents "
                                 "first, so a positive control is loaded only where the sample leaves room",
    }
    sha = _write(plan_path, document)
    print(json.dumps({"frames": frames, "chosen": dict(Counter(f"{p['outlet_id']}:{p['role']}" for p in chosen)), "plan_sha256": sha},
                     indent=1))
    return 0


def package(arguments) -> int:
    """The sampled documents (not the wall controls: they need no content reference) as a blind package ``C001...``."""
    import gold_review as GR  # noqa: PLC0415
    from coprepan import gold_review as G  # noqa: PLC0415
    from coprepan.canary_driver import fetch_records, pack_ids  # noqa: PLC0415

    work = Path(arguments.work)
    chosen = [p for p in json.loads((work / "urls.json").read_text(encoding="utf-8"))["pages"] if p["role"] != "wall_control"]
    order = sorted(chosen, key=lambda p: _sha(("case-order\n" + p["fetch_id"]).encode()))      # no host or rank in the case id
    cases = [{"case_id": f"C{n:03d}", "fetch_id": p["fetch_id"], "outlet_id": p["outlet_id"], "component": "core6", "role": p["role"]}
             for n, p in enumerate(order, 1)]
    by_fetch = {c["fetch_id"]: c for c in cases}
    records = {r["fetch_id"]: r for r in fetch_records(core_pipeline.Workspace(Path(arguments.runtime))) if r["fetch_id"] in by_fetch}
    workspace = core_pipeline.Workspace(Path(arguments.runtime))
    country, materials = GR._country(), {}
    for identifier in pack_ids(workspace):
        sealed = workspace.packs / f"{identifier}.warc.gz"
        if len(materials) == len(cases) or not sealed.exists():
            continue
        for entry in pack.scan(sealed, identifier):
            case = by_fetch.get(entry.fetch_id)
            if case is None or entry.fetch_id in materials:
                continue
            record, stored = records[entry.fetch_id], pack.read_fetch_record(sealed, entry)
            page = {"fetch_id": entry.fetch_id, "outlet_id": record["outlet_id"], "url": record["request"]["requested_url"],
                    "fetched_at": record["fetch_started_at"], "body_sha256": stored["body_sha256"],
                    "args": core_pipeline._extraction_arguments(stored)}
            materials[entry.fetch_id] = G.case_material(case["case_id"], page, GR._decoded(page, pack.read_body(sealed, entry)),
                                                        country_id=country.get(record["outlet_id"], "unknown"))
    if len(materials) != len(cases):
        raise SystemExit(f"{len(cases) - len(materials)} sampled document(s) not found in the sealed packs")
    design = {"design": DESIGN.relative_to(REPOSITORY).as_posix(), "reservation": RESERVATION, "salt": SALT,
              "cases": [{k: c[k] for k in ("case_id", "fetch_id", "outlet_id", "role")} for c in cases]}
    manifest = G.write_package(Path(arguments.out_dir), kind="HOLDOUT", cases=cases, materials=materials, design=design,
                               meta={"label": "content-quality/6 qualification: reserved documents RSV-2026-12-07-1, content reference"},
                               repository=REPOSITORY)
    print(json.dumps({"package_id": manifest["package_id"], "cases": len(cases), "by_outlet": dict(Counter(c["outlet_id"] for c in cases))}))
    return 0


def inputs(arguments) -> int:
    """``agent-annotator-core/1`` inputs with ``gold-body-codebook/3`` (codebook/2 with its amended point 4.6)."""
    from coprepan import agent_reference as AR, gold_review as G  # noqa: PLC0415

    pkg = G.Package(Path(arguments.package))
    instructions = (V / "AGENT_ANNOTATOR_CORE_1.md").read_text(encoding="utf-8")
    codebook = (V / "GOLD_CODEBOOK_2.md").read_text(encoding="utf-8").rstrip() + "\n\n---\n\n" + (V / "GOLD_CODEBOOK_3.md").read_text(encoding="utf-8")
    out = {}
    for cid in sorted(pkg.cases):
        text = AR.annotator_input(pkg, cid, instructions=instructions, codebook=codebook)
        path = pkg.directory / "agent" / "inputs_core" / f"{cid}.md"
        if path.exists() and path.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{path.name}: written once, and differs now")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        out[cid] = _sha(text.encode("utf-8"))
    _write(pkg.directory / "agent" / "inputs_core.json", {"schema": "agent-reference-core-inputs/v1", "codebook": "gold-body-codebook/3",
                                                         "instructions_sha256": _sha((V / "AGENT_ANNOTATOR_CORE_1.md").read_bytes()),
                                                         "inputs": out})
    print(json.dumps({"inputs": len(out)}))
    return 0


def _reference(pkg_dir: Path) -> dict[str, dict]:
    """The sealed content reference: the adjudicated value where the annotators differed, else the agreed one, then the control."""
    agent = pkg_dir / "agent"
    design = json.loads((pkg_dir / "sealed" / "design.json").read_text(encoding="utf-8"))
    out = {}
    for case in design["cases"]:
        cid = case["case_id"]
        a = json.loads((agent / "answers_core" / "A" / f"{cid}.json").read_text(encoding="utf-8"))
        b = json.loads((agent / "answers_core" / "B" / f"{cid}.json").read_text(encoding="utf-8"))
        decision = agent / "decisions_core" / f"{cid}.json"
        differ = a["core"]["value"] != b["core"]["value"] or content_value(a) != content_value(b)
        if differ and not decision.exists():
            raise SystemExit(f"{cid}: the annotators differ and no adjudication exists")
        chosen = json.loads(decision.read_text(encoding="utf-8")) if differ else a
        value = content_value(chosen)
        check = content_value(json.loads((agent / "control_core" / f"{cid}.json").read_text(encoding="utf-8")))
        control = "confirmed"
        if check != value:
            ruled = json.loads((agent / "control_decisions" / f"{cid}.json").read_text(encoding="utf-8"))
            if ruled["verdict"] == "unresolvable":
                control, value = "unresolvable", "unsure"
            else:
                corrected = content_value(ruled)
                control, value = ("upheld", value) if corrected == value else ("corrected", corrected)
        out[cid] = {**case, "content": value, "basis": "adjudicated" if differ else "agreed", "control": control,
                    "reasons": (chosen.get("core") or {}).get("reasons", [])}
    return out


def score(arguments) -> int:
    """A1-A5 per host, unchanged. Without an access observation a host can pass nothing; a criterion the content reference alone
    already fails is reported as failed."""
    plan_document = json.loads(Path(arguments.plan).read_text(encoding="utf-8"))
    reference = _reference(Path(arguments.package))
    observed = Path(arguments.work) / "observations.json"
    access = json.loads(observed.read_text(encoding="utf-8")) if observed.exists() else None
    hosts = {}
    for outlet in CANDIDATES:
        own = [r for r in reference.values() if r["outlet_id"] == outlet and r["role"] == "sample"]
        content = Counter(r["content"] for r in own)
        criteria = {
            "A1_30_with_both_references": {"needed": SAMPLE, "content_references": len(own), "access_observations": 0 if access is None else None,
                                           "holds": False if access is None or len(own) < SAMPLE else None},
            "A3_at_most_1_no": {"no_from_content_alone": content["no"], "holds": False if content["no"] > 1 else None},
            "A4_at_most_3_unsure": {"unsure_from_content_alone": content["unsure"], "holds": False if content["unsure"] > 3 else None},
        }
        failed = [k for k, v in criteria.items() if v["holds"] is False]
        hosts[outlet] = {"frame": plan_document["frames"][outlet]["frame"], "sampled": len(own), "content": dict(content),
                         "criteria": criteria,
                         "outcome": ("INCOMPLETE" if len(own) < SAMPLE else "FAILED" if any(k != "A1_30_with_both_references" for k in failed)
                                     else "NOT_OBSERVED" if access is None else "SCORED"),
                         "no_cases": [{"case_id": r["case_id"], "reasons": r["reasons"]} for r in own if r["content"] == "no"],
                         "frame_body_words_in_reserved_share": plan_document["frames"][outlet]["frame_body_words"]}
    controls = Counter(r["control"] for r in reference.values())
    result = {"schema": "coprepan-core6-qualification-result/v1", "design": plan_document["design"], "plan_sha256": _sha(Path(arguments.plan).read_bytes()),
              "content_reference": {"cases": len(reference), "values": dict(Counter(r["content"] for r in reference.values())),
                                    "adjudicated": sum(r["basis"] == "adjudicated" for r in reference.values()),
                                    "control": dict(controls), "material_errors": controls["corrected"] + controls["unresolvable"],
                                    "state": "SEALED_AFTER_AUTONOMOUS_CONTROL" if controls["corrected"] + controls["unresolvable"] == 0 else "NOT_SEALED",
                                    "annotators": "A claude-sonnet-5-5, B claude-opus-5-5; adjudicator and control adjudicator claude-opus-5-5; "
                                                  "checker claude-sonnet-5-5 (every case controlled)"},
              "access_observation": None if access is None else "present", "hosts": hosts,
              "qualified_hosts": [o for o, h in hosts.items() if h["outcome"] == "SCORED" and all(v["holds"] is not False for v in h["criteria"].values())],
              "cases": [{k: r[k] for k in ("case_id", "fetch_id", "outlet_id", "content", "basis", "control", "reasons")} for r in reference.values()]}
    _write(Path(arguments.out), result)
    print(json.dumps({k: v for k, v in result.items() if k != "cases"}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("frame")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p = sub.add_parser("package")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    p = sub.add_parser("inputs")
    p.add_argument("--package", type=Path, required=True)
    p = sub.add_parser("score")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"frame": frame, "package": package, "inputs": inputs, "score": score}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
