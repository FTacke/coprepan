"""The scientific processing path on stored development pages (CPD-0048, CPD-0049): extraction ``article_html/0.4.2`` →
CORE (``content-quality/4`` and ``/5``) → typed stock ``text-types/2`` → ``text-normalization/1`` → NLP (CO.RA.PAN's instrument)
→ a typed, normalised ``crosscorpus-analysis/v1`` bundle, validated. Offline: it reads preserved packs and writes only into
the layer store and the output directory it is given.

    python scripts/scientific_pipeline.py sample --runtime <workspace> --per-outlet 2 --seed 20261204 --out <sample.json>
    python scripts/scientific_pipeline.py run --runtime <workspace> --sample <sample.json> --store <layer store dir>
                                              --out <report.json> [--threads 6] [--bundle <bundle dir>]
    python scripts/scientific_pipeline.py determinism --runtime <workspace> --sample <sample.json> --n 10 --threads 2 --out <json>

Only the development population is read (``docs/intake/validation/development_population_2026-11-16.json``): the holdout runs
and the protected reserve are never opened. An intake that started after the holdout's protection start (CPD-0046) is read only
when a sample file names its run ids in ``allow_runs`` with a ``not_a_holdout_declaration`` (who, when) -- a run the holdout
register lists by id is never read. No text of a page is written into the report; the layer store and the bundle
(outside the repository) hold the derived texts.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import analysis_contract as AC  # noqa: E402
from coprepan import analysis_export, content_quality as Q, core_pipeline, extraction as E, identity, layer_store  # noqa: E402
from coprepan import nlp_annotation as NLP, pack, registry, reservations, source_monitor, text_types  # noqa: E402
from coprepan import canary_driver as D  # noqa: E402
from coprepan.canonical import record_json, sha256_bytes  # noqa: E402
from coprepan.extraction_body import ARTICLE_4_2  # noqa: E402
from coprepan.validation_holdout import holdout_runs  # noqa: E402

DEVELOPMENT = REPOSITORY / "docs" / "intake" / "validation" / "development_population_2026-11-16.json"
REGISTRY = REPOSITORY / "config" / "outlet_registry.json"


def development_ids() -> set[str]:
    data = json.loads(DEVELOPMENT.read_text(encoding="utf-8"))
    if data.get("schema") != "coprepan-development-population/v1" or len(data["fetch_ids"]) != data["pages"]:
        raise SystemExit(f"{DEVELOPMENT.name}: not the development population it says it is")
    return set(data["fetch_ids"])


def readable(run_id: str, excluded, allow_runs: frozenset[str] = frozenset()) -> bool:
    """A run this tool may read. Never a run the holdout register lists by id. A run that the register protects only by its
    start time (every run after ``protected_from``, CPD-0046) is read only when named in ``allow_runs`` -- an intake whose owner
    has declared, before any read, that no part of it is a holdout (the canary handover of 2026-12-04)."""
    if frozenset.__contains__(excluded, run_id):
        return False
    return run_id not in excluded or run_id in allow_runs


def pages(workspace: core_pipeline.Workspace, wanted: set[str], allow_runs: frozenset[str] = frozenset()):
    """``(fetch record, pack path, entry)`` of the wanted fetches -- never one of a holdout run, never a document an open
    reservation holds (CPD-0058)."""
    excluded = holdout_runs()
    register = reservations.load()
    records = {r["fetch_id"]: r for r in D.fetch_records(workspace)
               if r["fetch_id"] in wanted and readable(r["run_id"], excluded, allow_runs) and not reservations.reserved(r, register)}
    for path in sorted(workspace.packs.glob("*.warc.gz*")):
        if path.name.endswith((".pack.json", ".index.jsonl")) or ".torn-" in path.name:
            continue
        try:
            entries = pack.scan(path, path.name.split(".")[0])
        except (pack.PackError, OSError):
            continue
        for entry in entries:
            if entry.fetch_id in records and entry.body_sha256 is not None:
                yield records[entry.fetch_id], path, entry


def extract(path: Path, entry) -> tuple[dict, bytes, str]:
    stored = pack.read_fetch_record(path, entry)
    body = pack.read_body(path, entry)
    extracted = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored))
    try:
        html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                            E.declared_charset_of(stored["response"]["headers"]))
    except E.ContentDecodingError:
        html = None
    return extracted.record, extracted.payload, html


def cmd_sample(arguments) -> int:
    workspace = core_pipeline.Workspace(arguments.runtime)
    wanted = development_ids()
    records = [r for r in D.fetch_records(workspace) if r["fetch_id"] in wanted and r["fetch_kind"] == "item"
               and r["outcome"] == "FETCHED" and 200 <= int(r["response"]["status"]) < 300]
    by_outlet = defaultdict(list)
    for record in sorted(records, key=lambda r: r["fetch_id"]):
        by_outlet[record["outlet_id"]].append(record["fetch_id"])
    rng = random.Random(arguments.seed)
    chosen = []
    for outlet in sorted(by_outlet):
        ids = list(by_outlet[outlet])
        rng.shuffle(ids)
        chosen += [{"fetch_id": fid, "outlet_id": outlet, "country_id": outlet[:2]} for fid in ids[:arguments.per_outlet]]
    out = {"schema": "coprepan-scientific-pipeline-sample/v1", "population": str(DEVELOPMENT.relative_to(REPOSITORY).as_posix()),
           "seed": arguments.seed, "per_outlet": arguments.per_outlet, "outlets": len(by_outlet),
           "countries": len({c["country_id"] for c in chosen}), "documents": len(chosen), "items": chosen}
    Path(arguments.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in out.items() if k != "items"}))
    return 0


def _release_record(annotator_contract: dict) -> dict:
    not_pinned = {"state": AC.NOT_AVAILABLE, "id": None, "sha256": None}
    return {"release_id": "coprepan-0000.9", "release_kind": "fixture", "fixture": True, "created_at": "2026-12-04T00:00:00.000000Z",
            "annotator_contract": annotator_contract, "selection_policy": dict(not_pinned), "coverage_reference": dict(not_pinned)}


def cmd_run(arguments) -> int:
    workspace = core_pipeline.Workspace(arguments.runtime)
    sample = json.loads(Path(arguments.sample).read_text(encoding="utf-8"))
    wanted = {item["fetch_id"] for item in sample["items"]}
    # an intake after the holdout's protection start is read only by explicit allow-list with its owner's declaration
    allow = frozenset(sample.get("allow_runs", []))
    if allow and not (sample.get("not_a_holdout_declaration") or "").strip():
        raise SystemExit("allow_runs needs not_a_holdout_declaration: who declared, when, that no part of these runs is a holdout")
    store_root = Path(arguments.store)
    store_root.mkdir(parents=True, exist_ok=True)
    store = layer_store.LayerStore(store_root)
    holds = source_monitor.holds(REPOSITORY)
    load_started = time.perf_counter()
    annotator = NLP.Annotator(threads=arguments.threads)
    load_seconds = time.perf_counter() - load_started
    reg = registry.load_registry(REGISTRY)
    rows, documents, morph, failures = [], [], set(), []
    started = time.perf_counter()
    for record, path, entry in pages(workspace, wanted, allow):
        t0 = time.perf_counter()
        extraction_record, payload, html = extract(path, entry)
        t_extract = time.perf_counter() - t0
        row = {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "outcome": extraction_record["outcome"],
               "extract_seconds": round(t_extract, 3)}
        if extraction_record["outcome"] != E.OUTCOME_EXTRACTED:
            rows.append(row)
            continue
        f = Q.features(extraction_record, http_status=record["response"]["status"], html=html)
        url = record["request"]["requested_url"]
        row["core_4"] = Q.assess(f, url=url, ruleset=Q.RULESET_4)["decision"]
        if hasattr(Q, "RULESET_5"):
            access = Q.access_features(html) if html is not None else None
            row["core_5"] = Q.assess(f, url=url, ruleset=Q.RULESET_5, access=access)["decision"]
        held = source_monitor.is_held(record["outlet_id"], record["fetch_started_at"], holds)
        row["scientific_hold"] = held.get("hold_id") if held else None
        try:
            annotation, fingerprint, reused, seconds = NLP.annotate_stored(
                store, extraction_payload=payload, annotator=annotator, provenance={"tool": "scripts/scientific_pipeline.py run"})
        except NLP.AnnotationError as error:
            failures.append({"fetch_id": record["fetch_id"], "error": str(error)})
            row["nlp"] = "FAILED"
            rows.append(row)
            continue
        letter = text_types.units(extraction_record)
        row.update({"nlp": "REUSED" if reused else "ANNOTATED", "annotation_seconds": round(seconds, 3), "fingerprint": fingerprint,
                    "units": len(annotation["units"]), "sentences": annotation["sentences"], "tokens": annotation["tokens"],
                    "parser_words": annotation["parser_words_by_text_type"],
                    "letter_words": {name: sum(u["words"] for u in letter["units"] if u["text_type"] == name) for name in text_types.TEXT_TYPES},
                    "normalization": dict(sum((Counter(u["normalization"]["counts"]) for u in annotation["units"]), Counter())),
                    "replacement_characters": sum(u["normalization"]["replacement_characters"] for u in annotation["units"])})
        for unit in annotation["units"]:
            for sentence in unit["sentences"]:
                for token in sentence:
                    morph.update(token["morph"])
        outlet = reg.resolve(record["outlet_id"])
        key = identity.canonical_url_key(reg.url_rules(record["outlet_id"]), requested_url=url,
                                         final_url=record["response"].get("final_url")).key
        document = identity.document_id(record["outlet_id"], key)
        sentences, texts = NLP.export_annotation(annotation)
        documents.append({"outlet_id": outlet["outlet_id"], "document_id": document, "record": extraction_record,
                          "document_version_id": identity.document_version_id(document, extraction_record["extracted_text_sha256"]),
                          "annotation": sentences, "unit_texts": texts, "normalized": True})
        rows.append(row)
    wall = time.perf_counter() - started

    bundle_result = {"state": "NOT_BUILT"}
    if documents:
        contract = {"annotator_id": NLP.ANNOTATOR_VERSION,
                    "pins": {"spacy": NLP.SPACY_VERSION, "model": NLP.PARSER_MODEL, "model_version": NLP.PARSER_MODEL_VERSION},
                    "chain_version": f"{NLP.VERSION}:{NLP.instrument_sha256()[:16]}",
                    "sentence_boundary_policy": NLP.SENTENCE_BOUNDARY_POLICY, "morph_features": sorted(morph), "masked_event_types": []}
        outlets = [reg.resolve(o) for o in sorted({d["outlet_id"] for d in documents})]
        seen, unique = set(), []
        for d in documents:          # one version per document in a bundle
            if d["document_id"] not in seen:
                seen.add(d["document_id"])
                unique.append(d)
        try:
            bundle = analysis_export.export_bundle(release=_release_record(contract), outlets=outlets, documents=unique, typed=True)
            problems = AC.validate(bundle)
            tables = bundle["tables"]
            totals = Counter()
            for doc in tables["documents"]:
                totals.update(doc["text_type_tokens"])
            bundle_result = {"state": "VALID" if not problems else "INVALID", "problems": problems[:20],
                             "manifest_sha256": bundle["release"]["manifest_sha256"],
                             "rows": {name: len(rows_) for name, rows_ in tables.items()},
                             "text_type_tokens": dict(totals),
                             "tokens_counted": sum(doc["tokens_counted"] for doc in tables["documents"]),
                             "default_equals_body": all(doc["tokens_counted"] == doc["text_type_tokens"]["body"] for doc in tables["documents"])}
            if arguments.bundle:
                AC.write_bundle(bundle, Path(arguments.bundle))
                bundle_result["written"] = True
        except analysis_export.ExportRefused as error:
            bundle_result = {"state": "REFUSED", "reason": str(error)}

    annotated = [r for r in rows if r.get("nlp") == "ANNOTATED"]
    tokens = sum(r["tokens"] for r in annotated)
    seconds = sum(r["annotation_seconds"] for r in annotated)
    by_type_parser = Counter()
    by_type_letter = Counter()
    for r in rows:
        if "parser_words" in r:
            by_type_parser.update(r["parser_words"])
            by_type_letter.update(r["letter_words"])
    report = {"schema": "coprepan-scientific-pipeline-run/v1", "sample": sample.get("population"), "sample_seed": sample.get("seed"),
              "documents_in_sample": len(wanted), "documents_read": len(rows), "instrument": NLP.instrument_identity(),
              "instrument_sha256": NLP.instrument_sha256(), "threads": arguments.threads, "model_load_seconds": round(load_seconds, 1),
              "wall_seconds": round(wall, 1), "annotated": len(annotated), "reused": sum(1 for r in rows if r.get("nlp") == "REUSED"),
              "nlp_failures": failures, "tokens_annotated": tokens, "annotation_seconds": round(seconds, 1),
              "tokens_per_second": round(tokens / seconds, 1) if seconds else None,
              "seconds_per_document": round(seconds / len(annotated), 2) if annotated else None,
              "outcomes": dict(Counter(r["outcome"] for r in rows)),
              "core_4": dict(Counter(r.get("core_4") for r in rows if "core_4" in r)),
              "core_5": dict(Counter(r.get("core_5") for r in rows if "core_5" in r)),
              "parser_words_by_text_type": dict(by_type_parser), "letter_words_by_text_type": dict(by_type_letter),
              "normalization": dict(sum((Counter(r.get("normalization", {})) for r in rows), Counter())),
              "replacement_characters": sum(r.get("replacement_characters", 0) for r in rows),
              "bundle": bundle_result, "documents": rows}
    Path(arguments.out).write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in report.items() if k not in ("documents", "instrument")}, ensure_ascii=False, indent=1))
    return 0 if bundle_result.get("state") in ("VALID", "NOT_BUILT") and not failures else 1


def cmd_determinism(arguments) -> int:
    """The same units annotated again with another thread count, in another process: identical sentences and tokens?"""
    workspace = core_pipeline.Workspace(arguments.runtime)
    sample = json.loads(Path(arguments.sample).read_text(encoding="utf-8"))
    wanted = {item["fetch_id"] for item in sample["items"][:arguments.n]}
    annotator = NLP.Annotator(threads=arguments.threads)
    store = layer_store.LayerStore(Path(arguments.store))
    compared, differing = 0, []
    for record, path, entry in pages(workspace, wanted):
        extraction_record, payload, _ = extract(path, entry)
        if extraction_record["outcome"] != E.OUTCOME_EXTRACTED:
            continue
        held = store.get(NLP.STAGE, NLP.fingerprint(sha256_bytes(payload)))
        if held is None:
            continue
        stored = json.loads(store.read(NLP.STAGE, NLP.fingerprint(sha256_bytes(payload))).decode("utf-8"))
        again = NLP.annotate_record(extraction_record, annotator)["payload"]
        compared += 1
        if record_json(again) != record_json(stored):
            differing.append(record["fetch_id"])
    out = {"compared": compared, "identical": compared - len(differing), "differing": differing, "threads": arguments.threads}
    Path(arguments.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out))
    return 0 if not differing else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("sample")
    c.add_argument("--runtime", type=Path, required=True)
    c.add_argument("--per-outlet", type=int, default=2)
    c.add_argument("--seed", type=int, default=20261204)
    c.add_argument("--out", type=Path, required=True)
    c = commands.add_parser("run")
    c.add_argument("--runtime", type=Path, required=True)
    c.add_argument("--sample", type=Path, required=True)
    c.add_argument("--store", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--threads", type=int, default=6)
    c.add_argument("--bundle", type=Path, default=None)
    c = commands.add_parser("determinism")
    c.add_argument("--runtime", type=Path, required=True)
    c.add_argument("--sample", type=Path, required=True)
    c.add_argument("--store", type=Path, required=True)
    c.add_argument("--n", type=int, default=10)
    c.add_argument("--threads", type=int, default=2)
    c.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"sample": cmd_sample, "run": cmd_run, "determinism": cmd_determinism}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
