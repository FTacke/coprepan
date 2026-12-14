"""Archive packages of a frozen state (contract section 10; CO.RA.PAN handover 4, points 7 and 8) -- BagIt 1.0 + RO-Crate 1.1.

A package is **physically minimised**: it holds the rows of the documents cleared for it and nothing else.

* A segment whose parts are all bound by the state and all belong to cleared documents is copied byte for byte (same id).
* Any other segment holding bound parts of cleared documents is rewritten with those parts only; every part's rows are compared
  with the original before the package is sealed (``PACKAGE_PROOF.json``). A manifest filter alone is never used.
* ``corpus_scoped`` tables (proposed extension) are left out unless ``include_corpus_scoped`` is set: their rows speak about
  documents that are not members.

``data/`` is itself a conforming store (``STORE.json``, ``objects/``, ``segments/``, ``TYPES.json``, ``releases/<state>/``) holding
one state with the same id, the same part ids and the cleared documents as members, plus ``CORPUS_SPEC.json``, ``views.sql``
(root placeholder ``${PACKAGE}``), the source state's manifest (``SOURCE_CSD_RELEASE.json``), the source registry prefix up to the
state's recorded head (``SOURCE_REGISTRY.jsonl``), the contract text and vectors of its revision, and ``ro-crate-metadata.json``.

Which documents are cleared for which package (licence, takedown) is not decided here: the caller passes the set; ``None`` is
refused for any package marked ``external``.
"""

from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path
from typing import Any, Iterable

from . import release as R
from .identity import sha256_file
from .spec import CorpusSpec
from .store import Store, StoreError, utc_now
from .views import view_sql

BAGIT_VERSION = "1.0"


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def package(store: Store, spec: CorpusSpec, state_id: str, out: Path, *, cleared: Iterable[str] | None, external: bool,
            contract_dir: Path, include_corpus_scoped: bool = False, title: str | None = None) -> dict[str, Any]:
    import pyarrow as pa
    import pyarrow.parquet as pq

    started = time.perf_counter()
    out = Path(out)
    if out.exists():
        raise StoreError(f"{out} exists; a package is written once")
    if external and cleared is None:
        raise StoreError("an external package needs the explicit set of documents cleared for it")
    man = R.manifest(store, state_id)
    documents, cluster_of, binding, groups = R.binding_of(store, state_id)
    allowed = set(documents) if cleared is None else set(cleared) & set(documents)
    members = [d for d in documents if d in allowed]
    kinds = {t.name: t.kind for t in spec.tables}
    keep = {k: pid for k, pid in binding.items()
            if (kinds[k[0]] == "corpus_scoped" and include_corpus_scoped) or (kinds[k[0]] != "corpus_scoped" and k[2] in allowed)}
    keep_groups = {t: g for t, g in groups.items() if include_corpus_scoped}
    data = out / "data"
    target = Store(data, create=True)
    target.register_types({t: dict(c) for t, c in store.types().items()}, source=f"package of {state_id}")
    by_seg: dict[str, set[str]] = {}
    for pid in keep.values():
        seg, _a, _b = store.current_location(pid)
        by_seg.setdefault(seg, set()).add(pid)
    proof = {"copied": [], "rewritten": []}
    bytes_read = 0
    for seg, pids in sorted(by_seg.items()):
        header = store.segments()[seg]
        parts = store.catalogue_parts(seg)
        if len(pids) == len(parts):
            tmp = target.tmp_dir() / f"{seg}.parquet"
            shutil.copyfile(store.object_path(seg), tmp)
            bytes_read += header["bytes"]
            new = target.add_segment(tmp, table=header["table"], layer=header["layer"], columns=header["columns"],
                                     parts=[{k: p[k] for k in ("part_id", "document_id", "content_digest", "rows", "anchor", "binds",
                                                               "cluster")} for p in parts],
                                     intake=f"package:{state_id}", cluster=header["cluster"], row_groups=header.get("row_groups"))
            if new["segment"] != seg:
                raise StoreError(f"{seg}: the copy has another id")
            proof["copied"].append(seg)
            continue
        src = pq.read_table(store.object_path(seg))
        bytes_read += header["bytes"]
        chosen = [p for p in parts if p["part_id"] in pids]
        slices = [src.slice(p["row_start"], p["rows"]) for p in chosen]
        table = pa.concat_tables(slices) if slices else src.slice(0, 0)
        tmp = target.tmp_dir() / f"rewrite-{seg}.parquet"
        ints = [f.name for f in table.schema if str(f.type) in ("int64", "int32")]
        pq.write_table(table, tmp, compression="zstd", compression_level=9, use_dictionary=[f.name for f in table.schema if f.name not in ints],
                       column_encoding={c: "DELTA_BINARY_PACKED" for c in ints}, row_group_size=max(len(table), 1))
        check = pq.read_table(tmp)
        offset = 0
        for p, original in zip(chosen, slices):
            if not check.slice(offset, p["rows"]).equals(original):
                raise StoreError(f"package: part {p['part_id']} differs after rewriting")
            offset += p["rows"]
        new = target.add_segment(tmp, table=header["table"], layer=header["layer"], columns=header["columns"],
                                 parts=[{k: p[k] for k in ("part_id", "document_id", "content_digest", "rows", "anchor", "binds",
                                                           "cluster")} for p in chosen],
                                 intake=f"package:{state_id}", cluster=header["cluster"], compacted_from=[seg])
        proof["rewritten"].append({"from": seg, "to": new["segment"], "parts": len(chosen), "of": len(parts), "rows_equal": True})
    frozen = R.freeze(target, spec, state_id=state_id, kind=man["freeze_kind"], documents=members,
                      cluster_of={d: cluster_of[d] for d in members}, binding=keep, groups=keep_groups,
                      previous=None, provenance={"package_of": {"state": state_id, "manifest_sha256": sha256_file(
                          store.release_dir(state_id) / "CSD_RELEASE.json"), "store_format": man["format"]},
                          "external": external, "cleared_documents": len(members), "source_documents": len(documents)},
                      readings=man.get("readings"), decision=man.get("decision"))
    shutil.copyfile(store.release_dir(state_id) / "CSD_RELEASE.json", data / "SOURCE_CSD_RELEASE.json")
    head = man["registry_head"]
    reg_src = store.root / "REGISTRY.jsonl"
    if head["epoch"] == 0 and reg_src.exists():
        with open(reg_src, "rb") as src, open(data / "SOURCE_REGISTRY.jsonl", "wb") as dst:
            for i, line in enumerate(src, 1):
                if i > head["lines"]:
                    break
                dst.write(line)
    _write_text(data / "CORPUS_SPEC.json", json.dumps(spec.to_json(), ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    _write_text(data / "views.sql", ";\n".join(view_sql(target, state_id, root_placeholder="${PACKAGE}")) + ";\n")
    for name in ("CONTRACT.md", "conformance/VECTORS.json"):
        dest = data / "contract" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(contract_dir / name, dest)
    _write_text(data / "PACKAGE_PROOF.json", json.dumps(proof, indent=1, sort_keys=True) + "\n")
    for p in (data / ".tmp",):
        if p.exists() and not any(p.iterdir()):
            p.rmdir()
    files = sorted(p for p in data.rglob("*") if p.is_file())
    crate = {"@context": "https://w3id.org/ro/crate/1.1/context", "@graph": [
        {"@id": "ro-crate-metadata.json", "@type": "CreativeWork", "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"},
         "about": {"@id": "./"}},
        {"@id": "./", "@type": "Dataset", "name": title or f"{spec.corpus} scientific dataset state {state_id}",
         "identifier": state_id, "datePublished": utc_now()[:10],
         "description": f"{frozen['freeze_kind']} of {spec.corpus}: {len(members)} documents, crosscorpus-scientific-dataset/v1 "
                        f"revision {frozen['contract_revision']}. Not a release unless freeze_kind is release.",
         "conformsTo": {"@id": "crosscorpus-scientific-dataset/v1"},
         "hasPart": [{"@id": p.relative_to(data).as_posix()} for p in files]},
        *[{"@id": p.relative_to(data).as_posix(), "@type": "File", "contentSize": str(p.stat().st_size),
           "sha256": sha256_file(p)} for p in files]]}
    _write_text(data / "ro-crate-metadata.json", json.dumps(crate, indent=1, sort_keys=True) + "\n")
    files = sorted(p for p in data.rglob("*") if p.is_file())
    manifest_lines = [f"{sha256_file(p)}  {p.relative_to(out).as_posix()}" for p in files]
    _write_text(out / "manifest-sha256.txt", "\n".join(manifest_lines) + "\n")
    _write_text(out / "bagit.txt", f"BagIt-Version: {BAGIT_VERSION}\nTag-File-Character-Encoding: UTF-8\n")
    oxum = f"{sum(p.stat().st_size for p in files)}.{len(files)}"
    _write_text(out / "bag-info.txt", f"Bagging-Date: {utc_now()[:10]}\nExternal-Identifier: {state_id}\nPayload-Oxum: {oxum}\n"
                                      f"Bag-Software-Agent: coprepan-csd archive/1\n"
                                      f"Internal-Sender-Description: {'external' if external else 'internal'} package of {spec.corpus} "
                                      f"{frozen['freeze_kind']} {state_id}\n")
    tags = [out / "bagit.txt", out / "bag-info.txt", out / "manifest-sha256.txt"]
    _write_text(out / "tagmanifest-sha256.txt", "\n".join(f"{sha256_file(p)}  {p.name}" for p in tags) + "\n")
    return {"package": str(out), "documents": len(members), "segments_copied": len(proof["copied"]),
            "segments_rewritten": len(proof["rewritten"]), "files": len(files), "payload_bytes": int(oxum.split(".")[0]),
            "bytes_read": bytes_read, "seconds": round(time.perf_counter() - started, 3)}


def verify_package(out: Path, *, forbidden: Iterable[str] = ()) -> dict[str, Any]:
    """Re-hash every file, check Payload-Oxum and the tag manifest, the package store's registry, and -- physically -- that no
    forbidden document id occurs in any segment's ``document_id`` column."""
    import pyarrow.parquet as pq

    out = Path(out)
    problems = []
    for name in ("manifest-sha256.txt", "tagmanifest-sha256.txt"):
        for line in (out / name).read_text(encoding="utf-8").splitlines():
            sha, rel = line.split("  ", 1)
            if not (out / rel).is_file() or sha256_file(out / rel) != sha:
                problems.append(f"{name}: {rel} does not match")
    listed = {l.split("  ", 1)[1] for l in (out / "manifest-sha256.txt").read_text(encoding="utf-8").splitlines()}
    actual = {p.relative_to(out).as_posix() for p in (out / "data").rglob("*") if p.is_file()}
    if listed != actual:
        problems.append(f"payload files and manifest differ: {sorted(listed ^ actual)[:5]}")
    info = dict(l.split(": ", 1) for l in (out / "bag-info.txt").read_text(encoding="utf-8").splitlines())
    size, count = info["Payload-Oxum"].split(".")
    if int(size) != sum((out / p).stat().st_size for p in actual) or int(count) != len(actual):
        problems.append("Payload-Oxum does not match")
    store = Store(out / "data")
    problems += store.check_registry()
    bad = set(forbidden)
    found = 0
    for seg in store.segments():
        ids = set(pq.read_table(store.object_path(seg), columns=["document_id"]).column("document_id").to_pylist())
        found += len(ids & bad)
    if found:
        problems.append(f"{found} forbidden document id(s) physically present")
    return {"ok": not problems, "problems": problems[:20], "files": len(actual)}


__all__ = ["package", "verify_package"]
