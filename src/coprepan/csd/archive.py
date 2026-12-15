"""Archive packages of a frozen state (contract section 10; CO.RA.PAN handover 4, points 7 and 8) -- BagIt 1.0 + RO-Crate 1.1.

A package is **physically minimised**: it holds the rows of the documents cleared for it and nothing else.

* A segment whose parts are all bound by the state and all belong to cleared documents is copied byte for byte (same id).
* Any other segment holding bound parts of cleared documents is rewritten with those parts only; every part's rows are compared
  with the original before the package is sealed (``PACKAGE_PROOF.json``). A manifest filter alone is never used.
* ``corpus_scoped`` tables (proposed extension) are left out unless ``include_corpus_scoped`` is set: their rows speak about
  documents that are not members.

``data/`` is itself a conforming store (``STORE.json``, ``objects/``, ``segments/``, ``TYPES.json``, ``REGISTRY.jsonl``,
``releases/<state>/``) holding one state with the same id, the same part ids and the cleared documents as members. Its manifest
records ``package_derivation`` (section 9.3: ``MINIMISED``, the SHA-256 of the source release's manifest, the segment map); a
reader pins the package by ``package_derivation.from_release_manifest_sha256``. Beside it: ``CORPUS_SPEC.json``, ``views.sql``
(root placeholder ``${PACKAGE}``), ``contract/CONTRACT.md`` and ``contract/VECTORS.json`` of the revision, ``ro-crate-metadata.json``,
and under ``provenance/`` the source release's own manifest and binding files and the source registry prefix up to the release's
head (``provenance/registry/epoch-<k>.jsonl``, verified when the package is built). ``data/REGISTRY.jsonl`` is the package
store's own chain, which ends with the packaged state's ``RELEASE`` event.

A package is refused when the source state does not pass :func:`release.check_release`, or when the specification passed is not
the one the state names (``corpus_spec.sha256``).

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
from .identity import canonical, registry_head_problems, sha256_bytes, sha256_file
from .spec import CorpusSpec
from .store import Store, StoreError, utc_now
from .views import view_sql

BAGIT_VERSION = "1.0"


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def epoch_files(directory: Path) -> tuple[list[Path], list[str]]:
    """Section 10 (text 3.3): ``epoch-<kkkk>.jsonl``, ordered by the parsed ``k``, never by name; the unpadded names of packages
    built before 3.3 are accepted. Returns the files in epoch order and the problems (a gap, a duplicate, an unreadable name)."""
    by_k: dict[int, list[Path]] = {}
    problems = []
    for p in directory.glob("epoch-*.jsonl") if directory.is_dir() else ():
        k = p.name[len("epoch-"):-len(".jsonl")]
        if not k.isdigit():
            problems.append(f"{p.name}: not an epoch number")
            continue
        by_k.setdefault(int(k), []).append(p)
    problems += [f"epoch {k} given twice ({', '.join(sorted(x.name for x in v))})" for k, v in sorted(by_k.items()) if len(v) > 1]
    if by_k and sorted(by_k) != list(range(max(by_k) + 1)):
        problems.append(f"epochs are not 0..{max(by_k)} without a gap")
    return [v[0] for _k, v in sorted(by_k.items())], problems


def package(store: Store, spec: CorpusSpec, state_id: str, out: Path, *, cleared: Iterable[str] | None, external: bool,
            contract_dir: Path, include_corpus_scoped: bool = False, title: str | None = None,
            selection_decision: str | None = None) -> dict[str, Any]:
    """``selection_decision``: the recorded decision that chose a SUBSET's members and tables (section 10, revision 3.2);
    required whenever the package keeps fewer members than the release or leaves a bound table out."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    started = time.perf_counter()
    out = Path(out)
    if out.exists():
        raise StoreError(f"{out} exists; a package is written once")
    if external and cleared is None:
        raise StoreError("an external package needs the explicit set of documents cleared for it")
    problems = R.check_release(store, state_id, spec_sha256=spec.sha256())
    if problems:
        raise StoreError("package refused: " + "; ".join(problems[:5]))
    man = R.manifest(store, state_id)
    if external and man["freeze_kind"] != "release":
        # section 6.5 (text 3.3): a working state is never handed to a consumer; only an internal package of it is allowed
        raise StoreError(f"{state_id} is a {man['freeze_kind']}, not a release: no external package")
    source_manifest_sha = sha256_file(store.release_dir(state_id) / "CSD_RELEASE.json")
    documents, cluster_of, binding, groups = R.binding_of(store, state_id)
    allowed = set(documents) if cleared is None else set(cleared) & set(documents)
    members = [d for d in documents if d in allowed]
    kinds = {t.name: t.kind for t in spec.tables}
    keep = {k: pid for k, pid in binding.items()
            if (kinds[k[0]] == "corpus_scoped" and include_corpus_scoped) or (kinds[k[0]] != "corpus_scoped" and k[2] in allowed)}
    keep_groups = {t: g for t, g in groups.items() if include_corpus_scoped}
    # section 10 (revision 3.2): fewer members or a bound table left out make a SUBSET -- another dataset than the release
    tables_left_out = sorted(set(man["tables"]) - {k[0] for k in keep})
    subset = len(members) != len(documents) or bool(tables_left_out)
    if subset and not (selection_decision and str(selection_decision).strip()):
        raise StoreError(f"a SUBSET package ({len(members)} of {len(documents)} members; tables left out: {tables_left_out}) "
                         "needs the recorded decision that chose its selection")
    data = out / "data"
    # copy state (COPY_ID, EVIDENCE.jsonl) is never payload (section 10, revision 3.2): the writer's lies outside the bag
    target = Store(data, create=True, copy_state=out.parent / f".{out.name}.packaging-copy-state")
    target.register_types({t: dict(c) for t, c in man["types"].items()}, source=f"package of {state_id}")   # the bound types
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
                                 intake=f"package:{state_id}", cluster=header["cluster"], derived_from=seg)
        proof["rewritten"].append({"from": seg, "to": new["segment"], "parts": len(chosen), "of": len(parts), "rows_equal": True})
    segment_map = {**{s: s for s in proof["copied"]}, **{r["from"]: r["to"] for r in proof["rewritten"]}}
    # section 10 (revision 3.2): the package's manifest is derived -- its own binding and registry head, package_derivation,
    # and otherwise the release's fields. PACKAGED: the release's content, every segment copied; MINIMISED: the release's
    # content, some segments rewritten (where rows lie changes, never which rows); SUBSET: a selection (see above).
    kind = "SUBSET" if subset else "MINIMISED" if proof["rewritten"] else "PACKAGED"
    selection = ({"selection": {"members_kept": len(members), "members_of_release": len(documents),
                                "tables_left_out": tables_left_out, "decision": selection_decision}} if subset else {})
    frozen = R.freeze(target, spec, state_id=state_id, kind=man["freeze_kind"], documents=members,
                      cluster_of={d: cluster_of[d] for d in members}, binding=keep, groups=keep_groups,
                      previous=man.get("previous_release"), provenance=man.get("provenance"),
                      readings=man.get("readings"), decision=man.get("decision"),
                      package_derivation={"kind": kind, **selection,
                                          "from_release_manifest_sha256": source_manifest_sha,
                                          "source_registry_head": man["registry_head"],
                                          "from_release_id": state_id, "segment_map": segment_map,
                                          "rewritten": len(proof["rewritten"]), "copied": len(proof["copied"]),
                                          "external": external, "cleared_documents": len(members),
                                          "source_documents": len(documents)})
    if kind != "SUBSET":                    # the release's whole content: its digests, checked here and by the verifier
        for field in ("membership_sha256", "types_sha256", "corpus_spec"):
            if frozen[field] != man[field]:
                raise StoreError(f"package: {kind} must carry the release's {field}; it does not")
    prov = data / "provenance"
    prov.mkdir(parents=True, exist_ok=True)
    for name in ["CSD_RELEASE.json", *R.binding_entries(man)[0], "CORPUS_SPEC.json", "TYPES.json"]:
        src = store.release_dir(state_id) / name
        if src.exists():
            shutil.copyfile(src, prov / name)
    for k, lines in enumerate(store.registry_prefix(man["registry_head"])):      # verified prefix (section 6.4)
        dest = prov / "registry" / f"epoch-{k:04d}.jsonl"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"".join(line + b"\n" for line in lines))
    _write_text(data / "CORPUS_SPEC.json", json.dumps(spec.to_json(), ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    _write_text(data / "views.sql", ";\n".join(view_sql(target, state_id, root_placeholder="${PACKAGE}",
                                                    allow_working_state=man["freeze_kind"] != "release")) + ";\n")
    for name, dest_name in (("CONTRACT.md", "CONTRACT.md"), ("conformance/VECTORS.json", "VECTORS.json")):
        dest = data / "contract" / dest_name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(contract_dir / name, dest)
    _write_text(data / "PACKAGE_PROOF.json", json.dumps(proof, indent=1, sort_keys=True) + "\n")
    for p in (data / ".tmp",):
        if p.exists() and not any(p.iterdir()):
            p.rmdir()
    files = sorted(p for p in data.rglob("*") if p.is_file())
    # P5: each payload file is hashed once. A segment object and its catalogue were hashed by ``add_segment`` when this copy's
    # file was registered (the object's id is that digest; the catalogue's is in the header) -- the first verification of the
    # new physical copy; every other file is hashed here, once, for both the RO-Crate and the BagIt manifest. The bag is then
    # verified independently (``verify_package``).
    known: dict[Path, str] = {}
    for sha, h in target.segments().items():
        known[target.object_path(sha).resolve()] = sha
        known[(data / "segments" / h["parts_table"]["file"]).resolve()] = h["parts_table"]["sha256"]
    digests: dict[Path, str] = {}
    hashing = {"reused_from_registration": 0, "hashed": 0, "bytes_hashed": 0}

    def digest(p: Path) -> str:
        if p not in digests:
            if p.resolve() in known:
                digests[p] = known[p.resolve()]
                hashing["reused_from_registration"] += 1
            else:
                digests[p] = sha256_file(p)
                hashing["hashed"] += 1
                hashing["bytes_hashed"] += p.stat().st_size
        return digests[p]

    crate = {"@context": "https://w3id.org/ro/crate/1.1/context", "@graph": [
        {"@id": "ro-crate-metadata.json", "@type": "CreativeWork", "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"},
         "about": {"@id": "./"}},
        {"@id": "./", "@type": "Dataset", "name": title or f"{spec.corpus} scientific dataset state {state_id}",
         "identifier": state_id, "datePublished": utc_now()[:10],
         "description": f"{frozen['freeze_kind']} of {spec.corpus}: {len(members)} documents, crosscorpus-scientific-dataset/v1 "
                        f"revision {frozen['contract_revision']}. " + (
                            "A release (readings.release_decision)." if frozen["freeze_kind"] == "release" else
                            "NOT A RELEASE: an internal qualification package of a working state (section 6.5); it must not be "
                            "cited, packaged or handed to a consumer as a release."),
         "csd:freezeKind": frozen["freeze_kind"],
         "conformsTo": {"@id": "crosscorpus-scientific-dataset/v1"},
         "hasPart": [{"@id": p.relative_to(data).as_posix()} for p in files]},
        *[{"@id": p.relative_to(data).as_posix(), "@type": "File", "contentSize": str(p.stat().st_size),
           "sha256": digest(p)} for p in files]]}
    _write_text(data / "ro-crate-metadata.json", json.dumps(crate, indent=1, sort_keys=True) + "\n")
    files = sorted(p for p in data.rglob("*") if p.is_file())
    manifest_lines = [f"{digest(p)}  {p.relative_to(out).as_posix()}" for p in files]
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
            "bytes_read": bytes_read, "hashing": hashing, "seconds": round(time.perf_counter() - started, 3)}


def verify_package(out: Path, *, forbidden: Iterable[str] = (), evidence_root: Path | None = None) -> dict[str, Any]:
    """Re-hash every file, check Payload-Oxum and the tag manifest; run the unchanged store verifier on ``data/`` (section 9.2,
    every class, full) with this verifier's copy state and evidence in ``evidence_root`` -- OUTSIDE the bag, so verifying never
    changes it (section 10, revision 3.2); check the derivation and the source registry prefix; and -- physically -- that no
    forbidden document id occurs in any segment's ``document_id`` column."""
    import pyarrow.parquet as pq

    from . import verify as V

    out = Path(out)
    evidence_root = Path(evidence_root) if evidence_root is not None else out.parent / f".{out.name}.verify-copy-state"
    if evidence_root.resolve().is_relative_to(out.resolve()):
        raise StoreError("the verifier's copy state must lie outside the bag")
    problems = []
    for name in ("COPY_ID", "EVIDENCE.jsonl", "COPY_ID.binding.json", "seals"):
        if (out / "data" / name).exists():
            problems.append(f"data/{name}: copy state in the payload (section 10)")
    # P5: a segment object whose manifest digest is its own id is not hashed here -- the store verifier below re-hashes every
    # bound object against its id in full (one read serving fixity and content); an object it does not confirm is hashed here
    deferred: dict[str, str] = {}
    for name in ("manifest-sha256.txt", "tagmanifest-sha256.txt"):
        for line in (out / name).read_text(encoding="utf-8").splitlines():
            sha, rel = line.split("  ", 1)
            parts = rel.split("/")
            if name == "manifest-sha256.txt" and len(parts) == 4 and parts[:2] == ["data", "objects"] \
                    and parts[3] == f"{sha}.parquet" and (out / rel).is_file():
                deferred[sha] = rel
                continue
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
    data = out / "data"
    store = Store(data, copy_state=evidence_root)
    problems += store.check_registry()
    states = store.states()
    if len(states) != 1:
        problems.append(f"data/ holds {len(states)} releases; a package holds exactly one (section 10)")
    store_verification = {}
    confirmed: set[str] = set()
    for state in states:
        result = V.verify_state(store, state, full=True, report_objects=True)
        confirmed |= set((result.get("fixity") or {}).get("ok_objects", []))
        store_verification[state] = result["outcome"]
        if not result["ok"]:
            problems += [f"store verifier on data/: {k}: {p}" for k in ("release", "registry", "referential", "fixity", "content")
                         for p in result.get(k, {}).get("problems", [])][:10] or [f"store verifier on data/: {result['outcome']}"]
        man = R.manifest(store, state)
        spec_raw = json.loads((data / "CORPUS_SPEC.json").read_text(encoding="utf-8"))
        if sha256_bytes(canonical(spec_raw).encode("utf-8")) != man["corpus_spec"]["sha256"]:
            problems.append("CORPUS_SPEC.json is not the specification the release names")
        derivation = man.get("package_derivation") or {}
        source = data / "provenance" / "CSD_RELEASE.json"
        if derivation.get("kind") not in ("PACKAGED", "MINIMISED", "SUBSET"):
            problems.append(f"{state}: no package_derivation PACKAGED, MINIMISED or SUBSET")
        elif not source.exists() or sha256_file(source) != derivation.get("from_release_manifest_sha256"):
            problems.append(f"{state}: provenance/CSD_RELEASE.json is not the release the package derives from")
        else:
            source_man = json.loads(source.read_text(encoding="utf-8"))
            if derivation["kind"] == "SUBSET":
                sel = derivation.get("selection") or {}
                if not sel.get("decision") or sel.get("members_kept") != man["documents"]:
                    problems.append(f"{state}: SUBSET without a consistent selection (decision, members kept)")
            else:
                problems += [f"{state}: {derivation['kind']} does not carry the release's {f}"
                             for f in ("membership_sha256", "types_sha256", "corpus_spec") if man.get(f) != source_man.get(f)]
            head = derivation.get("source_registry_head")
            if head != source_man["registry_head"]:
                problems.append(f"{state}: source_registry_head is not the source release's registry_head")
            ordered, bad_names = epoch_files(data / "provenance" / "registry")
            problems += [f"source registry prefix: {p}" for p in bad_names]
            epochs = [p.read_bytes().splitlines() for p in ordered]
            problems += [f"source registry prefix: {p}" for p in registry_head_problems(epochs, head or {})]
    unconfirmed = {sha: rel for sha, rel in deferred.items() if sha not in confirmed}
    for sha, rel in sorted(unconfirmed.items()):                 # not bound by the state: hashed here instead
        if sha256_file(out / rel) != sha:
            problems.append(f"manifest-sha256.txt: {rel} does not match")
    hashing = {"objects_confirmed_by_store_verifier": len(deferred) - len(unconfirmed), "objects_hashed_here": len(unconfirmed)}
    # the forbidden-id check reads one column (document_id) of every object: a content check of its own, not fixity
    bad = set(forbidden)
    found = 0
    for seg in store.segments():
        try:
            ids = set(pq.read_table(store.object_path(seg), columns=["document_id"]).column("document_id").to_pylist())
        except Exception as error:  # noqa: BLE001 -- an unreadable object is a finding (and fails the check), never a crash
            problems.append(f"segment {seg}: unreadable for the forbidden-id check ({str(error)[:120]})")
            continue
        found += len(ids & bad)
    if found:
        problems.append(f"{found} forbidden document id(s) physically present")
    return {"ok": not problems, "problems": problems[:20], "files": len(actual), "store_verification": store_verification,
            "hashing": hashing}


__all__ = ["package", "verify_package"]
