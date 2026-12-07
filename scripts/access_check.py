"""The bounded real access check (CPD-0054; operator brief of 2026-12-07 §6): does an anonymous browser see the whole article?

    python scripts/access_check.py plan    --runtime <ws> --work <work dir> --plan config/access_checks/<plan>.json
    python scripts/access_check.py run     --runtime <ws> --work <work dir> --authorization config/access_checks/<record>.json
    python scripts/access_check.py analyze --work <work dir> --out <result.json>

``plan`` is offline: it draws development URLs, writes the pre-registered allow rules, budgets and judging rules (the tracked plan
holds fetch ids and digests; the URLs and the stored article words stay in the work directory). ``run`` is the only part that
touches the network and refuses unless the authorisation record is tracked, unchanged and pushed, names exactly this plan, today is
inside its window, the acquisition switch is armed and no block has run before. Every request of the browser is counted; images,
media, fonts and hosts outside the allow rules are never sent. Nothing logs in, bypasses a wall or overrides a robots rule: a
refusal, a challenge or a Disallow ends that path. The result is development evidence only -- nothing is acquired into the corpus.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import access_control, acquisition, core_pipeline, crawler_identity, extraction as E, pack, policy, registry, robots  # noqa: E402

SEED = 20261207
OUTLETS = ("es_el_mundo", "ar_perfil", "co_semana", "cr_la_nacion", "uy_ladiaria")
PAGES_PER_OUTLET = 6
BUDGET = {"navigations": 30, "transport_requests": 300, "issue_stop_total": 285, "issue_stop_per_outlet": 56,
          "seconds_between_loads_of_one_outlet": 20, "block_seconds": 1800, "no_new_load_after_seconds": 1650}
# Hosts a request may be sent to: the publisher's own, and what a wall, a subscription, a consent dialog or the tag manager that
# injects them is served from. Everything else (advertising, analytics, social, video, widgets) is refused before it is sent.
VENDOR_SUFFIXES = ("piano.io", "tinypass.com", "cxense.com", "evolok.net", "zephr.com", "pelcro.com", "poool.fr", "wallkit.net",
                   "arc-cdn.net", "arc.pub", "privacy-center.org", "consentmanager.net", "cmp.inmobi.com",
                   "fundingchoicesmessages.google.com", "googletagmanager.com", "tiqcdn.com", "mrf.io", "news.google.com")
FIRST_PARTY = {"es_el_mundo": ("elmundo.es", "uecdn.es", "unidadeditorial.es"), "ar_perfil": ("perfil.com",),
               "co_semana": ("semana.com",), "cr_la_nacion": ("nacion.com", "gruponacion.biz"),
               "uy_ladiaria": ("ladiaria.com.uy", "cdn.jsdelivr.net")}
BLOCKED_TYPES = ("image", "media", "font", "websocket", "eventsource", "texttrack", "manifest", "ping")
WALL_PHRASES = re.compile(
    r"suscr[ií]bete (?:para|y) (?:seguir|continuar|leer)|para (?:seguir|continuar) leyendo|"
    r"contenido (?:exclusivo|premium) (?:para|de) (?:suscriptores|socios|miembros)|"
    r"(?:art[ií]culo|nota|contenido) (?:exclusiv[oa]|solo|sólo) para (?:suscriptores|socios|miembros)|"
    r"ya (?:soy|eres) suscriptor|hazte (?:suscriptor|socio|premium) para|"
    r"(?:reg[ií]strate|inicia sesi[oó]n)(?: gratis)? para (?:seguir|continuar|leer)|"
    r"(?:has alcanzado|llegaste al|has llegado al) (?:el )?l[ií]mite", re.I)
CONSENT_SELECTORS = ("#didomi-notice-agree-button", "a.cmpboxbtnyes", ".cmpboxbtnyes", ".qc-cmp2-summary-buttons button[mode='primary']",
                     "button.fc-cta-consent", "#onetrust-accept-btn-handler")
CONSENT_TEXTS = ("Aceptar y continuar", "Aceptar y cerrar", "Aceptar todo", "Aceptar", "Acepto", "Consentir", "Agree")
RULES = {
    "coverage": "share of the 5-word sequences of the stored article body (article_html/0.4.2 on the development page) found in the "
                "live page: 'visible' in rendered, unclipped text after waiting and scrolling; 'delivered' in all DOM text",
    "page": "not_loaded: no 2xx document, an access control, a refusal or no budget; walled: a covering subscription dialog without a "
            "close control, or a wall phrase and visible < 0.9, or visible < 0.5 while delivered >= 0.9; free_complete: visible >= "
            "0.9 and none of the former (a subscription notice that restricts nothing does not count); unresolved: everything else",
    "outlet": "over the loaded pages that declared themselves not free (at least 2): all free_complete -> declaration_not_a_restriction; "
              "all walled -> effective_paywall; first free and a later one walled -> metered_or_mixed; otherwise unresolved",
}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, value) -> str:
    data = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return _sha(data)


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def grams(tokens: list[str], n: int = 5) -> set[str]:
    return {" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)} if len(tokens) >= n else set()


def coverage(reference: set[str], text: str) -> float | None:
    return round(len(reference & grams(words(text))) / len(reference), 4) if reference else None


def host_allowed(outlet_id: str, host: str, resource_type: str) -> bool:
    if resource_type in BLOCKED_TYPES or not host:
        return False
    return any(host == suffix or host.endswith("." + suffix) for suffix in FIRST_PARTY[outlet_id] + VENDOR_SUFFIXES)


def classify_page(*, loaded: bool, visible: float | None, delivered: float | None, wall_phrase: bool, covering_dialog: bool) -> str:
    if not loaded or visible is None:
        return "not_loaded"
    if covering_dialog or (wall_phrase and visible < 0.9) or (visible < 0.5 and (delivered or 0) >= 0.9):
        return "walled"
    return "free_complete" if visible >= 0.9 else "unresolved"


def outlet_verdict(pages: list[dict]) -> str:
    seen = [p["class"] for p in pages if p["declared"] == "not_free" and p["class"] != "not_loaded"]
    if len(seen) < 2:
        return "unresolved"
    if all(c == "free_complete" for c in seen):
        return "declaration_not_a_restriction"
    if all(c == "walled" for c in seen):
        return "effective_paywall"
    if seen[0] == "free_complete" and "walled" in seen[1:]:
        return "metered_or_mixed"
    return "unresolved"


# --- plan (offline) -----------------------------------------------------------------------------------------------------


def plan(arguments) -> int:
    import study_content_quality as S  # noqa: PLC0415

    from coprepan import content_quality as Q  # noqa: PLC0415
    from coprepan.canary_driver import access_holds_from_evidence  # noqa: PLC0415
    from coprepan.extraction_body import ARTICLE_4_2  # noqa: PLC0415

    work = Path(arguments.work)
    development = set(json.loads((REPOSITORY / "docs/intake/validation/development_population_2026-11-16.json").read_text(encoding="utf-8"))["fetch_ids"])
    workspace = core_pipeline.Workspace(Path(arguments.runtime))
    pool: dict[str, dict[str, list]] = {o: {"not_free": [], "free": []} for o in OUTLETS}
    for record, path, entry in S.pages(workspace):
        outlet = record["outlet_id"]
        if outlet not in OUTLETS or record["fetch_id"] not in development:
            continue
        stored = pack.read_fetch_record(path, entry)
        body = pack.read_body(path, entry)
        rec = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
        if rec["outcome"] != E.OUTCOME_EXTRACTED:
            continue
        text = E.body_text(rec["blocks"])
        if len(words(text)) < 150:
            continue
        try:
            html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                                E.declared_charset_of(stored["response"]["headers"]))
        except E.ContentDecodingError:
            continue
        access = Q.access_features(html, rec)
        declared = "not_free" if access.get("declared_not_free") else "free"
        pool[outlet][declared].append({"fetch_id": record["fetch_id"], "url": record["request"]["requested_url"], "declared": declared,
                                       "body": text})
    rng = random.Random(SEED)
    chosen: list[dict] = []
    for outlet in OUTLETS:
        not_free = sorted(pool[outlet]["not_free"], key=lambda p: p["fetch_id"])
        free = sorted(pool[outlet]["free"], key=lambda p: p["fetch_id"])
        rng.shuffle(not_free)
        rng.shuffle(free)
        # order: two not-free pages, then one declared-free control where the outlet has one, then not-free pages
        order = not_free[:2] + free[:1] + not_free[2:]
        for position, page in enumerate(order[:PAGES_PER_OUTLET], 1):
            chosen.append({**page, "outlet_id": outlet, "position": position})
    holds = access_holds_from_evidence(workspace, reclassify=True)
    held = sorted(k for k in holds if any(urlsplit(p["url"]).netloc == urlsplit(k).netloc for p in chosen))
    chosen.sort(key=lambda p: (p["position"], OUTLETS.index(p["outlet_id"])))       # round robin across the outlets
    private = {"pages": chosen}
    urls_sha = _write(work / "urls.json", private)
    document = {
        "schema": "coprepan-access-check-plan/v1", "plan_id": "ac-2026-12-07", "seed": SEED,
        "population": "development_population_2026-11-16 only (extracted body >= 150 words); no holdout and no reserve page",
        "outlets": list(OUTLETS), "pages_per_outlet": PAGES_PER_OUTLET,
        "pages": [{"fetch_id": p["fetch_id"], "outlet_id": p["outlet_id"], "position": p["position"], "declared": p["declared"],
                   "url_sha256": _sha(p["url"].encode("utf-8"))} for p in chosen],
        "private_urls_sha256": urls_sha, "budget": BUDGET, "judging_rules": RULES, "wall_phrases": WALL_PHRASES.pattern,
        "allowed_hosts": {o: sorted(FIRST_PARTY[o] + VENDOR_SUFFIXES) for o in OUTLETS}, "blocked_resource_types": list(BLOCKED_TYPES),
        "consent": "a consent dialog that covers the page is accepted once per outlet (a reader's ordinary step; the browser profile "
                   "is new and discarded); nothing else is clicked",
        "static_files": "scripts and style sheets already received in the outlet's session are served locally again (a browser cache)",
        "known_holds_on_these_origins": held,
        "not_covered": "a metered wall that appears after more articles; behaviour behind blocked hosts; walls for returning readers",
    }
    sha = _write(Path(arguments.plan), document)
    print(json.dumps({"pages": len(chosen), "by_outlet": Counter(p["outlet_id"] for p in chosen),
                      "declared": Counter(p["declared"] for p in chosen), "holds": held, "plan_sha256": sha}))
    return 0


# --- run (the only part that touches the network) -----------------------------------------------------------------------


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPOSITORY), *args], capture_output=True, text=True)


def gate(record_path: Path, work: Path, *, now: datetime | None = None) -> dict:
    """Every refusal before the first request. Returns the record, plan and private pages."""
    problems: list[str] = []
    record = json.loads(record_path.read_text(encoding="utf-8"))
    relative = record_path.resolve().relative_to(REPOSITORY.resolve()).as_posix()
    plan_path = REPOSITORY / record["plan"]
    if record.get("kind") != "DELEGATED_ACCESS_CHECK_AUTHORIZATION":
        problems.append("not an access-check authorisation")
    for tracked in (relative, record["plan"], "config/acquisition_policy.json"):
        if _git("ls-files", "--error-unmatch", tracked).returncode or _git("diff", "--quiet", "HEAD", "--", tracked).returncode:
            problems.append(f"{tracked} is not tracked and unchanged")
    if len(_git("log", "--format=%H", "--", relative).stdout.split()) != 1:
        problems.append("the authorisation record was not written exactly once")
    _git("fetch", "--quiet", "origin")
    if _git("rev-parse", "HEAD").stdout.strip() != _git("rev-parse", "origin/main").stdout.strip():
        problems.append("HEAD is not origin/main")
    local = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo("Europe/Berlin"))
    first = datetime.fromisoformat(record["valid_from"]).replace(tzinfo=ZoneInfo("Europe/Berlin"))
    last = datetime.fromisoformat(record["valid_until"]).replace(tzinfo=ZoneInfo("Europe/Berlin"))
    if not first <= local <= last:
        problems.append(f"{local.isoformat()} is outside {record['valid_from']} .. {record['valid_until']}")
    if _sha(plan_path.read_bytes()) != record["plan_sha256"]:
        problems.append("the plan is not the authorised one")
    plan_document = json.loads(plan_path.read_text(encoding="utf-8"))
    private = work / "urls.json"
    if not private.exists() or _sha(private.read_bytes()) != plan_document["private_urls_sha256"]:
        problems.append("the private URL file is not the planned one")
    if (work / "run_started.json").exists():
        problems.append("a block has already run: this authorisation covers one")
    acquisition_policy = policy.load_policy()
    if acquisition_policy["external_acquisition"] != "enabled":
        problems.append("the acquisition switch is not armed")
    if acquisition_policy["policy_version"] not in record["policy_versions"]:
        problems.append("the policy in force is not one the record names")
    if problems:
        raise SystemExit("refused: " + "; ".join(problems))
    return {"record": record, "plan": plan_document, "pages": json.loads(private.read_text(encoding="utf-8"))["pages"],
            "policy": acquisition_policy}


class Counter300:
    """Every request that is sent, by outlet; the hard stops of the budget."""

    def __init__(self) -> None:
        self.total, self.by_outlet, self.log = 0, Counter(), []

    def may_issue(self, outlet: str) -> bool:
        return self.total < BUDGET["issue_stop_total"] and self.by_outlet[outlet] < BUDGET["issue_stop_per_outlet"]

    def sent(self, outlet: str, url: str, kind: str, how: str) -> None:
        self.total += 1
        self.by_outlet[outlet] += 1
        self.log.append({"at": datetime.now(timezone.utc).isoformat(), "outlet_id": outlet, "host": urlsplit(url).hostname,
                         "type": kind, "how": how})

    def refused(self, outlet: str, url: str, kind: str, why: str) -> None:
        self.log.append({"at": datetime.now(timezone.utc).isoformat(), "outlet_id": outlet, "host": urlsplit(url).hostname,
                         "type": kind, "how": f"not_sent:{why}"})


class _CountRedirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, counter: Counter300, outlet: str) -> None:
        self.counter, self.outlet = counter, outlet

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.counter.sent(self.outlet, newurl, "robots", "redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_robots(origin: str, outlet: str, user_agent: str, counter: Counter300) -> tuple[robots.RobotsEvidence, str]:
    counter.sent(outlet, origin + "/robots.txt", "robots", "sent")
    opener = urllib.request.build_opener(_CountRedirects(counter, outlet))
    request = urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": user_agent})
    try:
        with opener.open(request, timeout=20) as response:
            status, headers, body = response.status, list(response.headers.items()), response.read(robots.MAX_ROBOTS_BYTES)
    except urllib.error.HTTPError as error:
        status, headers, body = error.code, list(error.headers.items()), error.read(robots.MAX_ROBOTS_BYTES)
    except (urllib.error.URLError, TimeoutError, OSError):
        return robots.evidence_from_response(None, None), access_control.UNKNOWN
    encoding = next((v for k, v in headers if k.lower() == "content-encoding"), "identity")
    return robots.evidence_from_response(status, body, encoding), access_control.classify_response(status, headers, body)


_TEXT_JS = """() => {
  const shown = el => { for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false; }
    return true; };
  const visible = [], all = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const p = n.parentElement; if (!p || ['SCRIPT','STYLE','NOSCRIPT','TEMPLATE'].includes(p.tagName)) continue;
    const t = n.nodeValue.trim(); if (!t) continue;
    all.push(t);
    if (!shown(p)) continue;
    const range = document.createRange(); range.selectNodeContents(n);
    const rects = range.getClientRects(); if (!rects.length) continue;
    let clipped = false;
    for (let e = p; e && e !== document.body; e = e.parentElement) {
      const s = getComputedStyle(e);
      if (s.overflowY === 'hidden' || s.overflowY === 'clip') { const b = e.getBoundingClientRect();
        if (rects[0].top >= b.bottom - 1 || rects[0].bottom <= b.top + 1) { clipped = true; break; } } }
    if (!clipped) visible.push(t);
  }
  return {visible: visible.join(' '), all: all.join(' ')};
}"""

_DIALOG_JS = """() => {
  const vw = innerWidth, vh = innerHeight;
  return [...document.querySelectorAll('body *')].filter(e => {
    const s = getComputedStyle(e); if (!(s.position === 'fixed' || s.position === 'sticky')) return false;
    if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) < 0.1) return false;
    const r = e.getBoundingClientRect();
    const w = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0)), h = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
    return w * h >= 0.4 * vw * vh;
  }).map(e => { const text = (e.innerText || '').slice(0, 600);
    const close = !!e.querySelector('[aria-label*="errar" i],[aria-label*="close" i],[class*="close" i],[class*="cerrar" i]')
                  || /(^|\\n)\\s*(×|x|cerrar|no, gracias|ahora no)\\s*($|\\n)/i.test(text);
    return {cls: String(e.className).slice(0, 80), text, close}; });
}"""


def covering_dialogs(found: list[dict]) -> tuple[bool, bool]:
    """(a covering subscription dialog without a close control, a covering consent dialog)."""
    subscription = re.compile(r"suscr|suscriptor|premium|reg[ií]strate|inicia sesi[oó]n", re.I)
    consent = re.compile(r"cookie|privacidad|consentimiento|consent", re.I)
    wall = any(subscription.search(d["text"]) and not consent.search(d["text"]) and not d["close"] for d in found)
    return wall, any(consent.search(d["text"]) for d in found)


def _accept_consent(page) -> str | None:
    for frame in page.frames:
        for selector in CONSENT_SELECTORS:
            try:
                target = frame.locator(selector).first
                if target.is_visible():
                    target.click(timeout=3000)
                    return selector
            except Exception:  # noqa: BLE001 -- a selector that is not there or not clickable is not an error of the check
                continue
        for text in CONSENT_TEXTS:
            try:
                target = frame.get_by_role("button", name=text, exact=True).first
                if target.is_visible():
                    target.click(timeout=3000)
                    return f"button:{text}"
            except Exception:  # noqa: BLE001
                continue
    return None


def _json_ld_free(html: str) -> list[str]:
    return sorted({m.lower() for m in re.findall(r'"isAccessibleForFree"\s*:\s*"?(true|false)"?', html, re.I)})


def observe(context, outlet: str, page_plan: dict, counter: Counter300, work: Path, *, consented: bool, wait_ms: int = 8000) -> dict:
    """One navigation, one measurement. The page is closed afterwards so nothing keeps requesting."""
    page = context.new_page()
    row = {"fetch_id": page_plan["fetch_id"], "outlet_id": outlet, "position": page_plan["position"], "declared": page_plan["declared"],
           "started_at": datetime.now(timezone.utc).isoformat(), "status": None, "loaded": False, "consent": None}
    reference = grams(words(page_plan["body"]))
    sent_before = counter.by_outlet[outlet]
    try:
        try:
            response = page.goto(page_plan["url"], wait_until="load", timeout=45000)
        except Exception as error:  # noqa: BLE001 -- a load event that never comes: measure what arrived
            response = None
            row["navigation_note"] = type(error).__name__
        document_status = row.get("document_status") or (response.status if response else None)
        row["status"] = document_status
        row["final_host"] = urlsplit(page.url).hostname
        page.wait_for_timeout(wait_ms)
        html = page.content()
        if response is not None:
            seen = access_control.classify_response(response.status, list(response.headers.items()), html.encode("utf-8")[:200000])
            redirect = access_control.classify_redirect(page.url) if page.url != page_plan["url"] else None
            if redirect or (seen != access_control.NONE_OBSERVED and not 200 <= response.status < 300):
                row["access_control"] = redirect or seen
                return row
            if not 200 <= response.status < 300:
                return row
        first = page.evaluate(_TEXT_JS)
        row["visible_t1"] = coverage(reference, first["visible"])
        wall, consent = covering_dialogs(page.evaluate(_DIALOG_JS))
        if not consented:
            accepted = _accept_consent(page)
            if accepted:
                row["consent"] = accepted
                page.wait_for_timeout(2500)
        for _ in range(8):
            page.mouse.wheel(0, 900)
            page.wait_for_timeout(600)
        page.wait_for_timeout(4000)
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(1000)
        later = page.evaluate(_TEXT_JS)
        html = page.content()
        wall, consent = covering_dialogs(page.evaluate(_DIALOG_JS))
        phrases = sorted({m.group(0).lower() for m in WALL_PHRASES.finditer(later["visible"])})
        row.update({"loaded": True, "visible": coverage(reference, later["visible"]), "delivered": coverage(reference, later["all"]),
                    "visible_words": len(words(later["visible"])), "stored_body_words": len(words(page_plan["body"])),
                    "wall_phrases": phrases[:5], "covering_dialog": wall, "covering_consent_dialog": consent,
                    "live_is_accessible_for_free": _json_ld_free(html)})
        stem = f"{page_plan['outlet_id']}_{page_plan['position']}"
        (work / "dom").mkdir(exist_ok=True)
        (work / "dom" / f"{stem}.html").write_text(html, encoding="utf-8", newline="\n")
        (work / "shots").mkdir(exist_ok=True)
        page.screenshot(path=str(work / "shots" / f"{stem}.jpg"), type="jpeg", quality=55, full_page=False)
    except Exception as error:  # noqa: BLE001 -- one page that cannot be measured is a result, not a failed block
        row["measurement_error"] = f"{type(error).__name__}: {str(error)[:200]}"
    finally:
        page.close()
        row["requests_sent"] = counter.by_outlet[outlet] - sent_before
    return row


def make_context(browser, outlet: str, counter: Counter300, user_agent: str, cache: dict, allowed=host_allowed):
    context = browser.new_context(user_agent=user_agent, locale="es-ES", viewport={"width": 1366, "height": 900},
                                  service_workers="block", accept_downloads=False)

    def handle(route):
        request = route.request
        url, kind = request.url, request.resource_type
        if url.startswith(("data:", "blob:")):
            return route.continue_()
        if not allowed(outlet, urlsplit(url).hostname or "", kind):
            counter.refused(outlet, url, kind, "rule")
            return route.abort()
        if kind in ("script", "stylesheet") and request.method == "GET" and url in cache:
            counter.refused(outlet, url, kind, "served_from_session_cache")
            return route.fulfill(**cache[url])
        if not counter.may_issue(outlet):
            counter.refused(outlet, url, kind, "budget")
            return route.abort()
        counter.sent(outlet, url, kind, "sent")
        return route.continue_()

    def finished(request):
        if request.resource_type in ("script", "stylesheet") and request.method == "GET" and request.url not in cache:
            try:
                response = request.response()
                if response and response.status == 200:
                    headers = {k: v for k, v in response.headers.items() if k.lower() in ("content-type", "access-control-allow-origin")}
                    cache[request.url] = {"status": 200, "headers": headers, "body": response.body()}
            except Exception:  # noqa: BLE001 -- not cached: it is requested again and counted again
                pass

    def seen(request):
        if request.redirected_from is not None:       # a redirect hop bypasses the route handler: counted here
            counter.sent(outlet, request.url, request.resource_type, "redirect")

    context.route("**/*", handle)
    context.route_web_socket("**/*", lambda ws: ws.close())
    context.on("requestfinished", finished)
    context.on("request", seen)
    return context


def run(arguments) -> int:
    from coprepan.canary_driver import access_holds_from_evidence  # noqa: PLC0415
    from playwright.sync_api import sync_playwright  # noqa: PLC0415

    work = Path(arguments.work)
    state = gate(Path(arguments.authorization), work)
    identity = crawler_identity.load_identity()
    gatekeeper = policy.PolicyGate(state["policy"], registry.load_registry(REPOSITORY / "config" / "outlet_registry.json"), identity)
    holds = access_holds_from_evidence(core_pipeline.Workspace(Path(arguments.runtime)), reclassify=True)
    counter, cache, rows, stopped, last_load, evidence = Counter300(), {}, [], {}, {}, {}
    start = time.monotonic()
    _write(work / "run_started.json", {"at": datetime.now(timezone.utc).isoformat(), "authorization_id": state["record"]["authorization_id"]})
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", headless=True,
                                             args=["--disable-background-networking", "--disable-component-update", "--no-first-run",
                                                   "--disable-default-apps", "--disable-sync"])
        browser_version = browser.version
        probe = browser.new_context()
        default_agent = probe.new_page().evaluate("() => navigator.userAgent")
        probe.close()
        agent = f"{default_agent} {identity.user_agent}"      # the browser as it is, and who is asking (CPD-0014)
        contexts, consented = {}, set()
        for page_plan in state["pages"]:
            outlet, url = page_plan["outlet_id"], page_plan["url"]
            if time.monotonic() - start > BUDGET["no_new_load_after_seconds"] or len([r for r in rows if r.get("navigated")]) >= BUDGET["navigations"]:
                break
            row = {"fetch_id": page_plan["fetch_id"], "outlet_id": outlet, "position": page_plan["position"], "declared": page_plan["declared"],
                   "loaded": False, "navigated": False}
            if outlet in stopped:
                rows.append({**row, "skipped": stopped[outlet]})
                continue
            if not counter.may_issue(outlet):
                rows.append({**row, "skipped": "request budget"})
                continue
            origin = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}"
            if origin in holds or url in holds:
                rows.append({**row, "skipped": f"held: {holds.get(origin) or holds.get(url)}"})
                continue
            if origin not in evidence:
                evidence[origin], seen = fetch_robots(origin, outlet, identity.user_agent, counter)
                if seen not in (access_control.NONE_OBSERVED,) and evidence[origin].state != robots.EVIDENCE_ABSENT:
                    stopped[outlet] = f"robots address: {seen}"
                    rows.append({**row, "skipped": stopped[outlet]})
                    continue
            decision = gatekeeper.evaluate(policy.FetchIntent(url=url, outlet_id=outlet, fetch_kind=acquisition.FETCH_KIND_ITEM,
                                                              at=datetime.now(timezone.utc), transport_host=urlsplit(url).hostname),
                                           evidence[origin])
            if decision.decision != policy.ALLOW or decision.acquisition_decision != policy.ALLOW:
                # a Disallow is not overridden here (brief §6: no robots rule is worked around)
                rows.append({**row, "skipped": f"policy: {decision.acquisition_decision} {decision.reasons}"})
                continue
            pause = max(BUDGET["seconds_between_loads_of_one_outlet"], gatekeeper.interval_seconds(evidence[origin]))
            wait = last_load.get(outlet, -1e9) + pause - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            if outlet not in contexts:
                contexts[outlet] = make_context(browser, outlet, counter, agent, cache)
            last_load[outlet] = time.monotonic()
            observed = observe(contexts[outlet], outlet, page_plan, counter, work, consented=outlet in consented)
            if observed.get("consent"):
                consented.add(outlet)
            observed["navigated"] = True
            observed["browser_seconds"] = round(time.monotonic() - last_load[outlet], 1)
            rows.append(observed)
            if observed.get("access_control"):
                stopped[outlet] = f"access control: {observed['access_control']}"
            print(json.dumps({"outlet": outlet, "position": page_plan["position"], "status": observed.get("status"),
                              "visible": observed.get("visible"), "requests_total": counter.total}), flush=True)
            _write(work / "observations.json", {"rows": rows, "requests_total": counter.total})
            if counter.total >= BUDGET["transport_requests"] - 2:
                break
        for context in contexts.values():
            context.close()
        browser.close()
    _write(work / "requests.json", counter.log)
    _write(work / "observations.json",
           {"schema": "coprepan-access-check-observations/v1", "authorization_id": state["record"]["authorization_id"],
            "browser": f"chromium {browser_version} (headless)", "seconds": round(time.monotonic() - start, 1),
            "requests_total": counter.total, "requests_by_outlet": dict(counter.by_outlet), "stopped": stopped,
            "robots": {o: {"state": e.state, "sha256": e.sha256, "detail": e.detail} for o, e in evidence.items()}, "rows": rows})
    print(json.dumps({"requests_total": counter.total, "rows": len(rows), "seconds": round(time.monotonic() - start, 1)}))
    return 0


def analyze(arguments) -> int:
    work = Path(arguments.work)
    observed = json.loads((work / "observations.json").read_text(encoding="utf-8"))
    log = json.loads((work / "requests.json").read_text(encoding="utf-8"))
    rows = []
    for row in observed["rows"]:
        loaded = bool(row.get("loaded"))
        row["class"] = classify_page(loaded=loaded, visible=row.get("visible"), delivered=row.get("delivered"),
                                     wall_phrase=bool(row.get("wall_phrases")), covering_dialog=bool(row.get("covering_dialog")))
        rows.append(row)
    outlets = {}
    for outlet in OUTLETS:
        own = sorted((r for r in rows if r["outlet_id"] == outlet), key=lambda r: r["position"])
        outlets[outlet] = {"verdict": outlet_verdict(own), "classes": dict(Counter(r["class"] for r in own)),
                           "navigations": sum(bool(r.get("navigated")) for r in own),
                           "requests": observed.get("requests_by_outlet", {}).get(outlet, 0),
                           "hosts_refused_by_rule": sorted({e["host"] for e in log if e["outlet_id"] == outlet and e["how"] == "not_sent:rule"
                                                            and e["type"] in ("script", "xhr", "fetch", "document", "stylesheet")}),
                           "refused_for_budget": sum(e["outlet_id"] == outlet and e["how"] == "not_sent:budget" for e in log)}
    keep = ("fetch_id", "outlet_id", "position", "declared", "status", "class", "visible_t1", "visible", "delivered", "visible_words",
            "stored_body_words", "wall_phrases", "covering_dialog", "covering_consent_dialog", "consent", "live_is_accessible_for_free",
            "requests_sent", "skipped", "access_control", "measurement_error", "navigation_note", "final_host", "started_at")
    result = {"schema": "coprepan-access-check-result/v1", **{k: observed[k] for k in
              ("authorization_id", "browser", "seconds", "requests_total", "requests_by_outlet", "stopped", "robots")},
              "judging_rules": RULES, "outlets": outlets, "pages": [{k: r[k] for k in keep if k in r} for r in rows]}
    _write(Path(arguments.out), result)
    print(json.dumps({o: {k: v for k, v in s.items() if k != "hosts_refused_by_rule"} for o, s in outlets.items()}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--runtime", type=Path, required=True)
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
