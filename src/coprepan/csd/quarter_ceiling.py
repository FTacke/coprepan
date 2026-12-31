"""The ceiling of CPD-0092 on a release of the press corpus (CPD-0095): the exact cut and the independent check.

No CO.PRE.PAN release holds more than :func:`coprepan.quota.ceiling_for` qualified BODY words per country and quarter. A member's
facts are read from the parts the release binds, by the definitions the scientific stock counts with: the quarter of the
publication date (``date`` of the documents base layer ``document``, the ``publication-date/1`` day of ``quarter-scope/1``), its ``country_id``,
and the BODY words of the annotation (``documents.nlp.nlp_parser_words_by_text_type``). Later exact copies count, as they do against
the ceiling in the stock. A quarter without a ceiling is not judged.

**A member without a publication date** is in no quarter (``quarter-scope/1``). Its article cannot have been published after it was
fetched: fetched (``documents.provenance.fetch_started_at``, as a day in the outlet's zone, ``publication_date.pd_time_zone``)
before the first quarter with a ceiling, it is not judged. Fetched later, or with no fetch time bound, its quarter cannot be
proved to have none: the cut leaves it out with its own reason (:data:`UNDATED_REASON`) and the check refuses a release holding it.

* :func:`select` cuts the members named for a release (``quarter-selection/1``, one quarter at a time) and says what it did.
* :func:`release_problems` only adds up what a binding holds. ``release.freeze`` and ``verify.verify_state`` use it, so that a
  release made another way is refused or reported.
* :func:`restate_relations` states the reuse relations of the kept members again, in a working state of its own, where the cut
  took away a document that one of them names (section 15.3); a release adds no part (section 6.5).

``ceiling_words`` can only tighten the binding ceiling, never raise or lift it (tests use a small one).
"""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any, Mapping, Sequence

from .. import quarter as Q
from .. import quarter_selection, quota
from .identity import membership_sha256, sha256_file
from .relations import TARGET_COLUMN, column_values
from .spec import CorpusSpec
from .store import Store

READING = "quarter_selection"                                  # readings.quarter_selection of a release
CUT_STATE_KIND = "csd-quarter-ceiling-cut/v1"
NLP = "nlp"
WORDS_COLUMN = "nlp_parser_words_by_text_type"
FETCH_LAYER, FETCH_COLUMN = "provenance", "fetch_started_at"
ZONE_LAYER, ZONE_COLUMN = "publication_date", "pd_time_zone"
UNDATED_REASON = "undated_no_provable_quarter"
EXCEEDED = "QUARTER_CEILING_EXCEEDED"
UNCHECKABLE = "QUARTER_CEILING_UNCHECKABLE"


class CeilingRefused(ValueError):
    pass


def _ceiling(label: str, ceiling_words: int | None) -> int | None:
    binding = quota.ceiling_for(label)
    return binding if binding is None or ceiling_words is None else min(binding, ceiling_words)


def _values(store: Store, spec: CorpusSpec, binding: Mapping[tuple[str, str, str], str], documents: Sequence[str], layer: str,
            column: str) -> dict[str, Any]:
    """``{document: value}`` of one column of a documents layer, for the documents that bind it."""
    table = spec.documents_table
    if column not in spec.table(table).layers.get(layer, ()):
        return {}
    keys = {(table, layer, d): binding[(table, layer, d)] for d in documents if (table, layer, d) in binding}
    return {key: value for _t, _l, key, _pid, value in column_values(store, keys, {(table, layer)}, column)}


def _fetched(value: Any) -> datetime | None:
    """A bound fetch instant, or ``None``: a value without an offset is no instant."""
    try:
        instant = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return instant if instant.tzinfo else None


def _words_of(by_type: Any) -> int | None:
    from .. import scientific_stock as SS  # noqa: PLC0415 -- the one counting rule of the target and the ceiling

    if isinstance(by_type, str):
        by_type = json.loads(by_type)
    return SS._words({"nlp": {"parser_words_by_text_type": by_type}}) if isinstance(by_type, Mapping) else None


def member_facts(store: Store, spec: CorpusSpec, binding: Mapping[tuple[str, str, str], str], documents: Sequence[str], *,
                 ceiling_words: int | None = None,
                 ) -> tuple[dict[str, tuple[str, str, int, str | None]], dict[str, tuple[int | None, bool]], list[str]]:
    """``(facts, unprovable, problems)``. ``facts``: ``{document: (quarter, country, body_words, work)}`` of the members of a
    quarter with a ceiling. ``unprovable``: ``{document: (body_words or None, fetch time bound)}`` of the undated members whose
    fetch does not prove a quarter without one. A problem is a member that cannot be read: an unreadable date, or (in a quarter with
    a ceiling) no country or word count; what cannot be checked is not released."""
    base = spec.table(spec.documents_table).base
    dates = _values(store, spec, binding, documents, base, "date")
    quarters: dict[str, str] = {}
    undated: list[str] = []
    problems: list[str] = []
    for document in documents:
        stated = dates.get(document)
        if not stated:
            undated.append(document)
            continue
        try:
            label = Q.quarter_of(date.fromisoformat(str(stated)[:10])).label
        except ValueError:
            problems.append(f"{UNCHECKABLE}: {document}: documents.{base}.date {stated!r} is no calendar date")
            continue
        if _ceiling(label, ceiling_words) is not None:
            quarters[document] = label
    fetches = _values(store, spec, binding, undated, FETCH_LAYER, FETCH_COLUMN)
    zones = _values(store, spec, binding, undated, ZONE_LAYER, ZONE_COLUMN)
    late: dict[str, bool] = {}
    for document in undated:
        instant = _fetched(fetches.get(document))
        # local_date gives no day where the zone is unknown and the zones of the world disagree about the quarter
        day = None if instant is None else Q.local_date(instant, zones.get(document))
        if day is None or _ceiling(Q.quarter_of(day).label, ceiling_words) is not None:
            late[document] = instant is not None
    wanted = [d for d in documents if d in quarters]
    countries = _values(store, spec, binding, wanted, base, "country_id")
    works = _values(store, spec, binding, wanted, base, "editorial_id")
    counts = _values(store, spec, binding, [*wanted, *late], NLP, WORDS_COLUMN)
    facts: dict[str, tuple[str, str, int, str | None]] = {}
    for document in wanted:
        country, words = countries.get(document), _words_of(counts.get(document))
        if not country or words is None:
            problems.append(f"{UNCHECKABLE}: {document}: {quarters[document]} has a ceiling and the release binds no "
                            f"{'country' if not country else 'BODY word count (documents.' + NLP + '.' + WORDS_COLUMN + ')'} for it")
            continue
        facts[document] = (quarters[document], str(country), words, works.get(document))
    return facts, {d: (_words_of(counts.get(d)), bound) for d, bound in late.items()}, problems


def release_problems(store: Store, spec: CorpusSpec, binding: Mapping[tuple[str, str, str], str], documents: Sequence[str], *,
                     ceiling_words: int | None = None) -> list[str]:
    """The independent check: what these members hold per quarter and country, against the ceiling, and that none of them is
    undated with no provable quarter. No selection is made."""
    facts, unprovable, problems = member_facts(store, spec, binding, documents, ceiling_words=ceiling_words)
    if unprovable:
        problems.append(f"{UNCHECKABLE}: {len(unprovable)} member(s) without a publication date whose fetch does not prove a "
                        f"quarter without a ceiling, e.g. {next(iter(unprovable))}")
    totals: dict[tuple[str, str], int] = {}
    for label, country, words, _work in facts.values():
        totals[(label, country)] = totals.get((label, country), 0) + words
    for (label, country), words in sorted(totals.items()):
        ceiling = _ceiling(label, ceiling_words)
        if words > ceiling:
            problems.append(f"{EXCEEDED}: {label} {country}: {words} qualified BODY words, at most {ceiling}")
    return problems


def select(store: Store, spec: CorpusSpec, binding: Mapping[tuple[str, str, str], str], documents: Sequence[str], *,
           ceiling_words: int | None = None) -> tuple[list[str], dict[str, Any] | None]:
    """``(kept members in the given order, record)`` of the members named for a release. The record is ``None`` when none of them
    lies in a quarter with a ceiling or is undated with no provable quarter. The documents of a quarter are ordered by their work id
    (``editorial_id``), so that a newer text of an article keeps the article's place."""
    from .. import scientific_stock as SS  # noqa: PLC0415

    facts, unprovable, problems = member_facts(store, spec, binding, documents, ceiling_words=ceiling_words)
    if problems:
        raise CeilingRefused(f"{len(problems)} problem(s): " + "; ".join(problems[:5]))
    if not facts and not unprovable:
        return list(documents), None
    excluded: set[str] = set(unprovable)
    quarters: dict[str, Any] = {}
    for label in sorted({row[0] for row in facts.values()}):
        of_work: dict[str, str] = {}
        rows = []
        for document, (quarter, country, words, work) in facts.items():
            if quarter != label:
                continue
            if not work or work in of_work:
                raise CeilingRefused(f"{document}: {'no work id (editorial_id)' if not work else 'two versions of ' + work}; an "
                                     "article is counted once")
            of_work[work] = document
            rows.append((work, country, words))
        ceiling = _ceiling(label, ceiling_words)
        kept, _left = quarter_selection.cut(rows, label, ceiling=ceiling)
        countries: dict[str, dict[str, int]] = {}
        for work, country, words in rows:
            entry = countries.setdefault(country, {"selected_documents": 0, "selected_body_words": 0, "excluded_documents": 0,
                                                   "excluded_body_words": 0})
            side = "selected" if work in kept else "excluded"
            entry[f"{side}_documents"] += 1
            entry[f"{side}_body_words"] += words
            if work not in kept:
                excluded.add(of_work[work])
        quarters[label] = {"ceiling_body_words_per_country": ceiling, "countries": dict(sorted(countries.items()))}
    record = {"version": quarter_selection.VERSION, "excluded_reason": quarter_selection.EXCLUDED_REASON,
              "counting_rule": SS.COUNTING_RULE, "counted_text_type": SS.COUNTED_TEXT_TYPE,
              "candidates": {"documents": len(documents), "membership_sha256": membership_sha256(list(documents))},
              "excluded": {"documents": len(excluded), "membership_sha256": membership_sha256([d for d in documents if d in excluded])},
              "quarters": quarters}
    if unprovable:
        record["undated_left_out"] = {
            "reason": UNDATED_REASON, "documents": len(unprovable),
            "body_words": sum(words or 0 for words, _bound in unprovable.values()),
            "documents_without_word_count": sum(words is None for words, _bound in unprovable.values()),
            "documents_without_fetch_time": sum(not bound for _words, bound in unprovable.values()),
            "membership_sha256": membership_sha256([d for d in documents if d in unprovable])}
    kept_members = [d for d in documents if d not in excluded]
    if not kept_members:
        raise CeilingRefused(f"no member is left: {len(unprovable)} undated with no provable quarter, {len(excluded)} left out")
    return kept_members, record


def _rows(store: Store, spec: CorpusSpec, table: str, layer: str, part_id: str) -> list[dict[str, Any]]:
    import pyarrow.parquet as pq

    segment, start, rows = store.current_location(part_id)
    columns = spec.table(table).layer_columns(layer)
    tags = store.types().get(table, {})
    held = pq.read_table(store.object_path(segment), columns=columns).slice(start, rows).to_pylist()
    return [{c: (json.loads(r[c]) if r[c] is not None and tags.get(c) in ("json", None) else r[c]) for c in columns} for r in held]


def restate_relations(store: Store, spec: CorpusSpec, *, from_state: str, members: Sequence[str], cluster_of: Mapping[str, str],
                      binding: Mapping[tuple[str, str, str], str], groups: Mapping[str, Sequence[str]],
                      record: Mapping[str, Any]) -> tuple[str, dict[tuple[str, str, str], str]]:
    """``(state, binding)`` a release of ``members`` is frozen from. When no kept part of a release-scope relation layer names a
    document outside ``members``, that is ``from_state`` and its binding. Otherwise the rows naming such a document are left out of
    the subject's part, and a working state holding exactly ``members`` is frozen (its id follows from them; an existing one of the
    same members and source is used again). No document, part or state is removed, and the chain's head does not move."""
    from . import release as R  # noqa: PLC0415
    from .intake import Intake  # noqa: PLC0415

    kept = set(members)
    kinds = {t.name: t.kind for t in spec.tables}
    keep = {k: pid for k, pid in binding.items() if kinds[k[0]] == "corpus_scoped" or k[2] in kept}
    relation_layers = [(t.name, layer) for t in spec.tables if t.kind == "release_wide" for layer in t.layers
                       if spec.layers[layer].scope == "release" and TARGET_COLUMN in t.layer_columns(layer)]
    stale: dict[tuple[str, str, str], None] = {}
    for table, layer in relation_layers:
        for _t, _l, subject, _pid, target in column_values(store, keep, {(table, layer)}, TARGET_COLUMN):
            if target is not None and target not in kept:
                stale[(table, layer, subject)] = None
    if not stale:
        return from_state, dict(binding)

    order_sha = membership_sha256(list(members))
    state_id = f"{from_state}.cut-{order_sha[:12]}"
    source_sha = sha256_file(store.release_dir(from_state) / "CSD_RELEASE.json")
    if state_id in store.states():
        held = R.manifest(store, state_id)
        said = held.get("provenance") or {}
        if (held.get("freeze_kind") != "working_state" or held.get("membership_sha256") != order_sha
                or said.get("kind") != CUT_STATE_KIND or said.get("from_state_manifest_sha256") != source_sha):
            raise CeilingRefused(f"{state_id} exists and is not the cut of {from_state} for these members")
        return state_id, R.binding_of(store, state_id)[2]
    intake = Intake(store, spec, intake_id=f"quarter-cut-{state_id}", staging=True)
    for table, layer, subject in stale:
        if layer != spec.table(table).base or any((table, other, subject) in keep for other in spec.table(table).layers if other != layer):
            raise CeilingRefused(f"{table}/{layer}: only a one-layer relation table is stated again")
        rows = [r for r in _rows(store, spec, table, layer, keep.pop((table, layer, subject)))
                if r[TARGET_COLUMN] is None or r[TARGET_COLUMN] in kept]
        if rows:
            intake.add_table(table, subject, {layer: rows}, cluster=cluster_of[subject])
    intake.close()
    keep.update(intake.binding)
    source = R.manifest(store, from_state)
    R.freeze(store, spec, state_id=state_id, kind="working_state", documents=list(members),
             cluster_of={d: cluster_of[d] for d in members}, binding=keep, groups=groups, previous=from_state,
             provenance={"kind": CUT_STATE_KIND, "from_state": from_state, "from_state_manifest_sha256": source_sha,
                         "relation_subjects_stated_again": len(stale), READING: dict(record)},
             readings={k: v for k, v in (source.get("readings") or {}).items() if k != READING})
    return state_id, keep


__all__ = ["READING", "CUT_STATE_KIND", "EXCEEDED", "UNCHECKABLE", "UNDATED_REASON", "CeilingRefused", "member_facts",
           "release_problems", "select", "restate_relations"]
