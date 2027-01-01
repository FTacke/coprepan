"""May this component be used? Read from ``approval`` in ``INSTRUMENT.json`` and nothing else.

Three statements are kept apart for every group of rules: ``qualification`` (did an expert's review meet its criterion), ``ai_evaluation`` (what language
models found; never a qualification) and ``operator_approval`` (the project lead takes the group over for the general annotation although the criterion was
missed or not asked). An approval names the component by id and digest, so it ends with the next change of the rules: ``bundle.py seal`` never writes it.
Whether a corpus produces with the component is not said here; that is the corpus' own switch.
"""

from __future__ import annotations

from typing import Any, Mapping

MET = "MET"
#: what a review can have said without the rules being shut out for good; anything else is refused
NOT_MET = frozenset({"MISSED", "NOT_REVIEWED"})


def refusal(instrument: Mapping[str, Any], name: str) -> str | None:
    """Why the component ``name`` may not be used, or ``None``."""
    if "-candidate" in str(instrument.get("id") or "-candidate"):
        return f"{instrument.get('id')} is a candidate"
    part, given = (instrument.get("components") or {}).get(name), (instrument.get("approval") or {}).get(name)
    if not part or not part.get("sha256"):
        return f"{name}: the instrument has no such component"
    if not given:
        return f"{name}: no approval is stated"
    if (given.get("component"), given.get("component_sha256")) != (part["id"], part["sha256"]):
        return f"{name}: the approval is for {given.get('component')} with another content"
    groups = given.get("groups") or {}
    if not groups:
        return f"{name}: the approval names no group of rules"
    off = set(part.get("rules_off") or ())
    for group, stated in sorted(groups.items()):
        if stated.get("rules") and set(stated["rules"]) <= off:                  # a group whose rules are all switched off needs nothing
            continue
        if stated.get("qualification") == MET:
            continue
        if stated.get("qualification") not in NOT_MET:
            return f"{name}: {group}: unknown qualification {stated.get('qualification')}"
        operator = stated.get("operator_approval") or {}
        if not all(operator.get(key) for key in ("decision", "date", "scope")):
            return f"{name}: {group}: criterion {stated['qualification']} and no approval of the operator"
    return None
