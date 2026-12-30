"""Retention of the dated CSD BACKUP copies (decision CPD-0087): which stay and why, which may go, how a copy is removed, and
what an earlier copy held that today's does not.

Kept by the rule: the newest ``keep_daily`` verified dated copies, and of the older ones the newest of each of the ``keep_weekly``
most recent ISO weeks that have one. A copy beyond that is removed only if nothing speaks against it. It stays when

* it is the newest copy in which every state was verified, the source of an unfinished preservation, the local counterpart of the
  newest preserved copy, or today's;
* its directory holds anything besides the copy, its record and the started marker (a keep marker of a person, say);
* it holds a file that no retained copy holds: the same path and size, an append-only register (``.jsonl``) at least as long and
  beginning with the same bytes, the type register with every registration of the older one. Per-copy artifacts (``COPY_ID``,
  evidence, seals, locks) and temporary files are not compared. A state retired or lost in the store is therefore never removed
  with its last copy;
* it holds a state that no retained copy verified or carried;
* a retained copy still carries a state on a verification this copy made (CPD-0079), no older than that record's limit, and no
  retained copy has verified the same inputs itself;
* a protection copy reports a failed fixity rotation: then nothing is removed at all.

Nothing but verified dated directories is ever a candidate, and only verified retained copies count as holders.

A removal is one rename out of the date names (``.removing-<date>``), then the deletion: a run killed in between, or a deletion
that fails half way, leaves no directory that reads as a verified copy. The next run finishes such a leftover if this module's log
says it began the removal and everything left in it is still held by the verified copies.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import shutil
import stat
from pathlib import Path
from typing import Any, Iterable

from .store import utc_now

REMOVING_PREFIX = ".removing-"
ACCEPTED_LOSSES = "accepted_file_losses.json"         # in the backup root, written by a person: {path: reason}
TEMPORARY_DIR = ".tmp"                                   # the store's scratch directory (Store.tmp_dir)
ADDRESSED_DIRS = ("objects", "retired", "quarantine")    # files named by the SHA-256 of their bytes; a recorded decision moves them
Listing = dict[str, tuple[int, Path]]


def payload(store_dir: Path) -> Listing:
    """``relative path -> (size, path)`` of what a store copy holds, per-copy artifacts and temporary files left out. A link is
    listed with size -1, which no copy "holds": a directory with one is never removed."""
    from . import copying

    out: Listing = {}
    pending = [Path(store_dir)]
    while pending:
        here = pending.pop()
        with os.scandir(here) as entries:
            for entry in entries:
                path = Path(entry.path)
                rel = path.relative_to(store_dir)
                if rel.parts[0] == TEMPORARY_DIR:
                    continue
                if entry.is_dir(follow_symlinks=False):
                    pending.append(path)
                elif not copying._is_copy_state(rel):
                    out[rel.as_posix()] = (-1 if entry.is_symlink() else entry.stat(follow_symlinks=False).st_size, path)
    return out


class Listings:
    """The listings of the dated copies of one root, each read once per run."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.seen: dict[str, Listing] = {}

    def __call__(self, name: str) -> Listing:
        if name not in self.seen:
            from .backup import COPY_DIR

            self.seen[name] = payload(self.root / name / COPY_DIR)
        return self.seen[name]


def _begins_with(longer: Path, shorter: Path) -> bool:
    with open(longer, "rb") as theirs, open(shorter, "rb") as mine:
        while chunk := mine.read(1 << 20):
            if theirs.read(len(chunk)) != chunk:
                return False
    return True


def _types_contained(older: Path, newer: Path) -> bool:
    """Every registration of the older type register is in the newer one (a column registered all-null may have got its type)."""
    try:
        a, b = json.loads(older.read_text(encoding="utf-8")), json.loads(newer.read_text(encoding="utf-8"))
        return all(column in b[table] and (tag is None or b[table][column] == tag)
                   for table, columns in a.items() for column, tag in columns.items())
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def same_content(rel: str, size: int, path: Path, holder: Listing) -> bool:
    """Whether ``holder`` holds the file ``rel`` of another copy."""
    theirs = holder.get(rel)
    if theirs is None or size < 0 or theirs[0] < 0:
        return False
    if rel.endswith(".jsonl"):
        return theirs[0] >= size and _begins_with(theirs[1], path)
    if rel == "TYPES.json":
        return _types_contained(path, theirs[1])
    return theirs[0] == size


# --- what an earlier copy held and today's does not --------------------------------------------------------------------------


def _goes_in_normal_operation(rel: str, listing: Listing, retired: set[str]) -> bool:
    parts = rel.split("/")
    if parts[0] != "releases" or len(parts) < 2:
        return False
    if parts[1].startswith("."):                                 # the directory of an interrupted freeze, set aside
        return True
    # a retired state (journalled), or a directory that was no state yet: an unfinished freeze, later set aside
    return len(parts) > 2 and (parts[1] in retired or f"releases/{parts[1]}/CSD_RELEASE.json" not in listing)


def accepted_losses(root: Path) -> set[str]:
    """Store paths a person accepted as changed or gone (a documented repair, say): each with a written reason, so that the check
    cannot stay red for good. The older copy that holds such a file is still kept (dependency rule). Unreadable: nothing accepted."""
    try:
        doc = json.loads((Path(root) / ACCEPTED_LOSSES).read_text(encoding="utf-8"))
        return {path for path, reason in doc.items() if isinstance(reason, str) and reason.strip()}
    except (OSError, ValueError, AttributeError):
        return set()


def lost_files(root: Path, dated: Path, retired: Iterable[str], listings: Listings) -> list[str]:
    """What a verified copy of an earlier date holds and the copy ``dated`` does not: missing, shortened or changed files. Not
    counted: temporary files, per-copy artifacts, the directory of a retired or unfinished state, an object moved between
    ``objects``, ``retired`` and ``quarantine``, and registry lines that a sealed epoch now holds."""
    from .backup import classify

    present = listings(dated.name)
    retired = set(retired)
    accepted = accepted_losses(root)
    moved = {(rel.rsplit("/", 1)[-1], size) for rel, (size, _p) in present.items() if rel.split("/")[0] in ADDRESSED_DIRS}
    sealed = [p for rel, (_s, p) in present.items() if rel.startswith("provenance/registry/epoch-")]
    lost: dict[str, str] = {}
    for name in sorted(classify(root)["verified"], reverse=True):
        if name >= dated.name:
            continue
        theirs = listings(name)
        for rel, (size, path) in theirs.items():
            if rel in lost or rel in accepted or _goes_in_normal_operation(rel, theirs, retired) or same_content(rel, size, path, present):
                continue
            if rel.split("/")[0] in ADDRESSED_DIRS and (rel.rsplit("/", 1)[-1], size) in moved:
                continue
            if rel == "REGISTRY.jsonl" and any(_begins_with(epoch, path) for epoch in sealed):
                continue
            lost[rel] = f"{rel}: {'shortened or changed' if rel in present else 'missing'} (the {name} copy holds it)"
    return [lost[rel] for rel in sorted(lost)]


# --- the plan ------------------------------------------------------------------------------------------------------------------


def _instant(text: Any) -> _dt.datetime | None:
    try:
        moment = _dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=_dt.timezone.utc)


def _facts(record: dict[str, Any]) -> dict[str, Any]:
    """What the plan needs of one verification record."""
    from .backup_verify import REVERIFY_DAYS_DEFAULT

    verified = {s: v for s, v in (record.get("verified") or {}).items() if v.get("ok")}
    carried = record.get("carried") or {}
    limit = float(record.get("reverify_days") or REVERIFY_DAYS_DEFAULT)
    return {"copy_id": record.get("copy_id"), "complete": bool(record.get("verification_complete", True)),
            "claims": set(verified) | set(carried), "proved": {s: v.get("fingerprint") for s, v in verified.items()},
            "carries": [(s, c.get("verified_on"), c.get("copy_id"), c.get("verified_utc"), c.get("fingerprint"), limit)
                        for s, c in carried.items()]}


def _holds_more(dated: Path) -> str | None:
    from .backup import COPY_DIR, RECORD, STARTED

    extra = sorted(p.name for p in dated.iterdir() if p.name not in (COPY_DIR, RECORD, STARTED))
    if extra or (dated / COPY_DIR).is_symlink():
        return f"holds more than the copy and its record: {extra[:5]}"
    return None


def _protection_hold(root: Path) -> str | None:
    from . import protection

    for role, entry in (protection.read_status(root).get("copies") or {}).items():
        if entry.get("result") == "FAIL" or entry.get("damaged"):
            return f"the {role} protection copy reports a failed fixity rotation: nothing is removed until that is resolved"
    return None


def _preserve_state(root: Path) -> tuple[str | None, str | None, str | None]:
    """``(date of the unfinished preservation, date and backup copy id of the newest preserved copy)`` from the preserve step's
    local state."""
    try:
        doc = json.loads((Path(root) / "preserve_state.json").read_text(encoding="utf-8"))
        pending, last = doc.get("pending") or {}, doc.get("last_preserved") or {}
        return pending.get("date"), last.get("date"), last.get("backup_copy_id")
    except (OSError, ValueError, AttributeError):
        return None, None, None


def _dependency(name: str, copies: dict[str, dict[str, Any]], retained: list[str], listings: Listings,
                now: _dt.datetime) -> str | None:
    """Why the copy ``name`` is needed by or beyond the ``retained`` copies, or ``None``."""
    mine = copies[name]
    listing = listings(mine["listing"])
    holders = [listings(copies[n]["listing"]) for n in retained]
    unheld = [rel for rel, (size, path) in sorted(listing.items())
              if not any(same_content(rel, size, path, holder) for holder in holders)]
    if unheld:
        return (f"holds {len(unheld)} file(s) that no retained copy holds (retired, lost, moved or changed since): it is their "
                f"last copy, e.g. {unheld[:3]}")
    only = sorted(mine["claims"] - set().union(set(), *(copies[n]["claims"] for n in retained)))
    if only:
        return f"no retained copy has verified {len(only)} of its states, e.g. {only[:3]}"
    for other in sorted(retained, reverse=True):
        for state, on, copy_id, verified_utc, fingerprint, limit in copies[other]["carries"]:
            if on != name or (copy_id and mine["copy_id"] and copy_id != mine["copy_id"]):
                continue
            at = _instant(verified_utc)
            if at is not None and (now - at).total_seconds() > limit * 86400:
                continue                                          # too old to prove anything: nothing depends on it
            if fingerprint and any(copies[n]["proved"].get(state) == fingerprint for n in retained):
                continue                                          # a retained copy verified the same inputs itself
            return (f"the basis of a carried verification: the {other} copy carries {state} on the full verification this copy "
                    f"made ({verified_utc}), still within {limit:g} days")
    return None


def plan(root: Path | str, *, keep_daily: int, keep_weekly: int, today: str, now: _dt.datetime | None = None,
         hypothetical: Iterable[str] = (), carry_days: float = 0, listings: Listings | None = None) -> dict[str, Any]:
    """What the rule does with every verified dated copy. READ-ONLY.

    ``hypothetical``: dates of copies that do not exist yet, for a forecast: each is taken to hold what the newest real copy
    holds, completely verified; with ``carry_days`` each is further taken to carry a state verified by every copy of the
    ``carry_days`` days before it (the carried dependency at its widest). Their sizes are not known and not stated."""
    from .backup import classify, read_record, _is_date_name, _tree_bytes

    root = Path(root)
    if keep_daily < 1 or keep_weekly < 0:
        raise ValueError("keep-daily must be at least 1 and keep-weekly at least 0")
    now = now or _dt.datetime.now(_dt.timezone.utc)
    listings = listings or Listings(root)
    seen = classify(root)
    copies = {n: {**_facts(read_record(root / n) or {}), "listing": n, "hypothetical": False} for n in seen["verified"]}
    newest_real = max(copies) if copies else None
    for date in sorted(set(hypothetical)):
        if newest_real is None:
            raise ValueError("a forecast needs a real verified copy to start from")
        if not _is_date_name(date) or date <= newest_real:
            raise ValueError(f"{date!r}: a hypothetical copy is a date after the newest real one ({newest_real})")
        day = _dt.date.fromisoformat(date)
        before = [n for n in copies if carry_days and 0 < (day - _dt.date.fromisoformat(n)).days <= carry_days]
        copies[date] = {"copy_id": None, "complete": True, "claims": set(copies[newest_real]["claims"]), "proved": {},
                        "carries": [(f"(assumed state of {n})", n, None, f"{n}T22:00:00Z", None, carry_days) for n in before],
                        "listing": newest_real, "hypothetical": True}

    names = sorted(copies, reverse=True)
    kept: dict[str, tuple[str, str]] = {n: ("daily", f"one of the newest {keep_daily} verified copies")
                                        for n in names[:keep_daily]}
    weeks: set[tuple[int, int]] = set()
    for name in names[keep_daily:]:
        year, week = _dt.date.fromisoformat(name).isocalendar()[:2]
        if (year, week) not in weeks and len(weeks) < keep_weekly:
            weeks.add((year, week))
            kept[name] = ("weekly", f"the newest older copy of ISO week {year}-W{week:02d} ({len(weeks)} of {keep_weekly})")

    pending, preserved, preserved_id = _preserve_state(root)
    complete = next((n for n in names if copies[n]["complete"]), None)
    hold = _protection_hold(root)
    for name in names:
        if name in kept:
            continue
        why = None
        if name == complete:
            why = "the newest copy in which every state was verified"
        elif name == pending:
            why = "the source of an unfinished preservation: kept until it is finished (CPD-0070)"
        elif name == preserved and preserved_id in (None, copies[name]["copy_id"]):
            why = "the local counterpart of the newest preserved copy"
        elif name == today:
            why = "today's copy is never removed"
        elif not copies[name]["hypothetical"]:
            why = _holds_more(root / name)
        why = why or hold
        if why:
            kept[name] = ("protected", why)

    changed = True
    while changed:                                  # a copy that is held back may itself carry from, or hold for, another
        changed = False
        for name in names:
            if name not in kept:
                why = _dependency(name, copies, list(kept), listings, now)
                if why:
                    kept[name] = ("protected", why)
                    changed = True

    rows = []
    for name in names:
        files, nbytes = (None, None) if copies[name]["hypothetical"] else _tree_bytes(root / name)
        kind, why = kept.get(name, ("remove", f"beyond the newest {keep_daily} daily and {keep_weekly} weekly verified copies; "
                                              "everything it holds is held by retained copies"))
        rows.append({"dir": name, "verdict": "REMOVE" if kind == "remove" else "KEEP", "class": kind, "why": why, "files": files,
                     "bytes": nbytes, "hypothetical": copies[name]["hypothetical"]})
    for name in (*seen["unverified"], *seen["removing"]):
        files, nbytes = _tree_bytes(root / name)
        rows.append({"dir": name, "verdict": "KEEP", "class": "not_a_copy",
                     "why": ("an interrupted or incomplete removal: finished by the next run if everything left is held elsewhere"
                             if name in seen["removing"] else "no verification record: never counted, never removed by retention"),
                     "files": files, "bytes": nbytes, "hypothetical": False})

    def total(verdict: str, hypothetical: bool) -> dict[str, int]:
        hit = [r for r in rows if r["verdict"] == verdict and r["hypothetical"] is hypothetical]
        return {"copies": len(hit), "bytes": sum(r["bytes"] or 0 for r in hit)}

    return {"event": "backup_retention_plan", "read_only": True, "at": utc_now(), "root": str(root), "today": today,
            "keep_daily": keep_daily, "keep_weekly": keep_weekly, "hold": hold, "copies": rows, "foreign": seen["foreign"],
            "keep": total("KEEP", False), "remove": total("REMOVE", False),
            "hypothetical": {"kept": total("KEEP", True)["copies"], "removed": total("REMOVE", True)["copies"],
                             "carry_days": carry_days},
            "note": "a real run removes nothing when its check of expected against present states or files fails"}


# --- removing ------------------------------------------------------------------------------------------------------------------


def _delete_tree(path: Path) -> None:
    for directory, _dirs, files in os.walk(path):
        for name in files:
            full = os.path.join(directory, name)
            if not os.stat(full).st_mode & stat.S_IWRITE:          # Windows does not delete a read-only file
                os.chmod(full, stat.S_IWRITE | stat.S_IREAD)
    shutil.rmtree(path)


def remove_copy(root: Path, name: str, *, why: str) -> dict[str, Any]:
    """Remove one dated copy the plan released. ``outcome``: ``REMOVED``, ``REMOVE_FAILED`` (nothing was touched, the copy is
    whole) or ``REMOVE_INCOMPLETE`` (renamed out of the date names, not wholly deleted)."""
    from .backup import _append_log, _tree_bytes, read_record

    dated = root / name
    files, nbytes = _tree_bytes(dated)
    receipt = {"event": "remove", "at": utc_now(), "dir": name, "files": files, "bytes": nbytes, "why": why,
               "record": read_record(dated)}
    _append_log(root, {"event": "remove_begun", "at": receipt["at"], "dir": name, "files": files, "bytes": nbytes})
    aside = root / (REMOVING_PREFIX + name)
    try:
        os.rename(dated, aside)                                  # one step: from here on it is no dated copy
    except OSError as error:
        receipt.update(outcome="REMOVE_FAILED", error=f"{type(error).__name__}: {error}"[:300])
    else:
        try:
            _delete_tree(aside)
        except OSError as error:
            receipt.update(outcome="REMOVE_INCOMPLETE", error=f"{type(error).__name__}: {error}"[:300])
        else:
            receipt["outcome"] = "REMOVED"
    _append_log(root, receipt)
    return {k: receipt[k] for k in ("dir", "files", "bytes", "outcome")}


def _begun(root: Path) -> set[str]:
    from .backup import LOG

    out: set[str] = set()
    try:
        lines = (root / LOG).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        if '"remove_begun"' in line:
            try:
                out.add(str(json.loads(line).get("dir")))
            except ValueError:
                continue
    return out


def finish_removals(root: Path, listings: Listings) -> dict[str, list[dict[str, Any]]]:
    """Finish the removals a killed or failed run left behind (``.removing-<date>``)."""
    from .backup import COPY_DIR, _append_log, _tree_bytes, classify

    removed: list[dict[str, Any]] = []
    left: list[dict[str, str]] = []
    seen = classify(root)
    hold = _protection_hold(root) if seen["removing"] else None
    begun = _begun(root) if seen["removing"] else set()
    for name in seen["removing"]:
        aside = root / name
        date = name[len(REMOVING_PREFIX):]
        why = hold
        if why is None and date not in begun:
            why = "the log records no removal of it by this module: for a person"
        if why is None:
            why = _holds_more(aside)
        if why is None and (aside / COPY_DIR).is_dir():
            holders = [listings(n) for n in seen["verified"]]
            unheld = [rel for rel, (size, path) in sorted(payload(aside / COPY_DIR).items())
                      if not any(same_content(rel, size, path, holder) for holder in holders)]
            if unheld:
                why = f"holds {len(unheld)} file(s) that no verified copy holds, e.g. {unheld[:3]}: for a person"
        if why:
            left.append({"dir": name, "why": why})
            continue
        files, nbytes = _tree_bytes(aside)
        receipt = {"event": "remove", "at": utc_now(), "dir": date, "files": files, "bytes": nbytes, "resumed": True,
                   "why": "finishing a removal that was interrupted or failed; what was left is held by verified copies"}
        try:
            _delete_tree(aside)
        except OSError as error:
            receipt.update(outcome="REMOVE_INCOMPLETE", error=f"{type(error).__name__}: {error}"[:300])
            left.append({"dir": name, "why": receipt["error"]})
        else:
            receipt["outcome"] = "REMOVED"
        _append_log(root, receipt)
        removed.append({k: receipt[k] for k in ("dir", "files", "bytes", "outcome")})
    return {"removed": removed, "left": left}


__all__ = ["plan", "remove_copy", "finish_removals", "lost_files", "payload", "same_content", "Listings", "REMOVING_PREFIX"]
