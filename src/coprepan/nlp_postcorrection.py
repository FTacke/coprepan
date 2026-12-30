"""Deterministic post-correction of Spanish verb lemmas and morphology, the layer ``morph_post``. **PREPARED, NOT ACTIVE.**

Nothing productive imports this module and no corpus has the layer. The source of the rules is ``panhispanic_studies``
(correction ``morph_es_3``, PHS-D038/D039; its R function ``morph_layer()`` is the specification of the output). This is the
second implementation: it reads the rule bundle that repository exports (``contracts/morph-post-v1/``, every file held to the
``DIGEST.json`` beside it). Plan: ``docs/nlp/MORPH_POST_LAYER.md``.

Standard library only and nothing from ``coprepan``, so that the radio corpus can use the file unchanged.

The form decides, never the context: :func:`judge` is a pure function of one observation (form, part of speech, lemma and the
parser's mood, tense, person and number). The parser's values are never changed; the result stands beside them.

One point where R can differ: R derives its lemma additions from all observations of one data set, so there a token whose lemma
this function keeps (another spelling of the same verb, or none) can get the lexicon's lemma because another token of the same
form had a wrong one. Here each observation is judged alone.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import lzma
import re
from pathlib import Path
from typing import Any, Iterable, Mapping, NamedTuple

LAYER = "morph_post"
CONTRACT = "morph-post/v1"
#: The files of a bundle, in the order of ``bundle_sha256``.
BUNDLE_FILES = ("lemma_rules.csv", "lexicon.csv.xz", "rules.json", "transitions.csv", "vectors.csv")
FEATURES = ("mood", "tense", "person", "number")
VERB_POS = ("VERB", "AUX")

_ACCENTED = "\u00e1\u00e9\u00ed\u00f3\u00fa"
_PLAIN = str.maketrans(_ACCENTED, "aeiou")
_STATES = {"CONSISTENT": "KEPT", "AMBIGUOUS": "KEPT", "CORRECTED": "CORRECTED", "IMPOSSIBLE_OPEN": "OPEN"}
_UD_PIECE = r"[A-Za-z][A-Za-z0-9]*(\[[a-z0-9]+\])?=[^|=]*"
_UD = re.compile(rf"^{_UD_PIECE}(\|{_UD_PIECE})*$")


class BundleRefused(RuntimeError):
    """The rule bundle is incomplete, is not what its ``DIGEST.json`` pins, or is not one this module can read."""


class DoubleCorrection(RuntimeError):
    """The data already carry the layer: their morphology is corrected, and it is never corrected twice."""


class Features(NamedTuple):
    mood: str
    tense: str
    person: str
    number: str


class Judgement(NamedTuple):
    """One row of the layer. The five ``post_`` values only with a ``rule_id``; the marking only for finite verbs. ``stated``: the
    layer has a row for this observation."""

    post_lemma: str
    post_mood: str
    post_tense: str
    post_person: str
    post_number: str
    rule_id: str
    analysis_state: str
    open_features: str
    ambiguity_types: str
    stated: bool


class _Entry(NamedTuple):
    readings: tuple[str, ...]
    lemmas: str
    twins: str
    guard: str


class _Verdict(NamedTuple):
    """What the form alone says about the parser's reading (R ``morph_judge_form()``)."""

    status: str
    readings: tuple[str, ...]
    to: Features
    kind: str


def _lower(text: str) -> str:
    """R's ``tolower``: one character for one character (``str.lower`` alone would turn a dotted capital I into two)."""
    return text.lower() if text.isascii() else "".join(char.lower()[0] for char in text)


def _plain(text: str) -> str:
    return text.translate(_PLAIN)


def _slot(person: str, number: str) -> str:
    if person not in ("1", "2", "3") or number not in ("Sing", "Plur"):
        return ""
    return str(int(person) + (3 if number == "Plur" else 0))


class Rules:
    """A verified rule bundle. Build it with :func:`load_rules`; it keeps the judgements of the observations it has seen."""

    def __init__(self, spec: Mapping[str, Any], lexicon: list[Mapping[str, str]], transitions: list[Mapping[str, str]],
                 lemma_rules: list[Mapping[str, str]], bundle_sha256: str, correction_sha256: str) -> None:
        self.correction_id: str = spec["id"]
        self.version: int = spec["version"]
        self.bundle_sha256 = bundle_sha256
        self.correction_sha256 = correction_sha256
        self._codes = {row["code"]: (row["mood"], row["tense"]) for row in spec["codes"]}
        self._code_of = {reading: code for code, reading in self._codes.items()}
        self._same_verb = [frozenset(pair) for pair in spec["same_verb"]]
        self._ambiguity = [(name, [pair.split() for pair in pairs]) for name, pairs in spec["ambiguity_types"].items()]
        self._markers = frozenset(spec["markers"])
        self._no_verbs = frozenset(spec["no_verbs"])
        clitics = "(" + "|".join(spec["clitics"]) + ")"
        self._clitic_end = re.compile(clitics + r"\Z")
        self._host_and_clitic = re.compile("^(..+?)" + clitics + "$")
        self._host_end = re.compile("(?<=..)" + clitics + "$")
        # an accent before the last vowel of the host: it shows that a clitic is there
        self._accent_host = re.compile(f"[{_ACCENTED}][a-z\u00f1\u00fc]*[a-z\u00f1](?={clitics}{{1,2}}$)(?<![{_ACCENTED}])")
        self._lexicon: dict[str, _Entry] = {}
        self._host_readings: set[str] = set()                          # "host code" of every form, without accents
        self._imperative_hosts: dict[str, set[int]] = {}               # host of an imperative -> its persons and numbers
        for row in lexicon:
            form, readings = row["form"], tuple(row["readings"].split())
            self._lexicon.setdefault(form, _Entry(readings, row["lemmas"], row["twins"], row["guard"]))
            self._host_readings.update(f"{_plain(form)} {reading}" for reading in readings)
            slots = {int(reading[1]) for reading in readings if reading.startswith("M")}
            if slots:
                self._imperative_hosts.setdefault(_plain(form), set()).update(slots)
                if form[-1] in _ACCENTED:                              # a host accented on its last vowel is also taken as written
                    self._imperative_hosts.setdefault(form, set()).update(slots)
        self._transitions: dict[tuple[str, ...], tuple[Features, str]] = {}
        for row in transitions:
            key = (row["form"], row["upos"], *(row[f"from_{name}"] for name in FEATURES))
            self._transitions.setdefault(key, (Features(*(row[f"to_{name}"] for name in FEATURES)), row["class"]))
        # every lemma of the lexicon without accents: the infinitives that can carry a clitic (erratum 1 of morph_es_3)
        self._infinitives = {_plain(lemma) for row in lexicon for lemma in row["lemmas"].split()}
        self._lemma_rules: dict[tuple[str, str], str] = {}
        for row in lemma_rules:
            self._lemma_rules.setdefault((row["form"], row["upos"]), row["lemma"])
        self._cache: dict[tuple[str, ...], Judgement] = {}

    def _clitic_slots(self, form: str) -> set[int] | None:
        """The persons and numbers an imperative host of ``form`` can have with these clitics. ``None``: no imperative with
        clitics; empty: host and clitic do not agree."""
        rest, tail, out, seen = form, [], set(), False
        for _ in range(2):
            match = self._host_and_clitic.search(rest)
            if match is None:
                break
            rest = match.group(1)
            tail.insert(0, match.group(2))
            host = rest if re.search(rf"[aeiou].*[{_ACCENTED}]\Z", rest) else _plain(rest)
            if tail[0] == "os":                                        # the second person plural loses its -d, but "idos"
                hosts = []
                if host == "id" or re.search("[aei\u00ed]\\Z", host):
                    hosts = [_plain(host) + "d"] + (["id"] if host == "id" else [])
            else:
                hosts = [host] + ([host + "s"] if host.endswith("mo") else [])
            slots: set[int] = set()
            for candidate in hosts:
                slots |= self._imperative_hosts.get(candidate, set())
            if not slots:
                continue
            seen = True
            if "te" in tail:
                slots &= {2}
            if "os" in tail:
                slots &= {5}
            if "se" in tail and tail[-1] not in ("lo", "la", "los", "las"):
                slots &= {3, 6}
            out |= slots
        return out if seen else None

    def _host_has(self, form: str, code: str) -> bool:
        """Does the verb without its clitics have the parser's reading?"""
        first = self._host_end.sub("", _plain(form), count=1)
        hosts = [first, self._host_end.sub("", first, count=1)]
        hosts += [host + "s" for host in hosts if host.endswith("mo")]
        return any(f"{host} {code}" in self._host_readings for host in hosts)

    def _judge_form(self, form: str, upos: str, parsed: Features) -> _Verdict:
        """A feature is replaced only where every reading of the form has one value for it; ``form`` is lower case."""
        mood = parsed.mood
        code = self._code_of.get((mood, parsed.tense), "?" if mood else "")
        person = parsed.person if parsed.person in ("1", "2", "3") else ""
        number = parsed.number if parsed.number in ("Sing", "Plur") else ""
        entry = self._lexicon.get(form)
        readings = entry.readings if entry else ()
        guard, twins = (entry.guard, entry.twins) if entry else ("", "")
        clitic = conflict = False
        # an imperative with clitics: out of the lexicon, or a form that is one besides its own readings (guard K)
        if mood and form not in self._no_verbs and self._clitic_end.search(form):
            if entry is None:
                asked = mood == "Imp" or (self._accent_host.search(form) is not None
                                          and not self._host_has(form, code + _slot(person, number)))
            else:
                asked = "K" in guard
            slots = self._clitic_slots(form) if asked else None
            if slots is not None:
                imperatives = tuple(f"M{slot}" for slot in sorted(slots))
                if entry:
                    readings = tuple(sorted({*readings, *imperatives}))
                else:
                    clitic, conflict, readings = True, not slots, imperatives

        triples = [(r[0], str((int(r[1]) - 1) % 3 + 1), "Plur" if int(r[1]) > 3 else "Sing") for r in readings]

        def settle(position: int, now: str) -> str:     # the value all readings share, else the parser's if possible, else ""
            values = {triple[position] for triple in triples}
            if len(values) == 1:
                return next(iter(values))
            return now if now in values else ""

        to_code, to_person, to_number = settle(0, code), settle(1, person), settle(2, number)
        has = (code, person, number) in triples
        full = (to_code, to_person, to_number) in triples
        new_code = bool(to_code) and to_code != code
        has_code = any(triple[0] == code for triple in triples)
        partial = not full and new_code and not clitic
        if partial:                                     # mood and tense are proven, the person is not: it is left empty
            to_person = ""

        if conflict:
            reason = "CLITIC_CONFLICT"
        elif "O" in guard or "K" in guard:
            reason = "LEFT_OPEN"
        elif "P" in guard:
            reason = "ALSO_NON_FINITE"
        elif not has_code and code and code in twins:
            reason = "ACCENT"
        elif ("N" in guard or "F" in guard) and upos != "AUX":
            reason = "HOMOGRAPH"
        elif full or partial:
            reason = ""
        else:
            reason = "COMPETING" if has_code or clitic else "SEVERAL"

        if (entry is None and not clitic) or form in self._no_verbs:
            return _Verdict("NO_VERB" if form in self._no_verbs else "UNKNOWN_FORM", (), parsed, "")
        if not mood:
            status = "NO_READING"
        elif has:
            status = "AMBIGUOUS" if len(readings) > 1 else "CONSISTENT"
        else:
            status = "IMPOSSIBLE_OPEN" if reason else "CORRECTED"
        if status != "CORRECTED":
            return _Verdict(status, readings, parsed, "")
        kind = ("CLITIC_" if clitic else "") + ("MOOD_TENSE" if new_code else "PERSON_NUMBER")
        return _Verdict(status, readings, Features(*self._codes[to_code], to_person, to_number), kind)

    def _lemma(self, form: str, upos: str, lemma: str) -> str:
        """The lemma to read: a listed one; else the lexicon's where the form belongs to one verb and is nothing else."""
        listed = self._lemma_rules.get((form, upos))
        if listed is not None:
            return listed
        entry = self._lexicon.get(form)
        if (upos not in VERB_POS or not lemma or entry is None or " " in entry.lemmas or entry.guard or lemma == entry.lemmas
                or any(lemma in pair and entry.lemmas in pair for pair in self._same_verb)
                or self._infinitive_with_clitic(form)):
            return lemma
        return entry.lemmas

    def _infinitive_with_clitic(self, form: str) -> bool:
        """Is the form also an infinitive with one or two clitics ("verse": "ver" + "se", not only "versar")?"""
        host = _plain(form)
        for _ in range(2):
            shorter = self._host_end.sub("", host)
            if shorter == host:
                return False
            host = shorter
            if host in self._infinitives:
                return True
        return False

    def _open(self, form: str, readings: tuple[str, ...]) -> tuple[str, str]:
        """``open_features`` and ``ambiguity_types`` of a form with these readings."""
        if not readings:
            return "", ""
        moods = [self._codes[code][0] for code in {r[0] for r in readings}]
        slots = [int(r[1]) for r in readings]
        features = [name for name, more in (("MOOD", len(set(moods)) > 1),
                                            ("TENSE", len(set(moods)) < len(moods)),
                                            ("PERSON", len({(s - 1) % 3 for s in slots}) > 1),
                                            ("NUMBER", len({s > 3 for s in slots}) > 1)) if more]
        types = [name for name, pairs in self._ambiguity if any(all(r in readings for r in pair) for pair in pairs)]
        entry = self._lexicon.get(form)
        if entry and " " in entry.lemmas:
            features.append("LEMMA")
            types.append("LEMMA_SHARED")
        if form in self._markers:
            features.append("FUNCTION")
            types.append("MARKER")
        return " ".join(features), " ".join(types)

    def _judge(self, form: str, upos: str, lemma: str, mood: str, tense: str, person: str, number: str) -> Judgement:
        low, parsed = _lower(form), Features(mood, tense, person, number)
        finite = upos in VERB_POS and bool(mood)
        verdict = self._judge_form(low, upos, parsed)
        # the proven table first, then what the form proves about every other verb
        listed = self._transitions.get((low, upos, *parsed)) if form else None
        move = listed
        if move is None and finite and form and verdict.status == "CORRECTED":
            move = (verdict.to, verdict.kind + "_RULE")
        new_lemma = self._lemma(low, upos, lemma) if form and upos else lemma
        changed = new_lemma != lemma
        if move:
            rule_id = move[1] + ("+LEMMA" if changed else "")
        else:
            rule_id = "LEMMA" if changed else ""
        post = (new_lemma, *(move[0] if move else parsed)) if rule_id else ("", "", "", "", "")
        state = open_features = types = ""
        if finite:
            state = "CORRECTED" if listed else _STATES.get(verdict.status, "NOT_JUDGED")
            open_features, types = self._open(low, verdict.readings)
        stated = bool(rule_id) or state == "OPEN" or bool(open_features)
        return Judgement(*post, rule_id, state, open_features, types, stated)


def load_rules(bundle_dir: str | Path) -> Rules:
    """The bundle in ``bundle_dir``, or :class:`BundleRefused`: every file must be the one ``DIGEST.json`` pins."""
    folder = Path(bundle_dir)
    try:
        digest = json.loads((folder / "DIGEST.json").read_bytes())
        contents = {name: (folder / name).read_bytes() for name in BUNDLE_FILES}
    except (OSError, ValueError) as error:
        raise BundleRefused(f"the rule bundle cannot be read: {error}") from error
    pins = digest.get("files", {})
    if digest.get("contract") != CONTRACT or sorted(pins) != sorted(BUNDLE_FILES):
        raise BundleRefused(f"DIGEST.json is not that of a {CONTRACT} bundle with the files {', '.join(BUNDLE_FILES)}")
    changed = [name for name in BUNDLE_FILES if hashlib.sha256(contents[name]).hexdigest() != pins[name]]
    if changed:
        raise BundleRefused(f"not the bytes that DIGEST.json pins: {', '.join(changed)}")
    listing = "\n".join(f"{name} {pins[name]}" for name in BUNDLE_FILES)
    if hashlib.sha256(listing.encode("utf-8")).hexdigest() != digest.get("bundle_sha256"):
        raise BundleRefused("bundle_sha256 of DIGEST.json does not agree with its file digests")
    spec = json.loads(contents["rules.json"])
    if (spec["id"] != digest.get("correction") or spec["layer"] != LAYER
            or (*spec["columns"], "stated") != Judgement._fields):
        raise BundleRefused(f"rules.json states another correction, layer or columns than this module writes ({LAYER})")

    def table(data: bytes) -> list[dict[str, str]]:
        return list(csv.DictReader(io.StringIO(data.decode("utf-8"), newline="")))

    return Rules(spec, table(lzma.decompress(contents["lexicon.csv.xz"])), table(contents["transitions.csv"]),
                 table(contents["lemma_rules.csv"]), digest["bundle_sha256"], digest["correction_sha256"])


def judge(rules: Rules, form: str | None, upos: str | None, lemma: str | None, mood: str | None, tense: str | None,
          person: str | None, number: str | None) -> Judgement:
    """The row of the layer for one token as the parser wrote it. A missing value is ``None`` or ``""``; an empty result is ``""``."""
    key = tuple("" if value is None else value for value in (form, upos, lemma, mood, tense, person, number))
    found = rules._cache.get(key)
    if found is None:
        found = rules._cache[key] = rules._judge(*key)
    return found


def features(morph: str | None) -> Features:
    """Mood, tense, person and number from a UD string (``Mood=Ind|Number=Sing``) or a JSON object (``{"Mood":"Ind"}``), as
    ``phs_morph_feature()`` reads them; ``""`` for an absent one. Anything else raises ``ValueError``."""
    names = ("Mood", "Tense", "Person", "Number")
    if not morph or morph == "_":
        return Features("", "", "", "")
    if morph.startswith("{"):
        values = json.loads(morph)
        found = (values.get(name) for name in names)
        return Features(*("" if v is None else ",".join(map(str, v)) if isinstance(v, list) else str(v) for v in found))
    if not _UD.search(morph):
        raise ValueError(f"neither a UD feature string (A=x|B=y) nor a JSON object: {morph[:80]!r}")
    matches = (re.search(rf"(^|\|){name}=([^|]*)", morph) for name in names)
    return Features(*(match.group(2) if match else "" for match in matches))


def refuse_double(existing_layers: Iterable[str]) -> None:
    """Refuse data that already have the layer: their morphology is corrected, and a second correction would go unnoticed."""
    names = [existing_layers] if isinstance(existing_layers, str) else existing_layers
    if LAYER in names:
        raise DoubleCorrection(f"the layer {LAYER} is already there: its corrections are not applied on top of it")
