"""The accounting of one intake wave from what is on disk. Read-only; no request, no write into the workspace.

    python scripts/intake_wave_accounting.py --intake in7-20261218-24h --workspace <runtime workspace> --out <file.json> [--markdown <file.md>]

It reads the intake's state directory (state.json, controller.log, selection.jsonl), the request log of the workspace (streamed, only the rows of the
intake's runs) and the versioned stock files of scientific processing (``scientific/stock/history``), and reports

* the **cost**: transport requests per cycle and per kind (channel document, item), per outlet where the state holds it;
* the **waiting** of every cycle: the time from the cycle's start (its run id names the instant) to its first request -- what the synchronous
  preservation catch-up at the start of a cycle took from the cycle -- and the cycle's item requests;
* the **gain**: BODY words and documents per country, month and outlet between the last stock written before the intake started and the last
  one written after processing had admitted every unit of the intake, the attainment of the quarter target per country, and the concentration
  of every country's words on its outlets (largest outlet share, Herfindahl index, outlets counted).

Nothing is estimated: a number the files do not hold is ``null`` and says why. Nothing here changes the intake, the stock or any state file.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


def instant(text: str | None) -> datetime | None:
    if not text:
        return None
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)


def run_start(run_id: str) -> datetime:
    """``acq1-20261218T075251555648Z-<hash>``: the run id names the instant the cycle began."""
    stamp = run_id.split("-")[1]
    return datetime.strptime(stamp, "%Y%m%dT%H%M%S%fZ").replace(tzinfo=timezone.utc)


def read_jsonl(path: Path):
    with open(path, "rb") as handle:
        for line in handle:
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue


def cycles(workspace: Path, state: dict) -> list[dict]:
    """Per run of the intake: its start, first and last request, and the requests by kind."""
    runs = {run_id: {"run_id": run_id, "started_at": run_start(run_id), "first": None, "last": None, "kinds": Counter(), "finished": 0}
            for run_id in state["run_ids"]}
    for row in read_jsonl(workspace / "requests" / "requests.jsonl"):
        record = runs.get(row.get("run_id"))
        if record is None or row.get("event") != "FINISHED":
            continue
        at = instant(row.get("finished_at"))
        record["kinds"][row.get("fetch_kind")] += 1
        record["finished"] += 1
        if at is not None:
            record["first"] = at if record["first"] is None or at < record["first"] else record["first"]
            record["last"] = at if record["last"] is None or at > record["last"] else record["last"]
    out = []
    for number, record in enumerate(runs.values(), 1):
        first, last, started = record["first"], record["last"], record["started_at"]
        out.append({"cycle": number, "run_id": record["run_id"], "started_at": started.isoformat().replace("+00:00", "Z"),
                    "first_request_at": first.isoformat().replace("+00:00", "Z") if first else None,
                    "last_request_at": last.isoformat().replace("+00:00", "Z") if last else None,
                    "waited_before_first_request_seconds": round((first - started).total_seconds()) if first else None,
                    "request_span_seconds": round((last - first).total_seconds()) if first and last else None,
                    "requests": record["finished"], "channel_requests": record["kinds"].get("channel_document", 0),
                    "item_requests": record["kinds"].get("item", 0), "other_kinds": {k: v for k, v in record["kinds"].items()
                                                                                      if k not in ("channel_document", "item")}})
    return out


def stock_files(workspace: Path) -> list[tuple[datetime, Path]]:
    found = []
    for path in sorted((workspace / "scientific" / "stock" / "history").glob("*.json")):
        try:
            generated = instant(json.loads(path.read_text(encoding="utf-8")).get("generated_at"))
        except ValueError:
            continue
        if generated is not None:
            found.append((generated, path))
    return sorted(found)


def by_country(stock: dict) -> dict[str, dict]:
    return {c["country_id"]: {"body_words": c["body_words"], "documents": c["documents"], "attainment": c.get("attainment")} for c in stock["countries"]}


def by_month(stock: dict) -> dict[str, dict]:
    out: dict[str, dict] = defaultdict(lambda: {"body_words": 0, "documents": 0})
    for row in stock["rows"]:
        key = f"{row['country_id']}|{row['month']}"
        out[key]["body_words"] += row["body_words"]
        out[key]["documents"] += row["documents"]
    return dict(out)


def by_outlet(stock: dict) -> dict[str, dict]:
    out: dict[str, dict] = defaultdict(lambda: {"country_id": None, "body_words": 0, "documents": 0})
    for row in stock["rows"]:
        entry = out[row["outlet_id"]]
        entry["country_id"] = row["country_id"]
        entry["body_words"] += row["body_words"]
        entry["documents"] += row["documents"]
    return dict(out)


def concentration(outlets: dict[str, dict]) -> dict[str, dict]:
    per: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for outlet_id, entry in outlets.items():
        per[entry["country_id"]].append((outlet_id, entry["body_words"]))
    out = {}
    for country, items in sorted(per.items()):
        total = sum(words for _, words in items)
        shares = sorted(((words / total, outlet) for outlet, words in items if total), reverse=True)
        out[country] = {"outlets": sum(1 for _, words in items if words), "body_words": total,
                        "largest_outlet": shares[0][1] if shares else None, "largest_share": round(shares[0][0], 4) if shares else None,
                        "herfindahl": round(sum(share ** 2 for share, _ in shares), 4) if shares else None}
    return out


def delta(before: dict, after: dict) -> dict[str, dict]:
    out = {}
    for key in sorted(set(before) | set(after)):
        a, b = before.get(key, {}), after.get(key, {})
        out[key] = {"words_before": a.get("body_words", 0), "words_after": b.get("body_words", 0),
                    "words_gain": b.get("body_words", 0) - a.get("body_words", 0),
                    "documents_before": a.get("documents", 0), "documents_after": b.get("documents", 0),
                    "documents_gain": b.get("documents", 0) - a.get("documents", 0)}
    return out


def account(intake_id: str, workspace: Path, stock_after: str | None = None) -> dict:
    state_dir = workspace / "intake" / intake_id
    state = json.loads((state_dir / "state.json").read_text(encoding="utf-8"))
    started = instant(state["started_at_utc"])
    files = stock_files(workspace)
    before_at, before_path = max(((at, p) for at, p in files if at <= started), default=(None, None))
    if stock_after:
        after_at, after_path = next(((at, p) for at, p in files if p.name == stock_after), (None, None))
    else:
        after_at, after_path = files[-1] if files else (None, None)
    out: dict = {"intake_id": intake_id, "status": state["status"], "started_at": state["started_at_utc"], "deadline_at": state["deadline_at_utc"],
                 "requests_total": state.get("requests_total"), "item_requests": sum((state.get("items_by_outlet") or {}).values()),
                 "errors": len(state.get("errors", [])), "restarts": state.get("restarts"), "holds": state.get("holds"),
                 "cycles": cycles(workspace, state), "item_requests_by_outlet": state.get("items_by_outlet")}
    waited = [c["waited_before_first_request_seconds"] for c in out["cycles"] if c["waited_before_first_request_seconds"] is not None]
    out["waiting"] = {"cycles": len(out["cycles"]), "cycles_with_no_item_request": [c["cycle"] for c in out["cycles"] if not c["item_requests"]],
                      "waited_seconds_total": sum(waited), "waited_seconds_max": max(waited, default=None)}
    if before_path is None or after_path is None:
        out["gain"] = None
        out["gain_note"] = "no stock file before the start or none after it: nothing to compare"
        return out
    before = json.loads(before_path.read_text(encoding="utf-8"))
    after = json.loads(after_path.read_text(encoding="utf-8"))
    out["stock_before"] = {"file": before_path.name, "generated_at": before["generated_at"], "ledger_rows": before["ledger"]["rows"]}
    out["stock_after"] = {"file": after_path.name, "generated_at": after["generated_at"], "ledger_rows": after["ledger"]["rows"],
                          "units_admitted": after["completeness"]["units_admitted"], "backlog": after["completeness"]["backlog"]}
    out["gain_note"] = ("the difference of two stock files includes whatever else processing counted between them (other intakes' units, "
                        "re-processing); the intake's own units are the ones named under runs_accounted")
    out["runs_in_the_stock_that_are_the_intakes"] = sorted(set(state["run_ids"]) & set(after.get("runs_accounted", [])))
    out["runs_of_the_intake_not_yet_in_the_stock"] = sorted(set(state["run_ids"]) - set(after.get("runs_accounted", [])))
    out["gain"] = {"by_country": delta(by_country(before), by_country(after)), "by_country_and_month": delta(by_month(before), by_month(after)),
                   "by_outlet": delta(by_outlet(before), by_outlet(after))}
    out["concentration"] = {"before": concentration(by_outlet(before)), "after": concentration(by_outlet(after))}
    out["target_body_words_per_country"] = after["target_body_words_per_country"]
    out["totals"] = {"body_words_before": sum(c["body_words"] for c in before["countries"]), "body_words_after": sum(c["body_words"] for c in after["countries"]),
                     "documents_before": sum(c["documents"] for c in before["countries"]), "documents_after": sum(c["documents"] for c in after["countries"])}
    return out


def markdown(result: dict) -> str:
    lines = [f"# Accounting of {result['intake_id']}", "", f"Status {result['status']}; {result['requests_total']} transport requests, {result['item_requests']} item requests, "
             f"{result['errors']} errors, {result['restarts']} restarts, holds {result['holds']}.", "", "## Cycles", "",
             "| cycle | start (UTC) | waited before the first request (s) | requests | channel | item |", "|---|---|---|---|---|---|"]
    for c in result["cycles"]:
        lines.append(f"| {c['cycle']} | {c['started_at']} | {c['waited_before_first_request_seconds']} | {c['requests']} | {c['channel_requests']} | {c['item_requests']} |")
    lines += ["", f"Cycles without an item request: {result['waiting']['cycles_with_no_item_request']}; waited in all {result['waiting']['waited_seconds_total']} s.", ""]
    if result.get("gain"):
        lines += ["## Gain by country (BODY words, documents)", "", "| country | words before | words after | gain | documents gain | attainment after |", "|---|---|---|---|---|---|"]
        target = result["target_body_words_per_country"]
        for country, d in result["gain"]["by_country"].items():
            lines.append(f"| {country} | {d['words_before']} | {d['words_after']} | {d['words_gain']} | {d['documents_gain']} | {d['words_after'] / target:.3f} |")
        t = result["totals"]
        lines += ["", f"All countries: {t['body_words_before']} -> {t['body_words_after']} BODY words, {t['documents_before']} -> {t['documents_after']} documents.", ""]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--intake", required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--stock-after", help="name of the stock file to compare with (default: the newest)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--markdown", type=Path)
    arguments = parser.parse_args(argv)
    result = account(arguments.intake, arguments.workspace, arguments.stock_after)
    arguments.out.write_text(json.dumps(result, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if arguments.markdown:
        arguments.markdown.write_text(markdown(result), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
