"""``own-editorial-material/1`` -- the admission condition of an outlet, made effective (CPD-0064 point 3, CPD-0080 point 8).

An outlet whose registry entry says ``editorial_profile.admission_condition = own_editorial_material_only`` gives a document to
CORE **only with positive evidence that it is the outlet's own editorial material**. The gate is independent of the CORE rule set
and applies under every one of them. It fails closed:

* a page the publisher itself files as opinion or guest writing is **rejected** (:data:`NOT_OWN`); no verdict overrides that;
* a recorded review verdict ``not_own_editorial`` rejects, ``own_editorial`` admits;
* everything else is **held** as ``UNSURE`` with the named reason :data:`UNPROVEN`.

No publisher statement proves own authorship on its own. A personal byline and a news category do not (Chiapas Paralelo files a
short story under its news category with a byline), so there is no automatic admission.

**Verdicts** are recorded in ``config/validation/own_material_verdicts.json`` (who, when, on what evidence), appended by
``scripts/record_own_material_verdict.py``, never edited: the latest entry of a document **and its BODY text** holds, except that a
person's verdict is not overridden by an agent's (CPD-0084). ``reviewed_by`` names an entry of the reviewer register
``config/validation/reviewers.json``; a verdict by anyone else is a refusal. A changed text is a new question. A verdict takes effect on a document by processing it again by name (targeted reprocessing); a withdrawn
admission also takes the document out of exports, the CSD and the stock at their next run (:func:`blocks`).
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping
from urllib.parse import urlsplit

GATE_VERSION = "own-editorial-material/1"
CONDITION = "own_editorial_material_only"
VERDICTS_PATH = "config/validation/own_material_verdicts.json"
VERDICTS_SCHEMA = "coprepan-own-material-verdicts/v1"
REVIEWERS_PATH = "config/validation/reviewers.json"
REVIEWERS_SCHEMA = "coprepan-reviewers/v1"
HUMAN, AGENT = "human", "agent"
UNPROVEN = "own_authorship_unproven"
NOT_OWN = "not_own_editorial_material"
OWN, NOT_OWN_VERDICT = "own_editorial", "not_own_editorial"
ADMIT, HOLD, EXCLUDE = "admit", "hold", "exclude"
REASONS = {NOT_OWN: "the publisher files the page as opinion or guest writing, or a recorded review found it is not own editorial material"}
UNSURE_REASONS = {UNPROVEN: "the outlet is admitted for its own editorial material only and this document's authorship is not proven"}
_REPOSITORY = Path(__file__).resolve().parents[2]
_ENTRY = ("outlet_id", "fetch_id", "document_id", "body_canonical_sha256", "verdict", "reviewed_by", "reviewed_at", "evidence")
_HEX = re.compile(r"[0-9a-f]{64}")

# outlet -> (path prefixes, category classes of the post) by which the publisher itself files opinion and guest writing
PUBLISHER_EXCLUSIONS: Mapping[str, tuple[tuple[str, ...], frozenset[str]]] = {
    "mx_chiapas_paralelo": (("/opinion/",), frozenset({"category-opinion", "category-invitados"})),
}


class VerdictError(ValueError):
    """The verdict register is missing or not this schema -- a refusal, never an empty register."""


def conditioned_outlets(registry: Any) -> frozenset[str]:
    """The outlets of a registry that are admitted for own editorial material only."""
    from . import registry as R  # noqa: PLC0415

    return frozenset(oid for oid, outlet in registry.outlets.items() if R.profile_of(outlet)["admission_condition"] == CONDITION)


def state(registry: Any, root: Path = _REPOSITORY) -> tuple[frozenset[str], list[dict[str, str]]]:
    """``(conditioned outlets, verdicts)``, what every caller of the gate needs once per run. The register is read only where
    an outlet carries the condition -- and then it must be there."""
    conditioned = conditioned_outlets(registry)
    return conditioned, load_verdicts(root) if conditioned else []


def check_entry(entry: Any) -> dict[str, str]:
    """One verdict entry, complete and well formed, or a refusal."""
    if not isinstance(entry, dict) or set(entry) != set(_ENTRY):
        raise VerdictError(f"{VERDICTS_PATH}: an entry has exactly {list(_ENTRY)}")
    if not all(isinstance(entry[k], str) and entry[k].strip() for k in _ENTRY):
        raise VerdictError(f"{VERDICTS_PATH}: every field of an entry is a non-empty string")
    if entry["verdict"] not in (OWN, NOT_OWN_VERDICT):
        raise VerdictError(f"{VERDICTS_PATH}: verdict is {OWN!r} or {NOT_OWN_VERDICT!r}")
    if not _HEX.fullmatch(entry["body_canonical_sha256"]):
        raise VerdictError(f"{VERDICTS_PATH}: body_canonical_sha256 is a sha256 hex digest")
    if not entry["document_id"].startswith(entry["outlet_id"] + ":"):
        raise VerdictError(f"{VERDICTS_PATH}: {entry['document_id']!r} is not a document of {entry['outlet_id']}")
    try:
        when = datetime.fromisoformat(entry["reviewed_at"].replace("Z", "+00:00"))
    except ValueError:
        raise VerdictError(f"{VERDICTS_PATH}: reviewed_at is an ISO 8601 instant") from None
    if when.tzinfo is None:
        raise VerdictError(f"{VERDICTS_PATH}: reviewed_at states its time zone")
    return dict(entry)


def load_reviewers(root: Path = _REPOSITORY) -> dict[str, str]:
    """``{reviewer_id: kind}`` of the reviewer register."""
    path = root / REVIEWERS_PATH
    if not path.is_file():
        raise VerdictError(f"{REVIEWERS_PATH}: missing -- the reviewer register is required")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != REVIEWERS_SCHEMA or not isinstance(data.get("reviewers"), list):
        raise VerdictError(f"{REVIEWERS_PATH}: not a {REVIEWERS_SCHEMA} register")
    found: dict[str, str] = {}
    for entry in data["reviewers"]:
        if not (isinstance(entry, dict) and set(entry) == {"reviewer_id", "kind", "registered_by", "registered_at"}
                and all(isinstance(v, str) and v.strip() for v in entry.values()) and entry["kind"] in (HUMAN, AGENT)
                and entry["reviewer_id"] not in found):
            raise VerdictError(f"{REVIEWERS_PATH}: a reviewer has a unique reviewer_id, a kind (human or agent), registered_by and registered_at")
        found[entry["reviewer_id"]] = entry["kind"]
    return found


def load_verdicts(root: Path = _REPOSITORY) -> list[dict[str, str]]:
    path = root / VERDICTS_PATH
    if not path.is_file():
        raise VerdictError(f"{VERDICTS_PATH}: missing -- the verdict register is required")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != VERDICTS_SCHEMA or not isinstance(data.get("verdicts"), list):
        raise VerdictError(f"{VERDICTS_PATH}: not a {VERDICTS_SCHEMA} register")
    reviewers = load_reviewers(root)
    verdicts = [check_entry(entry) for entry in data["verdicts"]]
    for entry in verdicts:
        if entry["reviewed_by"] not in reviewers:
            raise VerdictError(f"{VERDICTS_PATH}: {entry['reviewed_by']!r} is not in the reviewer register")
        entry["reviewer_kind"] = reviewers[entry["reviewed_by"]]
    return verdicts


def standing_verdict(verdicts: Iterable[Mapping[str, str]], document_id: str | None, body_sha256: str | None) -> dict[str, str] | None:
    """The verdict that holds for this document with this BODY text: the latest of a person, else the latest, or ``None``."""
    found = person = None
    for entry in verdicts:
        if document_id and entry["document_id"] == document_id and entry["body_canonical_sha256"] == body_sha256:
            found = dict(entry)
            if entry.get("reviewer_kind") == HUMAN:
                person = found
    return person or found


def publisher_marks(outlet_id: str, url: str | None, html: str | None) -> list[str]:
    """The publisher's own marks by which a page is opinion or guest writing. Only the classes of the post the page is about
    are read (WordPress ``postid-N`` of ``<body>``), not those of the teasers beside it."""
    paths, classes = PUBLISHER_EXCLUSIONS.get(outlet_id, ((), frozenset()))
    path = urlsplit(url or "").path
    marks = [f"path:{prefix}" for prefix in paths if path.startswith(prefix)]
    post = re.search(r"<body\b[^>]*\bclass\s*=\s*\"[^\"]*\bpostid-(\d+)\b", html or "", re.I)
    if post and classes:
        for found in re.findall(r"\bclass\s*=\s*\"([^\"]*)\"", html or "", re.I):
            tokens = set(found.split())
            if f"post-{post.group(1)}" in tokens:
                marks += [f"class:{name}" for name in sorted(tokens & classes) if f"class:{name}" not in marks]
    return marks


def judge(outlet_id: str, *, conditioned: frozenset[str], verdicts: Iterable[Mapping[str, str]], document_id: str | None,
          body_sha256: str | None, url: str | None, html: str | None) -> dict[str, Any] | None:
    """The gate's answer for one document, or ``None`` when the outlet carries no admission condition."""
    if outlet_id not in conditioned:
        return None
    marks = publisher_marks(outlet_id, url, html)
    verdict = standing_verdict(verdicts, document_id, body_sha256)
    if marks:
        decision, reason = EXCLUDE, NOT_OWN
    elif verdict is None:
        decision, reason = HOLD, UNPROVEN
    elif verdict["verdict"] == OWN:
        decision, reason = ADMIT, None
    else:
        decision, reason = EXCLUDE, NOT_OWN
    return {"gate": GATE_VERSION, "condition": CONDITION, "decision": decision, "reason": reason, "publisher_marks": marks,
            "verdict": verdict}


def apply(core: dict[str, Any], admission: Mapping[str, Any] | None) -> dict[str, Any]:
    """The CORE record of a ledger row with the gate's answer in it: an admitted document keeps the rule set's decision, a held
    one is at best ``UNSURE``, an excluded one is ``REJECT``. Both carry the named reason."""
    if admission is None or admission["decision"] == ADMIT:
        return core
    reasons, unsure = list(core.get("reasons") or ()), list(core.get("unsure") or ())
    (reasons if admission["decision"] == EXCLUDE else unsure).append(admission["reason"])
    return {**core, "reasons": reasons, "unsure": unsure, "decision": "REJECT" if reasons else "UNSURE"}


def outdated(row: Mapping[str, Any], *, conditioned: frozenset[str], verdicts: Iterable[Mapping[str, str]]) -> bool:
    """Whether a ledger row of a conditioned outlet was made without the gate, or under another verdict than the standing one:
    processing it again by name would answer it anew. A row without a BODY (not extractable) has no question to answer."""
    if row.get("outlet_id") not in conditioned or not row.get("body_canonical_sha256"):
        return False
    admission = row.get("admission")
    if not admission:
        return True
    return admission.get("verdict") != standing_verdict(verdicts, row.get("document_id"), row.get("body_canonical_sha256"))


def blocks(row: Mapping[str, Any], *, conditioned: frozenset[str], verdicts: Iterable[Mapping[str, str]]) -> bool:
    """Whether an annotated ledger row may **not** be taken into an export, a CSD state or the stock: its outlet carries the
    condition and the row was not admitted by the gate, or the admission no longer stands."""
    if row.get("outlet_id") not in conditioned:
        return False
    if (row.get("admission") or {}).get("decision") != ADMIT:
        return True
    verdict = standing_verdict(verdicts, row.get("document_id"), row.get("body_canonical_sha256"))
    return verdict is None or verdict["verdict"] != OWN


__all__ = ["GATE_VERSION", "CONDITION", "VERDICTS_PATH", "VERDICTS_SCHEMA", "UNPROVEN", "NOT_OWN", "OWN", "NOT_OWN_VERDICT",
           "ADMIT", "HOLD", "EXCLUDE", "REASONS", "UNSURE_REASONS", "PUBLISHER_EXCLUSIONS", "VerdictError",
           "conditioned_outlets", "state", "check_entry", "load_reviewers", "load_verdicts", "REVIEWERS_PATH", "REVIEWERS_SCHEMA",
           "HUMAN", "AGENT", "standing_verdict", "publisher_marks", "judge", "apply",
           "outdated", "blocks"]
