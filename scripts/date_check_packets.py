"""Blind packets for the independent check of ``publication-date/1`` on the wave (design ``DATE_VALIDATION_DESIGN_2026-12-07.md``).

    python scripts/date_check_packets.py draw    --runtime <ws> --census <date_census.jsonl> --out-dir <package>
    python scripts/date_check_packets.py score   --out-dir <package>

``draw`` writes ``inputs/<case>.md`` (the URL, the outlet's time zone, date statements of the page, the page's text view, the
feed dates; no verdict, no output of the rule) and ``sealed/key.json`` (the rule's verdict per case; never in an input).
``score`` reads ``answers/<case>.json`` (reader) and ``decisions/<case>.json`` (adjudicator, where the reader and the rule
differ) and evaluates V1, V2, V3. The package lies outside the repository (publisher text).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import core_pipeline, extraction as E, pack, reservations, scientific_processing as SP  # noqa: E402
from coprepan.canary_driver import pack_ids  # noqa: E402
from coprepan.extraction_body import ARTICLE_4_2  # noqa: E402

SALT = "coprepan-date-sample/2026-12-07"
LIMITS = {"IN_QUARTER": 60, "OUTSIDE_QUARTER": 25, "UNKNOWN": 25, "CONTRADICTORY": 15}
PER_OUTLET_IN_QUARTER = 2
_LD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)
_META = re.compile(r"<meta\b[^>]*>", re.I)
_TIME = re.compile(r"<time\b[^>]*>", re.I)
_ATTR = re.compile(r'(\w[\w:-]*)\s*=\s*("([^"]*)"|\'([^\']*)\')', re.S)
_DATE_KEY = re.compile(r"(date|time|publish|modif|creat|updat|issued|pubdate)", re.I)
_DATE_LD = re.compile(r"(date|time|publish|modif|creat|updat)", re.I)
INSTRUCTIONS = """# Reader instruction: original publication date of one article

You get one packet. It holds the URL of a news article, the outlet's time zone, the date statements of the page (meta, JSON-LD
with the article body removed, `<time>` elements), the page's text view and any date the outlet's feed or news sitemap stated for
the address. Answer one question: the **original publication date** of this article in the outlet's local time (`YYYY-MM-DD`),
or `cannot_tell`, and where you read it.

A date of modification, of another article (a related item, a teaser, a sidebar), of the page's retrieval or an event date in the
text is not the publication date. A date in the URL path alone is weak evidence; use it only to corroborate. Convert an instant to
the outlet's local date (a statement `2026-12-07T23:30:00Z` for `America/Argentina/Buenos_Aires` is the local date 2026-12-07; for
`Europe/Madrid` it is 2026-12-08). Statements that contradict each other are reported as they stand: name both and give your
best reading, or `cannot_tell`.

Use only the packet. Do not open anything else. Write the answer as a JSON file at the path given to you:
`{"case_id": "...", "date": "YYYY-MM-DD" or "cannot_tell", "where": "short quote or field name", "confidence": "high|medium|low",
"note": "optional, one sentence"}`.
"""


def _write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _strip(node):
    """JSON-LD as evidence: article bodies removed, long strings cut, long lists shortened."""
    if isinstance(node, dict):
        return {k: ("[article body removed]" if k == "articleBody" else _strip(v)) for k, v in node.items()}
    if isinstance(node, list):
        return [_strip(v) for v in node[:25]] + (["[... list shortened]"] if len(node) > 25 else [])
    if isinstance(node, str) and len(node) > 300:
        return node[:300] + "..."
    return node


def _dated(node, path=""):
    """Every JSON-LD property that names a date, with the type it sits in."""
    found = []
    if isinstance(node, dict):
        kind = node.get("@type")
        for key, value in node.items():
            if isinstance(value, (str, int)) and _DATE_LD.search(key):
                found.append(f"{path}[{kind}].{key}: {value}")
            else:
                found.extend(_dated(value, f"{path}{key}/"))
    elif isinstance(node, list):
        for item in node[:25]:
            found.extend(_dated(item, path))
    return found


def packet_text(case_id: str, url: str, zone: str, feed: list[str], html: str | None, blocks: list[dict]) -> str:
    ld, ld_dates = [], []
    for block in _LD.findall(html or ""):
        try:
            value = json.loads(block.strip())
        except ValueError:
            continue
        ld.append(_strip(value))
        ld_dates.extend(_dated(value))
    metas = []
    for tag in _META.findall(html or ""):
        attrs = {m.group(1).lower(): (m.group(3) if m.group(3) is not None else m.group(4)) for m in _ATTR.finditer(tag)}
        key = attrs.get("property") or attrs.get("name") or attrs.get("itemprop") or attrs.get("http-equiv")
        if key and attrs.get("content") and _DATE_KEY.search(key):
            metas.append(f"{key}: {attrs['content'][:200]}")
    times = []
    for tag in _TIME.findall(html or ""):
        attrs = {m.group(1).lower(): (m.group(3) if m.group(3) is not None else m.group(4)) for m in _ATTR.finditer(tag)}
        times.append(" ".join(f"{k}={v}" for k, v in attrs.items() if k in ("datetime", "class", "itemprop", "pubdate")))
    lines = ["# date packet date-check-packet/v1", f"case_id: {case_id}", f"url: {url}", f"outlet time zone: {zone}", "",
             "## feed / news sitemap dates for this address", ""] + (feed or ["none"]) + [
             "", "## date properties found in JSON-LD (type in brackets)", ""] + (ld_dates or ["none"]) + [
             "", "## meta statements naming a date", ""] + (metas or ["none"]) + [
             "", "## `<time>` elements (attributes only)", ""] + (times[:20] or ["none"]) + [
             "", "## JSON-LD (article bodies removed)", "", json.dumps(ld, ensure_ascii=False, indent=1)[:12000] if ld else "none", "",
             f"## text view: first {min(len(blocks), 40)} of {len(blocks)} blocks, one per line: kind | text", ""]
    for block in blocks[:40]:
        flat = re.sub(r"\s+", " ", block["text"]).strip()[:400]
        lines.append(f"{block['kind']}|{flat}")
    return "\n".join(lines) + "\n"


def draw(arguments) -> int:
    runtime, out_dir = Path(arguments.runtime), Path(arguments.out_dir)
    census = [json.loads(line) for line in Path(arguments.census).read_text(encoding="utf-8").splitlines() if line]
    for row in census:
        row["position"] = reservations.position(SALT, row["url_sha"])
    chosen: list[dict] = []
    seen_outlet: Counter = Counter()
    for row in sorted((r for r in census if r["verdict"] == "IN_QUARTER"), key=lambda r: r["position"]):
        if seen_outlet[row["outlet_id"]] < PER_OUTLET_IN_QUARTER and len([c for c in chosen if c["verdict"] == "IN_QUARTER"]) < LIMITS["IN_QUARTER"]:
            seen_outlet[row["outlet_id"]] += 1
            chosen.append(row)
    for verdict in ("OUTSIDE_QUARTER", "UNKNOWN", "CONTRADICTORY"):
        chosen += sorted((r for r in census if r["verdict"] == verdict), key=lambda r: r["position"])[:LIMITS[verdict]]
    chosen.sort(key=lambda r: r["position"])          # the order carries no stratum
    cases = {row["fetch_id"]: f"D{i + 1:03d}" for i, row in enumerate(chosen)}
    ws = core_pipeline.Workspace(runtime)
    zones, context = SP.outlet_zones(REPOSITORY), SP.acquisition_context(ws)
    scope = SP.load_scope(REPOSITORY)
    due = {r["fetch_id"]: r for r in SP.plan(ws, scope)["due"]}
    key, written = {}, 0
    wanted = set(cases)
    for identifier in pack_ids(ws):
        sealed = ws.packs / f"{identifier}.warc.gz"
        if not wanted or not sealed.exists():
            continue
        for entry in pack.scan(sealed, identifier):
            if entry.fetch_id not in wanted:
                continue
            wanted.discard(entry.fetch_id)
            record = due[entry.fetch_id]
            stored, body = pack.read_fetch_record(sealed, entry), pack.read_body(sealed, entry)
            try:
                html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                                    E.declared_charset_of(stored["response"]["headers"]))
            except E.ContentDecodingError:
                html = None
            try:
                blocks = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record["blocks"]
            except Exception:  # noqa: BLE001 - a page that does not extract is shown without a text view
                blocks = []
            row = next(r for r in chosen if r["fetch_id"] == entry.fetch_id)
            case_id = cases[entry.fetch_id]
            text = packet_text(case_id, record["request"]["requested_url"], zones.get(record["outlet_id"], "unknown"),
                               context.of(record)["feed_published"], html, blocks)
            path = out_dir / "inputs" / f"{case_id}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(INSTRUCTIONS + "\n---\n\n" + text, encoding="utf-8", newline="\n")
            key[case_id] = {k: row.get(k) for k in ("fetch_id", "outlet_id", "verdict", "reason", "date", "basis", "deciding", "quarter_in_force")}
            written += 1
    _write(out_dir / "sealed" / "key.json", {"schema": "date-check-key/v1", "salt": SALT, "cases": dict(sorted(key.items()))})
    print(json.dumps({"cases": written, "missing": sorted(wanted), "strata": dict(Counter(r["verdict"] for r in chosen))}))
    return 0


def _reference(out_dir: Path, case_id: str) -> tuple[str | None, str]:
    """The reference date: the adjudicator's where there is one, else the reader's."""
    decision = out_dir / "decisions" / f"{case_id}.json"
    answer = out_dir / "answers" / f"{case_id}.json"
    if decision.exists():
        value = json.loads(decision.read_text(encoding="utf-8"))
        return value.get("date"), "adjudicator"
    if answer.exists():
        return json.loads(answer.read_text(encoding="utf-8")).get("date"), "reader"
    return None, "missing"


def _quarter_bounds(quarter: str) -> tuple[str, str]:
    year, q = quarter.split("-Q")
    first = (int(q) - 1) * 3 + 1
    last = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}[int(q)]
    return f"{year}-{first:02d}-01", f"{year}-{last}"


def score(arguments) -> int:
    out_dir = Path(arguments.out_dir)
    key = json.loads((out_dir / "sealed" / "key.json").read_text(encoding="utf-8"))["cases"]
    from datetime import date  # noqa: PLC0415
    rows, v1, v2_off, v2_far, v3, pending = [], [], [], [], [], []
    for case_id, k in sorted(key.items()):
        reference, source = _reference(out_dir, case_id)
        if source == "missing":
            pending.append(case_id)
            continue
        low, high = _quarter_bounds(k["quarter_in_force"] or "2026-Q4")
        inside = reference not in (None, "cannot_tell") and low <= reference <= high
        row = {"case_id": case_id, "outlet_id": k["outlet_id"], "verdict": k["verdict"], "rule_date": k["date"], "reference": reference,
               "reference_source": source, "reason": k["reason"], "basis": k["basis"]}
        if k["verdict"] == "IN_QUARTER":
            if reference not in (None, "cannot_tell") and not inside:
                v1.append(row)
            if reference not in (None, "cannot_tell") and k["date"] != reference:
                days = abs((date.fromisoformat(k["date"]) - date.fromisoformat(reference)).days)
                (v2_off if days == 1 and inside else v2_far).append({**row, "days": days})
        elif inside:
            v3.append(row)
        rows.append(row)
    cannot = [r for r in rows if r["verdict"] == "IN_QUARTER" and r["reference"] in (None, "cannot_tell")]
    summary = {"schema": "date-check-result/v1", "scored": len(rows), "pending": pending,
               "in_quarter_cases": sum(r["verdict"] == "IN_QUARTER" for r in rows),
               "V1_in_quarter_with_reference_outside": v1, "V2_one_day_off_inside": v2_off, "V2_other_difference": v2_far,
               "in_quarter_reference_cannot_tell": cannot,
               "V3_losses": v3, "V3_by_verdict_reason_outlet": dict(Counter(f"{r['verdict']}/{r['reason']}/{r['outlet_id']}" for r in v3)),
               "V1_pass": not v1 and not pending, "V2_pass": len(v2_off) <= 2 and not v2_far and not pending,
               "rows": rows}
    _write(out_dir / "result.json", summary)
    print(json.dumps({k: (v if not isinstance(v, list) or k == "pending" else len(v)) for k, v in summary.items() if k != "rows"}, indent=1))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("draw")
    d.add_argument("--runtime", required=True)
    d.add_argument("--census", required=True)
    d.add_argument("--out-dir", required=True)
    s = sub.add_parser("score")
    s.add_argument("--out-dir", required=True)
    arguments = parser.parse_args()
    return {"draw": draw, "score": score}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
