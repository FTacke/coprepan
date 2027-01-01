"""The lemma layer L1 (``phs-lemma-l1/v1``): lemmas of verbs with pronouns, discourse markers, shortened adjectives and plural nouns and adjectives. Standard library only.

It reads the lemma the chain has so far (``post_lemma`` of ``morph_post`` where a rule set it, else the parser's) and never writes over it: its answer stands in columns
of its own, with the rule that made it. The decision functions are those of ``tools/nlp_dev/lemmas.py`` of panhispanic_studies as the expert check of 2026-12-31 saw them
(sha256 2ce91ad2b5a69dec85990dcd90106f309e0d9d98a5d7545110dcb801ffecfe63); the loading of the files differs, and NO_INFINITIVE has been narrowed since: it no longer
gives its verb where the neighbouring words show a noun or a foreign passage (:func:`verb_place`, not part of that check). Rules can be switched off in ``INSTRUMENT.json``
(``components.lemmas.rules_off``) for both corpora at once; there is no other switch. What is changed here is changed in the component's digest.
"""

from __future__ import annotations

import csv
import hashlib
import io
import lzma
import re
from pathlib import Path
from typing import Any, Mapping, NamedTuple

from . import identity

LAYER = "lemma_l1"
CONTRACT = "lemma-l1/v1"
VERSION_ID = "phs-lemma-l1/v1"
#: every rule that can change a lemma
RULES = ("ACCENT", "APOCOPE", "CLITIC_HOST", "CLITIC_OFF", "MARKER", "NO_INFINITIVE", "TABLE")
#: CHANGED: the lemma given; AMBIGUOUS: grammar leaves two verbs; OPEN: a pronoun stands in the lemma and no host is found; WITHHELD: a rule that is switched off would change it
STATES = ("CHANGED", "AMBIGUOUS", "OPEN", "WITHHELD")
COLUMNS = ("l1_lemma", "l1_rule", "l1_state")
TABLES = ("rules/lemma-l1/plural_lemmas.csv", "rules/lemma-l1/adjective_lemmas.csv")
NOMINAL = "rules/lemma-l1/nominal_homographs.csv"
LEXICON = "rules/morph-post-v1/lexicon.csv.xz"

# --- the qualified rules ----------------------------------------------------------------------------------------------------------------

CLITICS = ("nos", "los", "las", "les", "me", "te", "se", "os", "lo", "la", "le")
PLAIN = str.maketrans("áéíóú", "aeiou")
VERB = ("VERB", "AUX")
INFINITIVE = re.compile(r"(ar|er|ir|ír)$")
#: hosts where grammar leaves one verb: the other reading is a finite past or present form, and those take no clitic behind them (dar "di", saber "sé")
HOST = {"di": "decir", "haz": "hacer", "se": "ser"}
#: forms that are no verb any more: their lemma stays whatever it is
INTERJECTIONS = {"ándale", "ándele", "órale", "híjole", "újule", "épale"}
#: convention of 2026-12-31: a discourse marker that still has the form of its verb takes the verb's lemma; only where the parser gave no infinitive
MARKERS = {"anda": "andar", "andá": "andar", "vamos": "ir", "venga": "venir", "vaya": "ir", "oye": "oír", "oiga": "oír", "oigan": "oír", "mira": "mirar", "mirá": "mirar", "mire": "mirar", "miren": "mirar", "viva": "vivir", "vivan": "vivir", "vale": "valer", "calla": "callar", "quita": "quitar"}
#: shortened adjectives and the adjective they belong to
APOCOPE = {"buen": "bueno", "gran": "grande", "primer": "primero", "tercer": "tercero", "postrer": "postrero"}
PRONOUN = {"yo", "tú", "él", "se", "vos", "usted"}
# What stands beside a verb form, for NO_INFINITIVE (:func:`verb_place`). All are words of Spanish grammar, none a list of forms to correct or to spare.
#: a finite verb follows: "que", "no", a pronoun before the verb, a subject pronoun
BEFORE_VERB = frozenset("que no se me te nos os le les lo ojalá usted ustedes yo tú él ella ellos ellas nosotros nosotras vos quien quién quienes".split())
#: also a pronoun before the verb, where the parser says it is one and no article
BEFORE_VERB_IF_PRONOUN = frozenset("la los las".split())
#: an object or a person addressed follows the verb
AFTER_VERB = frozenset("lo la los las el un una uno unos unas su sus mi mis tu tus este esta estos estas ese esa esos esas eso esto usted ustedes vos".split())
#: after one of these the word is the head of a noun phrase, whatever follows it
NOMINAL_BEFORE = frozenset("el un una del al de en con por sin para sobre entre su sus mi mis tu tus este ese esta esa otro otra".split())
#: parts of speech of the word before that leave room for a finite verb; None: the form opens its sentence
OPEN_BEFORE = frozenset({None, "PUNCT", "CCONJ", "SCONJ", "ADV", "INTJ", "VERB"})


def plain(x): return x.translate(PLAIN)


def addressee(lemma, host):
    """Which imperative (or subjunctive used as one) the ending of ``host`` makes it for this verb: "tú", "usted", "ustedes"; None for a form that takes no
    clitic; "?" where the ending does not say (ven, pon, haz, di, vámos, fijá)."""
    h = plain(host); ar = plain(lemma[-2:]) == "ar"
    if lemma.endswith(("tener", "venir", "poner")) and h.endswith(("ten", "ven", "pon")): return "?"
    if h.endswith(("a", "e")): return "tú" if h[-1] == ("a" if ar else "e") else "usted"
    if h.endswith(("an", "en")): return "ustedes" if h[-2] == ("e" if ar else "a") else None
    return "?"


def agrees(who, clitics):
    """"te" goes only with tú, a single "se" only with usted and ustedes."""
    if who == "?": return True
    if who is None or (clitics[0] == "te" and who != "tú"): return False
    return not (clitics == ["se"] and who == "tú")


def narrow(verbs, host, clitics):
    """The verbs of a host that two or more verbs share, without those the clitics rule out. No choice by frequency."""
    if len(verbs) < 2: return verbs
    left = {v for v in verbs if agrees(addressee(v, host), clitics)}
    if clitics[0] in ("lo", "la", "los", "las"): left -= {"ir"}                                        # ir takes no direct object
    return left or verbs


class Lexicon:
    def __init__(self, data: bytes, nominal: set):
        self.nominal = nominal; rows = csv.DictReader(io.TextIOWrapper(lzma.open(io.BytesIO(data)), encoding="utf-8")); self.forms, self.hosts, self.infinitives = {}, {}, {}
        self.guard = {}
        for r in rows:
            L = r["lemmas"].split(); self.forms.setdefault(r["form"], (L, r["readings"].split())); self.guard.setdefault(r["form"], r["guard"] or "")
            codes = {x[0] for x in r["readings"].split()}
            if codes & {"M", "S"}: self.hosts.setdefault(plain(r["form"]), set()).update(L)          # only imperative and subjunctive carry a clitic behind them
            for x in L: self.infinitives.setdefault(plain(x), x)
        self.gerunds = {}
        for r in list(self.infinitives.values()):
            s = r[:-2]; e = plain(r[-2:])
            if e == "ar": self.gerunds[plain(s) + "ando"] = r
            else: self.gerunds.setdefault(plain(s) + "iendo", r); s[-1:] in "aeou" and self.gerunds.setdefault(plain(s) + "yendo", r)
        self.gerunds.update(GERUND_IRREGULAR)

    def host(self, form):
        """Verbs that can stand in ``form`` before one or two clitics: (set of lemmas, clitics)."""
        def cut(x, n):
            for c in CLITICS:
                if x.endswith(c) and len(x) - len(c) >= 2:
                    yield x[:-len(c)], [c]
                    if n > 1: yield from ((h, [*cs, c]) for h, cs in cut(x[:-len(c)], 1))
        found = []
        for h, cs in cut(form, 2):
            p = plain(h); L = set()
            if p in self.infinitives: L = {self.infinitives[p]}
            elif p in self.gerunds: L = {self.gerunds[p]}
            else:
                L = {HOST[p]} if p in HOST else narrow(set(self.hosts.get(p, ())), h, cs)
                if cs[0] in ("nos",) and p.endswith("mo"): L |= self.hosts.get(p + "s", set())       # vámonos
                if cs[0] == "se" and p.endswith("mo"): L |= self.hosts.get(p + "s", set())
                if cs[0] == "os" and p[-1] in "aei": L |= self.hosts.get(p + "d", set())             # fijaos
            if L: found.append((L, cs, h))
        return found


GERUND_IRREGULAR = {"diciendo": "decir", "viniendo": "venir", "pudiendo": "poder", "yendo": "ir", "siendo": "ser", "pidiendo": "pedir", "siguiendo": "seguir", "sintiendo": "sentir", "durmiendo": "dormir", "muriendo": "morir", "sirviendo": "servir", "vistiendo": "vestir", "repitiendo": "repetir", "eligiendo": "elegir", "midiendo": "medir",
                    "despidiendo": "despedir", "consiguiendo": "conseguir", "convirtiendo": "convertir", "divirtiendo": "divertir", "mintiendo": "mentir", "riendo": "reír", "sonriendo": "sonreír", "friendo": "freír", "trayendo": "traer", "cayendo": "caer", "leyendo": "leer", "creyendo": "creer", "oyendo": "oír", "viendo": "ver", "dando": "dar", "refiriendo": "referir", "corrigiendo": "corregir",
                    "sugiriendo": "sugerir", "advirtiendo": "advertir", "invirtiendo": "invertir", "impidiendo": "impedir", "persiguiendo": "perseguir", "rindiendo": "rendir", "previniendo": "prevenir", "interviniendo": "intervenir", "conviniendo": "convenir", "maldiciendo": "maldecir", "hiriendo": "herir", "digiriendo": "digerir", "compitiendo": "competir", "tiñendo": "teñir", "prefiriendo": "preferir", "arrepintiendo": "arrepentir", "despidiendo": "despedir", "vistiendo": "vestir"}


def rival(lx, form, known):
    """Verbs that the same spelling also has as a short verb and one clitic (vete: vetar, and "ve" + "te"). Longer hosts carry a written accent, so they cannot collide."""
    return set().union(set(), *(L for L, cs, h in lx.host(form) if len(cs) == 1 and len(re.findall("[aeiou]+", plain(h))) == 1)) - set(known)


def verb(lx, form, lemma):
    """(lemma, rule) for a verb form by itself, or (None, reason). "AMBIGUOUS": two readings are possible and nothing here decides; the annotation stays."""
    f = form.lower(); head, *rest = lemma.split(" "); rest = [x for x in rest if x]; attached = bool(rest) and set(rest) <= PRONOUN; sound = bool(INFINITIVE.search(head)); known = lx.forms.get(f)
    if f in INTERJECTIONS or not f.isalpha(): return None, "KEEP"
    accented = lx.infinitives.get(plain(head))
    if sound and not attached and accented and accented != head and plain(head) == head: return accented, "ACCENT"                  # oir -> oír
    if f in MARKERS and not sound and not attached: return MARKERS[f], "MARKER"
    if lemma.lower() == f and not sound and f in lx.nominal: return None, "AMBIGUOUS"                  # "sujeto" tagged as a verb, lemma "sujeto": may be no verb here
    if known and not attached:                                                                        # the shared layer has looked at it; only a lemma that is no infinitive is left over
        if rival(lx, f, known[0]): return None, "AMBIGUOUS"
        if sound: return None, "KEEP"
        return (known[0][0], "NO_INFINITIVE") if len(known[0]) == 1 else (None, "AMBIGUOUS")
    H = lx.host(f)
    if plain(f) in lx.infinitives and not attached: return (None, "KEEP") if sound else (lx.infinitives[plain(f)], "NO_INFINITIVE")
    if not H: return (head, "CLITIC_OFF") if attached and sound else (None, "OPEN" if attached else "KEEP")
    accent = any(c in "áéíóú" for c in f); real = [x for x in H if accent or attached or not sound or plain(x[2]) in lx.infinitives or plain(x[2]) in lx.gerunds or f.endswith("os")]
    if not real: return None, "KEEP"                                                                  # no accent, no pronoun in the lemma: may be no clitic at all
    L = set().union(*(x[0] for x in real))
    if attached and sound and head in L: return head, "CLITIC_OFF"
    if len(L) == 1: return (None, "KEEP") if lemma in L else (next(iter(L)), "CLITIC_HOST")
    return None, "KEEP" if sound and not attached and head in L else "AMBIGUOUS"


def verb_place(lx, form, before=None, before_upos=None, after=None):
    """May NO_INFINITIVE give ``form`` its verb where it stands? ``before`` / ``after``: the neighbouring words of the same sentence, None where there is none.
    The guard of the lexicon names the forms that are also another word: "N" the parser reads them as another part of speech (pase, saque, sujeta), "F" they are
    a word of another language too (are, use). Such a form keeps its lemma unless the neighbours speak for a verb; one with "F" needs a Spanish neighbour that
    says so. Forms without either, and infinitives, are not looked at here."""
    f, b, a = form.lower(), (before or "").lower() or None, (after or "").lower()
    guard = lx.guard.get(f, "")
    if ("N" not in guard and "F" not in guard) or INFINITIVE.search(plain(f)):
        return True
    if b in (BEFORE_VERB - {"no"} if "F" in guard else BEFORE_VERB) or (b in BEFORE_VERB_IF_PRONOUN and before_upos == "PRON"):
        return True
    if a in AFTER_VERB and b not in NOMINAL_BEFORE:
        return True
    return "F" not in guard and (before_upos if b else None) in OPEN_BEFORE


def noun(table, form, upos, lemma, start=False):
    """Nouns and adjectives. A word with a capital inside a sentence may be part of a name and stays (``start``: first word of its sentence)."""
    if form[:1].isupper() and not start: return None, "KEEP"
    f = form.lower()
    if upos == "ADJ" and f in APOCOPE and lemma.lower() != APOCOPE[f]: return APOCOPE[f], "APOCOPE"
    t = table.get((f, upos, lemma.lower())); return (t, "TABLE") if t else (None, "KEEP")


def decide(lx, table, form, upos, lemma, start=False):
    """L1 for one token: (lemma or None where it stays, rule). ``lemma`` is the one of L0 (post_lemma of morph_es_3 where set, else the parser's)."""
    lemma = lemma.lower().strip()
    if upos in ("VERB", "AUX"): new, rule = verb(lx, form, lemma)
    elif upos in ("NOUN", "ADJ"): new, rule = noun(table, form, upos, lemma, start)
    else: return None, "KEEP"
    return (None, rule) if new == lemma else (new, rule)


# --- the layer ------------------------------------------------------------------------------------------------------------------------------


class Refused(RuntimeError):
    """The tables or the lexicon are not those the instrument names, or the instrument's own statement does not hold."""


class Judgement(NamedTuple):
    l1_lemma: str | None
    l1_rule: str | None
    l1_state: str | None


NOTHING = Judgement(None, None, None)


class Rules(NamedTuple):
    lexicon: Lexicon
    table: dict
    off: frozenset
    id: str
    sha256: str
    cache: dict


def load_rules(bundle_dir: str | Path, instrument: Mapping[str, Any]) -> Rules:
    """The tables of ``bundle_dir`` with the switches of ``instrument``, or :class:`Refused`. The component's digest is checked against what it states, so a
    switch changed in memory without a new digest is refused, and every file must have the bytes the component names."""
    part = (instrument.get("components") or {}).get("lemmas") or {}
    if part.get("id") != VERSION_ID or not part.get("sha256") or not part.get("files"):
        raise Refused(f"the instrument names no {VERSION_ID} with files and digest")
    if identity.digest({k: v for k, v in part.items() if k not in ("sha256", "same_answers_as")}) != part["sha256"]:
        raise Refused("the component's digest is not that of its statement: a changed table or switch needs `bundle.py seal` in the canonical home")
    off = frozenset(part.get("rules_off") or ())
    if unknown := off - set(RULES):
        raise Refused(f"rules_off names unknown rules: {', '.join(sorted(unknown))}")
    names = (*TABLES, NOMINAL, LEXICON)
    if missing := [n for n in names if n not in part["files"]]:
        raise Refused(f"no digest for {', '.join(missing)}")
    held = {n: (Path(bundle_dir) / n).read_bytes() for n in names}
    if changed := [n for n in names if hashlib.sha256(held[n]).hexdigest() != part["files"][n]]:
        raise Refused(f"not the bytes the component names: {', '.join(changed)}")

    def rows(name: str):
        return csv.DictReader(io.StringIO(held[name].decode("utf-8"), newline=""))

    table = {(r["form"], r["upos"], r["stored_lemma"]): r["lemma"] for name in TABLES for r in rows(name)}
    return Rules(Lexicon(held[LEXICON], {r["form"] for r in rows(NOMINAL)}), table, off, part["id"], part["sha256"], {})


def judge(rules: Rules, form: str | None, upos: str | None, lemma: str | None, start: bool = False, around: tuple = (None, None, None)) -> Judgement:
    """The row of the layer for one token, or :data:`NOTHING`. ``lemma``: the one the chain has so far. ``start``: first word of its sentence. ``around``: the word
    before in the same sentence, its part of speech and the word after (read for NO_INFINITIVE only). A verb that NO_INFINITIVE would give where the neighbours
    speak against it is not given: the row says AMBIGUOUS and names the rule, also while the rule is switched off."""
    if not form or not lemma or upos not in ("VERB", "AUX", "NOUN", "ADJ"):
        return NOTHING
    key = (form, upos, lemma, bool(start))
    found = rules.cache.get(key)
    if found is None:
        new, rule = decide(rules.lexicon, rules.table, form, upos, lemma, start)
        if new is not None:
            found = Judgement(None, rule, "WITHHELD") if rule in rules.off else Judgement(new, rule, "CHANGED")
        else:
            found = Judgement(None, rule, rule) if rule in ("AMBIGUOUS", "OPEN") else NOTHING
        rules.cache[key] = found
    if found.l1_rule == "NO_INFINITIVE" and found.l1_state in ("CHANGED", "WITHHELD") and not verb_place(rules.lexicon, form, *around):
        return Judgement(None, "NO_INFINITIVE", "AMBIGUOUS")
    return found
