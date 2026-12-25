"""Qualification of ``content-quality/9`` and ``article_html/0.4.4`` (frozen design ``CQ9_QUALIFICATION_DESIGN_2026-12-25.md``).

    python scripts/cq9_qualification.py decide --runtime <ws> --work <work dir>          # offline: every ledger page, /5 and /9
    python scripts/cq9_qualification.py sample --work <work dir> --plan <tracked plan>   # offline: strata, samples, blind cases

``decide`` writes one row per fetch to ``<work>/decisions.jsonl``; ``sample`` draws the strata of the design and writes the blind
case files to ``<work>/cases/`` (no family, rule or verdict in them), the key to ``<work>/key.json`` and the tracked plan (ids,
counts, digests). Nothing here touches the network; the live observation is ``scripts/cq9_live.py``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import content_quality as Q, content_quality_8 as Q8, content_quality_9 as Q9  # noqa: E402
from coprepan import core_pipeline, extraction as E, pack, publication_date as P  # noqa: E402

SALT = "cq9-2026-12-25"
ACCESS_FROM = "2026-12-12"
SIZES = {"access": 30, "hidden": 30, "exclude": 20, "label": 10, "include": 20, "body044": 40}
BODY_CHARS = 5000
MARKS = re.compile(r"suscr|suscriptor|premium|exclusiv|patrocin|branded|publirr|presentado por|ofrecido por|con el apoyo|"
                   r"en colaboraci|reg[ií]strate|inicia sesi[oó]n|para seguir leyendo|publicidad pagada|especial comercial", re.I)


def _sha(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _write(path: Path, value) -> str:
    data = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def _decoded(stored, body) -> str | None:
    try:
        html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                            E.declared_charset_of(stored["response"]["headers"]))
    except E.ContentDecodingError:
        return None
    return html


def _one_pack(path: str, identifier: str, wanted: dict, out: str) -> int:
    """Every wanted fetch of one sealed pack, decided by /5 and /9; rows with the article text go to ``out``."""
    from coprepan.extraction_body import ARTICLE_4_2  # noqa: PLC0415
    from coprepan.extraction_gate import ARTICLE_4_4  # noqa: PLC0415

    n = 0
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        for entry in pack.scan(Path(path), identifier):
            item = wanted.get(entry.fetch_id)
            if item is None:
                continue
            stored = pack.read_fetch_record(Path(path), entry)
            body = pack.read_body(Path(path), entry)
            arguments = core_pipeline._extraction_arguments(stored)
            record = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **arguments).record
            html = _decoded(stored, body)
            url, extracted = item["url"], record["outcome"] == E.OUTCOME_EXTRACTED
            row = {k: item[k] for k in ("fetch_id", "outlet_id", "url", "fetched_at", "state")}
            row.update({"pack": identifier, "extracted": extracted, "five": None, "nine": None})
            if extracted and html is not None:
                status = item["status"]
                f = Q.features(record, http_status=status, html=html)
                five = Q.assess(f, url=url, ruleset=Q.RULESET_5, access=Q.access_features(html, record))
                access = Q9.access_features(html, record, url=url)
                nine = Q9.assess(f, url=url, access=access)
                row.update({"five": five["decision"], "five_reasons": five["reasons"], "five_unsure": five.get("unsure", []),
                            "nine": nine["decision"], "nine_reasons": nine["reasons"], "nine_unsure": nine.get("unsure", []),
                            "paid_family": nine["evidence"].get("paid_family"), "paid_labels": access["paid_labels"],
                            "service": nine["evidence"].get("service_page"), "notice": nine["evidence"].get("not_editorial_page"),
                            "declared_not_free": access["declared_not_free"]})
                changed_body = False
                if item["outlet_id"] == "co_el_espectador":
                    other = ARTICLE_4_4.run(body, body_sha256=stored["body_sha256"], **arguments).record
                    old = [b["text"] for b in record["blocks"] if b["role"] == E.ROLE_BODY]
                    new = [b["text"] for b in other["blocks"] if b["role"] == E.ROLE_BODY]
                    if old != new:
                        changed_body = True
                        row["added"] = [t for t in new if t not in old]
                        row["removed"] = [t for t in old if t not in new]
                if five["decision"] != nine["decision"] or changed_body:
                    date = P.decide(html=html, url=url, timezone_name=item["zone"], retrieved_at=item["fetched_at"],
                                    scope_at=item["scope_at"], feed_published=item["feed_published"])
                    title = next((b["text"] for b in record["blocks"] if b["kind"] == "title"), "")
                    lines = Q9._lines(html)
                    row.update({"date": date["verdict"], "title": title, "words": f["words"], "body": E.body_text(record["blocks"]),
                                "page_head": _around(lines, title, after=True), "page_marks": [x[:300] for x in lines if MARKS.search(x)][:12]})
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n


def _around(lines: list[str], title: str, *, after: bool) -> str:
    """The page's text from where the title stands: what a reader sees around the start of the article."""
    start = next((i for i, x in enumerate(lines) if title and x.strip() == title.strip()), None)
    if start is None:
        start = next((i for i, x in enumerate(lines) if title and title[:40] in x), 0)
    return " / ".join(lines[max(0, start - 6): start + 40])[:2200]


def decide(arguments) -> int:
    from coprepan import scientific_processing as SP  # noqa: PLC0415
    from coprepan.canary_driver import fetch_records, pack_ids  # noqa: PLC0415

    work = Path(arguments.work)
    (work / "parts").mkdir(parents=True, exist_ok=True)
    workspace = core_pipeline.Workspace(Path(arguments.runtime))
    last = {}
    for line in (Path(arguments.runtime) / "scientific" / "processing.jsonl").read_bytes().splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("scope_version") in ("scientific-processing/2", "scientific-processing/3"):
                last[r["fetch_id"]] = r
    zones, context = SP.outlet_zones(REPOSITORY), SP.acquisition_context(workspace)
    wanted = {}
    for r in fetch_records(workspace):
        if r["fetch_id"] not in last or r.get("fetch_kind") != "item" or not r.get("response"):
            continue
        acquired = context.of(r)
        wanted[r["fetch_id"]] = {"fetch_id": r["fetch_id"], "outlet_id": r["outlet_id"], "url": r["request"]["requested_url"],
                                 "fetched_at": r["fetch_started_at"], "state": last[r["fetch_id"]].get("state"),
                                 "status": r["response"]["status"], "zone": zones.get(r["outlet_id"]),
                                 "scope_at": acquired["scope_at"], "feed_published": acquired["feed_published"]}
    jobs = [(str(workspace.packs / f"{i}.warc.gz"), i) for i in pack_ids(workspace) if (workspace.packs / f"{i}.warc.gz").exists()]
    total = 0
    with ProcessPoolExecutor(max_workers=3) as pool:
        futures = {}
        for path, identifier in jobs:
            out = work / "parts" / f"{identifier}.jsonl"
            done = out.with_suffix(".done")
            if done.exists():
                total += int(done.read_text())
                continue
            futures[pool.submit(_one_pack, path, identifier, wanted, str(out))] = done
        for k, future in enumerate(as_completed(futures), 1):
            n = future.result()
            futures[future].write_text(str(n))
            total += n
            if k % 100 == 0:
                print(f"{k}/{len(futures)} packs, {total} pages", flush=True)
    seen = {}
    for part in sorted((work / "parts").glob("*.jsonl")):
        for line in part.open(encoding="utf-8"):
            row = json.loads(line)
            seen[row["fetch_id"]] = line
    (work / "decisions.jsonl").write_text("".join(seen[k] for k in sorted(seen)), encoding="utf-8", newline="\n")
    print(json.dumps({"ledger_fetches": len(last), "item_fetches": len(wanted), "decided": len(seen), "packs": len(jobs)}))
    return 0


def _spent() -> set[str]:
    """The documents of the 2026-12-10 qualification: spent test cases, in no new sample."""
    plan = json.loads((REPOSITORY / "config/access_checks/ac-2026-12-core6_plan.json").read_text(encoding="utf-8"))
    result = json.loads((REPOSITORY / "docs/intake/validation/CORE6_RESULT_2026-12-10.json").read_text(encoding="utf-8"))
    return {p["fetch_id"] for p in plan["pages"]} | {c["fetch_id"] for c in result["cases"]}


def strata(rows: list[dict]) -> dict[str, list[dict]]:
    spent, out = _spent(), defaultdict(list)
    for r in rows:
        if r["fetch_id"] in spent or r.get("five") is None:
            continue
        in_quarter = r.get("date") == P.IN_QUARTER
        five, nine = r["five"], r["nine"]
        host = urlsplit(r["url"]).hostname or ""
        if five != nine and in_quarter:
            if five == Q.ACCEPT:
                if r["service"]:
                    out[f"exclude:{r['service']}"].append(r)
                elif r["notice"]:
                    out[f"exclude:{r['notice']}"].append(r)
                elif r["paid_family"]:
                    out[f"exclude:{r['paid_family']}"].append(r)
                elif r["paid_labels"]:
                    out[f"label:{r['paid_labels'][0]}"].append(r)
                elif "sponsored" in r["nine_reasons"]:
                    out["exclude:brand_section"].append(r)
                else:
                    out["exclude:other"].append(r)
            elif nine == Q.ACCEPT:
                if host in Q9.ACCESS_HOSTS and r["five_unsure"] == ["access_unclear"] and not r["five_reasons"]:
                    if r["fetched_at"] >= ACCESS_FROM:
                        out[f"access:{host}"].append(r)
                elif r["five_unsure"] == ["access_unclear"] and not r["five_reasons"]:
                    out["hidden"].append(r)
                else:
                    out[f"include:{'+'.join(sorted(r['five_reasons'])) or 'other'}"].append(r)
        if "added" in r and in_quarter:
            out["body044"].append(r)
    for name, members in out.items():
        members.sort(key=lambda r: _sha(f"{SALT}\n{name}\n{r['fetch_id']}"))
    return dict(out)


def _case_text(case_id: str, r: dict, *, body044: bool) -> str:
    free = {True: "declares NOT free", False: "declares free", None: "no declaration"}[r.get("declared_not_free")]
    body = r["body"][:BODY_CHARS] + (f"\n[... cut, {len(r['body'])} characters in all]" if len(r["body"]) > BODY_CHARS else "")
    out = [f"# {case_id}", f"outlet: {r['outlet_id']}", f"address: {r['url']}", f"title: {r.get('title', '')}",
           f"publisher markup: {free}", "", "## Page text around the start of the article (from the stored page)", r.get("page_head", ""), "",
           "## Lines of the page that mention subscription or sponsorship", *([f"- {x}" for x in r.get("page_marks", [])] or ["(none)"]), "",
           "## Extracted article text (BODY)", body]
    if body044:
        out += ["", "## Blocks a second extractor adds to this BODY", *[f"+ {t}" for t in r.get("added", [])]]
    return "\n".join(out) + "\n"


def sample(arguments) -> int:
    work = Path(arguments.work)
    rows = [json.loads(x) for x in (work / "decisions.jsonl").open(encoding="utf-8")]
    groups = strata(rows)
    chosen = {name: members[:SIZES[name.split(":")[0]]] for name, members in groups.items()}
    pools = {"two": [], "one": [], "body044": []}
    for name, members in chosen.items():
        kind = name.split(":")[0]
        pool = "two" if kind in ("access", "hidden", "include") else "body044" if kind == "body044" else "one"
        pools[pool] += [(name, r) for r in members]
    key, digests = {}, {}
    for pool, members in pools.items():
        members.sort(key=lambda m: _sha(f"order\n{m[0]}\n{m[1]['fetch_id']}"))          # no family in the order
        for n, (name, r) in enumerate(members, 1):
            case_id = f"{ {'two': 'T', 'one': 'S', 'body044': 'B'}[pool] }{n:03d}"
            text = _case_text(case_id, r, body044=pool == "body044")
            path = work / "cases" / pool / f"{case_id}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            key[case_id] = {"stratum": name, "fetch_id": r["fetch_id"], "outlet_id": r["outlet_id"]}
            digests[case_id] = _sha(text)
    _write(work / "key.json", key)
    counts = Counter()
    for r in rows:
        if r.get("five") != r.get("nine"):
            counts[(r["outlet_id"], r["five"], r["nine"])] += 1
    plan = {"schema": "coprepan-cq9-qualification-plan/v1", "design": "docs/intake/validation/CQ9_QUALIFICATION_DESIGN_2026-12-25.md",
            "salt": SALT, "pages_decided": len(rows),
            "verdict_changes": [{"outlet_id": o, "five": a, "nine": b, "pages": n} for (o, a, b), n in sorted(counts.items(), key=str)],
            "body044_changed_pages": sum("added" in r for r in rows),
            "body044_removed_blocks": sum(len(r.get("removed", [])) for r in rows),
            "strata": {name: {"frame": len(members), "sampled": len(chosen[name])} for name, members in sorted(groups.items())},
            "cases": {c: {**key[c], "sha256": digests[c]} for c in sorted(key)}}
    sha = _write(Path(arguments.plan), plan)
    print(json.dumps({"plan_sha256": sha, "strata": plan["strata"], "pool_sizes": {p: len(m) for p, m in pools.items()},
                      "removed_blocks": plan["body044_removed_blocks"], "body044_pages": plan["body044_changed_pages"]}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("decide")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p = sub.add_parser("sample")
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"decide": decide, "sample": sample}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
