"""Blinded AI-Assisted Expert Adjudication for CO.PRE.PAN (CPD-0045) -- an exception procedure, not an annotation workflow.

The operator answers **prepared items**, never a whole page:

* ``decision`` -- an escalated question (``baea-item/v1``): the passage and its context, the disputed assignment, the evidence,
  the adjudicating agent's rationale, a recommendation and its alternative. Answers: ``confirm`` (the recommendation),
  ``alternative``, ``correct`` (another label or answer), ``discuss`` (a note; the item stays open).
* ``case_check`` -- a case of the initial expert check: the agent reference of the article region shown with its text types;
  the operator confirms it or marks the segments that are wrong with the right label.

"Blinded" means blind to every extractor, gate and baseline -- the operator sees the agent reference (it is what is checked),
never a candidate's output. Every answer is an event (``baea-event/v1``) in ``agent/baea_events.jsonl`` of the package (no
publisher text), bound to the item, the reference digest and the segments' digests. Items chosen by uncertainty give no
population rate; only the random part of the expert check bounds an error rate.
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Mapping

from . import body_review as BR
from . import gold_review as G

EVENT_SCHEMA = "baea-event/v1"
ITEMS_SCHEMA = "baea-items/v1"
ACTIONS = ("confirm", "alternative", "correct", "discuss")
APP_DIRECTORY = Path(__file__).resolve().parent / "baea_app"


class BaeaError(ValueError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_items(package: G.Package) -> dict[str, Any]:
    data = json.loads((package.directory / "agent" / "baea_items.json").read_text(encoding="utf-8"))
    if data.get("schema") != ITEMS_SCHEMA or data.get("package_id") != package.package_id:
        raise BaeaError("agent/baea_items.json: not this package's items")
    return data


def item_view(package: G.Package, item: Mapping[str, Any], reference_case: Mapping[str, Any] | None) -> dict[str, Any]:
    """An item with the texts of its context and the reference's label of each segment (from the local package)."""
    case = package.cases[item["case_id"]]
    first, last = item["context"]
    labels = {}
    if reference_case:
        for a, b, lab in reference_case["resolved"]["segments"]:
            for k in range(a, b + 1):
                labels[k] = lab
    segs = case["view"]["segments"]
    return {**item, "outlet_id": case["outlet_id"], "url": case["url"],
            "passage": [{"i": k, "text": segs[k]["text"], "tag": segs[k]["tag"], "flags": segs[k]["flags"], "sha256": segs[k]["sha256"],
                         "reference": labels.get(k), "disputed": item["segments"][0] <= k <= item["segments"][1]}
                        for k in range(first, last + 1)]}


def check_answer(package: G.Package, items: Mapping[str, Mapping[str, Any]], answer: Mapping[str, Any]) -> dict[str, Any]:
    item = items.get(answer.get("item_id"))
    if item is None:
        raise BaeaError(f"not an item: {answer.get('item_id')!r}")
    action = answer.get("action")
    if action not in ACTIONS:
        raise BaeaError(f"not an action: {action!r}")
    allowed = set(package.labels) | set(G.CORE_LABELS) | set(G.SOURCE_STATES)
    if action == "correct" and item["kind"] in ("decision", "exclusion_audit") and answer.get("value") not in allowed:
        raise BaeaError("a correction names a codebook label, a CORE answer or a source state")
    corrections = answer.get("segments") or []
    segs = package.cases[item["case_id"]]["view"]["segments"]
    for c in corrections:
        if not (isinstance(c, dict) and isinstance(c.get("i"), int) and item["context"][0] <= c["i"] <= item["context"][1]
                and c.get("label") in package.labels and c.get("sha256") == segs[c["i"]]["sha256"]):
            raise BaeaError(f"not a segment correction inside the item: {c!r}")
    if item["kind"] == "case_check" and action == "confirm" and answer.get("outside_checked") is not True:
        raise BaeaError("a case check is confirmed only after the text outside the article region has been checked")
    note = str(answer.get("note") or "")
    if len(note) > 2000:
        raise BaeaError("a note is at most 2,000 characters")
    if action == "discuss" and not note.strip():
        raise BaeaError("a discussion needs a note")
    return {"item_id": item["item_id"], "action": action, "value": answer.get("value"), "segments": corrections, "note": note.strip(),
            "outside_checked": answer.get("outside_checked") is True}


class Journal:
    def __init__(self, package: G.Package, items: Mapping[str, Any]) -> None:
        self.package, self.items_doc = package, items
        self.items = {i["item_id"]: i for i in items["items"]}
        self.path = package.directory / "agent" / "baea_events.jsonl"
        self.lock = threading.Lock()
        self.events = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()] \
            if self.path.exists() else []

    def state(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for e in self.events:
            out[e["item_id"]] = {"action": e["action"], "value": e["value"], "segments": e["segments"], "note": e["note"],
                                 "closed": e["action"] != "discuss", "at": e["at"]}
        return out

    def append(self, answer: Mapping[str, Any]) -> dict[str, Any]:
        with self.lock:
            clean = check_answer(self.package, self.items, answer)
            event = {"schema": EVENT_SCHEMA, "event_id": str(uuid.uuid4()), "at": _now(), "package_id": self.package.package_id,
                     "reference_sha256": self.items_doc.get("reference_sha256"), **clean}
            with self.path.open("ab") as handle:
                handle.write((json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())
            self.events.append(event)
            return event


def make_server(package: G.Package, reference: Mapping[str, Any] | None, *, port: int = 0) -> ThreadingHTTPServer:
    items = load_items(package)
    journal = Journal(package, items)
    ref_cases = {c["case_id"]: c for c in (reference or {}).get("cases", [])}
    assets = {n: (APP_DIRECTORY / n).read_bytes() for n in ("index.html", "app.js", "app.css")}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            return

        def _ok(self) -> bool:
            p = self.server.server_address[1]
            return self.headers.get("Host") in {f"127.0.0.1:{p}", f"localhost:{p}"}

        def _send(self, status, body, ctype, csp=BR.APP_CSP):
            self.send_response(status)
            for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                         ("X-Content-Type-Options", "nosniff"), ("Content-Security-Policy", csp)):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status, value):
            self._send(status, json.dumps(value, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self) -> None:  # noqa: N802
            if not self._ok():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "host not allowed"})
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                return self._send(200, assets["index.html"], "text/html; charset=utf-8")
            if path == "/app.js":
                return self._send(200, assets["app.js"], "text/javascript; charset=utf-8")
            if path == "/app.css":
                return self._send(200, assets["app.css"], "text/css; charset=utf-8")
            if path.startswith("/source/"):
                # the inert original of an item's case (sanitised, no script, nothing loaded from outside)
                cid = path.rsplit("/", 1)[-1]
                if cid not in {i["case_id"] for i in items["items"]}:
                    return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return self._send(200, package.source(cid), "text/html; charset=utf-8", csp=BR.SOURCE_CSP)
            if path == "/api/items":
                return self._json(200, {"package_id": package.package_id, "labels": package.labels,
                                        "items": [{"item_id": i["item_id"], "kind": i["kind"], "case_id": i["case_id"],
                                                   "part": i.get("part") or ("baea" if i["kind"] == "decision" else None)}
                                                  for i in items["items"]],
                                        "state": journal.state()})
            if path.startswith("/api/item/"):
                item = journal.items.get(path.rsplit("/", 1)[-1])
                if item is None:
                    return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return self._json(200, item_view(package, item, ref_cases.get(item["case_id"])))
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not self._ok() or self.headers.get("Origin") not in (None, f"http://{self.headers.get('Host')}"):
                return self._json(HTTPStatus.FORBIDDEN, {"error": "host or origin not allowed"})
            try:
                body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 1_000_000)) or b"{}")
                event = journal.append(body)
            except (ValueError, BaeaError) as error:
                return self._json(HTTPStatus.CONFLICT, {"error": str(error)})
            return self._json(200, {"event": event, "state": journal.state()})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


__all__ = ["make_server", "load_items", "item_view", "check_answer", "Journal", "BaeaError", "ACTIONS"]
