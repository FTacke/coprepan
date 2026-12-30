"""Qualification of ``content-quality/12`` (frozen design ``docs/intake/validation/CQ12_DESIGN_2026-12-27.md``). Offline, read only.

    python scripts/cq12_qualification.py decide  --runtime <ws> --work <dir>     # El Observador and Chiapas under /11 and /12
    python scripts/cq12_qualification.py replay  --runtime <ws> --work <dir>     # a sample of every other outlet: /12 == /11?
    python scripts/cq12_qualification.py package --runtime <ws> --work <dir> --cases <dir> --key <file> --plan <tracked json>
    python scripts/cq12_qualification.py list    --work <dir> --out <ids.txt>    # the targeted reprocessing list

Every decision is made by ``scientific_processing.process_document`` (El Observador through ``reprocess(dry_run=True)``), so it
is the production path's. Nothing is written to the workspace, no lock is taken, nothing touches the network. ``<dir>`` is a work
directory outside the repository.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import html as H
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import adoption, content_quality as Q, content_quality_9 as Q9, core_pipeline, editorial_metadata as M  # noqa: E402
from coprepan import extraction as E, own_material as OM, pack, registry, reservations, source_monitor  # noqa: E402
from coprepan import pipeline_versions as V, scientific_processing as SP  # noqa: E402
from coprepan.canonical import sha256_bytes  # noqa: E402
from coprepan.validation_holdout import holdout_runs  # noqa: E402

OUTLET, CHIAPAS = "uy_el_observador", "mx_chiapas_paralelo"
BASE, CANDIDATE = "content-quality/11", "content-quality/12"
SPLIT_SALT = "cq12-2026-12-27|split|"
SAMPLE_SALT = "cq12-2026-12-27|sample|"
#: one page outside the development third whose markup was read while the rule was written (a sponsored widget was located)
LOOKED_AT = frozenset({"ft1:033be04c43ee89acd90b305cb7826cc4fce0da1268d980cde4f8c74d646a1f4f"})
SIZES = {"accepted": 30, "listing": 30, "advertising": 20}
REPLAY_PER_OUTLET = 12
PINNED = ("content_quality_12.py", "content_quality_11.py", "content_quality_10.py", "content_quality_9.py", "content_quality_8.py",
          "content_quality.py", "own_material.py", "extraction_body.py")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def development(fetch_id: str) -> bool:
    return int(_sha(SPLIT_SALT + fetch_id), 16) % 3 == 0


def exposed_in_records() -> set[str]:
    """Every fetch id an earlier tracked validation file names (development population, earlier samples and reviews)."""
    out: set[str] = set()
    for path in sorted((REPOSITORY / "docs" / "intake" / "validation").rglob("*.json")):
        if not path.name.startswith("CQ12"):
            out |= set(re.findall(r"ft1:[0-9a-f]{64}", path.read_text(encoding="utf-8")))
    return out


def ledger_last(runtime: Path) -> dict[str, dict]:
    scope = SP.load_scope()
    return SP.last_state(SP.ledger_rows(core_pipeline.Workspace(runtime)), SP.versions_of(scope))


def outlet_pages(runtime: Path, outlet: str):
    for path in sorted((runtime / "packs").glob(f"pk1-{outlet}-*.warc.gz")):
        identifier = path.name.split(".")[0]
        for entry in pack.scan(path, identifier):
            yield path, entry


def preview(path: Path, entry, core: str, *, reg, section_map, zones, gate) -> dict:
    """One stored page through the production function, in preview (nothing derived, nothing annotated, no feed dates)."""
    stored = pack.read_fetch_record(path, entry)
    outlet = stored["outlet_id"]
    return SP.process_document(stored, path, entry, store=None, annotator=None, holds=source_monitor.holds(REPOSITORY),
                               section_map=section_map, country_id=outlet.split("_")[0], timezone_name=zones.get(outlet),
                               acquired={"scope_at": None, "feed_published": []}, registry_=reg, preview=True,
                               target=(V.adopted_extractor(outlet), core), gate=gate)


def body_of(path: Path, entry, extractor: str) -> tuple[dict, str | None, dict]:
    stored, body = pack.read_fetch_record(path, entry), pack.read_body(path, entry)
    record = V.extractor(extractor).run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
    try:
        html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                            E.declared_charset_of(stored["response"]["headers"]))
    except E.ContentDecodingError:
        html = None
    return record, html, stored


def tokens_of(record: dict) -> int:
    return len(E.body_text(record["blocks"]).split()) if record["outcome"] == E.OUTCOME_EXTRACTED else 0


def summarise(rows: list[dict]) -> dict:
    states, decisions, reasons = collections.Counter(), collections.Counter(), collections.Counter()
    for row in rows:
        core = row["core"]
        states[row["state"]] += 1
        decisions[core["decision"]] += 1
        reasons.update("reject:" + r for r in core.get("reasons") or ([core["reason"]] if core.get("reason") else []))
        reasons.update("unsure:" + r for r in core.get("unsure") or [])
    annotated = [r for r in rows if r["state"] == SP.DONE_ANNOTATED]
    return {"pages": len(rows), "states": dict(sorted(states.items())), "core": dict(sorted(decisions.items())),
            "reasons": dict(sorted(reasons.items())), "would_be_annotated": len(annotated),
            "body_whitespace_tokens_would_be_annotated": sum(r["_tokens"] for r in annotated)}


def decide(a) -> int:
    workspace, scope = core_pipeline.Workspace(a.runtime), SP.load_scope()
    last = ledger_last(a.runtime)
    ids = sorted(f for f, r in last.items() if r["outlet_id"] == OUTLET and r["state"] in SP.TERMINAL)
    captured: dict[tuple[str, str], dict] = {}
    original = SP.process_document

    def spy(record, *args, **kwargs):
        row = original(record, *args, **kwargs)
        captured[(record["fetch_id"], row["core"]["ruleset"])] = row
        return row

    SP.process_document = spy
    out = {"outlet": OUTLET, "ledger_terminal_rows": len(ids), "standing": {}, "rules": {}}
    standing = collections.Counter(f"{last[f]['state']} | {(last[f].get('core') or {}).get('ruleset')}" for f in ids)
    out["standing"] = dict(standing)
    try:
        for core in (BASE, CANDIDATE):
            result = SP.reprocess(workspace, scope, fetch_ids=ids, core=core, extractors={OUTLET: V.adopted_extractor(OUTLET)},
                                  decision="", store_root=a.work / "no_store", dry_run=True)
            out["rules"][core] = {"due": result["due"], "written": result["written"], "errors": len(result["errors"]),
                                  "skipped": len(result["skipped"])}
    finally:
        SP.process_document = original
    tokens = {}
    for path, entry in outlet_pages(a.runtime, OUTLET):
        if entry.fetch_id in set(ids):
            tokens[entry.fetch_id] = tokens_of(body_of(path, entry, V.adopted_extractor(OUTLET))[0])
    for (fetch_id, core), row in captured.items():
        row["_tokens"] = tokens[fetch_id]
    for core in (BASE, CANDIDATE):
        out["rules"][core].update(summarise([row for (_f, c), row in captured.items() if c == core]))

    reg = registry.load_registry(REPOSITORY / "config" / "outlet_registry.json")
    section_map, zones = M.load_section_map(adoption.SECTION_MAP_QUALIFIED), SP.outlet_zones()
    holdout = holdout_runs()
    chiapas = {}
    for core in (BASE, CANDIDATE):
        for label, gate in (("without_gate", (frozenset(), [])), ("with_gate", OM.state(reg))):
            rows = []
            for path, entry in outlet_pages(a.runtime, CHIAPAS):
                stored = pack.read_fetch_record(path, entry)
                if stored.get("fetch_kind") != "item" or entry.body_sha256 is None or frozenset.__contains__(holdout, stored["run_id"]):
                    continue
                row = preview(path, entry, core, reg=reg, section_map=section_map, zones=zones, gate=gate)
                row["_tokens"] = tokens_of(body_of(path, entry, V.adopted_extractor(CHIAPAS))[0])
                rows.append(row)
            chiapas[f"{core} {label}"] = summarise(rows)
    out["chiapas"] = chiapas
    a.work.mkdir(parents=True, exist_ok=True)
    (a.work / "summary.json").write_bytes((json.dumps(out, indent=1) + "\n").encode("utf-8"))
    with (a.work / "decisions.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for (fetch_id, core), row in sorted(captured.items()):
            handle.write(json.dumps({"fetch_id": fetch_id, "ruleset": core, "state": row["state"], "core": row["core"],
                                     "tokens": row["_tokens"]}, sort_keys=True) + "\n")
    print(json.dumps(out, indent=1))
    return 0


def replay(a) -> int:
    """A sample of pages of every other outlet, decided under /11 and /12: any difference is listed."""
    last = ledger_last(a.runtime)
    by_outlet: dict[str, list[str]] = {}
    for fetch_id, row in last.items():
        if row["outlet_id"] != OUTLET and row["state"] in SP.TERMINAL:
            by_outlet.setdefault(row["outlet_id"], []).append(fetch_id)
    reg = registry.load_registry(REPOSITORY / "config" / "outlet_registry.json")
    section_map, zones, gate = M.load_section_map(adoption.SECTION_MAP_QUALIFIED), SP.outlet_zones(), OM.state(reg)
    holdout, register = holdout_runs(), reservations.load()
    compared, differences, outlets, unreadable = 0, [], set(), []
    for outlet, ids in sorted(by_outlet.items()):
        wanted, found = set(ids), []
        paths = sorted((a.runtime / "packs").glob(f"pk1-{outlet}-*.warc.gz"), key=lambda p: _sha(SAMPLE_SALT + p.name))
        for path in paths:
            for entry in pack.scan(path, path.name.split(".")[0]):
                if entry.fetch_id in wanted:
                    found.append((path, entry))
            if len(found) >= REPLAY_PER_OUTLET:
                break
        for path, entry in sorted(found, key=lambda x: _sha(SAMPLE_SALT + x[1].fetch_id))[:REPLAY_PER_OUTLET]:
            stored = pack.read_fetch_record(path, entry)
            if frozenset.__contains__(holdout, stored["run_id"]) or reservations.reserved(stored, register):
                continue
            try:
                rows = [preview(path, entry, core, reg=reg, section_map=section_map, zones=zones, gate=gate) for core in (BASE, CANDIDATE)]
            except Exception as error:  # noqa: BLE001 -- named, never swallowed
                unreadable.append({"fetch_id": entry.fetch_id, "outlet_id": outlet, "error": f"{type(error).__name__}: {error}"[:200]})
                continue
            strip = [{**row, "core": {k: v for k, v in row["core"].items() if k != "ruleset"}} for row in rows]
            compared += 1
            outlets.add(outlet)
            if strip[0] != strip[1]:
                differences.append({"fetch_id": entry.fetch_id, "outlet_id": outlet})
    out = {"outlets_in_ledger": len(by_outlet), "outlets_compared": len(outlets), "pages_compared": compared,
           "differences": differences, "failed": unreadable}
    a.work.mkdir(parents=True, exist_ok=True)
    (a.work / "replay.json").write_bytes((json.dumps(out, indent=1) + "\n").encode("utf-8"))
    print(json.dumps(out, indent=1))
    return 0


def decisions_of(work: Path, core: str) -> dict[str, dict]:
    rows = [json.loads(line) for line in (work / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
    return {r["fetch_id"]: r for r in rows if r["ruleset"] == core}


def strata(candidate: dict[str, dict]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """``(population, frame)`` per stratum; the frame leaves out every page development or an earlier record may have shown."""
    population = {
        "accepted": [f for f, r in candidate.items() if r["state"] == SP.DONE_ANNOTATED],
        "listing": [f for f, r in candidate.items() if "service_page" in r["core"]["reasons"]],
        "advertising": [f for f, r in candidate.items() if r["core"]["reasons"] == ["sponsored"] and not r["core"]["unsure"]],
    }
    exposed = exposed_in_records() | LOOKED_AT
    frame = {k: sorted(f for f in ids if not development(f) and f not in exposed) for k, ids in population.items()}
    return {k: sorted(v) for k, v in population.items()}, frame


_WALL_CLASS = re.compile(r"stopper|paywall|premium|subscri|suscri", re.I)
_VOID = frozenset("area base br col embed hr img input link meta source track wbr".split())


class _Walls(HTMLParser):
    """Each element whose class names a subscription or registration device, with the elements around it, as written."""

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, str]] = []
        self.found: collections.Counter = collections.Counter()

    def handle_starttag(self, tag, attrs):
        kept = " ".join(n if v is None or v == "" else f'{n}="{v[:80]}"' for n, v in attrs if n in ("class", "hidden", "style"))
        opening = f"<{tag}{' ' + kept if kept else ''}>"
        if tag != "body" and _WALL_CLASS.search(dict(attrs).get("class") or ""):
            outer = [o for t, o in self.stack if t not in ("html", "body")]
            shown = [o for o in outer[:-3] if " hidden" in o or "display" in o] + outer[-3:]
            self.found[" ".join(shown + [opening])] += 1
        if tag not in _VOID:
            self.stack.append((tag, opening))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                return


def walls(html: str) -> collections.Counter:
    parser = _Walls()
    parser.feed(html)
    parser.close()
    return parser.found


def case_text(number: str, record: dict, html: str, url: str) -> str:
    """One case for a reviewer: what the stored page holds. No rule, stratum, verdict or internal content type."""
    ld = []
    for data in Q._json_ld(html):
        for node in Q9._nodes(data):
            if Q._types_of(node) & Q.ARTICLE_CONTENT_TYPES:
                author = node.get("author")
                names = [x.get("name") if isinstance(x, dict) else x for x in (author if isinstance(author, list) else [author]) if x]
                ld.append({"headline": node.get("headline"), "section": node.get("articleSection"), "authors": names,
                           "published": node.get("datePublished"), "isAccessibleForFree": node.get("isAccessibleForFree"),
                           "keywords": node.get("keywords")})
    lines = [f"# Case {number}", "", f"Address: {url}", "", "## Publisher metadata (JSON-LD of the article)", ""]
    lines += [json.dumps(entry, ensure_ascii=False) for entry in ld[:2]] or ["none"]
    lines += ["", "## Subscription or registration devices in the stored page", "",
              "Opening tags as written, each with the elements around it (outermost first). `hidden` is the publisher's own attribute.", ""]
    lines += [f"{n} x {path}" for path, n in walls(html).items()] or ["none"]
    blocks = record.get("blocks") or []
    lines += ["", "## Title", ""] + [b["text"] for b in blocks if b["role"] == E.ROLE_TITLE]
    lines += ["", "## Extracted article text (kind in brackets)", ""]
    lines += [f"[{b['kind']}] {H.unescape(b['text'])}" for b in blocks if b["role"] == E.ROLE_BODY] or ["(no text)"]
    lines += ["", "## Other text of the stored page, not taken as article text (navigation, teasers, templates, hidden or not)", ""]
    lines += [b["text"][:300] for b in blocks if b["role"] not in (E.ROLE_BODY, E.ROLE_TITLE)]
    return "\n".join(lines) + "\n"


def package(a) -> int:
    candidate = decisions_of(a.work, CANDIDATE)
    population, frame = strata(candidate)
    drawn = {k: sorted(ids, key=lambda f: _sha(SAMPLE_SALT + k + "|" + f))[:SIZES[k]] for k, ids in frame.items()}
    chosen = {f: k for k, ids in drawn.items() for f in ids}
    if len(chosen) != sum(len(v) for v in drawn.values()):
        raise SystemExit("a page is in two strata")
    order = sorted(chosen, key=lambda f: _sha(SAMPLE_SALT + "order|" + f))
    numbers = {f: f"C{n:03d}" for n, f in enumerate(order, 1)}
    a.cases.mkdir(parents=True, exist_ok=True)
    written = {}
    for path, entry in outlet_pages(a.runtime, OUTLET):
        if entry.fetch_id in numbers:
            record, html, stored = body_of(path, entry, V.adopted_extractor(OUTLET))
            text = case_text(numbers[entry.fetch_id], record, html or "", stored["request"]["requested_url"])
            (a.cases / f"{numbers[entry.fetch_id]}.md").write_bytes(text.encode("utf-8"))
            written[numbers[entry.fetch_id]] = sha256_bytes(text.encode("utf-8"))
    if len(written) != len(order):
        raise SystemExit(f"{len(order) - len(written)} sampled page(s) not found in a sealed pack")
    a.key.parent.mkdir(parents=True, exist_ok=True)
    a.key.write_bytes((json.dumps({"cases": {numbers[f]: {"fetch_id": f, "stratum": chosen[f], "state": candidate[f]["state"],
                                                          "core": candidate[f]["core"]} for f in order}}, indent=1) + "\n").encode("utf-8"))
    digests = {name: sha256_bytes((REPOSITORY / "src" / "coprepan" / name).read_bytes().replace(b"\r\n", b"\n")) for name in PINNED}
    plan = {"schema": "coprepan-cq12-qualification-plan/v1", "design": "docs/intake/validation/CQ12_DESIGN_2026-12-27.md",
            "split_salt": SPLIT_SALT, "sample_salt": SAMPLE_SALT, "sizes": SIZES, "code_sha256": digests,
            "population": {k: {"documents": len(v), "ids_sha256": _sha("\n".join(v))} for k, v in population.items()},
            "frame": {k: {"documents": len(v), "ids_sha256": _sha("\n".join(v))} for k, v in frame.items()},
            "sample": {k: sorted(v) for k, v in drawn.items()},
            "case_files_sha256": _sha("\n".join(f"{k} {written[k]}" for k in sorted(written)))}
    a.plan.write_bytes((json.dumps(plan, indent=1) + "\n").encode("utf-8"))
    print(json.dumps({"cases": len(written), "sampled": {k: len(v) for k, v in drawn.items()},
                      "frame": {k: len(v) for k, v in frame.items()}, "population": {k: len(v) for k, v in population.items()}}))
    return 0


def reprocessing_list(a) -> int:
    """The documents whose standing decision the candidate changes into an admission (they join the dataset)."""
    base, candidate = decisions_of(a.work, BASE), decisions_of(a.work, CANDIDATE)
    ids = sorted(f for f, r in candidate.items() if r["state"] != base[f]["state"] or r["core"]["decision"] != base[f]["core"]["decision"])
    a.out.write_bytes(("\n".join(ids) + "\n").encode("utf-8"))
    print(json.dumps({"listed": len(ids), "join": sum(1 for f in ids if candidate[f]["state"] == SP.DONE_ANNOTATED)}))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, function in (("decide", decide), ("replay", replay), ("package", package), ("list", reprocessing_list)):
        sub = commands.add_parser(name)
        sub.set_defaults(function=function)
        sub.add_argument("--work", type=Path, required=True)
        if name != "list":
            sub.add_argument("--runtime", type=Path, required=True)
        if name == "package":
            sub.add_argument("--cases", type=Path, required=True)
            sub.add_argument("--key", type=Path, required=True)
            sub.add_argument("--plan", type=Path, required=True)
        if name == "list":
            sub.add_argument("--out", type=Path, required=True)
    a = parser.parse_args(argv)
    return a.function(a)


if __name__ == "__main__":
    raise SystemExit(main())
