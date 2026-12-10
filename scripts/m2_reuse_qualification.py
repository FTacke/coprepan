"""Second metadata control M2 and the text-reuse classes (frozen design ``METADATA2_AND_REUSE_DESIGN_2026-12-07.md`` §2, §3, §5;
CPD-0058). It prepares the blind inputs and scores the finished references; it runs no annotator and touches no network.

    python scripts/m2_reuse_qualification.py m2-draw     --runtime <ws> --out-dir <package>
    python scripts/m2_reuse_qualification.py m2-declared --runtime <ws> --out-dir <package> --summary <tracked summary.json>
    python scripts/m2_reuse_qualification.py reuse-draw  --runtime <ws> --out-dir <package>
    python scripts/m2_reuse_qualification.py score       --out-dir <package> --reference <tracked reference.json> --out <result.json>
                                                         [--control <control.json>] [--causes <causes.json>] [--declared <summary.json>]

The package directory lies outside the repository (it holds publisher text): ``inputs/M###.md`` (M2, instructions
``agent-annotator-metadata/2`` + packet ``agent-reference-metadata-packet/v2``), ``reuse_inputs/P###.md`` (instructions
``agent-annotator-reuse/1`` + pair packet as M3 of CPD-0052), ``sealed/key.json`` and ``sealed/reuse_key.json`` (never in an input),
the annotators' answers under ``answers/`` and ``reuse_answers/`` (``<id>_<A|B>.json``), adjudications under ``decisions/`` and
``reuse_decisions/`` (``<id>.json``). What goes into the repository holds no publisher text.

Population (design §2, §3, §5): the item fetches of the runs of intake ``in4-20261208-24h`` (its ``state.json``), 2xx, ``RAW_PRESERVED``.
M2 cases: those the open reservation ``RSV-2026-12-07-1`` holds in its stratum ``m2_metadata`` and that extract to an article
(``article_html/0.4.2``, outcome extracted); one fetch per requested address; ordered by ``reservations.position(M2_SALT, address)``;
at most :data:`PER_OUTLET` per outlet and :data:`M2_TOTAL` in all, taken in that order. Declared check and reuse: the extracted pages
of the wave that no open reservation holds (the declared check adds the M2 cases).
"""

from __future__ import annotations

import argparse
import hashlib
import html as _html
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

import m2_declared_check as D  # noqa: E402
import metadata_qualification as MQ  # noqa: E402
from coprepan import core_pipeline, extraction as E, pack, reservations, text_reuse  # noqa: E402

V = REPOSITORY / "docs" / "intake" / "validation"
M_INSTR, R_INSTR = V / "AGENT_ANNOTATOR_METADATA_2.md", V / "AGENT_ANNOTATOR_REUSE_1.md"
FREEZE = V / "METADATA2_FREEZE_2026-12-07.json"
INTAKE = "in4-20261208-24h"
RESERVATION, STRATUM = "RSV-2026-12-07-1", "m2_metadata"
M2_SALT = "coprepan-m2-sample/2026-12-07"            # design §3
PER_OUTLET, M2_TOTAL = 3, 120                         # design §3
REUSE_SALT = "coprepan-reuse-sample/2026-12-10"       # order within a reuse class (the design names no order; fixed here)
PAIRS_PER_CLASS = 10                                  # design §5
MIN_PAIRS = 5                                         # design §5: fewer pairs of a class are cases and qualify nothing
REUSE_CLASSES_DRAWN = ("near_identical", "contained", "below_threshold")
SECTION_META = ("article:section", "parsely-section", "section")    # the meta section properties (publisher-metadata/1 reads these)
QUESTIONS = ("Q-SEC", "Q-AI", "Q-AGENCY")
SECTION_VALUES = ("section", "not_a_section")
SEALED = "SEALED_AFTER_AUTONOMOUS_CONTROL"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _write(path: Path, value) -> str:
    data = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return _sha(data)


def _write_once(path: Path, text: str) -> str:
    """An annotator input is written once; a rerun that would change it is refused."""
    if path.exists() and path.read_text(encoding="utf-8") != text:
        raise SystemExit(f"{path}: written once, and would differ now")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return _sha(text.encode("utf-8"))


def _fold(text: str) -> str:
    return MQ._norm(text)


# --- population ---------------------------------------------------------------------------------------------------------


def wave_runs(runtime: Path) -> frozenset[str]:
    state = json.loads((Path(runtime) / "intake" / INTAKE / "state.json").read_text(encoding="utf-8"))
    if state.get("intake_id") != INTAKE or not state.get("run_ids"):
        raise SystemExit(f"intake {INTAKE}: no run list in its state")
    return frozenset(state["run_ids"])


def wave_items(records: Iterable[Mapping[str, Any]], preservation: Mapping[str, str], runs: frozenset[str],
               register: list[dict[str, Any]]) -> list[tuple[dict[str, Any], tuple[str, str] | None]]:
    """``(record, held)`` of each item fetch of the wave with a 2xx answer that is ``RAW_PRESERVED``; ``held`` is the open
    reservation and stratum that hold it, or ``None``."""
    out = []
    for r in records:
        if r.get("fetch_kind") != "item" or r.get("outcome") != "FETCHED" or not 200 <= int(r["response"]["status"]) < 300:
            continue
        if r.get("run_id") not in runs or preservation.get(r["fetch_id"]) != "RAW_PRESERVED":
            continue
        out.append((dict(r), reservations.reserved(r, register)))
    return sorted(out, key=lambda x: (x[0]["fetch_started_at"], x[0]["fetch_id"]))


def m2_choose(items: Iterable[Mapping[str, Any]], *, salt: str = M2_SALT, per_outlet: int = PER_OUTLET,
              total: int = M2_TOTAL) -> list[dict[str, Any]]:
    """The M2 cases among eligible items (each ``{"fetch_id", "outlet_id", "url", "fetched_at"}``): in the order of the address
    position under ``salt``, one fetch per address (the earliest), at most ``per_outlet`` per outlet and ``total`` in all."""
    ordered = sorted(items, key=lambda i: (reservations.position(salt, i["url"]), i["url"], i["fetched_at"], i["fetch_id"]))
    chosen, seen, by_outlet = [], set(), Counter()
    for item in ordered:
        if len(chosen) >= total:
            break
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        if by_outlet[item["outlet_id"]] >= per_outlet:
            continue
        by_outlet[item["outlet_id"]] += 1
        chosen.append({**item, "position": reservations.position(salt, item["url"])})
    return chosen


def _pack_path(workspace: core_pipeline.Workspace, identifier: str) -> Path:
    sealed = workspace.packs / f"{identifier}.warc.gz"
    return sealed if sealed.exists() else workspace.packs / f"{identifier}.warc.gz.open"


def _load(runtime: Path):
    from coprepan.canary_driver import fetch_records  # noqa: PLC0415

    workspace = core_pipeline.Workspace(Path(runtime))
    register = reservations.load(REPOSITORY)
    items = wave_items(fetch_records(workspace), workspace.ledger().states(), wave_runs(runtime), register)
    return workspace, items


def pages(workspace: core_pipeline.Workspace, wanted: Mapping[str, Any]):
    """``(payload, page)`` for each wanted fetch id, read from its pack: the stored record, the extraction record
    (``article_html/0.4.2``) and the decoded page."""
    from coprepan.canary_driver import pack_ids  # noqa: PLC0415
    from coprepan.extraction_body import ARTICLE_4_2  # noqa: PLC0415

    left = dict(wanted)
    for identifier in pack_ids(workspace):
        if not left:
            break
        path = _pack_path(workspace, identifier)
        for entry in pack.scan(path, identifier):
            payload = left.pop(entry.fetch_id, None)
            if payload is None:
                continue
            stored = pack.read_fetch_record(path, entry)
            body = pack.read_body(path, entry)
            rec = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
            try:
                html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                                    E.declared_charset_of(stored["response"]["headers"]))
            except E.ContentDecodingError:
                html = ""
            yield payload, {"stored": stored, "rec": rec, "html": html, "extracted": rec["outcome"] == E.OUTCOME_EXTRACTED}
    if left:
        raise SystemExit(f"{len(left)} wanted fetch(es) not found in the packs")


def _country() -> dict[str, str]:
    registry = json.loads((REPOSITORY / "config" / "outlet_registry.json").read_text(encoding="utf-8"))
    return {o["outlet_id"]: o["country_id"] for o in registry["outlets"]}


# --- M2: candidates and packet ------------------------------------------------------------------------------------------


def _clean(value: str) -> str:
    return " ".join(_html.unescape(value).split())


def page_statements(html: str) -> dict[str, Any]:
    """The page's machine-readable statements as the packet shows them, read with the HTML parser of the second reading
    (``m2_declared_check``): JSON-LD blocks (non-strict JSON), ``meta`` tags, the first JSON-LD breadcrumb in position order, and
    the section candidates -- JSON-LD ``articleSection`` of an article-class node, the ``meta`` section properties, every
    breadcrumb level -- each value once (case-folded), with every place that states it."""
    page = D._Page()
    page.feed(html or "")
    blocks = []
    for block in page.ld:
        try:
            blocks.append(json.loads(block.strip(), strict=False))
        except ValueError:
            continue
    found: list[tuple[str, str]] = []
    breadcrumb: list[str] = []
    for node in (n for b in blocks for n in D._walk(b)):
        kinds = D._strings(node.get("@type"))
        if any(D._ARTICLE_CLASS.search(k) for k in kinds):
            found += [(_clean(v), "JSON-LD articleSection") for v in D._strings(node.get("articleSection"))]
        if "BreadcrumbList" in kinds and not breadcrumb:
            items = [i for i in (node.get("itemListElement") or []) if isinstance(i, dict)]
            items.sort(key=lambda i: int(i["position"]) if str(i.get("position", "")).strip().isdigit() else 0)
            for item in items:
                name = item.get("name")
                if not isinstance(name, str) and isinstance(item.get("item"), dict):
                    name = item["item"].get("name")
                if isinstance(name, str) and name.strip():
                    breadcrumb.append(_clean(name))
    found += [(_clean(content), f"meta {key}") for key, content in page.meta if key in SECTION_META and content.strip()]
    found += [(level, f"breadcrumb level {k} of {len(breadcrumb)}") for k, level in enumerate(breadcrumb, 1)]
    candidates: dict[str, dict[str, Any]] = {}
    for value, place in found:
        if not value:
            continue
        held = candidates.setdefault(value.casefold(), {"value": value, "places": []})
        label = place if value == held["value"] else f"{place} (as '{value}')"
        if label not in held["places"]:
            held["places"].append(label)
    listed = [{"id": f"C{k}", **c} for k, c in enumerate(candidates.values(), 1)]
    production = [f"{key}: {content[:200]}" for key, content in page.meta if "digitalsourcetype" in key]
    return {"ld": blocks, "meta": page.meta, "breadcrumb": breadcrumb, "candidates": listed, "production_meta": production}


def packet_v2(case: Mapping[str, Any], html: str, statements: Mapping[str, Any]) -> str:
    """``agent-reference-metadata-packet/v2``: the v1 packet of CPD-0052 (header, JSON-LD without article bodies, ``meta``
    statements, text view), its JSON-LD read non-strictly, with the breadcrumb and the numbered candidate section values added.
    No layer output."""
    ld = [MQ._strip(b) for b in statements["ld"]]
    metas = []
    for tag in MQ._META.findall(html or ""):
        attrs = {m.group(1).lower(): (m.group(3) if m.group(3) is not None else m.group(4)) for m in MQ._ATTR.finditer(tag)}
        key = attrs.get("name") or attrs.get("property") or attrs.get("itemprop")
        if key and attrs.get("content") and (MQ._META_KEYS.search(key) or "digitalsourcetype" in key.lower()):
            metas.append(f"{key}: {attrs['content'][:200]}")
    cands = [f"{c['id']} | {c['value']} | {'; '.join(c['places'])}" for c in statements["candidates"]]
    lines = ["# metadata packet agent-reference-metadata-packet/v2", f"case_id: {case['case_id']}", f"outlet_id: {case['outlet_id']}",
             f"url: {case['url']}", "", "## JSON-LD (article bodies removed)", "",
             json.dumps(ld, ensure_ascii=False, indent=1) if ld else "none", "", "## meta statements", ""] + (metas or ["none"]) + [
             "", "## breadcrumb (JSON-LD BreadcrumbList, in order)", "", " > ".join(statements["breadcrumb"]) or "none", "",
             "## candidate section values (answer each one in `sections`: id | value | where the page states it)", ""] + (
             cands or ["none"]) + ["", f"## text view: {len(case['view']['segments'])} segments, one per line: i | tag | flags | link% | text", ""]
    for s in case["view"]["segments"]:
        flat = re.sub(r"\s+", " ", s["text"]).strip()
        lines.append(f"{s['i']}|{s['tag']}|{','.join(s['flags'])}|{round(100 * (s['link_share'] or 0))}|{flat}")
    return "\n".join(lines) + "\n"


def frozen_layers(page: Mapping[str, Any], record: Mapping[str, Any], *, country_id: str, section_map) -> dict[str, Any]:
    """The frozen layers' values for one page, as scientific processing derives them (``editorial-metadata/3``, no site-wide
    statements, the section map of processing): ``publisher-metadata/1`` section labels, ``ai-disclosure/1``, ``agency-credit/3``."""
    from coprepan import editorial_metadata as M, enrichment  # noqa: PLC0415

    url = record["request"]["requested_url"]
    md = enrichment.derive(html=page["html"], url=url, record=page["rec"], outlet_id=record["outlet_id"], country_id=country_id,
                           section_map=section_map, version=enrichment.VERSION_3)
    pub = md["publisher"]
    known = (set(section_map.topics) | set(section_map.scope_of) | set(section_map.placement_of) | set(section_map.country_of)
             | set(section_map.outlet_scopes.get(record["outlet_id"], {})))
    keep = ("value", "value_state", "reason", "basis", "attributes")
    return {"publisher-metadata/1": {"sections": pub["sections"], "breadcrumb": pub["breadcrumb"], "url_path": pub["url_path"],
                                     "article_types": pub["article_types"], "genre": pub["genre"],
                                     "published": [{"basis": b, "value": v} for b, v, _ in M._sources(pub, known)]},
            "ai-disclosure/1": {k: md["layers"]["ai-disclosure/1"].get(k) for k in keep},
            "agency-credit/3": {k: md["layers"]["agency-credit/3"].get(k) for k in keep}}


def m2_draw(arguments) -> int:
    from coprepan import adoption, docview, editorial_metadata as M  # noqa: PLC0415

    out_dir = Path(arguments.out_dir)
    workspace, items = _load(arguments.runtime)
    held = {r["fetch_id"]: r for r, h in items if h == (RESERVATION, STRATUM)}
    extracted = {}
    for record, page in pages(workspace, held):
        if page["extracted"]:
            extracted[record["fetch_id"]] = (record, page)
    eligible = [{"fetch_id": f, "outlet_id": r["outlet_id"], "url": r["request"]["requested_url"], "fetched_at": r["fetch_started_at"]}
                for f, (r, _) in extracted.items()]
    chosen = m2_choose(eligible)
    country, smap = _country(), M.load_section_map(adoption.SECTION_MAP_QUALIFIED)
    instructions = M_INSTR.read_text(encoding="utf-8")
    key, written = {}, {}
    for n, item in enumerate(chosen, 1):
        cid = f"M{n:03d}"
        record, page = extracted[item["fetch_id"]]
        statements = page_statements(page["html"])
        case = {"case_id": cid, "outlet_id": record["outlet_id"], "url": item["url"], "view": {"segments": docview.segments(page["html"])}}
        written[cid] = _write_once(out_dir / "inputs" / f"{cid}.md",
                                   instructions.rstrip() + "\n\n---\n\n" + packet_v2(case, page["html"], statements))
        key[cid] = {"fetch_id": item["fetch_id"], "outlet_id": record["outlet_id"], "country_id": country.get(record["outlet_id"], "unknown"),
                    "url": item["url"], "position": item["position"], "candidates": statements["candidates"],
                    "breadcrumb": statements["breadcrumb"],
                    "layers": frozen_layers(page, record, country_id=country.get(record["outlet_id"], "unknown"), section_map=smap)}
    reserved_by = Counter(r["outlet_id"] for r in held.values())
    eligible_by = Counter(i["outlet_id"] for i in eligible)
    chosen_by = Counter(i["outlet_id"] for i in chosen)
    draw = {"schema": "m2-draw/v1", "design": "METADATA2_AND_REUSE_DESIGN_2026-12-07.md §3", "intake": INTAKE, "reservation": RESERVATION,
            "stratum": STRATUM, "salt": M2_SALT, "per_outlet": PER_OUTLET, "total_cap": M2_TOTAL,
            "reserved_2xx_preserved": len(held), "extracted": len(eligible), "distinct_addresses": len({i["url"] for i in eligible}),
            "cases": len(chosen), "outlets_reserved": len(reserved_by), "outlets_with_cases": len(chosen_by),
            "by_outlet": {o: {"reserved": reserved_by[o], "extracted": eligible_by[o], "cases": chosen_by[o]} for o in sorted(reserved_by)},
            "layers_derived_as": "editorial-metadata/3 as scientific processing derives it: no site-wide statements, "
                                 + adoption.SECTION_MAP_QUALIFIED}
    _write(out_dir / "m2_draw.json", draw)
    _write(out_dir / "sealed" / "key.json", key)
    _write(out_dir / "inputs.json", {"schema": "m2-inputs/v2", "instructions": M_INSTR.relative_to(REPOSITORY).as_posix(),
                                     "instructions_sha256": _sha(M_INSTR.read_bytes()), "packet": "agent-reference-metadata-packet/v2",
                                     "inputs": written})
    print(json.dumps({k: v for k, v in draw.items() if k != "by_outlet"}, indent=1))
    print(json.dumps({"cases_per_outlet": dict(Counter(chosen_by.values())), "by_outlet": dict(sorted(chosen_by.items()))}))
    return 0


# --- M2 §2: the declared check ------------------------------------------------------------------------------------------


def tolerated_blocks(html: str) -> list[str]:
    """The JSON-LD blocks that strict JSON refuses and the non-strict reading of ``m2_declared_check`` accepts (a control
    character inside a string: invalid JSON on the page)."""
    page = D._Page()
    page.feed(html or "")
    out = []
    for block in page.ld:
        try:
            json.loads(block.strip())
        except ValueError:
            try:
                json.loads(block.strip(), strict=False)
            except ValueError:
                continue
            out.append(block)
    return out


def classify_difference(field: str, side: str, value: str, other: Iterable[str], *, html: str, harvest: Mapping[str, Any]) -> tuple[str, str]:
    """``(cause, detail)`` of one value that only one reading has, where the cause is mechanically shown on the page; otherwise
    ``("to_examine", "")``. ``side`` is ``only_layer`` or ``only_second_reading``; ``other`` the other reading's values of the field.

    Shown causes: the layer's ``meta name="section"`` (a section property the second reading does not read) -> second parser; the
    same value with its HTML character references decoded on one side only (the layer decodes, the second reading keeps JSON-LD
    strings verbatim) -> second parser; the layer's cut at 300 characters -> layer; a value that the second reading takes from a
    JSON-LD block that strict JSON refuses -> page."""
    other = list(other)
    max_chars = 300
    if side == "only_layer":
        sections = harvest.get("sections") or []
        if field == "sections" and any(s["value"] == value and s["basis"] == "meta_section" for s in sections) \
                and not any(s["value"] == value and s["basis"] != "meta_section" for s in sections):
            return "second_parser", "meta 'section' property not read by the second reading"
        if any(_html.unescape(o) == value != o for o in other):
            return "second_parser", "HTML character reference kept undecoded by the second reading"
        if len(value) == max_chars and any(len(o) > max_chars and o.startswith(value) for o in other):
            return "layer", "value cut at publisher-metadata/1's 300-character limit"
        return "to_examine", ""
    if any(_html.unescape(value) == o != value for o in other):
        return "second_parser", "HTML character reference kept undecoded by the second reading"
    if len(value) > max_chars and any(len(o) == max_chars and value.startswith(o) for o in other):
        return "layer", "value cut at publisher-metadata/1's 300-character limit"
    for block in tolerated_blocks(html):
        if value in D.read(f'<script type="application/ld+json">{block}</script>').get(field, []):
            return "page", "invalid JSON-LD (control character in a string) that only the non-strict second reading accepts"
    return "to_examine", ""


def m2_declared(arguments) -> int:
    from coprepan import publisher_metadata  # noqa: PLC0415

    out_dir = Path(arguments.out_dir)
    key = json.loads((out_dir / "sealed" / "key.json").read_text(encoding="utf-8"))
    sample = {v["fetch_id"]: cid for cid, v in key.items()}
    workspace, items = _load(arguments.runtime)
    wanted = {r["fetch_id"]: ("m2_sample" if r["fetch_id"] in sample else "wave_unreserved", r) for r, h in items
              if h is None or r["fetch_id"] in sample}
    rows, checked = [], Counter()
    for (population, record), page in pages(workspace, wanted):
        if not page["extracted"]:
            continue
        checked[population] += 1
        url = record["request"]["requested_url"]
        found = D.differences(page["html"], url)
        if not found:
            continue
        harvest = publisher_metadata.harvest(page["html"], url=url)
        for field, sides in found.items():
            for side in ("only_layer", "only_second_reading"):
                other = sides["only_second_reading" if side == "only_layer" else "only_layer"]
                for value in sides[side]:
                    cause, detail = classify_difference(field, side, value, other, html=page["html"], harvest=harvest)
                    rows.append({"population": population, "fetch_id": record["fetch_id"], "case_id": sample.get(record["fetch_id"]),
                                 "outlet_id": record["outlet_id"], "field": field, "side": side, "value": value, "cause": cause,
                                 "detail": detail})
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "declared").mkdir(exist_ok=True)
    with (out_dir / "declared" / "differences.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = declared_summary(rows, checked)
    sha = _write(Path(arguments.summary), summary)
    print(json.dumps({k: summary[k] for k in ("pages_checked", "pages_with_difference", "differences", "by_cause")}, indent=1))
    print(json.dumps({"summary": str(arguments.summary), "sha256": sha}))
    return 0


def declared_summary(rows: list[Mapping[str, Any]], checked: Mapping[str, int]) -> dict[str, Any]:
    """The summary of the declared check, without publisher text."""
    pops = sorted(checked)
    per = {}
    for population in pops:
        mine = [r for r in rows if r["population"] == population]
        per[population] = {"pages_checked": checked[population], "pages_with_difference": len({r["fetch_id"] for r in mine}),
                           "differences": len(mine), "by_field": dict(Counter(f"{r['field']}:{r['side']}" for r in mine)),
                           "by_cause": dict(Counter(r["cause"] for r in mine)),
                           "by_cause_detail": dict(Counter(f"{r['cause']}: {r['detail']}" for r in mine if r["cause"] != "to_examine")),
                           "outlets_with_difference": dict(Counter(r["outlet_id"] for r in {r["fetch_id"]: r for r in mine}.values()))}
    examine = sorted({(r["population"], r["fetch_id"], r["field"], r["side"]) for r in rows if r["cause"] == "to_examine"})
    return {"schema": "m2-declared-check-summary/v1", "design": "METADATA2_AND_REUSE_DESIGN_2026-12-07.md §2", "intake": INTAKE,
            "second_reading": "scripts/m2_declared_check.py (frozen, sha256 in METADATA2_FREEZE_2026-12-07.json)",
            "layer": "publisher-metadata/1", "population": "the M2 sample (m2_sample) and every extracted page of the wave that no open "
            "reservation holds (wave_unreserved)", "unit": "one value that only one reading has (per page, field and side)",
            "pages_checked": sum(checked.values()), "pages_with_difference": len({r["fetch_id"] for r in rows}), "differences": len(rows),
            "by_cause": dict(Counter(r["cause"] for r in rows)), "by_population": per,
            "to_examine": [{"population": p, "fetch_id": f, "field": fl, "side": s} for p, f, fl, s in examine],
            "causes": {"layer": "publisher-metadata/1 reads the page differently from what it states", "second_parser": "the second reading "
                       "misses or keeps verbatim what the page states", "page": "the page's own markup is defective or ambiguous",
                       "to_examine": "no mechanical explanation; to be examined"},
            "values_outside_git": "declared/differences.jsonl in the package directory"}


# --- §5: text reuse ------------------------------------------------------------------------------------------------------


def pair_order(a: str, b: str, salt: str = REUSE_SALT) -> str:
    x, y = sorted((a, b))
    return _sha(f"{salt}\n{x}\n{y}".encode("utf-8"))


def below_threshold(shingles: Mapping[str, set[int]], detected: set[frozenset[str]]) -> tuple[list[tuple[str, str, float]], int]:
    """Every pair of compared documents (``MIN_WORDS`` or more words) that the rule does not relate, with its containment of the
    shorter text in the longer (the measure ``text-reuse/2`` thresholds: shared shingles / shingles of the shorter), if below
    ``MIN_CONTAINMENT``. Second value: undetected pairs at or above the threshold (missed by the sketch pre-selection)."""
    postings: dict[int, list[str]] = defaultdict(list)
    out, missed = [], 0
    for fid in sorted(shingles):
        mine = shingles[fid]
        if not mine:
            continue
        common = Counter(other for value in mine for other in postings.get(value, ()))
        for other, n in common.items():
            if frozenset((fid, other)) in detected:
                continue
            c = n / min(len(mine), len(shingles[other]))
            if c >= text_reuse.MIN_CONTAINMENT:
                missed += 1
                continue
            out.append((other, fid, c) if other < fid else (fid, other, c))
        for value in mine:
            postings[value].append(fid)
    return out, missed


def select_pairs(relations: list[Mapping[str, Any]], below: list[tuple[str, str, float]], *, n: int = PAIRS_PER_CLASS,
                 salt: str = REUSE_SALT) -> list[dict[str, Any]]:
    """Up to ``n`` detected pairs each of ``near_identical`` and ``contained`` in the order of :func:`pair_order`, and up to ``n``
    below-threshold pairs of the highest containment (ties in the same order)."""
    chosen = []
    for cls in ("near_identical", "contained"):
        found = {frozenset((r["document_id"], r["target_document_id"])): r for r in relations if r["text_match"] == cls}
        ranked = sorted(found.values(), key=lambda r: pair_order(r["document_id"], r["target_document_id"], salt))
        chosen += [{"class": cls, "first": r["document_id"], "second": r["target_document_id"], "machine": cls,
                    "containment": r["containment"], "order": pair_order(r["document_id"], r["target_document_id"], salt)} for r in ranked[:n]]
    ranked = sorted(below, key=lambda p: (-p[2], pair_order(p[0], p[1], salt)))
    chosen += [{"class": "below_threshold", "first": a, "second": b, "machine": "none", "containment": [round(c, 4)],
                "order": pair_order(a, b, salt)} for a, b, c in ranked[:n]]
    return chosen


def reuse_draw(arguments) -> int:
    out_dir = Path(arguments.out_dir)
    workspace, items = _load(arguments.runtime)
    wanted = {r["fetch_id"]: r for r, h in items if h is None}
    docs = {}
    for record, page in pages(workspace, wanted):
        if page["extracted"]:
            docs[record["fetch_id"]] = {"document_id": record["fetch_id"], "outlet_id": record["outlet_id"],
                                        "body_text": E.body_text(page["rec"]["blocks"]), "fetched_at": record["fetch_started_at"],
                                        "published": None, "day": record["fetch_started_at"][:10]}
    relations = text_reuse.relations(list(docs.values()), version=text_reuse.VERSION_2)
    detected = {frozenset((r["document_id"], r["target_document_id"])) for r in relations}
    shingles = {}
    for fid, d in docs.items():
        tokens = text_reuse.words(d["body_text"])
        shingles[fid] = text_reuse.shingles(tokens) if len(tokens) >= text_reuse.MIN_WORDS else set()
    below, missed = below_threshold(shingles, detected)
    chosen = select_pairs(relations, below)
    # pair ids in an order that says nothing of the class
    chosen.sort(key=lambda p: _sha(f"{REUSE_SALT}\npair-id\n{p['order']}".encode("ascii")))
    instructions = R_INSTR.read_text(encoding="utf-8")
    key, written, listing = {}, {}, []
    for n, p in enumerate(chosen, 1):
        pid = f"P{n:03d}"
        first, second = sorted((docs[p["first"]], docs[p["second"]]), key=lambda d: (d["fetched_at"], d["document_id"]), reverse=True)
        text = (instructions.rstrip() + "\n\n---\n\n" + f"# pair agent-reference-reuse-packet/v1\npair_id: {pid}\n\n"
                f"## first text — outlet {first['outlet_id']}, fetched {first['day']}\n\n{first['body_text']}\n\n"
                f"## second text — outlet {second['outlet_id']}, fetched {second['day']}\n\n{second['body_text']}\n")
        written[pid] = _write_once(out_dir / "reuse_inputs" / f"{pid}.md", text)
        key[pid] = {"class_drawn": p["class"], "machine": p["machine"], "containment": p["containment"],
                    "first": first["document_id"], "second": second["document_id"], "outlets": [first["outlet_id"], second["outlet_id"]]}
        listing.append({"pair_id": pid, "first": first["document_id"], "second": second["document_id"]})
    by_match = Counter(r["text_match"] for r in relations)
    cluster = text_reuse.clusters([r for r in relations])
    clusters_drawn = {cls: len({cluster.get(key[p]["first"]) for p in key if key[p]["class_drawn"] == cls}) for cls in ("near_identical", "contained")}
    summary = {"schema": "reuse-draw/v1", "design": "METADATA2_AND_REUSE_DESIGN_2026-12-07.md §5", "intake": INTAKE, "rule": text_reuse.VERSION_2,
               "population": "extracted pages (article_html/0.4.2 BODY) of the wave that no open reservation holds",
               "documents": len(docs), "compared": sum(1 for s in shingles.values() if s), "relations": len(relations),
               "relations_by_match": dict(by_match), "below_threshold_pairs_with_overlap": len(below),
               "undetected_at_or_above_threshold": missed, "drawn": dict(Counter(p["class_drawn"] for p in key.values())),
               "distinct_clusters_drawn": clusters_drawn,
               "below_threshold_containment_drawn": sorted((key[p]["containment"][0] for p in key if key[p]["class_drawn"] == "below_threshold"), reverse=True),
               "salt": REUSE_SALT, "order": "within a detected class: sha256(salt + LF + smaller id + LF + larger id) ascending; below the "
               "threshold: containment of the shorter text in the longer descending, ties in that order; pair ids: sha256(salt + "
               "'pair-id' + that digest) ascending", "first_text": "the later document by fetch time, id (as M3 of CPD-0052)"}
    _write(out_dir / "reuse_pairs.json", {**summary, "pairs": listing})
    _write(out_dir / "sealed" / "reuse_key.json", key)
    _write(out_dir / "reuse_inputs.json", {"schema": "reuse-inputs/v1", "instructions": R_INSTR.relative_to(REPOSITORY).as_posix(),
                                           "instructions_sha256": _sha(R_INSTR.read_bytes()), "inputs": written})
    print(json.dumps(summary, indent=1))
    return 0


# --- answers, reference, score -----------------------------------------------------------------------------------------


def check_m2(data: Mapping[str, Any], candidates: Iterable[str]) -> list[str]:
    """Problems of one ``agent-reference-metadata/v2`` answer against the case's candidate ids."""
    p = []
    if data.get("schema") != "agent-reference-metadata/v2":
        p.append("schema")
    if data.get("annotator") not in ("A", "B"):
        p.append("annotator")
    sections = data.get("sections")
    if not isinstance(sections, dict) or set(sections) != set(candidates) or not set(sections.values()) <= set(SECTION_VALUES):
        p.append("sections")
    if not isinstance(data.get("missing"), list) or not all(isinstance(m, str) for m in data["missing"]):
        p.append("missing")
    ai = data.get("ai") or {}
    if ai.get("value") not in MQ.AI_VALUES or not set(ai.get("components") or []) <= {"summary", "audio", "image"} \
            or not isinstance(ai.get("keyword_hint", False), bool):
        p.append("ai")
    for a in data.get("agencies") or []:
        if not a.get("agency") or a.get("role") not in MQ.ROLES or a.get("use") not in MQ.USES:
            p.append("agencies")
            break
    return p


def check_m3(data: Mapping[str, Any]) -> list[str]:
    p = []
    if data.get("schema") != "agent-reference-reuse/v1":
        p.append("schema")
    if data.get("class") not in MQ.REUSE_CLASSES:
        p.append("class")
    if data.get("same_text") not in ("yes", "no") or (data.get("same_text") == "yes") != (data.get("class") in text_reuse.TEXT_MATCHES):
        p.append("same_text")
    return p


def m2_view(answer: Mapping[str, Any]) -> dict[str, Any]:
    """The three judged questions of one answer, in a comparable form (design §3): Q-SEC the judgement of every candidate and the
    missing labels; Q-AI the value and components (``keyword_hint`` is recorded apart and is not a value); Q-AGENCY the agencies
    with role and declared use."""
    return {"Q-SEC": {"sections": dict(sorted((answer.get("sections") or {}).items())),
                      "missing": sorted({_fold(m) for m in answer.get("missing") or [] if _fold(m)})},
            "Q-AI": [answer["ai"]["value"], sorted(answer["ai"].get("components") or [])],
            "Q-AGENCY": sorted([a["agency"].strip().lower(), a["role"], a["use"]] for a in answer.get("agencies") or [])}


def _decided(question: str, answers: Mapping[str, Any]):
    """An adjudicator's value for one question, given either by question id or in the annotators' fields."""
    if question in answers:
        value = answers[question]
        if question == "Q-SEC" and isinstance(value, dict):
            return m2_view({"sections": value.get("sections"), "missing": value.get("missing"), "ai": {"value": "none_declared"}})["Q-SEC"]
        if question == "Q-AI" and isinstance(value, dict):
            return [value["value"], sorted(value.get("components") or [])]
        if question == "Q-AGENCY" and isinstance(value, list) and value and isinstance(value[0], dict):
            return m2_view({"agencies": value, "ai": {"value": "none_declared"}})["Q-AGENCY"]
        return value
    fields = {"Q-SEC": ("sections", "missing"), "Q-AI": ("ai",), "Q-AGENCY": ("agencies",)}[question]
    if not any(f in answers for f in fields):
        return None
    filler = {"sections": {}, "missing": [], "ai": {"value": "none_declared"}, "agencies": []}
    return m2_view({**filler, **{f: answers[f] for f in fields if f in answers}})[question]


def m2_reference_case(a: Mapping[str, Any], b: Mapping[str, Any], decision: Mapping[str, Any] | None) -> dict[str, Any]:
    """One case's reference: an agreed question takes the annotators' value; a differing one the adjudicator's, else it is
    ``missing_adjudication``."""
    va, vb = m2_view(a), m2_view(b)
    answers, basis = {}, {}
    for q in QUESTIONS:
        if va[q] == vb[q]:
            answers[q], basis[q] = va[q], "agreed"
            continue
        value = _decided(q, (decision or {}).get("answers") or {})
        answers[q], basis[q] = (value, "adjudicated") if value is not None else (None, "missing_adjudication")
    return {"answers": answers, "basis": basis}


def reuse_reference_pair(a: Mapping[str, Any], b: Mapping[str, Any], decision: Mapping[str, Any] | None) -> dict[str, Any]:
    if a["class"] == b["class"]:
        return {"class": a["class"], "same_text": "yes" if a["class"] in text_reuse.TEXT_MATCHES else "no", "basis": "agreed"}
    if decision and decision.get("class") in MQ.REUSE_CLASSES:
        return {"class": decision["class"], "same_text": "yes" if decision["class"] in text_reuse.TEXT_MATCHES else "no",
                "basis": "adjudicated"}
    return {"class": None, "same_text": None, "basis": "missing_adjudication"}


def apply_control(reference: dict[str, Any], control: Mapping[str, Any] | None, component: str) -> str:
    """The control results of ``autonomous-reference-control/1`` for one component (``M2`` or ``M3``): corrections taken,
    unresolved questions or pairs left out. Returns the component's reference state."""
    part = (control or {}).get(component) or {}
    items = reference[component.lower()]
    for key, values in (part.get("corrections") or {}).items():
        if key not in items:
            raise SystemExit(f"control correction for an unknown {component} item {key}")
        if component == "M2":
            for q, value in values.items():
                items[key]["answers"][q] = _decided(q, {q: value})
                items[key]["basis"][q] = "corrected"
        else:
            items[key].update({"class": values["class"], "same_text": "yes" if values["class"] in text_reuse.TEXT_MATCHES else "no",
                               "basis": "corrected"})
    unresolved = part.get("unresolved") or {}
    for key in unresolved:
        if component == "M2":
            items[key]["unresolved"] = sorted(unresolved[key])
        else:
            items[key]["unresolved"] = True
    state = part.get("state") or "NOT_CONTROLLED"
    if state == SEALED and any(b == "missing_adjudication" for v in items.values()
                               for b in (v["basis"].values() if component == "M2" else [v["basis"]])):
        raise SystemExit(f"{component}: the control says sealed, but an adjudication is missing")
    return state


def _rate(k: int, n: int) -> dict[str, Any]:
    """A share with its 95 % Wilson interval, or ``cases only`` below :data:`MIN_PAIRS` (rare classes are described as the cases
    they are, never as a rate, design §4)."""
    if n < MIN_PAIRS:
        return {"n": n, "k": k, "share": "cases only"}
    return {"n": n, "k": k, "share": round(k / n, 4), "wilson95": MQ._wilson(k, n)}


def _labels(published: list[Mapping[str, str]]) -> tuple[list[str], list[str]]:
    """The layer's declared section labels (JSON-LD, meta, breadcrumb levels) and its address labels, folded."""
    declared, address = [], []
    for source in published:
        parts = source["value"].split(" > ") if source["basis"] == "breadcrumb" else [source["value"]]
        (address if source["basis"] == "url_path" else declared).extend(_fold(p) for p in parts if _fold(p))
    return list(dict.fromkeys(declared)), list(dict.fromkeys(address))


def compare_m2_case(ref: Mapping[str, Any], key: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """One case: the frozen layers against the sealed reference. Per question ``{"status", "given", "correct", "ref_has"}``."""
    answers, unresolved = ref["answers"], set(ref.get("unresolved") or ())
    out: dict[str, dict[str, Any]] = {}
    layers = key["layers"]
    if "Q-SEC" not in unresolved:
        judged = {_fold(c["value"]): answers["Q-SEC"]["sections"].get(c["id"]) for c in key["candidates"]}
        sections = {v for v, j in judged.items() if j == "section"} | set(answers["Q-SEC"]["missing"])
        declared, address = _labels(layers["publisher-metadata/1"]["published"])
        wrong = [label for label in declared if label not in sections]
        status = ("agree" if not wrong else "disagree") if declared else ("layer_none" if sections else "agree_none")
        out["Q-SEC"] = {"status": status, "given": bool(declared), "correct": bool(declared) and not wrong, "ref_has": bool(sections),
                        "labels_given": len(declared), "labels_correct": len(declared) - len(wrong),
                        "labels_not_a_candidate": sum(label not in judged and label not in sections for label in wrong),
                        "reference_sections": len(sections), "reference_sections_given": len(sections & set(declared))}
        out["Q-SEC-address"] = {"status": ("agree" if set(address) <= sections else "disagree") if address else "n/a",
                                "given": bool(address), "correct": bool(address) and set(address) <= sections, "ref_has": bool(sections)}
    if "Q-AI" not in unresolved:
        ai = layers["ai-disclosure/1"]
        value = ai.get("value") if ai.get("value_state") == "known" else "none_declared"
        components = sorted((ai.get("attributes") or {}).get("components") or [])
        want, want_c = answers["Q-AI"][0], sorted(answers["Q-AI"][1])
        given, held = value != "none_declared" or bool(components), want != "none_declared" or bool(want_c)
        correct = value == want and components == want_c
        out["Q-AI"] = {"status": MQ._outcome(given, correct, held) if given or held else "agree_none", "given": given,
                       "correct": given and correct, "ref_has": held}
    if "Q-AGENCY" not in unresolved:
        agency = layers["agency-credit/3"]
        given_set = set(agency.get("value") or []) if agency.get("value_state") == "known" else set()
        stated = {("unspecified" if a[0] in ("agencias", "agencies") else a[0]) for a in answers["Q-AGENCY"] if a[1] != "quoted_only"}
        correct = given_set == stated
        out["Q-AGENCY"] = {"status": MQ._outcome(bool(given_set), correct, bool(stated)) if given_set or stated else "agree_none",
                           "given": bool(given_set), "correct": bool(given_set) and correct, "ref_has": bool(stated)}
    return out


ERROR_STATES = ("disagree", "ref_none", "layer_none")


def acceptance(rows: Mapping[str, Mapping[str, Mapping[str, Any]]], question: str, *, sealed: bool,
               causes: Mapping[str, Mapping[str, Mapping[str, str]]]) -> dict[str, Any]:
    """Design §4 for one question: usable as a selection basis when the reference is sealed and no cause stands behind three or
    more errors; errors whose cause is the reference are not layer errors. Until every error has a cause the verdict waits."""
    values = {c: r[question] for c, r in rows.items() if question in r and r[question]["status"] != "n/a"}
    given = [v for v in values.values() if v["given"]]
    held = [v for v in values.values() if v["ref_has"]]
    errors = sorted(c for c, v in values.items() if v["status"] in ERROR_STATES)
    classified = {c: (causes.get(c) or {}).get(question) for c in errors}
    by_class = Counter((v["cause"], v.get("error_class") or "unnamed") for v in classified.values() if v and v.get("cause") != "reference")
    systematic = sorted(f"{cause}: {name}" for (cause, name), n in by_class.items() if n >= 3)
    pending = sorted(c for c, v in classified.items() if not v)
    if not sealed:
        verdict = "NOT_SEALED"
    elif pending:
        verdict = "PENDING_CAUSES"
    else:
        verdict = "NOT_USABLE_SYSTEMATIC_ERROR" if systematic else "USABLE_AS_SELECTION_BASIS"
    return {"cases": len(values), "outcomes": dict(Counter(v["status"] for v in values.values())),
            "known_values": _rate(sum(v["correct"] for v in given), len(given)),
            "coverage": _rate(sum(v["correct"] for v in held), len(held)), "errors": errors,
            "errors_by_cause": {f"{c}: {n}": k for (c, n), k in sorted(by_class.items())},
            "errors_reference_caused": sorted(c for c, v in classified.items() if v and v.get("cause") == "reference"),
            "errors_without_cause": pending, "causes_with_three_or_more": systematic, "verdict": verdict}


def reuse_precision(pairs: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Design §5: per drawn class, how many pairs the sealed reference calls the same text. A detected class qualifies for precision
    when it has at least :data:`MIN_PAIRS` pairs and every one is the same text; fewer are reported as cases."""
    out = {}
    for cls in REUSE_CLASSES_DRAWN:
        mine = {p: v for p, v in pairs.items() if v["class_drawn"] == cls and not v.get("unresolved")}
        same = sum(v["same_text"] == "yes" for v in mine.values())
        row = {"pairs": len(mine), "same_text": same, "reference_classes": dict(Counter(v["reference"] for v in mine.values())),
               "left_out_unresolved": sum(1 for v in pairs.values() if v["class_drawn"] == cls and v.get("unresolved"))}
        if cls == "below_threshold":
            row["reading"] = "real reuse the rule does not relate, near its threshold (cases; no recall is claimed)"
        elif len(mine) < MIN_PAIRS:
            row["verdict"] = "CASES_ONLY"
        else:
            row["verdict"] = "QUALIFIED_FOR_PRECISION" if same == len(mine) else "NOT_QUALIFIED"
            row["not_same_text"] = sorted(p for p, v in mine.items() if v["same_text"] != "yes")
        out[cls] = row
    return out


def _answers(directory: Path) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = defaultdict(dict)
    for path in sorted(directory.glob("*.json")) if directory.is_dir() else []:
        data = json.loads(path.read_text(encoding="utf-8"))
        out[data.get("case_id") or data.get("pair_id") or path.stem][data.get("annotator") or path.stem.rsplit("_", 1)[-1]] = data
    return out


def _decisions(directory: Path) -> dict[str, dict]:
    if not directory.is_dir():
        return {}
    out = {}
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        out[data.get("case_id") or data.get("pair_id") or path.stem] = data
    return out


def _committed(path: Path) -> bool:
    try:
        rel = path.resolve().relative_to(REPOSITORY.resolve()).as_posix()
    except ValueError:
        return False
    listed = subprocess.run(["git", "-C", str(REPOSITORY), "ls-files", "--error-unmatch", rel], capture_output=True)
    dirty = subprocess.run(["git", "-C", str(REPOSITORY), "diff", "--quiet", "HEAD", "--", rel], capture_output=True)
    return listed.returncode == 0 and dirty.returncode == 0


def score(arguments) -> int:
    """Build the references (agreed or adjudicated, then the control), write them to ``--reference`` (labels of the page's
    section statements, no article text) and compare the frozen layers only for a component whose reference is sealed and whose
    reference file is committed unchanged -- the rule of CPD-0052/CPD-0055: sealed references before any comparison.

    ``--control`` (the outcome of ``autonomous-reference-control/1``, per component)::

        {"M2": {"state": "SEALED_AFTER_AUTONOMOUS_CONTROL" | "UNSEALED", "gates": {...},
                "corrections": {"M001": {"Q-AI": {"value": "assisted", "components": []}, "Q-SEC": {"sections": {...}, "missing": []},
                                         "Q-AGENCY": [{"agency": "efe", "role": "credited", "use": "not_stated"}]}},
                "unresolved": {"M007": ["Q-AI"]}},
         "M3": {"state": ..., "gates": {...}, "corrections": {"P004": {"class": "topical_only"}}, "unresolved": ["P009"]}}

    ``--causes`` (the cause of each layer error, given by an adjudicator after scoring)::

        {"M001": {"Q-AI": {"cause": "layer" | "reference" | "ambiguous_page", "error_class": "<short name of the mechanism>"}}}
    """
    out_dir = Path(arguments.out_dir)
    key = json.loads((out_dir / "sealed" / "key.json").read_text(encoding="utf-8"))
    reuse_key = json.loads((out_dir / "sealed" / "reuse_key.json").read_text(encoding="utf-8"))
    control = json.loads(Path(arguments.control).read_text(encoding="utf-8")) if arguments.control else None
    causes = json.loads(Path(arguments.causes).read_text(encoding="utf-8")) if arguments.causes else {}
    m2a, m3a = _answers(out_dir / "answers"), _answers(out_dir / "reuse_answers")
    m2d, m3d = _decisions(out_dir / "decisions"), _decisions(out_dir / "reuse_decisions")
    invalid = {f"{c}_{r}": check_m2(v, [x["id"] for x in key[c]["candidates"]]) for c, roles in m2a.items() if c in key
               for r, v in roles.items() if check_m2(v, [x["id"] for x in key[c]["candidates"]])}
    invalid.update({f"{p}_{r}": check_m3(v) for p, roles in m3a.items() for r, v in roles.items() if check_m3(v)})
    missing = [f"{c}_{r}" for c in sorted(key) for r in "AB" if r not in m2a.get(c, {})]
    missing += [f"{p}_{r}" for p in sorted(reuse_key) for r in "AB" if r not in m3a.get(p, {})]
    result: dict[str, Any] = {"schema": "m2-reuse-qualification-result/v1", "design": "METADATA2_AND_REUSE_DESIGN_2026-12-07.md §3-§5",
                              "cases": len(key), "pairs": len(reuse_key), "answers_missing": missing, "answers_invalid": invalid}
    if missing or invalid:
        result["state"] = "INCOMPLETE_ANSWERS"
        _write(Path(arguments.out), result)
        print(json.dumps({"state": result["state"], "missing": len(missing), "invalid": len(invalid)}))
        return 1
    reference = {"schema": "m2-reuse-reference/v1",
                 "m2": {c: m2_reference_case(m2a[c]["A"], m2a[c]["B"], m2d.get(c)) for c in sorted(key)},
                 "m3": {p: reuse_reference_pair(m3a[p]["A"], m3a[p]["B"], m3d.get(p)) for p in sorted(reuse_key)}}
    states = {"M2": apply_control(reference, control, "M2"), "M3": apply_control(reference, control, "M3")}
    reference["states"] = states
    reference["gates"] = {k: ((control or {}).get(k) or {}).get("gates") for k in ("M2", "M3")}
    reference_path = Path(arguments.reference)
    _write(reference_path, reference)
    committed = _committed(reference_path)
    result["reference"] = {"path": str(reference_path), "states": states, "committed_unchanged": committed,
                           "missing_adjudication": sorted(f"{c}:{q}" for c, v in reference["m2"].items() for q, b in v["basis"].items()
                                                          if b == "missing_adjudication")
                                                   + sorted(p for p, v in reference["m3"].items() if v["basis"] == "missing_adjudication"),
                           "basis": {"M2": dict(Counter(b for v in reference["m2"].values() for b in v["basis"].values())),
                                     "M3": dict(Counter(v["basis"] for v in reference["m3"].values()))}}
    # M2
    m2_ok = states["M2"] == SEALED and committed
    if m2_ok:
        rows = {c: compare_m2_case(v, key[c]) for c, v in reference["m2"].items()}
        result["m2"] = {q: acceptance(rows, q, sealed=True, causes=causes) for q in (*QUESTIONS, "Q-SEC-address")}
        result["m2"]["Q-SEC-address"]["reading"] = "the URL path is an address, evaluated apart as inferred (design §1); not a component"
        result["m2_rows"] = rows
        sec = result["m2"]["Q-SEC"]["verdict"]
        result["mapped_layers_section_map_2"] = ("may become non-provisional: section candidates and relevance pass"
                                                 if sec == "USABLE_AS_SELECTION_BASIS" else "stay provisional (Q-SEC: " + sec + ")")
    else:
        result["m2"] = {"comparison": "REFUSED", "why": f"reference state {states['M2']}, committed unchanged: {committed}",
                        **{q: {"verdict": "NOT_SEALED" if states["M2"] != SEALED else "REFERENCE_NOT_COMMITTED"} for q in QUESTIONS}}
        result["mapped_layers_section_map_2"] = "stay provisional"
    # M3
    if states["M3"] == SEALED and committed:
        pairs = {p: {"class_drawn": reuse_key[p]["class_drawn"], "machine": reuse_key[p]["machine"], "reference": v["class"],
                     "same_text": v["same_text"], "unresolved": bool(v.get("unresolved"))} for p, v in reference["m3"].items()}
        result["m3"] = {"pairs": pairs, "by_class": reuse_precision(pairs), "recall": "not claimed (design §5)"}
    else:
        result["m3"] = {"comparison": "REFUSED", "why": f"reference state {states['M3']}, committed unchanged: {committed}"}
    if arguments.declared:
        declared = json.loads(Path(arguments.declared).read_text(encoding="utf-8"))
        result["declared_check"] = {"summary": str(arguments.declared), "differences": declared["differences"],
                                    "by_cause": declared["by_cause"], "to_examine": len(declared["to_examine"]),
                                    "verdict": "every difference put down to a cause" if not declared["to_examine"]
                                    else "differences left to examine (design §2: every difference is examined)"}
    result["state"] = "SCORED" if m2_ok or result["m3"].get("comparison") != "REFUSED" else "REFERENCE_WRITTEN_COMPARISON_REFUSED"
    _write(Path(arguments.out), result)
    print(json.dumps({"state": result["state"], "reference": result["reference"]["states"],
                      "m2": {q: result["m2"][q]["verdict"] for q in QUESTIONS},
                      "m3": {c: v.get("verdict") for c, v in (result["m3"].get("by_class") or {}).items()}}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("m2-draw", "reuse-draw"):
        p = sub.add_parser(name)
        p.add_argument("--runtime", type=Path, required=True)
        p.add_argument("--out-dir", type=Path, required=True)
    p = sub.add_parser("m2-declared")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--summary", type=Path, required=True)
    p = sub.add_parser("score")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--control", type=Path, default=None)
    p.add_argument("--causes", type=Path, default=None)
    p.add_argument("--declared", type=Path, default=None)
    arguments = parser.parse_args(argv)
    return {"m2-draw": m2_draw, "m2-declared": m2_declared, "reuse-draw": reuse_draw, "score": score}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
