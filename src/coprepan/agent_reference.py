"""Agent reference annotation (CPD-0045): independent Claude annotators on the model-independent text view, uncertainty found by
evidence (not by self-reported confidence), adjudication, conservative exclusion of unclear optional parts, and BAEA items for
the few scientifically relevant questions no agent can settle. The result is an **agent reference**
(``agent-reference-body/v1``) -- never human gold.

**Packets.** A packet (``agent-reference-packet/v1``) holds exactly what a human reviewer of a gold package sees as text: the
``docview/1`` segments (index, tag, markup facts, link share, text) and what the page states about itself (JSON-LD headline,
description, articleBody). No extractor, gate, status, baseline, earlier reference or other annotator's answer is in it.

**Annotations** (``agent-reference-annotation/v1``) come back as structured JSON: segment ranges and spans with the codebook's
labels, the source state, CORE with reasons, page types, and *doubts* -- questions the annotator could not settle, with options
and a recommendation. :func:`check_annotation` refuses anything that does not fit the packet (view digest, ranges, labels, span
bounds, length of free text -- no quoted publisher text beyond a short excerpt).

**Uncertainty** (:func:`triggers`) is evidence-led: (1) the two annotators disagree on the text type of a segment run; (2) an
annotator states a doubt; (3) the publisher's own statement contradicts both -- a longer segment the stated articleBody contains
that both leave out of the BODY, or a longer BODY segment the stated body does not contain where it otherwise matches; (4) a
hidden segment marked as BODY; (5) CORE or the source state differ, or CORE is ``unsure``. Agreement alone is not taken as proof:
the triggers of (3) and (4) fire on agreed labels too, and a random share of agreed cases goes to the human check.

**Routing** (:func:`route`): an item that touches BODY words or the CORE decision goes to an adjudicating agent (who sees both
annotations and the evidence, still nothing of any extractor); an item that only touches an optional part (subtitle, caption,
subheading boundaries against foreign material) is resolved by **conservative exclusion** -- the part is left out of the reference
as ``foreign`` with the basis recorded; the adjudicator may answer ``escalate``, which makes a BAEA item.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from typing import Any, Iterable, Mapping

from . import gold_review as G

PACKET_SCHEMA = "agent-reference-packet/v1"
ANNOTATION_SCHEMA = "agent-reference-annotation/v1"
REFERENCE_SCHEMA = "agent-reference-body/v1"
BAEA_ITEM_SCHEMA = "baea-item/v1"
ROLES = ("A", "B", "adjudicator")
MAX_FREE_TEXT = 400                     # a reason, a question, a note: short, no copied publisher text beyond an excerpt
MIN_EVIDENCE_WORDS = 12                 # a segment this long is evidence of article text when the publisher states it
MIN_RELEVANT_WORDS = 8                  # a disagreement under this many words on BODY is routed like an optional one
OPTIONAL_TYPES = ("subtitle", "caption", "subheading")
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


class ReferenceError(ValueError):
    """An annotation, a packet or a resolution that does not fit the package."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _words(text: str) -> int:
    return len(_WORD.findall(text))


def _fold(text: str) -> str:
    """The comparison form against a stated articleBody: letter words only, lower case, one space -- publishers strip commas
    and spaces in their JSON-LD (found by the trial's adjudicator, D06), so a character match misses text that is there."""
    return " " + " ".join(_WORD.findall(text.lower())) + " "


# --- packets ----------------------------------------------------------------------------------------------------------------


PACKET_SCHEMA_2 = "agent-reference-packet/v2"
STATED_MIN_CHARS = 1000                  # a stated articleBody shorter than this tells nothing about the segments
_STATED_MIN_WORDS = 3                    # a segment shorter than this is not marked against the stated body


def stated_evidence(case: Mapping[str, Any]) -> dict[str, Any]:
    """Deterministic, model-independent evidence from the page's own JSON-LD, in place of its full articleBody (which doubled
    every packet): per segment ``+`` (its words are in the stated body), ``-`` (they are not) or ``""`` (no stated body, or
    the segment too short to tell); the stated body's length and how many of its words lie in **no** segment of the view (text
    the publisher states but the page does not show -- a paywall or a script-rendered body); the access statements."""
    st = case.get("stated") or {}
    body = st.get("article_body") or ""
    segs = case["view"]["segments"]
    marks = [""] * len(segs)
    outside = None
    if len(body) >= STATED_MIN_CHARS:
        folded = _fold(body)
        rest = folded
        for k, s in enumerate(segs):
            if _words(s["text"]) < _STATED_MIN_WORDS:
                continue
            f = _fold(s["text"])
            marks[k] = "+" if f in folded else "-"
            if f in rest:
                rest = rest.replace(f, " ", 1)
        outside = _words(rest)
    return {"marks": marks, "article_body_words": _words(body) if body else 0, "words_in_no_segment": outside,
            "is_accessible_for_free": list(st.get("is_accessible_for_free") or []), "not_free_parts": list(st.get("not_free_parts") or [])}


def _line(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def packet_text(package: G.Package, case_id: str) -> str:
    """The compact packet (``agent-reference-packet/v2``): one header, then one line per segment. Same content as v1 for a
    reader -- the view, its markup facts, what the page states -- with the stated articleBody replaced by deterministic
    per-segment evidence (:func:`stated_evidence`). Nothing of any extractor."""
    case = package.cases[case_id]
    ev = stated_evidence(case)
    st = case.get("stated") or {}
    if ev["words_in_no_segment"] is None:
        body = f"{ev['article_body_words']} words (too short to mark the segments)" if ev["article_body_words"] else "none"
    else:
        body = f"{ev['article_body_words']} words, of which {ev['words_in_no_segment']} are in no segment of the view"
    lines = [f"# packet {PACKET_SCHEMA_2}", f"case_id: {case_id}", f"view_sha256: {case['view']['sha256']}",
             f"codebook: {package.codebook}", f"outlet_id: {case['outlet_id']}", f"url: {case['url']}",
             f"stated.headline: {_line(st.get('headline') or '') or 'none'}",
             f"stated.description: {_line(st.get('description') or '') or 'none'}",
             f"stated.article_body: {body}",
             f"stated.is_accessible_for_free: {', '.join(ev['is_accessible_for_free']) or 'not stated'}"
             + (f" (parts marked not free: {', '.join(ev['not_free_parts'])})" if ev["not_free_parts"] else ""),
             f"segments: {len(case['view']['segments'])}, one per line: i | tag | flags | link% | st | text",
             "  st: + the segment's words are in the stated article_body; - they are not; empty: cannot tell", ""]
    for s, mark in zip(case["view"]["segments"], ev["marks"]):
        lines.append(f"{s['i']}|{s['tag']}|{','.join(s['flags'])}|{round(100 * (s['link_share'] or 0))}|{mark}|{_line(s['text'])}")
    return "\n".join(lines) + "\n"


def annotator_input(package: G.Package, case_id: str, *, instructions: str, codebook: str) -> str:
    """The one file an annotator reads: the frozen instructions, the codebook and the compact packet."""
    return (instructions.rstrip() + "\n\n---\n\n" + codebook.rstrip() + "\n\n---\n\n" + packet_text(package, case_id))


def adjudication_text(package: G.Package, case_id: str, a: Mapping[str, Any], b: Mapping[str, Any],
                      items: list[Mapping[str, Any]], *, context: int = 5) -> str:
    """The compact adjudication bundle of one case: every item to decide with the two readings, and the view lines around the
    items (``context`` segments either side; the whole view for a CORE item) with both annotators' text types per segment.
    Every item of the case in one context: recurring questions are decided together."""
    case = package.cases[case_id]
    segs = case["view"]["segments"]
    ta, tb = segment_types(case, a), segment_types(case, b)
    ev = stated_evidence(case)
    show: set[int] = {k for k, s in enumerate(segs) if s["tag"] == "h1"}
    for item in items:
        if item.get("segments") is None:
            show |= set(range(len(segs)))
        else:
            show |= set(range(max(0, item["segments"][0] - context), min(len(segs), item["segments"][1] + context + 1)))
    head = packet_text(package, case_id).split("\n")[:11]
    lines = ["# adjudication agent-reference-adjudication/v2", *head[1:], "",
             f"annotator A: source_state {a.get('source_state')}, core {json.dumps(a.get('core'), ensure_ascii=False)}, "
             f"page_types {a.get('page_types')}, note {json.dumps(a.get('note') or '', ensure_ascii=False)}",
             f"annotator B: source_state {b.get('source_state')}, core {json.dumps(b.get('core'), ensure_ascii=False)}, "
             f"page_types {b.get('page_types')}, note {json.dumps(b.get('note') or '', ensure_ascii=False)}", "", "items:"]
    for item in items:
        lines.append("- " + json.dumps({k: item.get(k) for k in ("item_id", "kind", "segments", "a", "b", "words", "by", "question",
                                                                 "options", "recommendation") if item.get(k) is not None},
                                       ensure_ascii=False))
    for who, d in (("A", a), ("B", b)):
        for doubt in d.get("doubts") or []:
            lines.append(f"  doubt of {who}: " + json.dumps(doubt, ensure_ascii=False))
    lines += ["", "view lines (… marks segments left out): i | tag | flags | link% | st | A | B | text"]
    gap = False
    for k, s in enumerate(segs):
        if k not in show:
            if not gap:
                lines.append("…")
            gap = True
            continue
        gap = False
        lines.append(f"{s['i']}|{s['tag']}|{','.join(s['flags'])}|{round(100 * (s['link_share'] or 0))}|{ev['marks'][k]}|{ta[k]}|{tb[k]}|"
                     f"{_line(s['text'])}")
    return "\n".join(lines) + "\n"


def packet(package: G.Package, case_id: str) -> dict[str, Any]:
    case = package.cases[case_id]
    return {"schema": PACKET_SCHEMA, "package_id": package.package_id, "case_id": case_id, "codebook": package.codebook,
            "labels": list(package.labels), "source_states": list(G.SOURCE_STATES), "core_labels": list(G.CORE_LABELS),
            "core_reasons": list(G.CORE_REASONS), "page_types": list(G.PAGE_TYPES), "view_sha256": case["view"]["sha256"],
            "outlet_id": case["outlet_id"], "url": case["url"],
            "segments": [{"i": s["i"], "tag": s["tag"], "flags": s["flags"], "link_share": s["link_share"], "text": s["text"]}
                         for s in case["view"]["segments"]],
            "stated": case["stated"]}


# --- annotations ----------------------------------------------------------------------------------------------------------


def check_annotation(package: G.Package, data: Mapping[str, Any]) -> dict[str, Any]:
    """An agent's annotation, validated against the case, or a refusal naming every problem."""
    problems = []
    if data.get("schema") != ANNOTATION_SCHEMA:
        problems.append(f"schema is not {ANNOTATION_SCHEMA}")
    cid = data.get("case_id")
    if cid not in package.cases:
        raise ReferenceError(f"not a case of this package: {cid!r}")
    case = package.cases[cid]
    segs = case["view"]["segments"]
    if data.get("view_sha256") != case["view"]["sha256"]:
        problems.append("view_sha256 is not the case's view")
    if data.get("annotator") not in ROLES:
        problems.append(f"annotator must be one of {ROLES}")
    labels = set(package.labels)
    for k, r in enumerate(data.get("labels") or []):
        if not (isinstance(r, list) and len(r) == 3 and isinstance(r[0], int) and isinstance(r[1], int)
                and 0 <= r[0] <= r[1] < len(segs) and r[2] in labels):
            problems.append(f"labels[{k}]: not [from, to, label] within the view and the codebook: {r!r}")
    for k, s in enumerate(data.get("spans") or []):
        if not (isinstance(s, list) and len(s) == 4 and isinstance(s[0], int) and 0 <= s[0] < len(segs)
                and isinstance(s[1], int) and isinstance(s[2], int) and 0 <= s[1] < s[2] <= len(segs[s[0]]["text"]) and s[3] in labels):
            problems.append(f"spans[{k}]: not [segment, start, end, label] within the segment: {s!r}")
    if data.get("source_state") not in G.SOURCE_STATES:
        problems.append(f"source_state not in {G.SOURCE_STATES}")
    core = data.get("core") or {}
    if core.get("value") not in G.CORE_LABELS or not set(core.get("reasons") or []) <= set(G.CORE_REASONS):
        problems.append("core: value and reasons must come from the codebook")
    if core.get("value") in ("no", "unsure") and not (core.get("reasons") or core.get("note")):
        problems.append("core: a reason or note is required for no and unsure")
    for k, d in enumerate(data.get("doubts") or []):
        rng = d.get("segments")
        if not (isinstance(rng, list) and len(rng) == 2 and 0 <= rng[0] <= rng[1] < len(segs)):
            problems.append(f"doubts[{k}]: segments must be [from, to] within the view")
        if not set(d.get("options") or []) <= labels | set(G.CORE_LABELS) | set(G.SOURCE_STATES):
            problems.append(f"doubts[{k}]: options must be codebook labels, CORE answers or source states")
    for field in ("note",):
        if len(str(data.get(field) or "")) > MAX_FREE_TEXT:
            problems.append(f"{field}: at most {MAX_FREE_TEXT} characters")
    for d in data.get("doubts") or []:
        if any(len(str(d.get(f) or "")) > MAX_FREE_TEXT for f in ("question", "why")):
            problems.append(f"a doubt's question or reason exceeds {MAX_FREE_TEXT} characters")
    if problems:
        raise ReferenceError(f"{cid}: " + "; ".join(problems))
    return dict(data)


def resolved(case: Mapping[str, Any], data: Mapping[str, Any]) -> dict[str, Any]:
    """An annotation as the gold's resolved structure: ranges in order (a later range overrides), unlabelled -> implicit."""
    n = len(case["view"]["segments"])
    labels = [G.IMPLICIT] * n
    for first, last, label in data.get("labels") or []:
        for i in range(first, last + 1):
            labels[i] = label
    runs, start = [], 0
    for i in range(1, n + 1):
        if i == n or labels[i] != labels[start]:
            runs.append([start, i - 1, labels[start]])
            start = i
    spans = [{"segment": s[0], "start": s[1], "end": s[2], "label": s[3], "sha256": case["view"]["segments"][s[0]]["sha256"]}
             for s in data.get("spans") or []]
    return {"segments": runs, "spans": spans}


def segment_types(case: Mapping[str, Any], data: Mapping[str, Any]) -> list[str]:
    """Per segment the text type its majority of characters carries (``foreign`` for every non-text label, ``unsure`` kept)."""
    rows = G.char_labels(case, resolved(case, data))
    out = []
    for row in rows:
        kinds: dict[str, int] = {}
        for label in row:
            t = G.LABEL_TEXT_TYPE.get(label, "unsure" if label == "unsure" else "foreign")
            kinds[t] = kinds.get(t, 0) + 1
        out.append(max(kinds, key=kinds.get) if kinds else "foreign")
    return out


# --- comparison and uncertainty -------------------------------------------------------------------------------------------


def triggers(case: Mapping[str, Any], a: Mapping[str, Any], b: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The uncertainty items of a case (see the module text): disagreements, stated doubts, stated-body conflicts, hidden BODY,
    CORE and source-state questions."""
    segs = case["view"]["segments"]
    ta, tb = segment_types(case, a), segment_types(case, b)
    items: list[dict[str, Any]] = []
    i = 0
    while i < len(segs):                                         # (1) runs of segments where the two annotators differ
        if ta[i] == tb[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(segs) and ta[j + 1] != tb[j + 1] and (ta[j + 1], tb[j + 1]) == (ta[i], tb[i]):
            j += 1
        items.append({"kind": "disagreement", "segments": [i, j], "a": ta[i], "b": tb[i],
                      "words": sum(_words(segs[k]["text"]) for k in range(i, j + 1))})
        i = j + 1
    for who, d in (("A", a), ("B", b)):                         # (2) stated doubts
        for doubt in d.get("doubts") or []:
            items.append({"kind": "doubt", "by": who, "segments": doubt["segments"], "question": doubt.get("question", ""),
                          "options": doubt.get("options", []), "recommendation": doubt.get("recommendation"),
                          "words": sum(_words(segs[k]["text"]) for k in range(doubt["segments"][0], doubt["segments"][1] + 1))})
    stated = _fold(case["stated"].get("article_body") or "")
    if len(case["stated"].get("article_body") or "") >= 1000:                                     # (3) the publisher's statement against an agreed decision
        inside = [k for k, s in enumerate(segs) if _words(s["text"]) >= MIN_EVIDENCE_WORDS and _fold(s["text"]) in stated]
        body = [k for k in range(len(segs)) if ta[k] == tb[k] == "body"]
        if inside and len(set(inside) & set(body)) >= 0.5 * len(inside):
            for k in inside:
                if ta[k] == tb[k] and ta[k] not in ("body", "subheading"):
                    items.append({"kind": "stated_body_left_out", "segments": [k, k], "a": ta[k], "b": tb[k], "words": _words(segs[k]["text"])})
            for k in body:
                if _words(segs[k]["text"]) >= MIN_EVIDENCE_WORDS and _fold(segs[k]["text"]) not in stated:
                    items.append({"kind": "body_not_stated", "segments": [k, k], "a": "body", "b": "body", "words": _words(segs[k]["text"])})
    for k, s in enumerate(segs):                                # (4) hidden text marked as BODY
        if "hidden" in s["flags"] and "body" in (ta[k], tb[k]):
            items.append({"kind": "hidden_body", "segments": [k, k], "a": ta[k], "b": tb[k], "words": _words(s["text"])})
    ca, cb = (a.get("core") or {}).get("value"), (b.get("core") or {}).get("value")   # (5) CORE and the source
    if ca != cb or "unsure" in (ca, cb):
        items.append({"kind": "core", "a": ca, "b": cb, "segments": None, "words": 0})
    if a.get("source_state") != b.get("source_state"):
        items.append({"kind": "source_state", "a": a.get("source_state"), "b": b.get("source_state"), "segments": None, "words": 0})
    items = _merge(items)
    for n, item in enumerate(items, 1):
        item["item_id"] = f"{case['case_id']}-{n:02d}"
    return items


MERGE_GAP = 3       # items of one kind and one reading whose segments lie at most this far apart are one question


def _merge(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One question per run: consecutive items of the same kind and the same readings are joined (a paywall hiding ten
    paragraphs is one item, not ten)."""
    out: list[dict[str, Any]] = []
    for item in items:
        prev = out[-1] if out else None
        if (prev and item["kind"] in ("hidden_body", "body_not_stated", "stated_body_left_out", "disagreement")
                and prev["kind"] == item["kind"] and (prev.get("a"), prev.get("b")) == (item.get("a"), item.get("b"))
                and prev["segments"] and item["segments"] and item["segments"][0] - prev["segments"][1] <= MERGE_GAP):
            prev["segments"] = [prev["segments"][0], item["segments"][1]]
            prev["words"] += item["words"]
            continue
        out.append(dict(item))
    return out


def route(item: Mapping[str, Any]) -> str:
    """``adjudicate`` (BODY words or CORE are at stake), ``conservative_exclusion`` (only an optional part against foreign
    material, or a few words), ``record`` (a source-state difference: kept as information)."""
    if item["kind"] == "core":
        return "adjudicate"
    if item["kind"] == "source_state":
        return "record"
    types = {item.get("a"), item.get("b")}
    if types & {"body"} and item.get("words", 0) >= MIN_RELEVANT_WORDS:
        return "adjudicate"
    if item["kind"] in ("stated_body_left_out", "body_not_stated", "hidden_body") and item.get("words", 0) >= MIN_EVIDENCE_WORDS:
        return "adjudicate"
    if item["kind"] == "doubt" and item.get("words", 0) >= MIN_RELEVANT_WORDS \
            and set(item.get("options") or []) & ({"body", "yes", "no"} | set(G.SOURCE_STATES)):
        return "adjudicate"
    return "conservative_exclusion"


# --- resolution -------------------------------------------------------------------------------------------------------------


def resolve(case: Mapping[str, Any], a: Mapping[str, Any], b: Mapping[str, Any], items: list[Mapping[str, Any]],
            decisions: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """The reference of one case. Agreed segments keep the agreed type; adjudicated items take the adjudicator's label; items of
    conservative exclusion become ``foreign``; an escalated item becomes a pending BAEA question (its segments ``unsure`` until
    the operator answers). Every segment's basis is recorded."""
    segs = case["view"]["segments"]
    ta, tb = segment_types(case, a), segment_types(case, b)
    label = [t if t in G.LABEL_TEXT_TYPE.values() or t == "unsure" else "foreign" for t in ta]
    basis = ["agreed" if ta[k] == tb[k] else "disputed" for k in range(len(segs))]
    pending = []
    for item in items:
        rng = item.get("segments")
        how = route(item)
        decision = decisions.get(item["item_id"])
        if rng is None:
            continue
        span = range(rng[0], rng[1] + 1)
        if how == "adjudicate" and decision:
            if decision.get("decision") == "escalate":
                # a question about the source or CORE leaves the labels as they are (found by the trial, D05)
                about_labels = bool(set(item.get("options") or [decision.get("recommendation"), decision.get("alternative")])
                                    & set(G.LABEL_TEXT_TYPE) | ({item.get("a"), item.get("b")} - {None}))
                if about_labels and not set(item.get("options") or []) <= set(G.SOURCE_STATES) | set(G.CORE_LABELS):
                    for k in span:
                        label[k], basis[k] = "unsure", "baea_pending"
                pending.append(item["item_id"])
            elif decision.get("label") in G.LABEL_TEXT_TYPE or decision.get("label") in ("foreign", "embed", "unsure"):
                for k in span:
                    # a merged item over agreed segments decides only the segments of its own reading: a subheading inside
                    # a hidden BODY run keeps its type (found by the trial's adjudicator, D01)
                    if item.get("a") == item.get("b") and item.get("a") and ta[k] != item["a"]:
                        continue
                    label[k], basis[k] = decision["label"], "adjudicated"
            else:                                                 # a source state or CORE answer: no segment changes
                for k in span:
                    basis[k] = "adjudicated" if basis[k] == "agreed" else basis[k]
        elif how == "adjudicate":
            for k in span:
                label[k], basis[k] = "unsure", "adjudication_missing"
        elif how == "conservative_exclusion" and item["kind"] in ("disagreement", "doubt"):
            for k in span:
                if label[k] != "body" or item.get("words", 0) < MIN_RELEVANT_WORDS:
                    label[k], basis[k] = "foreign", "conservative_exclusion"
    for k in range(len(segs)):
        if basis[k] == "disputed":                               # a disagreement no item covered: the conservative reading
            label[k], basis[k] = "foreign", "conservative_exclusion"
    runs, start = [], 0
    for k in range(1, len(segs) + 1):
        if k == len(segs) or label[k] != label[start]:
            runs.append([start, k - 1, label[start]])
            start = k
    # a possible BODY loss is counted apart (operator decision of 2026-11-28): segments one annotator read as running text that
    # the reference left out by conservative exclusion -- audited by the expert check, never folded into a minor error
    body_loss = [k for k in range(len(segs)) if basis[k] == "conservative_exclusion" and "body" in (ta[k], tb[k])]
    core_items = [i for i in items if i["kind"] == "core"]
    core = (a.get("core") or {}).get("value")
    if core_items:
        d = decisions.get(core_items[0]["item_id"])
        core = "unsure" if not d or d.get("decision") == "escalate" else d["label"]
    return {"resolved": {"segments": runs, "spans": []}, "basis": basis, "core": {"value": core},
            "source_state": a.get("source_state") if a.get("source_state") == b.get("source_state") else "not_assessable",
            "baea_pending": pending, "possible_body_loss": {"segments": body_loss,
                                                            "words": sum(_words(segs[k]["text"]) for k in body_loss)}}


def reference(package: G.Package, cases: Mapping[str, Mapping[str, Any]], *, provenance: Mapping[str, Any]) -> dict[str, Any]:
    """The sealed agent reference of a package (no publisher text): per case the resolved labels, the bases, CORE, and what is
    pending. ``provenance``: models, codebook digest, packets' digests, the annotators' contexts."""
    out = {"schema": REFERENCE_SCHEMA, "not_human_gold": True, "codebook": package.codebook, "package_id": package.package_id,
           "case_listing_sha256": package.manifest["case_listing_sha256"], "provenance": dict(provenance),
           "cases": [{"case_id": cid, "fetch_id": package.cases[cid]["fetch_id"], "view_sha256": package.cases[cid]["view"]["sha256"],
                      **c} for cid, c in sorted(cases.items())]}
    return out


FINAL_BASIS = "expert_corrected"


def finalize(reference: Mapping[str, Any], items: Mapping[str, Any], events: list[Mapping[str, Any]], *,
             gate: Mapping[str, Any]) -> dict[str, Any]:
    """The final sealed reference after the initial expert check (CPD-0046): the operator's answers (``baea-event/v1``; the last
    answer per item counts) are applied traceably -- a segment correction of a case check sets that segment's label, an
    exclusion audit answered with the alternative or a correction sets the audited segment; each changed segment gets the
    basis ``expert_corrected`` and a line in ``expert_check.corrections`` naming the item, the event, the old and the new label.
    A decision item's answer (BAEA) sets its segments too. Nothing else changes. Refused unless every item has an answer and
    the events belong to this reference."""
    if reference.get("schema") != REFERENCE_SCHEMA:
        raise ReferenceError("not an agent reference")
    if items.get("reference_sha256") is None:
        raise ReferenceError("the expert-check items name no reference")
    by_item = {i["item_id"]: i for i in items["items"]}
    last: dict[str, Mapping[str, Any]] = {}
    for e in events:
        if e.get("package_id") != reference["package_id"] or e.get("reference_sha256") != items["reference_sha256"]:
            raise ReferenceError(f"event {e.get('event_id')}: not an answer about this reference")
        last[e["item_id"]] = e
    missing = sorted(set(by_item) - set(last))
    open_items = sorted(i for i, e in last.items() if e["action"] == "discuss")
    if missing or open_items:
        raise ReferenceError(f"the expert check is not complete: unanswered {missing}, open {open_items}")
    settable = set(G.LABEL_TEXT_TYPE) | {"foreign", "embed", "unsure"}
    cases = {c["case_id"]: json.loads(json.dumps(c)) for c in reference["cases"]}
    corrections = []
    for iid, e in sorted(last.items()):
        item = by_item[iid]
        case = cases[item["case_id"]]
        labels: list[str] = []
        for a, b, lab in case["resolved"]["segments"]:
            labels += [lab] * (b - a + 1)
        changes = [(c["i"], c["label"]) for c in e.get("segments") or []]
        if item["kind"] in ("exclusion_audit", "decision") and e["action"] in ("alternative", "correct") and e.get("value") in settable:
            done = {k for k, _ in changes}
            changes += [(k, e["value"]) for k in range(item["segments"][0], item["segments"][1] + 1) if k not in done]
        for k, new in changes:
            if labels[k] != new:
                corrections.append({"case_id": item["case_id"], "segment": k, "from": labels[k], "to": new, "item_id": iid,
                                    "part": item.get("part"), "event_id": e["event_id"], "action": e["action"]})
                labels[k] = new
                case["basis"][k] = FINAL_BASIS
        runs, start = [], 0
        for k in range(1, len(labels) + 1):
            if k == len(labels) or labels[k] != labels[start]:
                runs.append([start, k - 1, labels[start]])
                start = k
        case["resolved"]["segments"] = runs
    out = {k: v for k, v in reference.items() if k != "cases"}
    out["expert_check"] = {"items": len(by_item), "answers": len(events), "answered_items": len(last),
                           "reference_checked_sha256": items["reference_sha256"],
                           "events_sha256": hashlib.sha256("".join(json.dumps(e, sort_keys=True) for e in events).encode()).hexdigest(),
                           "corrections": corrections, "gate": dict(gate),
                           "rule": "the last answer per item counts; only answered segments change; basis expert_corrected"}
    out["cases"] = [cases[c] for c in sorted(cases)]
    return out


# --- BAEA and the expert check -------------------------------------------------------------------------------------------


def baea_item(case: Mapping[str, Any], item: Mapping[str, Any], decision: Mapping[str, Any], *, context: int = 3) -> dict[str, Any]:
    """A prepared question for the operator: the passage and its context (segment indexes into the case), the disputed
    assignment, the evidence, a recommendation and its alternative. The text itself stays in the local package."""
    rng = item.get("segments") or [0, 0]
    n = len(case["view"]["segments"])
    return {"schema": BAEA_ITEM_SCHEMA, "item_id": item["item_id"], "case_id": case["case_id"], "kind": "decision",
            "segments": rng, "context": [max(0, rng[0] - context), min(n - 1, rng[1] + context)],
            "question": decision.get("question") or item.get("question") or f"{item['kind']}: {item.get('a')} or {item.get('b')}?",
            "options": [o for o in (decision.get("recommendation"), decision.get("alternative")) if o],
            "recommendation": decision.get("recommendation"), "alternative": decision.get("alternative"),
            "rationale": str(decision.get("why") or "")[:MAX_FREE_TEXT], "evidence": item.get("kind")}


def expert_check(references: Mapping[str, Mapping[str, Any]], *, n_random: int, seed: int,
                 strata: Mapping[str, Iterable[str]] | None = None, per_stratum: int = 2,
                 exclusion_audit: int = 10) -> dict[str, Any]:
    """The initial human control of the procedure: a random sample of cases the agents settled **without** any item (clear
    cases), up to ``per_stratum`` cases of each named stratum (page types, extraction constellations), and an audit of
    conservative exclusions. The BAEA items are answered apart. The random part is the only one that bounds an error rate."""
    rng = random.Random(seed)
    clear = sorted(c for c, r in references.items() if not r.get("items_routed"))
    random_cases = rng.sample(clear, min(n_random, len(clear)))
    targeted = {}
    for name, ids in (strata or {}).items():
        pool = sorted(set(ids) - set(random_cases))
        targeted[name] = rng.sample(pool, min(per_stratum, len(pool)))
    excluded = sorted((c, k) for c, r in references.items() for k, b in enumerate(r.get("basis", [])) if b == "conservative_exclusion")
    # possible BODY losses first (half the audit at most), then the other exclusions: a loss of running text must be seen
    loss = sorted((c, k) for c, r in references.items() for k in (r.get("possible_body_loss") or {}).get("segments", []))
    first = rng.sample(loss, min(len(loss), exclusion_audit // 2 or exclusion_audit))
    rest = sorted(set(excluded) - set(first))
    audit = first + rng.sample(rest, min(exclusion_audit - len(first), len(rest)))
    return {"random_clear_cases": random_cases, "targeted": targeted, "exclusion_audit": [list(x) for x in audit],
            "exclusion_audit_possible_body_loss": len(first), "exclusions_total": len(excluded),
            "possible_body_loss_total": len(loss), "clear_cases_total": len(clear), "seed": seed}


__all__ = ["finalize", "FINAL_BASIS", "packet", "check_annotation", "resolved", "segment_types", "triggers", "route", "resolve", "reference", "baea_item",
           "expert_check", "ReferenceError", "PACKET_SCHEMA", "ANNOTATION_SCHEMA", "REFERENCE_SCHEMA", "BAEA_ITEM_SCHEMA"]
