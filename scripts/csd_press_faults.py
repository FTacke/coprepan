"""Qualification item 16: missing, corrupt, contradictory or incompatible artefacts. Each case works on its own copy of the
trial store (the original is never touched); records what verify, the reader and the package check say."""
import json
import os
import shutil
import stat
import sys
import time
from pathlib import Path

from coprepan.csd import views, verify
from coprepan.csd.store import Store

SRC = Path(sys.argv[1])
WORK = Path(sys.argv[2])
STATE = sys.argv[3] if len(sys.argv) > 3 else "trial-1"


def fresh(name):
    d = WORK / name
    if d.exists():
        shutil.rmtree(d, onerror=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))
    shutil.copytree(SRC, d)
    for p in d.rglob("*"):
        if p.is_file():
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
    (d / "COPY_ID").write_text(f"copy-fault-{name}\n", encoding="utf-8")       # a copy is a copy of its own
    return d


def first_segment(root):
    seg = sorted((root / "segments").glob("*.json"))[0]
    return json.loads(seg.read_text(encoding="utf-8"))["segment"]


def flip(path, offset):
    b = bytearray(path.read_bytes())
    b[offset] ^= 0xFF
    path.write_bytes(bytes(b))


def read(root, verification):
    try:
        con = views.connect(root, STATE, allow_working_state=True, verification=verification)
        return {"opened": True, "tokens": con.execute("SELECT count(*) FROM tokens").fetchone()[0]}
    except Exception as e:                                                       # noqa: BLE001
        return {"opened": False, "error": f"{type(e).__name__}: {str(e)[:200]}"}


def run(root):
    out = {"reader_gated": read(root, "require")}       # the default: the seal of the clean copy, checked against what is there now
    try:
        r = verify.verify_state(Store(root), STATE, full=True)
        out["verify"] = {"outcome": r["outcome"], "failed_classes": [k for k in ("release", "registry", "referential", "fixity", "content")
                                                                      if k in r and not r[k]["ok"]],
                         "first_problems": [p for k in ("release", "registry", "referential", "fixity", "content") for p in r.get(k, {}).get("problems", [])][:2]}
    except Exception as e:                                                       # noqa: BLE001 -- recorded, not hidden
        out["verify"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
    out["reader_unverified_opt_in"] = read(root, "unverified")    # Phase II's reader: no evidence consulted
    return out


def case_missing_object(root):
    s = Store(root)
    os.remove(s.object_path(first_segment(root)))


def case_flipped_object(root):
    s = Store(root)
    p = s.object_path(first_segment(root))
    flip(p, p.stat().st_size // 2)


def case_flipped_catalogue(root):
    sha = first_segment(root)
    flip(root / "segments" / f"{sha}.parts.parquet", 200)


def case_missing_catalogue(root):
    sha = first_segment(root)
    os.remove(root / "segments" / f"{sha}.json")


def case_manifest_edited(root):
    p = root / "releases" / STATE / "CSD_RELEASE.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    m["documents"] += 1
    p.write_text(json.dumps(m, sort_keys=True, ensure_ascii=False, indent=1), encoding="utf-8")


def case_unknown_revision(root):
    p = root / "releases" / STATE / "CSD_RELEASE.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    m["contract_revision"] = 99
    p.write_text(json.dumps(m, sort_keys=True, ensure_ascii=False, indent=1), encoding="utf-8")


def case_binding_file_edited(root):
    flip(root / "releases" / STATE / "DOCUMENTS.parquet", 100)


def case_types_contradict(root):
    p = root / "releases" / STATE / "TYPES.json"
    t = json.loads(p.read_text(encoding="utf-8"))
    tab = sorted(t)[0]
    col = sorted(t[tab])[0]
    t[tab][col] = "int" if t[tab][col] != "int" else "str"
    p.write_text(json.dumps(t, sort_keys=True, ensure_ascii=False), encoding="utf-8")


def case_spec_contradicts(root):
    p = root / "releases" / STATE / "CORPUS_SPEC.json"
    s = json.loads(p.read_text(encoding="utf-8"))
    s["name"] = s["name"] + "-edited"
    p.write_text(json.dumps(s, sort_keys=True, ensure_ascii=False), encoding="utf-8")


def case_registry_line_edited(root):
    p = root / "REGISTRY.jsonl"
    lines = p.read_bytes().split(b"\n")
    lines[1] = lines[1].replace(b'"event"', b'"event" ', 1)
    p.write_bytes(b"\n".join(lines))


def case_registry_truncated(root):
    p = root / "REGISTRY.jsonl"
    lines = [l for l in p.read_bytes().split(b"\n") if l]
    p.write_bytes(b"\n".join(lines[: len(lines) // 2]) + b"\n")


def case_release_not_recorded(root):
    p = root / "REGISTRY.jsonl"
    lines = [l for l in p.read_bytes().split(b"\n") if l and b'"RELEASE"' not in l]
    p.write_bytes(b"\n".join(lines) + b"\n")


def case_missing_release_dir(root):
    shutil.rmtree(root / "releases" / STATE)


CASES = [("control (unchanged copy)", None), ("segment object missing", case_missing_object),
         ("segment object: one byte flipped", case_flipped_object), ("catalogue parts table: one byte flipped", case_flipped_catalogue),
         ("catalogue header missing", case_missing_catalogue), ("release manifest edited", case_manifest_edited),
         ("release manifest: unknown contract revision", case_unknown_revision), ("binding file edited", case_binding_file_edited),
         ("release TYPES.json contradicts", case_types_contradict), ("release CORPUS_SPEC.json contradicts", case_spec_contradicts),
         ("registry line edited", case_registry_line_edited), ("registry truncated", case_registry_truncated),
         ("RELEASE event missing", case_release_not_recorded), ("release directory missing", case_missing_release_dir)]

results = []
for i, (name, fn) in enumerate(CASES):
    root = fresh(f"f{i:02d}")
    sealed = verify.verify_state(Store(root), STATE, full=True)          # the clean copy verified (and sealed) before the damage
    if not sealed["ok"]:
        raise SystemExit(f"the clean copy does not verify: {sealed['outcome']}")
    if fn:
        fn(root)
    t0 = time.perf_counter()
    r = run(root)
    r["case"] = name
    r["seconds"] = round(time.perf_counter() - t0, 3)
    results.append(r)
    print(json.dumps(r, ensure_ascii=False), flush=True)
    shutil.rmtree(root, onerror=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))
json.dump(results, open(WORK / "faults.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
