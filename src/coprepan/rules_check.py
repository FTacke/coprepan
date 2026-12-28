"""The human check of the CORE and extraction rules of 2026-12-25 and 2026-12-26 (CPD-0073, CPD-0076): what a page belongs to,
how many of each stratum are drawn, and what a person's answers say. Pure: no file, no rule, no model.

**Domains.** Every unit is a document of the processing ledger:

* ``removed`` -- the earlier rules (``content-quality/5``) accept it and the adopted ones do not; ``family`` names the change;
* ``admitted`` -- the adopted rules accept it and the earlier ones did not;
* ``kept`` -- accepted by both: the control of what the changes did **not** remove;
* ``kept_doubtful`` -- kept, but a failed rule or La Vanguardia's address mark matches it (release limitations, section 2);
* ``marked`` -- archive material, kept and marked;
* ``short`` -- rejected for its length alone (the 150-word threshold; not a changed rule).

A stratum is a family at one outlet (small outlets of a family pooled). Inside a stratum the units are ordered by a digest of the
seed and the unit, the first ``n`` are drawn, and each has the inclusion probability ``n / N``.

**Estimates** are design-weighted (:mod:`coprepan.survey_stats`) with the finite population correction of each stratum. Nothing is
estimated unless every case of the package has a closed, blind answer.
"""

from __future__ import annotations

import hashlib
import math
from collections import Counter, defaultdict
from typing import Any, Mapping, Sequence

from . import survey_stats as SS

DESIGN_SCHEMA = "coprepan-rules-check-design/v1"
FRAME_SCHEMA = "coprepan-rules-check-frame/v1"
RESULT_SCHEMA = "coprepan-rules-check-result/v1"
TASK_POPULATION = "rules-check-population"
TASK_BODY = "rules-check-body"
OTHER_OUTLETS = "otros"
ACCEPT = "ACCEPT"

# the families of the two domains a rule change made, and the codebook/4 categories that agree with each
FAMILY_CATEGORIES: Mapping[str, frozenset[str]] = {
    "service_page": frozenset({"other_non_editorial"}),
    "paid_notice": frozenset({"other_non_editorial", "commercial_or_paid"}),
    "paid_section": frozenset({"commercial_or_paid"}),
    "paid_label": frozenset({"commercial_or_paid"}),
    "semana_support_line": frozenset({"commercial_or_paid"}),
    "reader_contribution": frozenset({"reader_contribution"}),
    "company_release": frozenset({"company_release", "commercial_or_paid"}),
    "commercial_content": frozenset({"commercial_or_paid", "company_release"}),
}
REMOVED, ADMITTED, KEPT, DOUBTFUL, MARKED, SHORT = "removed", "admitted", "kept", "kept_doubtful", "marked", "short"
DOMAINS = (REMOVED, ADMITTED, KEPT, DOUBTFUL, MARKED, SHORT)


class CheckError(ValueError):
    """A refusal: a design that cannot be drawn, answers that are missing or not blind."""


def classify(earlier: Mapping[str, Any], first: Mapping[str, Any], now: Mapping[str, Any]) -> tuple[str, str] | None:
    """``(domain, family)`` of a page from its decisions under the earlier rules (``/5``), under the rules of 25 December (``/9``)
    and under the adopted ones; ``None``: neither the earlier nor the adopted rules accept it (the changes decided nothing for
    it). A removal belongs to the change that made it first: a page that ``/9`` removes is a removal of 25 December also where a
    rule of 26 December matches it too. Each argument: ``{"decision", "reasons", "evidence"?}``."""
    before, after = earlier["decision"] == ACCEPT, now["decision"] == ACCEPT
    if before and after:
        return KEPT, KEPT
    if after:
        relaxed = (now.get("evidence") or {}).get("declaration_not_a_restriction")
        return ADMITTED, "access_relaxation" if relaxed else "false_exclusion_corrected"
    if not before:
        return None
    by = first if first["decision"] != ACCEPT else now
    added = set(by.get("reasons") or ()) - set(earlier.get("reasons") or ())
    evidence = by.get("evidence") or {}
    for reason, family in (("service_page", "service_page"), ("not_editorial_page", "paid_notice")):
        if reason in added:
            return REMOVED, family
    if "sponsored" in added:
        if by is first:                                  # 25 December: an address of a paid or brand section, or a page label
            return REMOVED, "paid_label" if evidence.get("paid_labels") and not evidence.get("paid_family") else "paid_section"
        return REMOVED, "semana_support_line" if "semana_supported_content" in (evidence.get("paid_labels") or ()) else "other_change"
    for reason in ("reader_contribution", "company_release", "commercial_content"):
        if reason in added:
            return REMOVED, reason
    return REMOVED, "other_change"


def digest_order(seed: int, salt: str, unit: str) -> str:
    return hashlib.sha256(f"{seed}|{salt}|{unit}".encode("utf-8")).hexdigest()


def allocate(sizes: Mapping[str, int], n: int, *, minimum: int = 2) -> dict[str, int]:
    """``n`` units over strata of these sizes: every stratum its minimum (or all it has), the rest proportional to the size by
    largest remainder, never more than a stratum holds."""
    out = {k: min(minimum, v) for k, v in sizes.items()}
    total = min(n, sum(sizes.values()))
    while sum(out.values()) < total:
        # the stratum furthest below its proportional share takes the next unit
        best = max((k for k in sizes if out[k] < sizes[k]), key=lambda k: (total * sizes[k] / sum(sizes.values()) - out[k], k))
        out[best] += 1
    return out


def stratify(units: Sequence[Mapping[str, Any]], n: int, *, label: str, minimum: int = 2) -> dict[str, list[Mapping[str, Any]]]:
    """The strata of one family: an outlet is a stratum of its own when its proportional share of ``n`` reaches ``minimum``;
    the others are pooled. All units, grouped; nothing is drawn here."""
    by_outlet: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for u in units:
        by_outlet[u["outlet_id"]].append(u)
    total = len(units)
    out: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for outlet, members in sorted(by_outlet.items()):
        own = total <= n or n * len(members) / total >= minimum
        out[f"{label}|{outlet if own else OTHER_OUTLETS}"].extend(members)
    return dict(out)


def draw_family(units: Sequence[Mapping[str, Any]], n: int, *, label: str, domain: str, family: str, seed: int,
                strata: Mapping[str, Sequence[Mapping[str, Any]]] | None = None, per_stratum: Mapping[str, int] | None = None
                ) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """``n`` units of one family: ``(cases, the strata record)``. ``strata``/``per_stratum`` replace the default grouping by
    outlet and the default allocation."""
    if not units or n <= 0:
        return [], {}
    strata = strata or stratify(units, n, label=label)
    per_stratum = per_stratum or allocate({k: len(v) for k, v in strata.items()}, n)
    cases, record = [], {}
    for name, members in sorted(strata.items()):
        take = per_stratum[name]
        if take < 1:
            raise CheckError(f"{name}: a stratum of the frame without a draw has no estimate")
        chosen = sorted(members, key=lambda u: digest_order(seed, name, u["unit"]))[:take]
        record[name] = {"domain": domain, "family": family, "N": len(members), "n": len(chosen)}
        cases += [{**u, "domain": domain, "family": family, "stratum": name, "N": len(members), "n": len(chosen),
                   "inclusion_probability": len(chosen) / len(members)} for u in chosen]
    return cases, record


# --- scoring -----------------------------------------------------------------------------------------------------------------


def require_complete(case_ids: Sequence[str], export: Mapping[str, Any], *, include_not_blind: bool = False) -> None:
    """Refuse unless every case of the package is closed, answered blind (never in diagnostic mode)."""
    closed = {c["case_id"]: c for c in export["cases"]}
    missing = sorted(set(case_ids) - set(closed))
    if missing:
        raise CheckError(f"{len(missing)} of {len(case_ids)} cases are not closed (first: {', '.join(missing[:8])}) -- nothing is "
                         "reported while answers are missing")
    diagnostic = sorted(c for c, x in closed.items() if x["mode"] == "diagnostic")
    if diagnostic:
        raise CheckError(f"{len(diagnostic)} case(s) judged with the machine labels visible (diagnostic mode): never scored")
    seen = sorted(c for c, x in closed.items() if not x["blind"])
    if seen and not include_not_blind:
        raise CheckError(f"{len(seen)} case(s) changed after the machine labels were shown (first: {', '.join(seen[:8])}): pass "
                         "--include-not-blind to report them as not blind")


def _estimate(rows: Sequence[Mapping[str, Any]], outcome) -> dict[str, Any]:
    y = [1.0 if outcome(r) else 0.0 for r in rows]
    out = SS.proportion(y, weights=[r["N"] / r["n"] for r in rows], strata=[r["stratum"] for r in rows],
                        fpc={r["stratum"]: r["n"] / r["N"] for r in rows})
    frame = sum({r["stratum"]: r["N"] for r in rows}.values())
    p = out.get("estimate")
    return {"sample_yes": int(sum(y)), "sample_n": len(y), "frame_documents": frame, "estimate": p,
            "interval_95": out.get("interval"), "estimated_documents": None if p is None else round(p * frame),
            **({"note": out["note"]} if out.get("note") else {}),
            **({"singleton_strata": out["singleton_strata"]} if out.get("singleton_strata") else {})}


def _core(value: str):
    return lambda r: r["core"] == value


# per domain: the measures, and what each one means for the rules
MEASURES = {
    REMOVED: {"wrongly_removed (CORE ja)": _core("yes"), "rightly_removed (CORE nein)": _core("no"), "unsure": _core("unsure"),
              "category_agrees_with_rule": lambda r: r["category"] in FAMILY_CATEGORIES.get(r["family"], ())},
    ADMITTED: {"wrongly_admitted (CORE nein)": _core("no"), "rightly_admitted (CORE ja)": _core("yes"), "unsure": _core("unsure"),
               "not_complete": lambda r: not r["complete"]},
    KEPT: {"missed_by_the_rules (CORE nein)": _core("no"), "rightly_kept (CORE ja)": _core("yes"), "unsure": _core("unsure"),
           "not_editorial_category": lambda r: r["category"] not in ("editorial", "archive_material", "unsure")},
    DOUBTFUL: {"missed_by_the_rules (CORE nein)": _core("no"), "rightly_kept (CORE ja)": _core("yes"), "unsure": _core("unsure")},
    MARKED: {"is_archive_material": lambda r: r["category"] == "archive_material", "CORE ja": _core("yes")},
    SHORT: {"editorial_and_complete": lambda r: r["category"] == "editorial" and r["complete"], "CORE ja": _core("yes")},
}


def score_population(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """``rows``: one per case -- ``case_id, domain, family, stratum, N, n, category, core, complete``."""
    out: dict[str, Any] = {"domains": {}, "strata": {}}
    for domain in DOMAINS:
        members = [r for r in rows if r["domain"] == domain]
        if not members:
            continue
        entry = {"all": {name: _estimate(members, f) for name, f in MEASURES[domain].items()}, "families": {}}
        for family in sorted({r["family"] for r in members}):
            part = [r for r in members if r["family"] == family]
            entry["families"][family] = {name: _estimate(part, f) for name, f in MEASURES[domain].items()}
        out["domains"][domain] = entry
    by_stratum: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for r in rows:
        by_stratum[r["stratum"]].append(r)
    for name, members in sorted(by_stratum.items()):
        out["strata"][name] = {"N": members[0]["N"], "n": members[0]["n"], "judged": len(members),
                               "core": dict(sorted(Counter(r["core"] for r in members).items())),
                               "category": dict(sorted(Counter(r["category"] for r in members).items()))}
    return out


def score_body(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The extraction change (``article_html/0.4.4`` against ``0.4.2``) on the judged blocks. ``rows``: one per case --
    ``case_id, family, stratum, N, n, complete, blocks: [{"human", "new", "old", "words"}]`` (``new``/``old``: the block is in
    the BODY of 0.4.4 / 0.4.2)."""
    def has(predicate):
        return lambda r: any(predicate(b) for b in r["blocks"])

    measures = {
        "added_block_is_foreign (false positive of the change)": has(lambda b: b["new"] and not b["old"] and b["human"] == "foreign"),
        "added_block_is_article (what the change recovers)": has(lambda b: b["new"] and not b["old"] and b["human"] == "article"),
        "removed_by_the_change_but_article": has(lambda b: b["old"] and not b["new"] and b["human"] == "article"),
        "0_4_4_keeps_foreign": has(lambda b: b["new"] and b["human"] == "foreign"),
        "0_4_4_drops_article_block": has(lambda b: not b["new"] and b["human"] == "article"),
        "0_4_2_drops_article_block": has(lambda b: not b["old"] and b["human"] == "article"),
        "text_missing_from_the_blocks_or_the_page": lambda r: not r["complete"],
        "a_block_unsure": has(lambda b: b["human"] == "unsure"),
    }
    out: dict[str, Any] = {"cases_with": {}, "words": {}}
    for family in sorted({r["family"] for r in rows}):
        part = [r for r in rows if r["family"] == family]
        out["cases_with"][family] = {name: _estimate(part, f) for name, f in measures.items()}
        words = Counter()
        for r in part:
            for b in r["blocks"]:
                if b["new"] != b["old"]:
                    words[f"{'added' if b['new'] else 'removed'}_{b['human']}"] += b["words"]
        out["words"][family] = dict(sorted(words.items()))
    return out


def wilson_upper(n: int, z: float = SS.Z95) -> float:
    """The upper bound of the 95 % Wilson interval after no hit in ``n`` draws -- what an error-free sample can still hide."""
    return (z * z) / (n + z * z) if n > 0 else math.nan


__all__ = ["CheckError", "classify", "allocate", "stratify", "draw_family", "digest_order", "require_complete", "score_population",
           "score_body", "wilson_upper", "FAMILY_CATEGORIES", "DOMAINS", "REMOVED", "ADMITTED", "KEPT", "DOUBTFUL", "MARKED", "SHORT",
           "OTHER_OUTLETS", "DESIGN_SCHEMA", "FRAME_SCHEMA", "RESULT_SCHEMA", "TASK_POPULATION", "TASK_BODY", "MEASURES"]
