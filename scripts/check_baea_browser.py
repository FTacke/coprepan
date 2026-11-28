"""Check the BAEA / expert-check client in a real browser (Chrome via Playwright), on a **copy** of a package -- the answers
it gives are test answers and never reach the package itself.

Usage:
  python scripts/check_baea_browser.py --package <package with agent/baea_items.json> --reference <reference.json>

Checks: the items are grouped by part (random control, targeted audit, exclusion audit, BAEA); a case check shows the whole
view with the article region marked; "Alles richtig" stays disabled until the text outside the region is confirmed as checked;
an answer is saved and the next open item opens; after a reload the answers are still there (resume); a segment correction is
saved with its label; the inert original is served without scripts; no request leaves the loopback.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import baea, gold_review as G  # noqa: E402


def wait(page, expression: str, timeout: float = 10.0) -> None:
    """Poll a JavaScript expression (the client's CSP refuses eval, so Playwright's wait_for_function cannot be used)."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if page.evaluate(expression):
            return
        time.sleep(0.1)
    raise AssertionError(f"not true within {timeout}s: {expression}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    arguments = parser.parse_args(argv)
    from playwright.sync_api import sync_playwright  # noqa: PLC0415

    results = []

    def check(name, ok):
        results.append((name, bool(ok)))
        print(("PASS " if ok else "FAIL ") + name, flush=True)

    with tempfile.TemporaryDirectory(prefix="baea-check-") as tmp:
        copy = Path(tmp) / "package"
        shutil.copytree(arguments.package, copy)
        (copy / "agent" / "baea_events.jsonl").unlink(missing_ok=True)
        package = G.Package(copy)
        reference = json.loads(arguments.reference.read_text(encoding="utf-8"))
        items = json.loads((copy / "agent" / "baea_items.json").read_text(encoding="utf-8"))["items"]
        server = baea.make_server(package, reference, port=0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_address[1]}/"
        outside = []
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(channel="chrome", headless=True)
                page = browser.new_page()
                page.on("request", lambda r: None if r.url.startswith(url) else outside.append(r.url))
                page.goto(url)
                wait(page, "document.querySelectorAll('#passage li').length > 0")
                groups = page.evaluate("[...document.querySelectorAll('#list .group')].map(e => e.textContent)")
                check("items grouped by part", len(groups) >= 2 and len(groups) == len(set(groups)))
                checks = [i for i in items if i["kind"] == "case_check"]
                if checks:
                    first = checks[0]
                    page.evaluate(f"open({json.dumps(first['item_id'])})")
                    wait(page, f"document.getElementById('meta').textContent.startsWith({json.dumps(first['case_id'])})")
                    shown = page.evaluate("document.querySelectorAll('#passage li:not(.marker)').length")
                    check("case check shows the whole view", shown == len(package.cases[first["case_id"]]["view"]["segments"]))
                    check("region marked", page.evaluate("document.querySelectorAll('#passage li.marker').length") >= 1)
                    check("confirm disabled before the outside is checked", page.evaluate("document.getElementById('confirm').disabled"))
                    page.check("#outside")
                    check("confirm enabled after the outside is checked", not page.evaluate("document.getElementById('confirm').disabled"))
                    page.click("#confirm")
                    wait(page, "document.getElementById('save').textContent.includes('gespeichert')")
                    check("answer saved and the next item opened",
                          page.evaluate(f"S.item.item_id !== {json.dumps(first['item_id'])}"))
                    if len(checks) > 1:
                        second = checks[1]
                        page.evaluate(f"open({json.dumps(second['item_id'])})")
                        wait(page, f"S.item && S.item.item_id === {json.dumps(second['item_id'])}")
                        page.select_option("#value", "body")
                        page.click("#passage li:not(.marker) >> nth=0")
                        page.click("#correct")
                        wait(page, "document.getElementById('save').textContent.includes('gespeichert')")
                page.reload()
                wait(page, "S.data && Object.keys(S.data.state).length > 0")
                state = page.evaluate("S.data.state")
                check("answers survive a reload (resume)", checks and checks[0]["item_id"] in state and state[checks[0]["item_id"]]["closed"])
                if len(checks) > 1:
                    s2 = state.get(checks[1]["item_id"]) or {}
                    check("segment correction saved with its label", s2.get("action") == "correct" and s2.get("segments")
                          and s2["segments"][0]["label"] == "body")
                src = page.request.get(url + "source/" + items[0]["case_id"])
                check("inert original served without scripts", src.status == 200 and "script-src" not in (src.headers.get("content-security-policy") or ""))
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
        events = (copy / "agent" / "baea_events.jsonl").read_text(encoding="utf-8").splitlines()
        check("every answer is one event in the journal", len(events) == (2 if len(checks) > 1 else 1))
        check("no request outside the loopback", not outside)
    failed = [n for n, ok in results if not ok]
    print(json.dumps({"checks": len(results), "failed": failed}))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
