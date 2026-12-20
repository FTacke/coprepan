"""The persistent work index of the incremental press intake (``press_incremental``): one SQLite file beside the store.

What it holds -- every part of it regenerable from the ledger, the native objects and the store, none of it part of the dataset:

* the **ledger cursor**: byte offset and line count of the processed prefix, the SHA-256 of every full 1 MiB block of that prefix
  and of its tail. An intake reads only the bytes after the cursor; before it does, the tail, the last full block and one block
  in rotation are hashed again (a change of the processed range is found within ``blocks`` intakes, and always by a full check:
  ``verify_prefix(full=True)``, the reconciliation). The ledger is append-only; a changed prefix refuses the intake.
* per fetch: its last state under the scope versions (``scientific_processing.last_state``), its failures, its run, whether a
  scientific hold covers it, where its fetch record lies (``loc``: the unit or the legacy pack), and what the intake made of it
  (``fetch``, ``member``, ``refused``, ``superseded``) -- the former ``memo.json``;
* every ledger row's location (offset, length, run): a run's decisions are re-read by seeking, never by reading the ledger;
* the ``text-reuse/2`` index (documents, sketch postings, pairs) -- the former ``reuse.pickle``, now read per candidate;
* the binding and the groups of the head state, with each part's location, and a cache of the store's catalogues (one row per
  part and segment) -- the freeze and the reuse test read it instead of every catalogue;
* a journal of intakes: an intake is begun (committed), the store is written, and the index changes commit in one transaction
  together with the new head only after the freeze. A crash between the two leaves a begun intake whose state may be frozen:
  ``press_incremental`` adopts it after recomputing it, or refuses.

Why SQLite: it is in the standard library, embedded (no service), transactional (atomic commit, rollback after a crash) and
gives keyed lookups on disk -- the four properties the brief asks of the index; a set of Parquet segments would need a commit
protocol of its own.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import zlib
from array import array
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping

SCHEMA = "coprepan-csd-work-index/2"
SCHEMA_1 = "coprepan-csd-work-index/1"      # migrated on open: bind gains ver and status (the freeze's carried validation)
BLOCK = 1 << 20

_DDL = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS blocks (ix INTEGER PRIMARY KEY, sha256 TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lrows (line INTEGER PRIMARY KEY, offset INTEGER NOT NULL, length INTEGER NOT NULL, run_id TEXT NOT NULL,
                                  fetch_id TEXT);
CREATE INDEX IF NOT EXISTS lrows_run ON lrows(run_id);
CREATE TABLE IF NOT EXISTS fstate (fetch_id TEXT PRIMARY KEY, state TEXT, failures INTEGER NOT NULL DEFAULT 0, last_line INTEGER,
                                   outlet_id TEXT, run_of TEXT NOT NULL, held INTEGER);
CREATE INDEX IF NOT EXISTS fstate_run ON fstate(run_of);
CREATE INDEX IF NOT EXISTS fstate_state ON fstate(state);
CREATE TABLE IF NOT EXISTS loc (fetch_id TEXT PRIMARY KEY, source TEXT NOT NULL, pack_id TEXT NOT NULL, record TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS packs_seen (pack_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS units (unit_sha256 TEXT PRIMARY KEY, intake_id TEXT NOT NULL, run_id TEXT NOT NULL, packs TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fetch (fetch_id TEXT PRIMARY KEY, work TEXT, dvid TEXT, fetched_at TEXT, published TEXT, outlet TEXT,
                                  cluster TEXT, run TEXT);
CREATE TABLE IF NOT EXISTS member (work TEXT PRIMARY KEY, fetch_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS refused (fetch_id TEXT PRIMARY KEY, reason TEXT NOT NULL, detail TEXT);
CREATE TABLE IF NOT EXISTS superseded (fetch_id TEXT PRIMARY KEY, dvid TEXT NOT NULL, newer TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rdoc (id INTEGER PRIMARY KEY, dvid TEXT UNIQUE NOT NULL, outlet TEXT NOT NULL, ord_pub TEXT NOT NULL,
                                 fetched_at TEXT NOT NULL, nsh INTEGER NOT NULL, canon TEXT NOT NULL, wc BLOB NOT NULL, sh BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS rpost (value INTEGER NOT NULL, doc INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS rpost_value ON rpost(value);
CREATE TABLE IF NOT EXISTS rpair (a INTEGER NOT NULL, b INTEGER NOT NULL, common INTEGER NOT NULL, PRIMARY KEY (a, b));
CREATE INDEX IF NOT EXISTS rpair_b ON rpair(b);
CREATE TABLE IF NOT EXISTS seg (segment TEXT PRIMARY KEY, seq INTEGER NOT NULL, parts_count INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS cat (segment TEXT NOT NULL, part_id TEXT NOT NULL, document_id TEXT, anchor TEXT, binds TEXT NOT NULL,
                                rows INTEGER NOT NULL, row_start INTEGER NOT NULL, PRIMARY KEY (segment, part_id));
CREATE INDEX IF NOT EXISTS cat_part ON cat(part_id);
CREATE TABLE IF NOT EXISTS bind (tbl TEXT NOT NULL, layer TEXT NOT NULL, key TEXT NOT NULL, pid TEXT NOT NULL, segment TEXT NOT NULL,
                                 row_start INTEGER NOT NULL, rows INTEGER NOT NULL, ver TEXT, status TEXT,
                                 PRIMARY KEY (tbl, layer, key));
CREATE TABLE IF NOT EXISTS grp (tbl TEXT NOT NULL, key TEXT NOT NULL, PRIMARY KEY (tbl, key));
CREATE TABLE IF NOT EXISTS journal (intake_no INTEGER PRIMARY KEY, state_id TEXT NOT NULL, status TEXT NOT NULL,
                                    cursor_from INTEGER NOT NULL, cursor_to INTEGER, detail TEXT);
"""


class LedgerChanged(RuntimeError):
    """The processed prefix of the ledger is not what the cursor recorded (append-only violated, a different file, a truncation)."""


class WorkIndexError(RuntimeError):
    pass


def _signed(v: int) -> int:                   # SQLite integers are signed 64-bit; shingle values unsigned
    return v - (1 << 64) if v >= (1 << 63) else v


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class WorkIndex:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path), isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript(_DDL)
        have = self.get("schema")
        if have is None:
            self.put("schema", SCHEMA)
        elif have == SCHEMA_1:
            cols = {r[1] for r in self.db.execute("PRAGMA table_info(bind)")}
            self.begin()
            for c in ("ver", "status"):
                if c not in cols:
                    self.db.execute(f"ALTER TABLE bind ADD COLUMN {c} TEXT")
            self.db.execute("DELETE FROM meta WHERE key='head_validation'")      # the next freeze validates in full
            self.put("schema", SCHEMA)
            self.commit()
        elif have != SCHEMA:
            raise WorkIndexError(f"{self.path}: schema {have}, not {SCHEMA}")

    # --- basics ---------------------------------------------------------------------------------------------------------------
    def close(self) -> None:
        if not self.db.in_transaction:
            self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")      # the index's bytes are then its file alone
        self.db.close()

    def get(self, key: str, default: Any = None) -> Any:
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key: str, value: Any) -> None:
        self.db.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (key, json.dumps(value, sort_keys=True)))

    def begin(self) -> None:
        self.db.execute("BEGIN IMMEDIATE")

    def commit(self) -> None:
        self.db.execute("COMMIT")

    def rollback(self) -> None:
        if self.db.in_transaction:
            self.db.execute("ROLLBACK")

    def bytes_on_disk(self) -> int:
        return sum(p.stat().st_size for p in self.path.parent.glob(self.path.name + "*") if p.is_file())

    # --- the ledger cursor ----------------------------------------------------------------------------------------------------
    def cursor(self) -> dict[str, Any]:
        return self.get("cursor", {"offset": 0, "lines": 0, "tail_sha256": _sha(b""), "checks": 0})

    def prefix_sha256(self, cur: Mapping[str, Any] | None = None) -> str:
        """One digest of the processed prefix: over the block digests in order, the tail's digest and the offset."""
        cur = cur or self.cursor()
        h = hashlib.sha256()
        for (sha,) in self.db.execute("SELECT sha256 FROM blocks ORDER BY ix"):
            h.update(sha.encode("ascii"))
        h.update(f"|{cur['tail_sha256']}|{cur['offset']}".encode("ascii"))
        return h.hexdigest()

    def verify_prefix(self, ledger: Path, *, full: bool = False) -> dict[str, Any]:
        """Check that ``ledger`` still begins with the processed prefix. Routine: the tail, the last full block and one block in
        rotation; ``full``: every block (the reconciliation)."""
        cur = self.cursor()
        offset = cur["offset"]
        size = ledger.stat().st_size
        if size < offset:
            raise LedgerChanged(f"{ledger.name}: {size} bytes, shorter than the processed prefix of {offset}")
        nfull = offset // BLOCK
        stored = dict(self.db.execute("SELECT ix, sha256 FROM blocks"))
        if len(stored) != nfull:
            raise WorkIndexError(f"the cursor names {nfull} full blocks, the index holds {len(stored)}")
        check = set(range(nfull)) if full else ({nfull - 1, cur["checks"] % nfull} if nfull else set())
        read = 0
        with open(ledger, "rb") as h:
            if offset:
                h.seek(offset - 1)
                if h.read(1) != b"\n":
                    raise LedgerChanged(f"{ledger.name}: the processed prefix does not end at a line end")
            for ix in sorted(check):
                h.seek(ix * BLOCK)
                data = h.read(BLOCK)
                read += len(data)
                if _sha(data) != stored[ix]:
                    raise LedgerChanged(f"{ledger.name}: block {ix} (bytes {ix * BLOCK}..{(ix + 1) * BLOCK}) changed after it was processed")
            h.seek(nfull * BLOCK)
            tail = h.read(offset - nfull * BLOCK)
            read += len(tail)
            if _sha(tail) != cur["tail_sha256"]:
                raise LedgerChanged(f"{ledger.name}: the tail of the processed prefix changed")
        return {"blocks_checked": sorted(check), "bytes_read": read, "full": full, "offset": offset}

    def read_new(self, ledger: Path) -> tuple[list[tuple[int, int, int, dict[str, Any]]], dict[str, Any], list[tuple[int, str]]]:
        """The complete lines after the cursor: [(line, offset, length, row)], the cursor after them and the new full blocks. A
        line still being written (no line end yet) is left for the next intake. Nothing is stored here."""
        cur = self.cursor()
        offset, lines = cur["offset"], cur["lines"]
        nfull = offset // BLOCK
        with open(ledger, "rb") as h:
            h.seek(nfull * BLOCK)
            buf = h.read()
        start_in_buf = offset - nfull * BLOCK
        end_in_buf = buf.rfind(b"\n") + 1
        if end_in_buf <= start_in_buf:
            end_in_buf = start_in_buf
        rows = []
        pos = start_in_buf
        while pos < end_in_buf:
            nl = buf.index(b"\n", pos)
            lines += 1
            raw = buf[pos:nl + 1]
            if raw.strip():
                rows.append((lines, nfull * BLOCK + pos, len(raw), json.loads(raw)))
            pos = nl + 1
        new_offset = nfull * BLOCK + end_in_buf
        new_full = new_offset // BLOCK
        blocks = [(ix, _sha(buf[(ix - nfull) * BLOCK:(ix - nfull + 1) * BLOCK])) for ix in range(nfull, new_full)]
        tail = buf[(new_full - nfull) * BLOCK:end_in_buf]
        return rows, {"offset": new_offset, "lines": lines, "tail_sha256": _sha(tail), "checks": cur["checks"] + 1}, blocks

    def advance(self, cursor: Mapping[str, Any], blocks: Iterable[tuple[int, str]]) -> None:
        self.db.executemany("INSERT INTO blocks(ix, sha256) VALUES (?, ?)", list(blocks))
        self.put("cursor", dict(cursor))

    # --- ledger rows ------------------------------------------------------------------------------------------------------------
    def run_rows(self, ledger: Path, run_id: str, skip_lines: Any = ()) -> list[tuple[int, dict[str, Any]]]:
        """The ledger rows of a run, by line. ``skip_lines``: lines the dataset does not take yet (CPD-0068: processed from a local
        unit, the raw data not preserved)."""
        out = []
        skip = frozenset(skip_lines)
        with open(ledger, "rb") as h:
            for line, offset, length in self.db.execute("SELECT line, offset, length FROM lrows WHERE run_id=? ORDER BY line", (run_id,)):
                if line in skip:
                    continue
                h.seek(offset)
                out.append((line, json.loads(h.read(length))))
        return out

    def row_at(self, ledger: Path, line: int) -> dict[str, Any]:
        offset, length = self.db.execute("SELECT offset, length FROM lrows WHERE line=?", (line,)).fetchone()
        with open(ledger, "rb") as h:
            h.seek(offset)
            return json.loads(h.read(length))

    # --- the text-reuse/2 index ---------------------------------------------------------------------------------------------------
    def reuse_add(self, dvid: str, *, outlet_id: str, body_text: str, published: str | None, fetched_at: str) -> list[int]:
        """``press.ReuseState.add`` on disk: the pairs a new document forms with the indexed ones (the same candidates, threshold
        and measured values). Returns the partners' row ids."""
        from .. import text_reuse as TR

        if self.db.execute("SELECT 1 FROM rdoc WHERE dvid=?", (dvid,)).fetchone():
            return []
        tokens = TR.words(body_text)
        if len(tokens) < TR.MIN_WORDS:
            return []
        grams = TR.shingles(tokens)
        sketch = sorted(grams)[:TR.SKETCH]
        shared: Counter = Counter()
        for v in sketch:
            shared.update(d for (d,) in self.db.execute("SELECT doc FROM rpost WHERE value=?", (_signed(v),)))
        cur = self.db.execute("INSERT INTO rdoc(dvid, outlet, ord_pub, fetched_at, nsh, canon, wc, sh) VALUES (?,?,?,?,?,?,?,?)",
                              (dvid, outlet_id, published or "9999", fetched_at, len(grams), TR.canonical_sha256(body_text),
                               zlib.compress(json.dumps(Counter(tokens), sort_keys=True).encode("utf-8")),
                               array("Q", sorted(grams)).tobytes()))
        me = cur.lastrowid
        partners = []
        for other, count in sorted(shared.items()):
            if count < TR.MIN_SHARED_SKETCH:
                continue
            (blob,) = self.db.execute("SELECT sh FROM rdoc WHERE id=?", (other,)).fetchone()
            theirs = array("Q")
            theirs.frombytes(blob)
            common = len(grams.intersection(theirs))
            a_in_b, b_in_a = common / len(grams), common / len(theirs)
            if min(len(grams), len(theirs)) and max(a_in_b, b_in_a) >= TR.MIN_CONTAINMENT \
                    and (a_in_b if len(grams) <= len(theirs) else b_in_a) >= TR.MIN_CONTAINMENT:
                self.db.execute("INSERT INTO rpair(a, b, common) VALUES (?, ?, ?)", (min(me, other), max(me, other), common))
                partners.append(other)
        self.db.executemany("INSERT INTO rpost(value, doc) VALUES (?, ?)", [(_signed(v), me) for v in sketch])
        return partners

    def reuse_partners(self, dvids: Iterable[str]) -> set[str]:
        """Every indexed document that forms a pair with one of ``dvids``."""
        out: set[str] = set()
        for d in dvids:
            row = self.db.execute("SELECT id FROM rdoc WHERE dvid=?", (d,)).fetchone()
            if not row:
                continue
            out.update(x for (x,) in self.db.execute(
                "SELECT r.dvid FROM rpair p JOIN rdoc r ON r.id = CASE WHEN p.a=? THEN p.b ELSE p.a END WHERE p.a=? OR p.b=?",
                (row[0], row[0], row[0])))
        return out

    def reuse_relations(self, subjects: Iterable[str], members: set[str]) -> list[dict[str, Any]]:
        """The ``text-reuse/2`` relations whose subject (the later document) is one of ``subjects`` and whose target is a member;
        the same rows as ``press.ReuseState.relations(members)`` restricted to these subjects."""
        from .. import text_reuse as TR

        def doc(rid):
            dvid, outlet, ord_pub, fetched_at, nsh, canon, wc = self.db.execute(
                "SELECT dvid, outlet, ord_pub, fetched_at, nsh, canon, wc FROM rdoc WHERE id=?", (rid,)).fetchone()
            return TR._Document(dvid, outlet, (ord_pub, fetched_at, dvid), range(nsh), (), canon,
                                Counter(json.loads(zlib.decompress(wc))))

        out = []
        for s in sorted(set(subjects)):
            row = self.db.execute("SELECT id FROM rdoc WHERE dvid=?", (s,)).fetchone()
            if not row:
                continue
            me = doc(row[0])
            for a, b, common in self.db.execute("SELECT a, b, common FROM rpair WHERE a=? OR b=?", (row[0], row[0])).fetchall():
                other = doc(b if a == row[0] else a)
                if other.document_id not in members or me.order <= other.order:
                    continue
                kind = TR.SYNDICATED if me.outlet_id != other.outlet_id else TR.DUPLICATE
                out.append(TR.ReuseIndex._relation_2(kind, me, other, common))
        out.sort(key=lambda r: (r["document_id"], r["target_document_id"]))
        return out

    def reuse_counts(self) -> dict[str, int]:
        return {t: self.db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("rdoc", "rpost", "rpair")}

    # --- the store's catalogues and the head binding ----------------------------------------------------------------------------
    def sync_catalogue(self, store) -> list[str]:
        """Add the catalogue of every segment the cache lacks (a new intake's, a compaction's); returns those segments. A
        catalogue is read through the store (its parts table hash-checked); segments are never removed from the cache (a retired
        object stays catalogued)."""
        known = {s for (s,) in self.db.execute("SELECT segment FROM seg")}
        added = []
        for sha, header in store.segments().items():
            if sha in known:
                continue
            parts = store.catalogue_parts(sha)
            self.db.executemany("INSERT INTO cat(segment, part_id, document_id, anchor, binds, rows, row_start) VALUES (?,?,?,?,?,?,?)",
                                [(sha, p["part_id"], p["document_id"], p.get("anchor"), json.dumps(p["binds"], sort_keys=True),
                                  int(p["rows"]), int(p["row_start"])) for p in parts])
            self.db.execute("INSERT INTO seg(segment, seq, parts_count) VALUES (?, ?, ?)", (sha, int(header["seq"]), len(parts)))
            added.append(sha)
        return added

    def parts_in(self, segments: Iterable[str]) -> set[str]:
        out: set[str] = set()
        for s in segments:
            out.update(p for (p,) in self.db.execute("SELECT part_id FROM cat WHERE segment=?", (s,)))
        return out

    def has_part(self, part_id: str) -> bool:
        return self.db.execute("SELECT 1 FROM cat WHERE part_id=? LIMIT 1", (part_id,)).fetchone() is not None

    def locations(self, part_id: str) -> list[tuple[str, int, int]]:
        """(segment, row_start, rows), newest first."""
        return self.db.execute("SELECT c.segment, c.row_start, c.rows FROM cat c JOIN seg s USING(segment) WHERE c.part_id=? "
                               "ORDER BY s.seq DESC", (part_id,)).fetchall()

    def catalogue(self, segment: str) -> list[dict[str, Any]]:
        return [{"part_id": p, "document_id": d, "anchor": a, "binds": json.loads(b), "rows": r, "row_start": s}
                for p, d, a, b, r, s in self.db.execute(
                    "SELECT part_id, document_id, anchor, binds, rows, row_start FROM cat WHERE segment=?", (segment,))]

    def catalogue_entries(self, segment: str, part_ids: Iterable[str]) -> list[dict[str, Any]]:
        """The catalogue entries of ``part_ids`` in ``segment`` (the parts not there are left out): what an incremental freeze
        validates, without the rest of the segment's catalogue."""
        ids = sorted(set(part_ids))
        out = []
        for i in range(0, len(ids), 500):
            chunk = ids[i:i + 500]
            out.extend({"part_id": p, "document_id": d, "anchor": a, "binds": json.loads(b), "rows": r, "row_start": s}
                       for p, d, a, b, r, s in self.db.execute(
                           "SELECT part_id, document_id, anchor, binds, rows, row_start FROM cat WHERE segment=? AND part_id IN "
                           f"({','.join('?' * len(chunk))})", (segment, *chunk)))
        return out

    def parts_count(self, segment: str) -> int:
        row = self.db.execute("SELECT parts_count FROM seg WHERE segment=?", (segment,)).fetchone()
        if row is None:
            raise WorkIndexError(f"segment {segment}: not in the catalogue cache")
        return int(row[0])

    def head_binding(self) -> dict[tuple[str, str, str], tuple[str, str, int, int, str | None, str | None]]:
        """(table, layer, key) -> (part id, segment, row_start, rows, layer_version, status) of the head state; the last two are
        the bound part's catalogue values (``None`` in an index migrated from schema /1 until a freeze fills them)."""
        return {(t, l, k): (p, s, a, n, v, st) for t, l, k, p, s, a, n, v, st in self.db.execute(
            "SELECT tbl, layer, key, pid, segment, row_start, rows, ver, status FROM bind")}

    @staticmethod
    def binding_digest(binding: Mapping[tuple[str, str, str], tuple]) -> str:
        """One SHA-256 over the head binding with its catalogue values, in key order: the validation record names it, and a carry
        is taken only from a stored binding with the same digest (a changed row in ``bind`` stops every carry)."""
        # one line per entry: the fields joined by US (0x1F), a missing value as NUL (neither occurs in an id or a version)
        lines = ["\x1f".join((*k, *("\x00" if x is None else str(x) for x in binding[k]))) for k in sorted(binding)]
        return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()

    def head_groups(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for t, k in self.db.execute("SELECT tbl, key FROM grp ORDER BY tbl, key"):
            out.setdefault(t, []).append(k)
        return out

    def set_head(self, binding: Mapping[tuple[str, str, str], tuple], groups: Mapping[str, Iterable[str]],
                 old: Mapping[tuple[str, str, str], tuple] | None = None) -> dict[str, int]:
        """Replace the stored head binding by the difference only (rows deleted and inserted are counted). A value is (part id,
        segment, row_start, rows[, layer_version, status])."""
        def six(v):
            v = tuple(v)
            return v + (None,) * (6 - len(v))

        old = self.head_binding() if old is None else old
        gone = [k for k in old if k not in binding or six(old[k]) != six(binding[k])]
        new = [(k, six(v)) for k, v in binding.items() if k not in old or six(old[k]) != six(v)]
        self.db.executemany("DELETE FROM bind WHERE tbl=? AND layer=? AND key=?", gone)
        self.db.executemany("INSERT INTO bind(tbl, layer, key, pid, segment, row_start, rows, ver, status) VALUES (?,?,?,?,?,?,?,?,?)",
                            [(*k, *v) for k, v in new])
        self.db.execute("DELETE FROM grp")
        self.db.executemany("INSERT INTO grp(tbl, key) VALUES (?, ?)", [(t, k) for t, keys in groups.items() for k in keys])
        return {"bind_deleted": len(gone), "bind_inserted": len(new)}

    # --- the journal ------------------------------------------------------------------------------------------------------------
    def begun(self) -> dict[str, Any] | None:
        """The newest begun entry; ``kind`` is added when the entry was begun with one (``restate``: a declared status change,
        resumed only by ``restate.restate_status``; an intake's entry has none)."""
        row = self.db.execute("SELECT intake_no, state_id, cursor_from, detail FROM journal WHERE status='BEGUN' "
                              "ORDER BY intake_no DESC").fetchone()
        if not row:
            return None
        out = {"intake_no": row[0], "state_id": row[1], "cursor_from": row[2]}
        kind = (json.loads(row[3]) if row[3] else {}).get("kind")
        if kind:
            out["kind"] = kind
        return out

    def journal_begin(self, state_id: str, cursor_from: int, *, kind: str | None = None) -> int:
        cur = self.db.execute("INSERT INTO journal(state_id, status, cursor_from, detail) VALUES (?, 'BEGUN', ?, ?)",
                              (state_id, cursor_from, json.dumps({"kind": kind}) if kind else None))
        return int(cur.lastrowid)

    def journal_end(self, intake_no: int, status: str, cursor_to: int | None, detail: Mapping[str, Any] | None = None) -> None:
        self.db.execute("UPDATE journal SET status=?, cursor_to=?, detail=? WHERE intake_no=?",
                        (status, cursor_to, json.dumps(detail or {}, sort_keys=True), intake_no))


__all__ = ["WorkIndex", "LedgerChanged", "WorkIndexError", "BLOCK", "SCHEMA"]
