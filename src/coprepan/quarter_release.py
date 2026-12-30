"""A release of the collection for one quarter, and the check of each window against it.

An intake authorisation covers one intake: one plan, one start (``intake.check_authorization``). A collection that runs window after
window would need the operator's written release every few days. The quarter release states once what the operator released for a
quarter; each window still has its own write-once authorisation record, which names the release by digest and must stay inside it.

The release alone starts nothing and arms nothing. It adds no permission to a window record: it is a second set of limits the window
has to pass. A record that names no release is judged as before.

Counted against the quarter are the **ceilings** of the window records that name the release, not the requests they used: what a
record permitted, whether or not it was spent. That needs no runtime state and cannot be exceeded by a crashed or restarted window.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import intake, quota
from .canonical import sha256_bytes

SCHEMA = "coprepan-quarter-release/v1"
RELEASE_RECORDS = "config/intake/releases"
_KEYS = {"schema", "release_id", "issued_by", "issued_on", "issued_to", "quarter", "valid_from", "valid_until", "policy_versions",
         "source", "limits", "outlets", "conditions"}
_LIMITS = {"windows_max", "total_requests_quarter", "per_window"}
_PER_WINDOW = ("duration_seconds", "item_requests_per_outlet", "item_requests_per_outlet_hour", "item_requests_per_origin",
               "total_requests", "requests_per_window", "transport_requests_per_outlet", "transport_requests_per_origin")
_QUARTER = re.compile(r"^(\d{4})-Q([1-4])$")


def quarter_days(label: str) -> tuple[date, date]:
    """The first and the last day of ``YYYY-Qn``."""
    found = _QUARTER.match(label or "")
    if not found:
        raise intake.IntakeStopped("a quarter is written YYYY-Qn")
    year, number = int(found.group(1)), int(found.group(2))
    first = date(year, 3 * number - 2, 1)
    following = date(year + 1, 1, 1) if number == 4 else date(year, 3 * number + 1, 1)
    return first, following - timedelta(days=1)


def _day(value: Any, name: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError) as error:
        raise intake.IntakeStopped(f"{name} is a date") from error


def _count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def validate_release(release: Any) -> None:
    """The form of a quarter release record."""
    if not isinstance(release, Mapping) or set(release) != _KEYS:
        raise intake.IntakeStopped(f"a quarter release has exactly the fields {sorted(_KEYS)}")
    if release["schema"] != SCHEMA:
        raise intake.IntakeStopped(f"not a record of {SCHEMA}")
    for name in ("release_id", "issued_by", "issued_to"):
        if not isinstance(release[name], str) or not release[name].strip() or release[name] == "NOT_ISSUED":
            raise intake.IntakeStopped(f"{name} is stated")
    _day(release["issued_on"], "issued_on")
    first, last = quarter_days(release["quarter"])
    begins, ends = _day(release["valid_from"], "valid_from"), _day(release["valid_until"], "valid_until")
    if not first <= begins <= ends <= last:
        raise intake.IntakeStopped("a quarter release is valid within its own quarter")
    source = release["source"]
    if not isinstance(source, Mapping) or not str(source.get("commission") or "").strip() or source.get("commission") == "NOT_ISSUED":
        raise intake.IntakeStopped("a quarter release names the commission it rests on")
    if not isinstance(release["policy_versions"], list) or not release["policy_versions"] or not isinstance(release["conditions"], list):
        raise intake.IntakeStopped("a quarter release names the policy versions it holds under, and its conditions")
    outlets = release["outlets"]
    if not isinstance(outlets, list) or not outlets or len(set(outlets)) != len(outlets) or not all(isinstance(o, str) and o for o in outlets):
        raise intake.IntakeStopped("a quarter release names its outlets, each once")
    limits = release["limits"]
    if (not isinstance(limits, Mapping) or set(limits) != _LIMITS or not _count(limits["windows_max"])
            or not _count(limits["total_requests_quarter"]) or not isinstance(limits["per_window"], Mapping)
            or set(limits["per_window"]) != set(_PER_WINDOW) or not all(_count(v) for v in limits["per_window"].values())):
        raise intake.IntakeStopped("the limits of a quarter release are windows_max, total_requests_quarter and every per_window ceiling")


def release_reference(record: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The release a window record names, or ``None`` for a record that stands on its own."""
    reference = record.get("source", {}).get("quarter_release")
    if reference is None:
        return None
    if (not isinstance(reference, Mapping) or set(reference) != {"record", "sha256"}
            or not str(reference["record"]).startswith(RELEASE_RECORDS + "/") or ".." in str(reference["record"])):
        raise intake.IntakeStopped(f"a window names its release as {{record: {RELEASE_RECORDS}/…, sha256}}")
    return reference


def check_window(release: Mapping[str, Any], record: Mapping[str, Any], plan: Mapping[str, Any], *,
                 other_records: Sequence[Mapping[str, Any]], today: date) -> None:
    """Whether this window stays inside the release. ``other_records`` are the other authorisation records that name it."""
    validate_release(release)
    intake.validate_authorization(record)
    if record["issued_by"] != release["issued_by"]:
        raise intake.IntakeStopped("the window is not issued by who issued the release")
    begins, ends = _day(release["valid_from"], "valid_from"), _day(release["valid_until"], "valid_until")
    if not begins <= today <= ends:
        raise intake.IntakeStopped(f"the release is valid from {begins} to {ends}; today is {today}")
    ceilings = record["intake"]["ceilings"]
    last_day = today + timedelta(seconds=ceilings["duration_seconds"])
    if last_day > ends + timedelta(days=1) or _day(record["valid_until"], "valid_until") > ends:
        raise intake.IntakeStopped("the window would reach past the end of the release")
    if not set(record["policy_versions"]) <= set(release["policy_versions"]):
        raise intake.IntakeStopped("the window names a policy version the release does not")
    outside = sorted({outlet["outlet_id"] for outlet in plan["outlets"]} - set(release["outlets"]))
    if outside:
        raise intake.IntakeStopped(f"the plan names outlets the release does not: {outside}")
    ceiling = quota.ceiling_for(release["quarter"])
    if ceiling is not None:
        stated = plan.get("budget", {}).get("ceiling_body_words_per_country")
        if (plan.get("quota") or {}).get("quarter") != release["quarter"] or not stated or stated > ceiling:
            raise intake.IntakeStopped(f"a plan of {release['quarter']} carries its quota block and a ceiling of at most {ceiling} "
                                       "BODY words per country (CPD-0092)")
    over = sorted(name for name, value in ceilings.items() if value > release["limits"]["per_window"][name])
    if over:
        raise intake.IntakeStopped(f"the window exceeds the release's ceiling per window: {', '.join(over)}")
    if set(ceilings) != set(release["limits"]["per_window"]):
        raise intake.IntakeStopped("a window under a release states every ceiling the release states")
    if any(other["intake"]["intake_id"] == record["intake"]["intake_id"] for other in other_records):
        raise intake.IntakeStopped("another record under this release names the same intake")
    windows = len(other_records) + 1
    if windows > release["limits"]["windows_max"]:
        raise intake.IntakeStopped(f"the release allows {release['limits']['windows_max']} windows; this would be number {windows}")
    total = ceilings["total_requests"] + sum(other["intake"]["ceilings"]["total_requests"] for other in other_records)
    if total > release["limits"]["total_requests_quarter"]:
        raise intake.IntakeStopped(f"the windows under the release would permit {total} requests; it releases "
                                   f"{release['limits']['total_requests_quarter']} for the quarter")


def check_record_in_checkout(run: Any, repository: Path, record: Mapping[str, Any], record_relative: str,
                             plan: Mapping[str, Any], today: date) -> Mapping[str, Any] | None:
    """The gate of a start: load the release the record names, written once and by digest, and check the window against it.

    Returns the release, or ``None`` for a record that names none."""
    reference = release_reference(record)
    if reference is None:
        return None
    relative = str(reference["record"])
    commits = run("git", "log", "--format=%H", "--", relative, capture=True).split()
    if len(commits) != 1:
        raise intake.IntakeStopped(f"a quarter release is written once: {len(commits)} commits touched {relative}")
    release_bytes = (repository / relative).read_bytes()
    if sha256_bytes(release_bytes) != reference["sha256"]:
        raise intake.IntakeStopped("the release is not the one the window names (digest)")
    release = json.loads(release_bytes.decode("utf-8"))
    others = []
    for path in sorted((repository / intake.AUTHORIZATION_RECORDS).glob("*.json")):
        if path.relative_to(repository).as_posix() == record_relative:
            continue
        other = json.loads(path.read_text(encoding="utf-8"))
        named = release_reference(other) if isinstance(other.get("source"), Mapping) else None
        if named is not None and named["record"] == relative:
            others.append(other)
    check_window(release, record, plan, other_records=others, today=today)
    return release
