"""Verbal complexes with the periphrases the parser does not mark (``corapan3-verbal-complex/v3.1``).

v2 joins what the parser attaches as an auxiliary: *haber, ser, estar, ir a, poder, deber*. The parser gives *tener que, haber que, volver a, acabar de,
empezar a, dejar de* another shape: the first verb is the head and the second hangs on it (``xcomp``, ``conj``).
v3.1 turns such a pair round, so that the first verb is an auxiliary of the second as everywhere else, and hands the text to the unchanged rules of v2.
*seguir, llevar, venir* with a gerund missed the criterion of the review LA-1 (10 of 12, 90 % asked) and are ``CANDIDATES``: the layer does not apply them, so a gerund is
joined only where the parser marks it, as in v2. The candidate version v3, never in use, joined them.
v3 also gives *ha* back to *tenido* and *habido*, and *va a* to *tener*, where the parser left them apart. A complex has the same fields; new are only values: the pattern ``ASPECTUAL_INFINITIVE``, more lemmas in ``modal`` and ``aspectual``, the evidence
``construction``. In a chain ``modal`` and ``aspectual`` name the innermost verb, as in v2; ``members`` holds all of them.

v3 reads the corrected values (layer ``morph_post``, see :func:`.layers.verbal_complexes`). It states the form only: whether *acaba de llegar* means "just" or
"finish" is for a study to say.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Mapping, NamedTuple, Sequence

from . import verbal_complex as v2
from .tokens import AnnotatedToken, AnnotatedView

RULES_VERSION = "corapan3-verbal-complex/v3.1"
PATTERNS = (*v2.PATTERNS, "ASPECTUAL_INFINITIVE")


class Construction(NamedTuple):
    particle: str                 # the word that must stand before the second verb; "" for a gerund
    form: str                     # what the second verb must be
    links: frozenset[str]         # how the second verb may hang on the first
    gap: str                      # what may stand between them, see _gap_allows


_XCOMP = frozenset({"xcomp"})
#: The parser hangs the verb after *tener que* and *haber que* on the first one as ``conj``.
_QUE = frozenset({"conj", "xcomp", "ccomp"})
CONSTRUCTIONS = {
    "tener": Construction("que", "INFINITIVE", _QUE, "SUBJECT"),
    "haber": Construction("que", "INFINITIVE", _QUE, "ADVERB"),
    "volver": Construction("a", "INFINITIVE", _XCOMP, "SUBJECT"),
    "acabar": Construction("de", "INFINITIVE", _XCOMP, "SUBJECT"),
    "empezar": Construction("a", "INFINITIVE", _XCOMP, "SUBJECT"),
    "dejar": Construction("de", "INFINITIVE", _XCOMP, "SUBJECT"),
}
#: Not qualified: only for the development of a later version, never for the layer.
CANDIDATES = {
    "seguir": Construction("", "GERUND", _XCOMP, "SUBJECT"),
    "llevar": Construction("", "GERUND", frozenset({"xcomp", "advcl"}), "TIME"),
    "venir": Construction("", "GERUND", _XCOMP, "TIME"),
}
#: *vino corriendo*: the gerund says how somebody came, it is no periphrasis. With a stretch of time it is: *lleva dos horas corriendo*.
MANNER_OF_MOTION = frozenset({"andar", "caminar", "cabalgar", "conducir", "correr", "galopar", "gatear", "manejar", "marchar", "nadar", "navegar",
                              "pedalear", "remar", "rodar", "saltar", "trotar", "volar"})
#: *tiene mucho que decir, no hay nada que hacer*: the infinitive belongs to the quantity.
QUANTITIES = frozenset({"algo", "alguien", "alguno", "bastante", "cuanto", "cuánto", "demasiado", "más", "menos", "mucho", "nada", "nadie", "ninguno", "poco",
                        "qué", "que", "suficiente", "tanto", "todo", "uno", "varios"})
TIME_WORDS = frozenset({"año", "bimestre", "década", "día", "hora", "instante", "jornada", "mes", "milenio", "minuto", "momento", "noche", "quincena", "rato", "desde",
                        "segundo", "semana", "semestre", "siglo", "temporada", "tiempo", "trimestre", "vida"})
_CORRECTED = {"Mood": "post_mood", "Tense": "post_tense", "Person": "post_person", "Number": "post_number"}
#: Auxiliaries whose voseo form the parser gives as its own lemma and ``morph_es_3`` leaves so: *podés salir* is *poder* like *puedes salir*.
_VOSEO = {"podés": "poder", "debés": "deber", "solés": "soler"}
#: Auxiliaries the parser sometimes leaves apart from their verb, and the form they ask of it.
_ASKS = {"haber": "PARTICIPLE", "estar": "GERUND", "ir": "INFINITIVE", "poder": "INFINITIVE", "deber": "INFINITIVE", "soler": "INFINITIVE"}
#: Words that may always stand between the two verbs; ``SYM`` are mostly quotation marks.
_FREE = frozenset({"PRON", "ADV", "PART", "INTJ", "SYM"})
#: The longest way between the two verbs, in words.
REACH = 10


def _verb(t: AnnotatedToken) -> str:
    """The verb without the pronoun the parser adds to its lemma (*irse*: ``ir él``)."""
    return _VOSEO.get(v2._lemma(t)) or v2._lemma(t).split(" ")[0]


def _gap_allows(gap: Sequence[AnnotatedToken], rule: Construction, first: AnnotatedToken, second: int, heads: dict[int, int], deps: dict[int, str]) -> bool:
    """May these words stand between the two verbs? Pronouns and adverbs may; a subject and a stretch of time where the construction knows them."""
    if any(v2._is_verbal(w) for w in gap):
        return False
    if rule.particle == "que" and any(v2._lemma(w) in QUANTITIES or w.text.lower() in QUANTITIES for w in gap):
        return False
    rest = [w for w in gap if w.pos not in _FREE]
    if not rest:
        return True
    if rule.gap == "ADVERB":
        return False
    if rule.gap == "TIME":
        return any(v2._lemma(w) in TIME_WORDS or w.text.lower() in TIME_WORDS for w in rest)
    inside = {w.index for w in gap}

    def of_subject(index: int) -> bool:
        for _ in range(len(gap) + 1):
            if heads[index] in (first.index, second):
                return deps[index].startswith("nsubj")
            if heads[index] not in inside or heads[index] == index:
                return False
            index = heads[index]
        return False
    return all(of_subject(w.index) for w in rest)


def _left_apart(words: Sequence[AnnotatedToken], heads: dict[int, int], deps: dict[int, str]) -> set[int]:
    """Give auxiliaries back to their verb where the parser left them apart, mostly before *tenido* and *habido*, which are auxiliaries' own forms. Two cases:
    the auxiliary hangs on the verb after it without a name (``dep``: *ha tenido*, *va a tener*); or *haber* and an invariable participle stand side by side
    and neither belongs to another verbal chain. *hay heridos*, *hubo detenidos* are not joined. The answer names those of the second case."""
    adjacent: set[int] = set()
    by_index = {t.index: t for t in words}
    named = {"aux", "aux:pass", "cop"}

    def alone(t: AnnotatedToken) -> bool:
        return deps[t.index] not in named and not any(heads[c.index] == t.index and c.index != t.index and v2._is_verbal(c) and deps[c.index] in named for c in words)

    for at, t in enumerate(words):
        asked = _ASKS.get(_verb(t)) if v2._is_verbal(t) else None
        if asked is None or deps[t.index] in named or t.text.lower() == "hay":
            continue
        verb = by_index[heads[t.index]]
        if t.pos == "AUX" and deps[t.index] == "dep" and verb.index > t.index and v2._is_verbal(verb) and v2._form(verb) == asked:
            gap = [w for w in words[at + 1:] if w.index < verb.index]
            particles = [w for w in gap if w.text.lower() in v2.PARTICLE_TEXTS]
            if all(w.pos in _FREE or w in particles for w in gap) and ([w.text.lower() for w in particles] == ["a"] if _verb(t) == "ir" else True):
                deps[t.index] = "aux"
                deps.update({w.index: "mark" for w in particles if deps[w.index] == "dep"})
                continue
        after = words[at + 1] if at + 1 < len(words) else None
        if _verb(t) != "haber" or after is None or not v2._is_verbal(after) or v2._form(after) != "PARTICIPLE" or not after.text.lower().endswith("o"):
            continue
        if alone(t) and alone(after):
            if heads[after.index] == t.index:
                heads[after.index], deps[after.index] = (after.index if heads[t.index] == t.index else heads[t.index]), deps[t.index]
            heads[t.index], deps[t.index] = after.index, "aux"
            adjacent.add(t.index)
    return adjacent


def _sentence(words: Sequence[AnnotatedToken], heads: dict[int, int], deps: dict[int, str], rules: Mapping[str, Construction]) -> dict[int, int | None]:
    """Turn round every construction of one sentence, the last first, so that *tiene que volver a salir* ends as two auxiliaries of *salir*. ``heads`` and
    ``deps`` are changed in place; the answer is the particle of each verb that became an auxiliary."""
    place = {t.index: i for i, t in enumerate(words)}
    found: dict[int, int | None] = {}

    def auxiliaries(head: int) -> list[AnnotatedToken]:
        by = next(t for t in words if t.index == head)
        return [t for t in words if heads[t.index] == head and t.index != head and v2._aux_like(replace(t, dep=deps[t.index]), by)]

    for first in reversed(words):
        rule = rules.get(_verb(first))
        if rule is None or not v2._is_verbal(first) or deps[first.index] in {"aux", "aux:pass", "cop"}:
            continue
        options = []
        for lexical in words[place[first.index] + 1:]:
            if heads[lexical.index] != first.index or deps[lexical.index] not in rule.links:
                continue
            chain = [t for t in auxiliaries(lexical.index) if t.index > first.index] + ([lexical] if v2._is_verbal(lexical) else [])
            if chain:
                options.append((min(chain, key=lambda t: place[t.index]), lexical, chain))
        if not options:
            continue
        second, lexical, chain = min(options, key=lambda o: place[o[0].index])
        between = list(words[place[first.index] + 1:place[second.index]])
        if v2._form(second) != rule.form or len(between) > REACH:
            continue
        particle = None
        if rule.particle:
            at = [i for i, w in enumerate(between) if w.text.lower() == rule.particle]
            if not at or any(w.pos not in _FREE for w in between[at[-1] + 1:]):
                continue
            particle, between = between[at[-1]], between[:at[-1]] + between[at[-1] + 1:]
        timed = any(v2._lemma(w) in TIME_WORDS or w.text.lower() in TIME_WORDS for w in between)
        if rule.gap == "TIME" and not timed and (deps[lexical.index] == "advcl" or _verb(second) in MANNER_OF_MOTION):
            continue                                     # *vino corriendo*, *lleva el paquete corriendo*
        if not _gap_allows(between, rule, first, lexical.index, heads, deps):
            continue
        # *hay que ir a comprar*: after another auxiliary *ir* is the movement, and what follows is its purpose (v2 decides *va a ir a comer* so)
        later = sorted((t for t in chain if place[t.index] > place[second.index]), key=lambda t: place[t.index])
        if _verb(second) == "ir" and later and v2._form(later[0]) == "INFINITIVE":
            heads[second.index], deps[second.index] = first.index, "xcomp"
            heads[lexical.index], deps[lexical.index] = second.index, "advcl"
            lexical = second
        if not v2._is_verbal(lexical) and all(deps[t.index] != "cop" for t in chain):
            last = max(chain, key=lambda t: place[t.index])  # *tiene que estar aquí*: the parser wrote ``aux`` of a word that is no verb; without this no complex holds it
            deps[last.index] = "cop"
        for t in auxiliaries(first.index):
            heads[t.index] = lexical.index
        root = heads[first.index] == first.index
        heads[lexical.index], deps[lexical.index] = (lexical.index if root else heads[first.index]), deps[first.index]
        heads[first.index], deps[first.index] = lexical.index, "aux"
        found[first.index] = particle.index if particle else None
    return found


def _typed(complex_: v2.VerbalComplex, found: dict[int, int | None], adjacent: set[int], by_index: dict[int, AnnotatedToken], rules: Mapping[str, Construction]) -> v2.VerbalComplex:
    """Name the members v3 added: v2 does not know an auxiliary with *a* or *de* and an infinitive."""
    mine = [m for m in complex_.members if m.token_index in found]
    if any(m.token_index in adjacent for m in complex_.members):
        complex_ = replace(complex_, members=tuple(replace(m, evidence="adjacency") if m.token_index in adjacent else m for m in complex_.members))
    foreign = {p for i, p in found.items() if p is not None} - {found[m.token_index] for m in mine}
    complex_ = replace(complex_, members=tuple(m for m in complex_.members if m.role != "PARTICLE" or m.token_index not in foreign))
    out = replace(complex_, rules_version=RULES_VERSION)
    if not mine:
        return out
    members, notes, aspectual = [], list(complex_.notes), complex_.aspectual
    for m in complex_.members:
        if m.token_index in found:
            role = m.role
            if role == "AUX_OTHER" and rules[m.lemma].particle in {"a", "de"}:
                role = "AUX_ASPECTUAL"
                notes.remove(f"untyped auxiliary {m.text!r} kept as AUX_OTHER")
            m = replace(m, role=role, evidence="construction")
        members.append(m)
    held = {m.token_index for m in members}
    for index in (found[m.token_index] for m in mine):
        if index is not None and index not in held:
            t = by_index[index]
            members.append(v2.Member(index, t.text, t.lemma.lower(), "PARTICLE", "construction"))
    members.sort(key=lambda m: m.token_index)
    for m in members:
        if m.role == "AUX_ASPECTUAL":
            aspectual = m.lemma
    patterns = iter(complex_.patterns)
    named = []
    for m in members:                                    # v2 gave one pattern to every member but the lexical verb, the untyped and the particles
        if m.role in {"PARTICLE", "PREDICATE", "AUX_OTHER"} or (
                m.role == "COPULA" and m.token_index != complex_.predicate_index and m.lemma not in {"ser", "estar"}):
            continue
        new = m.token_index in found and m.role == "AUX_ASPECTUAL" and rules[m.lemma].particle
        named.append("ASPECTUAL_INFINITIVE" if new else next(patterns))
    return replace(out, members=tuple(members), notes=tuple(notes), aspectual=aspectual, patterns=tuple(named))


def prepared(text_id: str, tokens: Sequence[AnnotatedToken], post_rows: Mapping[int, Mapping[str, Any]]) -> AnnotatedView:
    """The text as v3 reads it: the parser's tokens with the corrected values of ``morph_post``, without punctuation, heads led on through it. The index of a
    token stays what it was."""
    by_index = {t.index: t for t in tokens}
    if len(by_index) != len(tokens) or [t.index for t in tokens] != sorted(by_index):
        raise ValueError(f"{text_id}: the tokens have to come in the order of their index, each once")
    if unknown := set(post_rows) - set(by_index):
        raise ValueError(f"{text_id}: rows of morph_post without a token: {sorted(unknown)[:3]}")
    if lost := [t.index for t in tokens if t.head_index not in by_index]:
        raise ValueError(f"{text_id}: heads outside the text, for example of token {lost[0]}")

    def silent(t: AnnotatedToken) -> bool:
        return t.is_punct or t.pos == "PUNCT" or not t.text.strip()

    out = []
    for t in tokens:
        if silent(t):
            continue
        head, seen = by_index[t.head_index], set()
        while silent(head) and head.head_index != head.index and head.index not in seen:
            seen.add(head.index)
            head = by_index[head.head_index]
        row = post_rows.get(t.index) or {}
        if row.get("rule_id"):
            morph = {key: value for key, value in t.morph.items() if key not in _CORRECTED}
            morph.update({key: row[name] for key, name in _CORRECTED.items() if row.get(name)})
            t = replace(t, lemma=row.get("post_lemma") or t.lemma, morph=morph)
        out.append(replace(t, head_index=t.index if silent(head) else head.index))
    return AnnotatedView(text_id, tuple(out))


def derive(view: AnnotatedView, turn_id: str | None = None, *, candidates: bool = False) -> list[v2.VerbalComplex]:
    """Every verbal complex of a view made by :func:`prepared`. ``candidates``: with the constructions that are not qualified, for development."""
    rules = {**CONSTRUCTIONS, **CANDIDATES} if candidates else CONSTRUCTIONS
    heads, deps = {t.index: t.head_index for t in view.tokens}, {t.index: t.dep for t in view.tokens}
    found: dict[int, int | None] = {}
    adjacent: set[int] = set()
    for words in v2._sentences(view):
        known = {t.index for t in words}
        if all(heads[i] in known for i in known):
            adjacent |= _left_apart(words, heads, deps)
            if any(_verb(t) in rules for t in words):
                found.update(_sentence(words, heads, deps, rules))
    # the lemma of *haberse* and *volverse* is ``haber él`` and ``volver él``; as auxiliaries they are *haber* and *volver*
    view = replace(view, tokens=tuple(replace(t, head_index=heads[t.index], dep=deps[t.index], lemma=_verb(t) if v2._is_verbal(t) and deps[t.index] in {"aux", "aux:pass"} else t.lemma)
                                      for t in view.tokens))
    by_index = {t.index: t for t in view.tokens}
    return [_typed(c, found, adjacent, by_index, rules) for c in v2.derive(view, turn_id)]


__all__ = ["CANDIDATES", "CONSTRUCTIONS", "MANNER_OF_MOTION", "PATTERNS", "QUANTITIES", "RULES_VERSION", "TIME_WORDS", "derive", "prepared"]
