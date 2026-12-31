"""Verbal complexes with the periphrases the parser does not mark (``corapan3-verbal-complex/v3.2``).

v2 joins what the parser attaches as an auxiliary: *haber, ser, estar, ir a, poder, deber*. The parser gives *tener que, haber que, volver a, acabar de,
empezar a, dejar de* another shape: the first verb is the head and the second hangs on it (``xcomp``, ``conj``).
v3 turns such a pair round, so that the first verb is an auxiliary of the second as everywhere else, and hands the text to the unchanged rules of v2.
New in v3.2: *seguir, llevar, venir* with a gerund (``GERUNDS``). Version 1.2.0 of the bundle (rules v3.1) leaves them to the parser, because an earlier form of these rules
missed the criterion of the review LA-1 (10 of 12, 90 % asked). That result stands; the project lead approved them for the general annotation (``approval`` in INSTRUMENT.json). Who joined two verbs is said by ``evidence``: ``dependency`` is the parser, ``construction`` a rule;
a complex with *venir* carries a note, because course (*viene creciendo*) and movement (*viene bajando*) have no border in the form.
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

RULES_VERSION = "corapan3-verbal-complex/v3.2"
PATTERNS = (*v2.PATTERNS, "ASPECTUAL_INFINITIVE")


class Construction(NamedTuple):
    particle: str                 # the word that must stand before the second verb; "" for a gerund
    form: str                     # what the second verb must be
    links: frozenset[str]         # how the second verb may hang on the first
    gap: str                      # what may stand between them, see _gap_allows


_XCOMP = frozenset({"xcomp"})
#: The parser hangs the verb after *tener que* and *haber que* on the first one as ``conj``.
_QUE = frozenset({"conj", "xcomp", "ccomp"})
INFINITIVES = {
    "tener": Construction("que", "INFINITIVE", _QUE, "SUBJECT"),
    "haber": Construction("que", "INFINITIVE", _QUE, "ADVERB"),
    "volver": Construction("a", "INFINITIVE", _XCOMP, "SUBJECT"),
    "acabar": Construction("de", "INFINITIVE", _XCOMP, "SUBJECT"),
    "empezar": Construction("a", "INFINITIVE", _XCOMP, "SUBJECT"),
    "dejar": Construction("de", "INFINITIVE", _XCOMP, "SUBJECT"),
}
#: Reviewed by language models, not by an expert; each verb was judged by itself, so one can be taken out without the others.
GERUNDS = {
    "seguir": Construction("", "GERUND", frozenset({"xcomp", "advcl", "ccomp", "dep"}), "SUBJECT"),
    "llevar": Construction("", "GERUND", frozenset({"xcomp", "advcl"}), "TIME"),
    "venir": Construction("", "GERUND", frozenset({"xcomp", "advcl"}), "TIME"),
}
CONSTRUCTIONS = {**INFINITIVES, **GERUNDS}
MOVEMENT_NOTE = "venir + gerund: course or movement, the form does not decide"
#: *vino corriendo*: the gerund says how somebody came, it is no periphrasis. With a stretch of time it is: *lleva dos horas corriendo*.
MANNER_OF_MOTION = frozenset({"andar", "caminar", "cabalgar", "conducir", "correr", "galopar", "gatear", "manejar", "marchar", "nadar", "navegar",
                              "pedalear", "remar", "rodar", "saltar", "trotar", "volar"})
#: *lo viene manejando*, *se viene conduciendo mal*: with an object these two say how something is run, not how somebody comes.
STEERING = frozenset({"manejar", "conducir"})
#: Words of hesitation that may stand between the two verbs: *seguir pues manteniendo*, *seguir este aportando*.
FILLERS = frozenset({"pues", "este", "bueno", "como", "eh"})
#: What may stand before the time word of a stretch of time: *más de*, *cerca de*, *entre tres y cuatro*, *por lo menos*, *desde hace*.
_STRETCH = frozenset({"de", "del", "entre", "desde", "por", "a", "y", "o", "hace", "hacía"})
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


def _time(t: AnnotatedToken) -> bool:
    return v2._lemma(t) in TIME_WORDS - {"desde"} or t.text.lower() in TIME_WORDS - {"desde"}


def _stretch_of_time(gap: Sequence[AnnotatedToken]) -> bool:
    """Is the gap nothing but one stretch of time, with pronouns and adverbs: *más de tres años*, *desde las nueve de la mañana*, *usted*? *dos años en el punto de
    mira* is not: there the gerund adds a second statement."""
    seen = False
    for w in gap:
        text = w.text.lower()
        if _time(w) or text in {"mañana", "tarde", "madrugada", "mediodía"}:
            seen = True
        elif w.pos in _FREE or w.pos in {"DET", "NUM", "ADJ"} or text in {"medio", "media", "pico", "menos"} or text in FILLERS:
            continue
        elif text not in _STRETCH or (seen and text not in {"y", "de", "o"}):
            return False
    return seen


def _dated(after: Sequence[AnnotatedToken]) -> bool:
    """*hace años, desde 2014, desde hace tiempo* right after the gerund; *desde la plaza* is a place."""
    if not after or after[0].text.lower() not in {"desde", "hace"}:
        return False
    return after[0].text.lower() == "hace" or any(w.text.lower() in {"hace", "que"} or w.pos == "NUM" or _time(w) for w in after[1:4])


def _gerund(first: AnnotatedToken, second: AnnotatedToken, link: str, between: Sequence[AnnotatedToken], after: Sequence[AnnotatedToken], before: Sequence[AnnotatedToken],
            heads: dict[int, int], deps: dict[int, str], lexical: int, rule: Construction) -> bool:
    """Is *seguir, llevar, venir* with this gerund one construction? Decided for each verb by what is known of it."""
    name = _verb(first)
    rest = [w for w in between if w.text.lower() not in FILLERS]
    if name == "seguir":
        if link == "dep" and _verb(second) in {"ser", "estar"}:
            return False                                     # v2 joins these
        if link != "xcomp":
            return not between                               # *sigue habiendo*; *siguió con la línea diciendo* is a second statement
        return _gap_allows(rest, rule, first, lexical, heads, deps)
    # *llevó, llevado* is never the auxiliary; *se vino realizando desde 1950* is one in the River Plate region, *vino acompañando a su hija* is not
    if (v2._tense(first) == "PAST" or v2._form(first) == "PARTICIPLE") and (name == "llevar" or (link != "xcomp" and v2._form(first) == "FINITE")):
        return False
    whole = second.index - first.index == len(between) + 1       # no comma, no quotation mark between them
    timed = bool(rest) and whole and _stretch_of_time(rest)
    if name == "llevar":
        return timed or (link == "xcomp" and all(w.pos in _FREE for w in rest) and _verb(second) not in MANNER_OF_MOTION)
    if timed:
        return True
    if any(w.pos not in _FREE for w in rest) or (between and link != "xcomp"):
        return False
    if _verb(second) not in MANNER_OF_MOTION:
        return True
    if _verb(second) in STEERING and any(w.pos == "PRON" and w.text.lower() in {"lo", "la", "los", "las", "se"} for w in before[-2:]):
        return True
    return _dated(after)                                         # *venimos remando hace años*


def _attach(words: Sequence[AnnotatedToken], heads: dict[int, int], deps: dict[int, str], rules: Mapping[str, Construction]) -> None:
    """Two attachments of the parser that hide a gerund. *sigue siendo utilizado*: it hangs *siendo* on *sigue*; it belongs to the participle. *como lo vengo diciendo,
    es ...*: it calls *vengo* an auxiliary of a verb far away, though the gerund hangs on it."""
    for at, first in enumerate(words[:-1]):
        rule, near = rules.get(_verb(first)), words[at + 1]
        if rule is None or rule.form != "GERUND" or not v2._is_verbal(first) or v2._form(near) != "GERUND" or heads[near.index] != first.index:
            continue
        if deps[first.index] in {"aux", "aux:pass", "cop"} and deps[near.index] == "xcomp":
            deps[first.index] = "parataxis"
        if _verb(near) == "ser" and deps[near.index] in {"aux", "aux:pass", "mark", "dep"}:
            for w in words[at + 2:at + 5]:
                if heads[w.index] == first.index and deps[w.index] == "xcomp" and v2._is_verbal(w) and v2._form(w) == "PARTICIPLE":
                    heads[near.index], deps[near.index] = w.index, "aux:pass"
                    break
                if w.pos not in _FREE:
                    break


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
    _attach(words, heads, deps, rules)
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
        if rule.form == "GERUND":
            if not _gerund(first, second, deps[lexical.index], between, words[place[second.index] + 1:], words[:place[first.index]],
                           heads, deps, lexical.index, rule):
                continue
        elif not _gap_allows(between, rule, first, lexical.index, heads, deps):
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
            if m.lemma == "venir":
                notes.append(MOVEMENT_NOTE)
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


def derive(view: AnnotatedView, turn_id: str | None = None) -> list[v2.VerbalComplex]:
    """Every verbal complex of a view made by :func:`prepared`."""
    rules = CONSTRUCTIONS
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


__all__ = ["CONSTRUCTIONS", "GERUNDS", "INFINITIVES", "MANNER_OF_MOTION", "MOVEMENT_NOTE", "PATTERNS", "QUANTITIES", "RULES_VERSION", "TIME_WORDS", "derive", "prepared"]
