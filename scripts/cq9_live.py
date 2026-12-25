"""The live observation of the CQ9 qualification (frozen design, CPD-0073): does an anonymous browser see the whole article?

    python scripts/cq9_live.py plan    --work <work dir> --plan config/access_checks/<plan>.json                  # offline
    python scripts/cq9_live.py run     --runtime <ws> --work <work dir> --authorization config/access_checks/<record>.json
    python scripts/cq9_live.py analyze --work <work dir> --out <result.json>                                      # offline

``run`` is the only part that touches the network. It drives the instrument of ``scripts/access_check.py`` (imported, unchanged;
budget, first-party hosts and the two wall phrases of CPD-0058 are set at run time) and refuses like that instrument's gate. A
host's sequence stops at its first walled page, at an access control or at a robots refusal. Nothing logs in, resets a profile,
bypasses a wall or overrides a robots rule. Page copies stay in the work directory.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter as Count
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

import access_check as A  # noqa: E402
from coprepan import access_control, acquisition, core_pipeline, crawler_identity, policy, registry, robots  # noqa: E402

CAPS = {"co_semana": 30, "ar_perfil": 30, "ar_la_nacion": 30, "uy_el_observador": 10, "co_el_espectador": 10}
REQUEST_CAPS = {"co_semana": 900, "ar_perfil": 900, "ar_la_nacion": 900, "uy_el_observador": 300, "co_el_espectador": 300}
BUDGET = {"navigations": 110, "transport_requests": 3000, "issue_stop_total": 2990, "seconds_between_loads_of_one_outlet": 20,
          "block_seconds": 6000, "no_new_load_after_seconds": 5700}
FIRST_PARTY = {"co_semana": ("semana.com",), "ar_perfil": ("perfil.com",), "ar_la_nacion": ("lanacion.com.ar", "lanacion.com"),
               "uy_el_observador": ("elobservador.com.uy",), "co_el_espectador": ("elespectador.com",)}
EXTRA_WALL_PHRASES = (r"cre[aá] una cuenta[^.]{0,120}para (?:seguir|continuar) leyendo", r"contenido exclusivo(?s:.){0,200}suscr")
ACCESS_STRATA = {"access:www.semana.com": "co_semana", "access:www.perfil.com": "ar_perfil", "access:www.lanacion.com.ar": "ar_la_nacion"}


class Counter(A.Counter300):
    def may_issue(self, outlet: str) -> bool:
        return self.total < BUDGET["issue_stop_total"] and self.by_outlet[outlet] < REQUEST_CAPS[outlet] - 5


def _instrument() -> None:
    A.FIRST_PARTY = FIRST_PARTY
    A.BUDGET = BUDGET
    A.WALL_PHRASES = re.compile("|".join((A.WALL_PHRASES.pattern, *EXTRA_WALL_PHRASES)), re.I)


def plan(arguments) -> int:
    work = Path(arguments.work)
    key = json.loads((work / "key.json").read_text(encoding="utf-8"))
    rows = {r["fetch_id"]: r for r in map(json.loads, (work / "decisions.jsonl").open(encoding="utf-8"))}
    order = lambda case: A._sha(f"cq9-live\n{key[case]['fetch_id']}".encode())  # noqa: E731
    chosen: dict[str, list] = {o: [] for o in CAPS}
    for case in sorted(key, key=order):
        stratum, fetch_id = key[case]["stratum"], key[case]["fetch_id"]
        outlet = ACCESS_STRATA.get(stratum) or {"hidden": "uy_el_observador", "body044": "co_el_espectador"}.get(stratum)
        if outlet is None or len(chosen[outlet]) >= CAPS[outlet] or rows[fetch_id]["outlet_id"] != outlet:
            continue
        r = rows[fetch_id]
        chosen[outlet].append({"fetch_id": fetch_id, "outlet_id": outlet, "url": r["url"], "case_id": case,
                               "position": len(chosen[outlet]) + 1, "added": r.get("added", []),
                               "declared": "not_free" if r.get("declared_not_free") else "free",
                               "body": "\n\n".join([r["body"], *r.get("added", [])])})
    pages = sorted((p for members in chosen.values() for p in members), key=lambda p: (p["position"], list(CAPS).index(p["outlet_id"])))
    urls_sha = A._write(work / "urls.json", {"pages": pages})
    document = {"schema": "coprepan-cq9-access-plan/v1", "plan_id": "ac-2026-12-25-cq9",
                "design": "docs/intake/validation/CQ9_QUALIFICATION_DESIGN_2026-12-25.md", "private_urls_sha256": urls_sha,
                "page_caps": CAPS, "request_caps": REQUEST_CAPS, "budget": BUDGET, "first_party": FIRST_PARTY,
                "judging_rules": A.RULES, "wall_phrases_added": list(EXTRA_WALL_PHRASES),
                "pages": [{"fetch_id": p["fetch_id"], "outlet_id": p["outlet_id"], "position": p["position"], "case_id": p["case_id"],
                           "declared": p["declared"], "url_sha256": A._sha(p["url"].encode("utf-8"))} for p in pages]}
    sha = A._write(Path(arguments.plan), document)
    print(json.dumps({"pages": len(pages), "by_outlet": {o: len(m) for o, m in chosen.items()}, "plan_sha256": sha}))
    return 0


def gate(record_path: Path, work: Path) -> dict:
    problems: list[str] = []
    record = json.loads(record_path.read_text(encoding="utf-8"))
    relative = record_path.resolve().relative_to(REPOSITORY.resolve()).as_posix()
    plan_path = REPOSITORY / record["plan"]
    if record.get("kind") != "DELEGATED_ACCESS_CHECK_AUTHORIZATION":
        problems.append("not an access-check authorisation")
    for tracked in (relative, record["plan"], "config/acquisition_policy.json", "scripts/cq9_live.py", "scripts/access_check.py"):
        if A._git("ls-files", "--error-unmatch", tracked).returncode or A._git("diff", "--quiet", "HEAD", "--", tracked).returncode:
            problems.append(f"{tracked} is not tracked and unchanged")
    A._git("fetch", "--quiet", "origin")
    if A._git("rev-parse", "HEAD").stdout.strip() != A._git("rev-parse", "origin/main").stdout.strip():
        problems.append("HEAD is not origin/main")
    local = datetime.now(timezone.utc).astimezone(ZoneInfo("Europe/Berlin"))
    first = datetime.fromisoformat(record["valid_from"]).replace(tzinfo=ZoneInfo("Europe/Berlin"))
    last = datetime.fromisoformat(record["valid_until"]).replace(tzinfo=ZoneInfo("Europe/Berlin"))
    if not first <= local <= last:
        problems.append(f"{local.isoformat()} is outside the window")
    if A._sha(plan_path.read_bytes()) != record["plan_sha256"]:
        problems.append("the plan is not the authorised one")
    document = json.loads(plan_path.read_text(encoding="utf-8"))
    private = work / "urls.json"
    if not private.exists() or A._sha(private.read_bytes()) != document["private_urls_sha256"]:
        problems.append("the private URL file is not the planned one")
    if (work / "run_started.json").exists():
        problems.append("a block has already run")
    acquisition_policy = policy.load_policy()
    if acquisition_policy["external_acquisition"] != "enabled":
        problems.append("the acquisition switch is not armed")
    if acquisition_policy["policy_version"] not in record["policy_versions"]:
        problems.append("the policy in force is not one the record names")
    if problems:
        raise SystemExit("refused: " + "; ".join(problems))
    return {"record": record, "pages": json.loads(private.read_text(encoding="utf-8"))["pages"], "policy": acquisition_policy}


def run(arguments) -> int:
    from coprepan.canary_driver import access_holds_from_evidence  # noqa: PLC0415
    from playwright.sync_api import sync_playwright  # noqa: PLC0415

    _instrument()
    work = Path(arguments.work)
    state = gate(Path(arguments.authorization), work)
    identity = crawler_identity.load_identity()
    gatekeeper = policy.PolicyGate(state["policy"], registry.load_registry(REPOSITORY / "config" / "outlet_registry.json"), identity)
    holds = access_holds_from_evidence(core_pipeline.Workspace(Path(arguments.runtime)), reclassify=True)
    counter, cache, rows, stopped, last_load, evidence = Counter(), {}, [], {}, {}, {}
    start = time.monotonic()
    A._write(work / "run_started.json", {"at": datetime.now(timezone.utc).isoformat(), "authorization_id": state["record"]["authorization_id"]})
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", headless=True,
                                             args=["--disable-background-networking", "--disable-component-update", "--no-first-run",
                                                   "--disable-default-apps", "--disable-sync"])
        browser_version = browser.version
        probe = browser.new_context()
        default_agent = probe.new_page().evaluate("() => navigator.userAgent")
        probe.close()
        agent = f"{default_agent} {identity.user_agent}"
        contexts, consented = {}, set()
        for page_plan in state["pages"]:
            outlet, url = page_plan["outlet_id"], page_plan["url"]
            if time.monotonic() - start > BUDGET["no_new_load_after_seconds"] or sum(bool(r.get("navigated")) for r in rows) >= BUDGET["navigations"]:
                break
            row = {"fetch_id": page_plan["fetch_id"], "outlet_id": outlet, "position": page_plan["position"],
                   "case_id": page_plan["case_id"], "declared": page_plan["declared"], "loaded": False, "navigated": False}
            if outlet in stopped or not counter.may_issue(outlet):
                rows.append({**row, "skipped": stopped.get(outlet, "request budget")})
                continue
            origin = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}"
            if origin in holds or url in holds:
                rows.append({**row, "skipped": f"held: {holds.get(origin) or holds.get(url)}"})
                continue
            if origin not in evidence:
                evidence[origin], seen = A.fetch_robots(origin, outlet, identity.user_agent, counter)
                if seen != access_control.NONE_OBSERVED and evidence[origin].state != robots.EVIDENCE_ABSENT:
                    stopped[outlet] = f"robots address: {seen}"
                    rows.append({**row, "skipped": stopped[outlet]})
                    continue
            decision = gatekeeper.evaluate(policy.FetchIntent(url=url, outlet_id=outlet, fetch_kind=acquisition.FETCH_KIND_ITEM,
                                                              at=datetime.now(timezone.utc), transport_host=urlsplit(url).hostname),
                                           evidence[origin])
            if decision.decision != policy.ALLOW or decision.acquisition_decision != policy.ALLOW:
                rows.append({**row, "skipped": f"policy: {decision.acquisition_decision} {decision.reasons}"})
                continue
            pause = max(BUDGET["seconds_between_loads_of_one_outlet"], gatekeeper.interval_seconds(evidence[origin]))
            wait = last_load.get(outlet, -1e9) + pause - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            if outlet not in contexts:
                contexts[outlet] = A.make_context(browser, outlet, counter, agent, cache)
            last_load[outlet] = time.monotonic()
            observed = A.observe(contexts[outlet], outlet, page_plan, counter, work, consented=outlet in consented)
            if observed.get("consent"):
                consented.add(outlet)
            observed.update({"navigated": True, "case_id": page_plan["case_id"]})
            observed["class"] = A.classify_page(loaded=bool(observed.get("loaded")), visible=observed.get("visible"),
                                                delivered=observed.get("delivered"), wall_phrase=bool(observed.get("wall_phrases")),
                                                covering_dialog=bool(observed.get("covering_dialog")))
            if page_plan.get("added"):
                dom = work / "dom" / f"{outlet}_{page_plan['position']}.html"
                text = re.sub(r"<[^>]*>", " ", re.sub(r"<(script|style|noscript|template)\b.*?</\1\s*>", " ",
                                                      dom.read_text(encoding="utf-8"), flags=re.S | re.I)) if dom.exists() else ""
                observed["added_blocks_delivered"] = A.coverage(A.grams(A.words(" ".join(page_plan["added"]))), text)
            rows.append(observed)
            if observed.get("access_control"):
                stopped[outlet] = f"access control: {observed['access_control']}"
            elif observed["class"] == "walled":
                stopped[outlet] = "a walled page ends the host's sequence"
            print(json.dumps({"outlet": outlet, "position": page_plan["position"], "class": observed["class"],
                              "visible": observed.get("visible"), "requests_total": counter.total}), flush=True)
            A._write(work / "observations.json", {"rows": rows, "requests_total": counter.total})
        for context in contexts.values():
            context.close()
        browser.close()
    A._write(work / "requests.json", counter.log)
    A._write(work / "observations.json",
             {"schema": "coprepan-cq9-access-observations/v1", "authorization_id": state["record"]["authorization_id"],
              "browser": f"chromium {browser_version} (headless)", "seconds": round(time.monotonic() - start, 1),
              "requests_total": counter.total, "requests_by_outlet": dict(counter.by_outlet), "stopped": stopped,
              "robots": {o: {"state": e.state, "sha256": e.sha256, "detail": e.detail} for o, e in evidence.items()}, "rows": rows})
    print(json.dumps({"requests_total": counter.total, "rows": len(rows), "seconds": round(time.monotonic() - start, 1)}))
    return 0


def analyze(arguments) -> int:
    work = Path(arguments.work)
    observed = json.loads((work / "observations.json").read_text(encoding="utf-8"))
    log = json.loads((work / "requests.json").read_text(encoding="utf-8"))
    outlets = {}
    for outlet in CAPS:
        own = [r for r in observed["rows"] if r["outlet_id"] == outlet]
        outlets[outlet] = {"loaded": sum(bool(r.get("loaded")) for r in own), "classes": dict(Count(r.get("class", "not_loaded") for r in own)),
                           "declared_not_free_loaded": sum(r.get("loaded", False) and r["declared"] == "not_free" for r in own),
                           "requests": observed["requests_by_outlet"].get(outlet, 0), "stopped": observed["stopped"].get(outlet),
                           "script_hosts_refused_by_rule": sorted({e["host"] for e in log if e["outlet_id"] == outlet
                                                                   and e["how"] == "not_sent:rule" and e["type"] in ("script", "xhr", "fetch")
                                                                   and e["host"]})}
    keep = ("fetch_id", "case_id", "outlet_id", "position", "declared", "status", "class", "visible_t1", "visible", "delivered",
            "visible_words", "stored_body_words", "wall_phrases", "covering_dialog", "live_is_accessible_for_free",
            "added_blocks_delivered", "requests_sent", "skipped", "access_control", "measurement_error", "final_host", "started_at")
    result = {"schema": "coprepan-cq9-access-result/v1",
              **{k: observed[k] for k in ("authorization_id", "browser", "seconds", "requests_total", "stopped", "robots")},
              "outlets": outlets, "pages": [{k: r[k] for k in keep if k in r} for r in observed["rows"]]}
    A._write(Path(arguments.out), result)
    print(json.dumps({o: {k: v for k, v in s.items() if k != "script_hosts_refused_by_rule"} for o, s in outlets.items()}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p = sub.add_parser("run")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--authorization", type=Path, required=True)
    p = sub.add_parser("analyze")
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"plan": plan, "run": run, "analyze": analyze}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
