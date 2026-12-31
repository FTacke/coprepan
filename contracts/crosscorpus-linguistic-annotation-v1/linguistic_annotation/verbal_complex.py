"""Layer 4: CO.RA.PAN verbal complexes over a spaCy `AnnotatedView` (`corapan3-verbal-complex/v2`).

**The canonical and sole production representation of layer 4** (D36, 2026-09-11). Consumer code —
`ling_elab`, the export, any later instrument — reads the verbal complex below, never the historical
v1 construction label. The version id stays `v2` because the frozen gold, its hashes, the run logs
and the provenance chain are all sealed on that id; "v2" is the technical identity, and in the
architecture it is the *first* canonical, production-authorised layer 4.

Why a "v2" exists at all. The v1 derivation (`nlp/tense.py`, `corapan3-tense/v1`) was a provisional
benchmark candidate — the first deterministic transfer of the Legacy tense labels into one closed
vocabulary, built to make a goldset measurable — and it forced every verb into one
`construction` slot, so *había sido atacado* had to be **either** `PLUPERFECT` **or**
`PASSIVE_SER_PAST`, *estaba siendo tratado* fitted nowhere, and *ha podido conformar* could only be
described by pointing at one of its three members. The blinded human round on the 298-case TENSE-GOLD
sample surfaced exactly these failures before any scoring happened (the review record in
`data/human_review/tense_gold_v1/tense_gold_v1_review_issues.md`). v2 keeps the corpus-building goal --
robust **formal and constructional** annotation from which forms are trivially extractable -- and
represents the dimensions separately.

The unit is the **verbal complex**: a lexical predicate (or a copula) together with every auxiliary
that incides on it. This is the NGLE's *perífrasis verbal* (§28.1a: «un verbo auxiliar incide sobre un
verbo auxiliado ... construido en forma no personal ... sin dar lugar a dos predicaciones distintas»,
and auxiliaries «se pueden encadenar»), generalised to the compound tenses and the periphrastic
passive, which the NGLE treats beside the periphrases and which UD annotates with the same flat
structure: every auxiliary is a dependent (`aux`, `aux:pass`, `cop`) of the one lexical head.

    complex_id          "{turn_id}:VC{predicate_index}" -- one complex per predicate, stable as long as
                        the layer-3 analysis is (it is versioned; a re-parse invalidates the layer)
    members             every token of the complex, each with exactly one ROLE
    predicate_index     the lexical head; for a copular complex the copula itself
    features            orthogonal: finiteness, tense, mood, perfect, progressive, voice,
                        resultative, modal, future_periphrasis, existential
    paradigm            the traditional paradigm slot the finite carrier + perfect give
                        (PRESENT_PERFECT, PLUPERFECT, CONDITIONAL_PERFECT ...), derived
    patterns            the construction patterns present, in surface order = nesting order
    default_reference   PAST | FUTURE | UNMARKED -- **constructionally licensed default, not a
                        contextual temporal semantics**; kept for the variationist counts v1 was
                        built for and for the v1 compatibility view

Roles (the smallest set that separates what the corpus has to distinguish; UD-aligned):

    PREDICATE        the lexical head (verbo auxiliado / pleno); for an existential haber, haber itself
    COPULA           ser / estar as UD `cop` of a non-verbal predicate (*ha sido un placer*)
    AUX_PERFECT      haber + participle (tiempos compuestos; UD `aux`)
    AUX_PASSIVE      ser + participle (pasiva perifrástica; UD `aux:pass` / `aux`)
    AUX_PROGRESSIVE  estar + gerund (UD `aux`)
    AUX_RESULTATIVE  estar + participle (*estaba cerrado*; UD usually `cop` + ADJ, kept as a pattern
                     because v1 counted it and the corpus contains it)
    AUX_MODAL        poder / deber / soler / saber / querer / tener que / haber de|que + infinitive
                     (perífrasis modales, NGLE §28.6; UD Spanish lists them as AUX)
    AUX_FUTURE       ir + a + infinitive (perífrasis temporal, NGLE §28.8; UD `aux`)
    PARTICLE         the `a` / `que` / `de` that a periphrasis requires (RAE: «no debe omitirse la
                     preposición»); a member, so the surface span of the complex is reconstructable

Nothing here touches layer 3: `morph` is read, never written (the v1 test that asserts the spaCy
annotation is byte-identical before and after derivation applies to v2 too). A formal *-ra* form
stays `Mood=Sub, Tense=Imp` in `morph` whatever a later usage study says about it; usage is a separate,
optional note (`tense_gold_v2.py`), never a feature of the complex.

What v2 deliberately does **not** do: predict functional readings (epistemic vs temporal future,
condicional periodístico, indicative *-ra*), detect the language of a turn, or decide anything for
non-Spanish material. Those belong to corpus *use*, on an extracted sub-corpus with its own study.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Iterable, Sequence

from .tokens import AnnotatedToken, AnnotatedView

RULES_VERSION = "corapan3-verbal-complex/v2"

# ------------------------------------------------------------------------------ vocabularies

ROLES = ("PREDICATE", "COPULA", "AUX_PERFECT", "AUX_PASSIVE", "AUX_PROGRESSIVE", "AUX_RESULTATIVE",
         "AUX_MODAL", "AUX_FUTURE", "AUX_ASPECTUAL", "AUX_OTHER", "PARTICLE")
PATTERNS = ("HABER_PARTICIPLE", "SER_PARTICIPLE", "ESTAR_GERUND", "ESTAR_PARTICIPLE",
            "MODAL_INFINITIVE", "IR_A_INFINITIVE", "ASPECTUAL_GERUND", "COPULA")
#: Gerund periphrases other than the progressive (NGLE §28.14–28.15: *ir / venir / andar / seguir /
#: llevar / continuar + gerundio*). Typed only when the parser attached the verb as an auxiliary.
ASPECTUAL_GERUND_LEMMAS = frozenset({"ir", "venir", "andar", "seguir", "llevar", "continuar", "quedar"})
FINITENESS = ("FINITE", "INFINITIVE", "GERUND", "PARTICIPLE")
TENSES = ("PRESENT", "PAST", "IMPERFECT", "FUTURE")          # UD Pres / Past / Imp / Fut
MOODS = ("INDICATIVE", "SUBJUNCTIVE", "CONDITIONAL", "IMPERATIVE")  # UD Ind / Sub / Cnd / Imp
VOICES = ("ACTIVE", "PASSIVE")
PARADIGMS = (
    "PRESENT", "PRETERITE", "IMPERFECT", "FUTURE", "CONDITIONAL",
    "PRESENT_PERFECT", "PRETERITE_ANTERIOR", "PLUPERFECT", "FUTURE_PERFECT", "CONDITIONAL_PERFECT",
    "PRESENT_SUBJUNCTIVE", "IMPERFECT_SUBJUNCTIVE", "FUTURE_SUBJUNCTIVE",
    "PERFECT_SUBJUNCTIVE", "PLUPERFECT_SUBJUNCTIVE", "FUTURE_PERFECT_SUBJUNCTIVE",
    "IMPERATIVE",
    "INFINITIVE", "PERFECT_INFINITIVE", "GERUND", "PERFECT_GERUND", "PARTICIPLE",
)
REFERENCES = ("PAST", "FUTURE", "UNMARKED")

#: The modal auxiliaries of the Spanish UD `AUX` list (poder, saber, querer, soler, deber, haber
#: que/de) plus `tener que`, which the corpus uses constantly and the NGLE treats as a modal
#: periphrasis (§28.6). Only counted when the parser has attached them as an auxiliary.
MODAL_LEMMAS = frozenset({"poder", "deber", "soler", "saber", "querer", "tener", "haber"})
#: Particles a periphrasis may require between auxiliary and auxiliado.
PARTICLE_TEXTS = frozenset({"a", "que", "de"})
_IGNORABLE_POS = frozenset({"PRON", "ADV", "PART", "PUNCT"})
_IGNORABLE_TEXT = frozenset({"no", "ya", "se", "me", "te", "nos", "os", "lo", "la", "los", "las", "le", "les",
                             "aún", "aun", "todavía", "también", "solo", "sólo"})


def _vals(token: AnnotatedToken, key: str) -> set[str]:
    value = token.morph.get(key)
    if not value:
        return set()
    return {v.strip() for v in str(value).split(",") if v.strip()}


def _lemma(t: AnnotatedToken) -> str:
    return t.lemma.lower()


def _form(t: AnnotatedToken) -> str | None:
    forms = _vals(t, "VerbForm")
    for name, value in (("Fin", "FINITE"), ("Inf", "INFINITIVE"), ("Ger", "GERUND"), ("Part", "PARTICIPLE")):
        if name in forms:
            return value
    return None


def _tense(t: AnnotatedToken) -> str | None:
    tense = _vals(t, "Tense")
    for name, value in (("Pres", "PRESENT"), ("Past", "PAST"), ("Imp", "IMPERFECT"), ("Fut", "FUTURE")):
        if name in tense:
            return value
    return None


def _mood(t: AnnotatedToken) -> str | None:
    mood = _vals(t, "Mood")
    for name, value in (("Ind", "INDICATIVE"), ("Sub", "SUBJUNCTIVE"), ("Cnd", "CONDITIONAL"), ("Imp", "IMPERATIVE")):
        if name in mood:
            return value
    return None


def _is_verbal(t: AnnotatedToken) -> bool:
    return t.pos in {"VERB", "AUX"}


# ------------------------------------------------------------------------------ records


@dataclass(frozen=True)
class Member:
    token_index: int
    text: str
    lemma: str
    role: str
    evidence: str                      # dependency | adjacency | rule
    verb_form: str | None = None       # the member's own VerbForm, read from layer 3
    tense: str | None = None
    mood: str | None = None

    def to_dict(self) -> dict:
        return {"token_index": self.token_index, "text": self.text, "lemma": self.lemma, "role": self.role,
                "evidence": self.evidence, "verb_form": self.verb_form, "tense": self.tense, "mood": self.mood}


@dataclass(frozen=True)
class VerbalComplex:
    complex_id: str
    turn_id: str
    predicate_index: int
    predicate_lemma: str
    members: tuple[Member, ...]
    finiteness: str
    tense: str | None
    mood: str | None
    perfect: bool
    progressive: bool
    voice: str
    resultative: bool
    modal: str | None
    future_periphrasis: bool
    existential: bool
    copular: bool
    nonverbal_predicate_index: int | None
    patterns: tuple[str, ...]
    paradigm: str
    default_reference: str
    finite_carrier_index: int | None
    #: FINITE_CARRIER when the perfect auxiliary is the finite carrier (*ha cantado*, *ha podido
    #: cantar*); NONFINITE_AUXILIADO when it sits inside a modal / future auxiliado (*podría haber
    #: hecho*, *va a haber terminado*); None without a perfect.
    perfect_scope: str | None = None
    #: The paradigm of a non-finite perfect auxiliado (PERFECT_INFINITIVE / PERFECT_GERUND), only
    #: when `perfect_scope == "NONFINITE_AUXILIADO"`.
    auxiliado_paradigm: str | None = None
    #: the lemma of an aspectual gerund auxiliary (*vamos conociendo*), None otherwise
    aspectual: str | None = None
    rules_version: str = RULES_VERSION
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def member_indices(self) -> tuple[int, ...]:
        return tuple(m.token_index for m in self.members)

    def role_of(self, token_index: int) -> str | None:
        for m in self.members:
            if m.token_index == token_index:
                return m.role
        return None

    def to_dict(self) -> dict:
        return {
            "complex_id": self.complex_id, "turn_id": self.turn_id, "rules_version": self.rules_version,
            "predicate_index": self.predicate_index, "predicate_lemma": self.predicate_lemma,
            "members": [m.to_dict() for m in self.members],
            "features": {
                "finiteness": self.finiteness, "tense": self.tense, "mood": self.mood,
                "perfect": self.perfect, "progressive": self.progressive, "voice": self.voice,
                "resultative": self.resultative, "modal": self.modal,
                "future_periphrasis": self.future_periphrasis, "existential": self.existential,
                "copular": self.copular, "nonverbal_predicate_index": self.nonverbal_predicate_index,
                "aspectual": self.aspectual,
            },
            "patterns": list(self.patterns), "paradigm": self.paradigm,
            "perfect_scope": self.perfect_scope, "auxiliado_paradigm": self.auxiliado_paradigm,
            "default_reference": self.default_reference,
            "finite_carrier_index": self.finite_carrier_index, "notes": list(self.notes),
        }


# ------------------------------------------------------------------------------ derived dimensions


def paradigm_of(finiteness: str, tense: str | None, mood: str | None, perfect: bool) -> str:
    """The traditional paradigm slot from the finite carrier's features and the perfect auxiliary.

    UD keeps features on each word and never names the compound tense (Tense.html: «if a tense is
    constructed periphrastically ... the features will probably not directly reveal the tense»); the
    slot name is CO.RA.PAN's derived convenience, so a linguist can ask for "all pluperfects" without
    joining `haber(Imp)` with a participle by hand.
    """
    if finiteness == "INFINITIVE":
        return "PERFECT_INFINITIVE" if perfect else "INFINITIVE"
    if finiteness == "GERUND":
        return "PERFECT_GERUND" if perfect else "GERUND"
    if finiteness == "PARTICIPLE":
        return "PARTICIPLE"
    if mood == "IMPERATIVE":
        return "IMPERATIVE"
    if mood == "CONDITIONAL":
        return "CONDITIONAL_PERFECT" if perfect else "CONDITIONAL"
    if mood == "SUBJUNCTIVE":
        if tense in ("IMPERFECT", "PAST"):
            return "PLUPERFECT_SUBJUNCTIVE" if perfect else "IMPERFECT_SUBJUNCTIVE"
        if tense == "FUTURE":
            return "FUTURE_PERFECT_SUBJUNCTIVE" if perfect else "FUTURE_SUBJUNCTIVE"
        return "PERFECT_SUBJUNCTIVE" if perfect else "PRESENT_SUBJUNCTIVE"
    # indicative, or a finite form the parser left without Mood
    if tense == "PAST":
        return "PRETERITE_ANTERIOR" if perfect else "PRETERITE"
    if tense == "IMPERFECT":
        return "PLUPERFECT" if perfect else "IMPERFECT"
    if tense == "FUTURE":
        return "FUTURE_PERFECT" if perfect else "FUTURE"
    return "PRESENT_PERFECT" if perfect else "PRESENT"


def default_reference_of(paradigm: str, future_periphrasis: bool, tense: str | None) -> str:
    """The reference a construction licenses by its form alone -- the v1 mapping, kept so the two
    variationist counts (preterite vs present perfect; synthetic vs periphrastic future) remain
    computable. A present with a future adverbial stays UNMARKED; this is not temporal semantics."""
    if future_periphrasis:
        return "FUTURE" if tense == "PRESENT" else "UNMARKED"
    if paradigm in ("PRETERITE", "IMPERFECT", "PRESENT_PERFECT", "PLUPERFECT", "PRETERITE_ANTERIOR",
                    "PERFECT_INFINITIVE", "PERFECT_GERUND"):
        return "PAST"
    if paradigm == "FUTURE":
        return "FUTURE"
    return "UNMARKED"


# ------------------------------------------------------------------------------ derivation


def _sentences(view: AnnotatedView) -> list[list[AnnotatedToken]]:
    out: dict[int, list[AnnotatedToken]] = {}
    for t in view.tokens:
        if t.is_punct or t.text.isspace():
            continue
        out.setdefault(t.sentence_index, []).append(t)
    return [out[k] for k in sorted(out)]


def _aux_like(t: AnnotatedToken, head: AnnotatedToken) -> bool:
    """Is `t` an auxiliary dependent of `head` in the parse? UD `aux` / `aux:pass` / `cop`, plus the
    parser's occasional `dep` for a gerund *siendo* / *estando* between a finite auxiliary and the
    participle (observed on the canonical annotation: *estaba siendo tratado*)."""
    if not _is_verbal(t):
        return False
    if t.dep in {"aux", "aux:pass", "cop"}:
        return True
    return t.dep == "dep" and t.pos == "AUX" and _lemma(t) in {"ser", "estar"} and _form(t) == "GERUND"


#: What an auxiliary's auxiliado must look like. A parse that attaches *habían* to a finite verb, or
#: *va* to an adverb, has produced an auxiliary without a possible auxiliado; the repair below moves
#: it to the adjacent token that can take it. Observed on the canonical parse in three of 298 gold
#: cases (*habían alertado*, *va nuevamente a ser movido*, *no va a haber entrega*).
_REQUIRED_AUXILIADO = {"haber": ("PARTICIPLE",), "ser": ("PARTICIPLE",),
                       "estar": ("GERUND", "PARTICIPLE"), "ir": ("INFINITIVE",)}


def _repair_attachments(words: Sequence[AnnotatedToken], heads: dict[int, int]) -> dict[int, str]:
    """Re-attach an auxiliary whose parse head -- and whose head's whole auxiliary chain -- cannot
    contain its auxiliado. Returns the evidence per repaired token; `heads` is updated in place.

    UD attaches *every* auxiliary of a chain flat to one head (*va a ser convocado*: both `va` and
    `ser` under `convocado`; *ha sido una estrategia*: both under the noun), so an auxiliary is only
    misattached when nothing after it in the head's chain has the form it requires. The repair is
    local (a few tokens to the right, skipping particles, adverbs and clitics), moves the auxiliary
    onto the *lexical* head of the token it finds (flat, as UD would have it), and never touches a
    copular predicate."""
    evidence: dict[int, str] = {}
    positions = {t.index: i for i, t in enumerate(words)}
    by_index = {t.index: t for t in words}
    dependants: dict[int, list[AnnotatedToken]] = {}
    for t in words:
        dependants.setdefault(heads[t.index], []).append(t)

    def chain_after(head_index: int, t: AnnotatedToken) -> list[AnnotatedToken]:
        """The head and its *auxiliary* dependants after `t` -- a lexical `xcomp` / `ccomp` sibling
        is a different predicate, not a link of this chain."""
        head = by_index.get(head_index)
        out = [c for c in dependants.get(head_index, [])
               if c.index != t.index and c.index > t.index and head is not None and _aux_like(c, head)]
        if head is not None and _is_verbal(head) and head.index > t.index:
            out.append(head)
        return out

    for t in words:
        lemma = _lemma(t)
        if t.pos != "AUX" or t.dep not in {"aux", "aux:pass"} or lemma not in _REQUIRED_AUXILIADO:
            continue
        head = by_index.get(heads[t.index])
        if head is None:
            continue
        if not _is_verbal(head) and any(c.dep == "cop" for c in dependants.get(head.index, [])):
            continue                                  # a copular predicate: the attachment is UD's own
        required = _REQUIRED_AUXILIADO[lemma]
        if any(_form(c) in required for c in chain_after(head.index, t)):
            continue                                  # the chain can carry it: nothing to repair
        i = positions[t.index]
        for j in range(i + 1, min(len(words), i + 5)):
            w = words[j]
            if lemma == "haber" and _form(w) == "INFINITIVE" and _is_verbal(w) \
                    and any(x.text.lower() in {"de", "que"} for x in words[i + 1:j]):
                break                                 # haber de / haber que + infinitive: a modal, attached as parsed
            if _is_verbal(w) and _form(w) in required:
                target = w
                # flat attachment: if the token found is itself an auxiliary of a lexical head, attach there
                target_head = by_index.get(heads[target.index])
                if target_head is not None and target_head.index != target.index and target.dep in {"aux", "aux:pass", "cop", "dep"} \
                        and target.pos == "AUX":
                    target = target_head
                heads[t.index] = target.index
                evidence[t.index] = "adjacency_repair"
                break
            if w.text.lower() in PARTICLE_TEXTS or w.pos in _IGNORABLE_POS or w.text.lower() in _IGNORABLE_TEXT:
                continue
            break
    return evidence


def derive(view: AnnotatedView, turn_id: str | None = None) -> list[VerbalComplex]:
    """Every verbal complex of the view, dependency-first with a narrow adjacency fallback."""
    turn_id = turn_id or view.transcript_id
    by_index = {t.index: t for t in view.tokens}
    heads_of = {t.index: t.head_index for t in view.tokens}
    repaired: dict[int, str] = {}
    for words in _sentences(view):
        repaired.update(_repair_attachments(words, heads_of))
    children: dict[int, list[AnnotatedToken]] = {}
    for t in view.tokens:
        if heads_of[t.index] != t.index:
            children.setdefault(heads_of[t.index], []).append(t)
    out: list[VerbalComplex] = []
    consumed: set[int] = set()

    for words in _sentences(view):
        positions = {t.index: i for i, t in enumerate(words)}

        # --- 1. the heads: a verbal token that is not itself an auxiliary of another token, or a
        #        non-verbal token that carries a copula
        heads: list[tuple[AnnotatedToken, bool]] = []
        for t in words:
            if _is_verbal(t):
                head = by_index.get(heads_of[t.index])
                if head is not None and head.index != t.index and _aux_like(t, head):
                    continue                              # a member of another complex
                heads.append((t, False))
            elif any(c.dep == "cop" and _is_verbal(c) for c in children.get(t.index, [])):
                heads.append((t, True))

        for head, nonverbal in heads:
            if head.index in consumed:
                continue
            auxes = [c for c in children.get(head.index, []) if _aux_like(c, head) and c.index not in consumed]
            evidence = {c.index: repaired.get(c.index, "dependency") for c in auxes}
            # --- 2. adjacency fallback: an auxiliary the parser left unattached immediately before
            #        a non-finite head (v1 kept the same fallback; it is rare on the canonical parse)
            if not auxes and not nonverbal and _form(head) in ("PARTICIPLE", "INFINITIVE", "GERUND"):
                i = positions[head.index]
                for j in range(i - 1, max(-1, i - 4), -1):
                    w = words[j]
                    if w.pos == "AUX" and _lemma(w) in {"haber", "ser", "estar", "ir"} and w.index not in consumed \
                            and not any(x.head_index == w.index for x in words if x.index != w.index and _is_verbal(x)):
                        auxes = [w]
                        evidence[w.index] = "adjacency"
                        break
                    if w.text.lower() in PARTICLE_TEXTS or w.pos in _IGNORABLE_POS or w.text.lower() in _IGNORABLE_TEXT:
                        continue
                    break
            # copular participle used nominally (*no fue la impulsada por ...*): a `det` child makes the
            # participle a nominal predicate; treat the copula as the verbal part, the participle as
            # its non-verbal predicate
            if not nonverbal and _form(head) == "PARTICIPLE" and any(c.dep == "det" for c in children.get(head.index, [])) \
                    and any(c.dep == "cop" for c in auxes):
                nonverbal = True
            # --- 3. a non-verbal head left without any verbal member. Its copula is already a member of an
            #        earlier complex: a token has one parse head, so the only way there is the adjacency
            #        fallback of a bare non-finite verb between the copula and this head (*son, a ver, casi dos
            #        años*; *estás ahorrándote cosas*). A non-verbal token alone is no verbal complex, and a
            #        second complex over the same copula would count it twice, so the head forms none. The
            #        parse conflict stays visible as a note on the complex that holds the copula. Before
            #        2026-11-08 this input reached `_build` with an empty chain and raised IndexError; no
            #        input that derived before reaches this branch.
            if nonverbal and not auxes:
                _note_absorbed_copula(out, head, children, consumed)
                continue

            complexes = _assemble(turn_id, head, nonverbal, auxes, evidence, words, positions, by_index, children)
            for cx in complexes:
                consumed.update(cx.member_indices)
                out.append(cx)
    out.sort(key=lambda c: c.predicate_index)
    return out


def _note_absorbed_copula(out: list[VerbalComplex], head: AnnotatedToken, children: dict[int, list[AnnotatedToken]],
                          consumed: set[int]) -> None:
    """Note, on the complex that already holds it, every copula the parser attached to the non-verbal ``head``."""
    for cop in children.get(head.index, []):
        if cop.dep != "cop" or not _is_verbal(cop) or cop.index not in consumed:
            continue
        for k, cx in enumerate(out):
            if cop.index in cx.member_indices:
                note = (f"copula {cop.text!r} (token {cop.index}) is parsed as cop of the non-verbal {head.text!r} (token {head.index}); "
                        f"it stays a member of this complex only ({cx.members[[m.token_index for m in cx.members].index(cop.index)].evidence}), "
                        "and the non-verbal head forms no second complex")
                out[k] = replace(cx, notes=cx.notes + (note,))
                break


def _assemble(turn_id: str, head: AnnotatedToken, nonverbal: bool, auxes: list[AnnotatedToken],
              evidence: dict[int, str], words: Sequence[AnnotatedToken], positions: dict[int, int],
              by_index: dict[int, AnnotatedToken], children: dict[int, list[AnnotatedToken]]) -> list[VerbalComplex]:
    """Roles, features and the *van a ir a comer* split for one head and its auxiliaries."""
    ordered = sorted(auxes, key=lambda t: positions.get(t.index, 10**9))
    lo = min([positions[head.index]] + [positions[a.index] for a in ordered if a.index in positions])
    hi = positions[head.index]
    span = [w for w in words[lo:hi + 1]]
    aux_ids = {a.index for a in ordered}

    # --- the motion-verb split: ir(Fin) a ir(Inf) a INF  ->  [ir(Fin) a ir(Inf)] is the future
    #     periphrasis with a movement predicate; the final infinitive is its purpose complement.
    #     NGLE §28.8 keeps ir a + infinitivo a periphrasis only when ir has lost its movement sense;
    #     the reviewer read TG-060 *van a ir a comer* and TG-269 *va a ir a representar* that way.
    if not nonverbal and _form(head) == "INFINITIVE":
        fin_ir = [a for a in ordered if _lemma(a) == "ir" and _form(a) == "FINITE"]
        inf_ir = [a for a in ordered if _lemma(a) == "ir" and _form(a) == "INFINITIVE" and _lemma(head) != "ir"]
        if fin_ir and inf_ir:
            motion = inf_ir[0]
            inner = [a for a in ordered if positions[a.index] < positions[motion.index]]
            sub_span = [w for w in words[positions[inner[0].index] if inner else positions[motion.index]: positions[motion.index] + 1]]
            cx = _build(turn_id, motion, False, inner, evidence, sub_span, by_index, children,
                        notes=("motion_ir_split: the periphrasis ends at the movement verb; the following "
                               "a + infinitive is its purpose complement, not a member",))
            rest = [a for a in ordered if positions[a.index] > positions[motion.index]]
            # the purpose infinitive keeps a complex of its own (bare, or with whatever auxiliaries
            # follow the movement verb), so every verbal predicate stays representable
            start = positions[rest[0].index] if rest else hi
            return [cx, _build(turn_id, head, nonverbal, rest, evidence, words[start:hi + 1], by_index, children,
                               notes=("purpose infinitive after a movement ir; not part of the periphrasis",))]
    return [_build(turn_id, head, nonverbal, ordered, evidence, span, by_index, children)]


def _build(turn_id: str, head: AnnotatedToken, nonverbal: bool, auxes: list[AnnotatedToken],
           evidence: dict[int, str], span: Sequence[AnnotatedToken], by_index: dict[int, AnnotatedToken],
           children: dict[int, list[AnnotatedToken]], notes: tuple[str, ...] = ()) -> VerbalComplex:
    aux_ids = [a.index for a in auxes]
    verbal_chain: list[AnnotatedToken] = sorted(auxes + ([] if nonverbal else [head]), key=lambda t: t.index)
    if not verbal_chain:
        # `derive` never builds a complex without a verbal member (step 3); reaching this is an inconsistent call, refused explicitly
        raise ValueError(f"{turn_id}: no verbal member for head {head.text!r} (token {head.index}); a verbal complex needs one")
    # the copula of a non-verbal predicate is the predicate of the *verbal* complex
    copula = next((a for a in auxes if a.dep == "cop"), None) if nonverbal else None
    predicate = copula if (nonverbal and copula is not None) else (head if not nonverbal else None)
    if predicate is None:                       # a non-verbal head whose only auxiliaries are not a copula
        predicate = verbal_chain[-1]
    members: list[Member] = []
    patterns: list[str] = []
    perfect = progressive = resultative = future = False
    voice = "ACTIVE"
    modal: str | None = None
    aspectual: str | None = None
    existential = False

    def next_verbal(after: AnnotatedToken) -> AnnotatedToken | None:
        later = [t for t in verbal_chain if t.index > after.index]
        return later[0] if later else None

    for t in verbal_chain:
        role = None
        lemma = _lemma(t)
        following = next_verbal(t)
        if t.index == predicate.index:
            role = "COPULA" if (nonverbal and copula is not None and t.index == copula.index) else "PREDICATE"
            if role == "COPULA":
                patterns.append("COPULA")
            if role == "PREDICATE" and lemma == "haber" and not any(_form(x) == "PARTICIPLE" and x.index > t.index for x in verbal_chain):
                existential = True
        elif lemma == "haber" and following is not None and _form(following) == "PARTICIPLE":
            role, perfect = "AUX_PERFECT", True
            patterns.append("HABER_PARTICIPLE")
        elif lemma == "haber" and following is not None and _form(following) == "INFINITIVE":
            role, modal = "AUX_MODAL", "haber"          # haber de / haber que + infinitive
            patterns.append("MODAL_INFINITIVE")
        elif lemma == "ser" and following is not None and _form(following) == "PARTICIPLE" and not nonverbal:
            role, voice = "AUX_PASSIVE", "PASSIVE"
            patterns.append("SER_PARTICIPLE")
        elif lemma == "ser" and t.dep == "cop":
            role = "COPULA"
            patterns.append("COPULA")
        elif lemma == "estar" and following is not None and _form(following) == "GERUND":
            role, progressive = "AUX_PROGRESSIVE", True
            patterns.append("ESTAR_GERUND")
        elif lemma == "estar" and following is not None and _form(following) == "PARTICIPLE" and not nonverbal:
            role, resultative = "AUX_RESULTATIVE", True
            patterns.append("ESTAR_PARTICIPLE")
        elif lemma == "estar" and t.dep == "cop":
            role = "COPULA"
            patterns.append("COPULA")
        elif lemma == "ir" and following is not None and _form(following) == "INFINITIVE":
            role, future = "AUX_FUTURE", True
            patterns.append("IR_A_INFINITIVE")
        elif lemma in MODAL_LEMMAS and following is not None and _form(following) == "INFINITIVE":
            role, modal = "AUX_MODAL", lemma
            patterns.append("MODAL_INFINITIVE")
        elif lemma in ASPECTUAL_GERUND_LEMMAS and following is not None and _form(following) == "GERUND":
            role, aspectual = "AUX_ASPECTUAL", lemma
            patterns.append("ASPECTUAL_GERUND")
        else:
            # an auxiliary the rules cannot type (a parser error, or a periphrasis outside the
            # inventory): kept as a member so nothing is lost, typed by its parse relation, and
            # noted -- never promoted to a second predicate
            role = "COPULA" if t.dep == "cop" else "AUX_OTHER"
            if role == "AUX_OTHER":
                notes = notes + (f"untyped auxiliary {t.text!r} kept as AUX_OTHER",)
        members.append(Member(t.index, t.text, lemma, role, evidence.get(t.index, "rule" if t.index == predicate.index else "dependency"),
                              _form(t), _tense(t), _mood(t)))
    # particles inside the span between two verbal members
    verbal_idx = {m.token_index for m in members}
    for w in span:
        if w.index in verbal_idx:
            continue
        if w.text.lower() in PARTICLE_TEXTS and w.pos in {"ADP", "SCONJ"} and w.dep in {"mark", "case", "fixed"} \
                and any(m.token_index < w.index for m in members) and any(m.token_index > w.index for m in members):
            members.append(Member(w.index, w.text, w.lemma.lower(), "PARTICLE", "dependency", None, None, None))
    members.sort(key=lambda m: m.token_index)

    carrier = next((t for t in verbal_chain if _form(t) == "FINITE"), None)
    if carrier is not None:
        finiteness, tense, mood = "FINITE", _tense(carrier), _mood(carrier)
    else:
        first = verbal_chain[0]
        finiteness, tense, mood = _form(first) or "FINITE", _tense(first), _mood(first)
    # Where the perfect sits. *ha podido conformar*: haber is the finite carrier, the whole complex
    # is a present perfect. *podría haber hecho*: the carrier is the modal and `haber hecho` is its
    # non-finite auxiliado (NGLE §28.1a: auxiliaries chain, the auxiliado keeps its own form), so the
    # paradigm is the modal's CONDITIONAL and the perfect is scoped to the auxiliado -- which is what
    # the reviewer decided for TG-084 (`PERFECT_INFINITIVE` on *hecho*, the modal beside it).
    perfect_member = next((m for m in members if m.role == "AUX_PERFECT"), None)
    perfect_scope: str | None = None
    if perfect_member is not None:
        if carrier is None or perfect_member.token_index == carrier.index:
            perfect_scope = "FINITE_CARRIER"
        else:
            perfect_scope = "NONFINITE_AUXILIADO"
    paradigm = paradigm_of(finiteness, tense, mood, perfect and perfect_scope == "FINITE_CARRIER")
    auxiliado_paradigm = None
    if perfect_scope == "NONFINITE_AUXILIADO":
        auxiliado_paradigm = paradigm_of(_form(by_index[perfect_member.token_index]) or "INFINITIVE", None, None, True)
    reference = default_reference_of(paradigm, future, tense)
    return VerbalComplex(
        complex_id=f"{turn_id}:VC{predicate.index}", turn_id=turn_id,
        predicate_index=predicate.index, predicate_lemma=_lemma(predicate), members=tuple(members),
        finiteness=finiteness, tense=tense, mood=mood, perfect=perfect, progressive=progressive,
        voice=voice, resultative=resultative, modal=modal, future_periphrasis=future,
        existential=existential, copular=nonverbal or any(m.role == "COPULA" for m in members), aspectual=aspectual,
        nonverbal_predicate_index=head.index if nonverbal else None,
        patterns=tuple(patterns), paradigm=paradigm, default_reference=reference,
        finite_carrier_index=carrier.index if carrier is not None else None,
        perfect_scope=perfect_scope, auxiliado_paradigm=auxiliado_paradigm, notes=tuple(notes),
    )


def complex_of(complexes: Iterable[VerbalComplex], token_index: int) -> VerbalComplex | None:
    for cx in complexes:
        if token_index in cx.member_indices:
            return cx
    return None


# ------------------------------------------------- v1 compatibility view (HISTORICAL EVALUATION ONLY)
#
# D36 retired `corapan3-tense/v1` from the production architecture, so this is **not** a layer-4
# production field and no new consumer should read it. It exists for exactly one purpose: the
# completed TENSE-GOLD evaluation scored four arms in the v1 construction vocabulary, and that
# published result has to stay reproducible. The per-token `v1_records()` shim, which existed only
# to feed hypothetical consumers of the v1 field set, was removed with D36: no consumer existed and
# carrying a retired representation through the production record is exactly what the decision
# rules out.

#: v1 constructions that v2 expresses as one paradigm value with no further dimension.
_V1_FROM_PARADIGM = {
    "PRETERITE": "PRETERITE", "IMPERFECT": "IMPERFECT", "FUTURE": "SYNTHETIC_FUTURE",
    "CONDITIONAL": "CONDITIONAL", "IMPERFECT_SUBJUNCTIVE": "IMPERFECT_SUBJUNCTIVE",
    "PRESENT_PERFECT": "PRESENT_PERFECT", "PLUPERFECT": "PLUPERFECT", "FUTURE_PERFECT": "FUTURE_PERFECT",
    "CONDITIONAL_PERFECT": "CONDITIONAL_PERFECT", "PERFECT_INFINITIVE": "PERFECT_INFINITIVE",
    "PERFECT_SUBJUNCTIVE": "PERFECT_SUBJUNCTIVE", "PLUPERFECT_SUBJUNCTIVE": "PERFECT_SUBJUNCTIVE",
    "PRETERITE_ANTERIOR": "OTHER_PAST_FORM", "PERFECT_GERUND": "PERFECT_INFINITIVE",
}


def v1_construction(cx: VerbalComplex) -> str:
    """The single v1 label a complex would carry, applying v1's own rule precedence.
    **Historical evaluation only** — see the section note above; not a production field.

    **Approximate compatibility, documented as such.** v1 put voice, perfect and periphrasis into one
    slot with a fixed precedence (periphrastic future > haber+sido passive > passive > resultative >
    haber+participle > finite form). This function reproduces that precedence so historical counts
    and the frozen goldset strata stay comparable. It is lossy by construction: `PLUPERFECT` +
    `PASSIVE` becomes `PASSIVE_SER_PAST`, and *va a ser convocado* becomes `PERIPHRASTIC_FUTURE`
    with the voice dropped. Exact reconstruction is only possible from the v2 record.
    """
    if cx.future_periphrasis:
        if cx.tense == "PRESENT" and cx.mood in (None, "INDICATIVE"):
            return "PERIPHRASTIC_FUTURE"
        if cx.tense == "IMPERFECT" and cx.mood in (None, "INDICATIVE"):
            return "PERIPHRASTIC_FUTURE_PAST"
        return "NONE"
    if cx.perfect_scope == "NONFINITE_AUXILIADO":
        # v1 labelled the `haber(Inf) + participle` pair and never saw the modal in front of it
        return "PASSIVE_SER_PAST" if cx.voice == "PASSIVE" else "PERFECT_INFINITIVE"
    if cx.voice == "PASSIVE":
        if cx.perfect or (cx.tense in ("PAST", "IMPERFECT") and cx.mood in (None, "INDICATIVE")):
            return "PASSIVE_SER_PAST"
        return _V1_FROM_PARADIGM.get(cx.paradigm, "NONE")
    if cx.resultative and cx.tense in ("PAST", "IMPERFECT") and cx.mood in (None, "INDICATIVE") and not cx.perfect:
        return "RESULTATIVE_ESTAR_PAST"
    return _V1_FROM_PARADIGM.get(cx.paradigm, "NONE")


__all__ = ["ASPECTUAL_GERUND_LEMMAS", "FINITENESS", "MODAL_LEMMAS", "MOODS", "PARADIGMS", "PATTERNS", "REFERENCES", "ROLES",
           "RULES_VERSION", "TENSES", "VOICES", "Member", "VerbalComplex", "complex_of",
           "default_reference_of", "derive", "paradigm_of", "v1_construction"]
