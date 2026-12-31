"""The parser both corpora use, held to its files and not only to its name.

:class:`Parser` refuses to start when a pinned library or model is another version, or when a model's files are not the pinned bytes. What a
medium prepares (which text, which sentence starts) is its own and comes in as an argument: ``sentence_starts`` empty means that the parser
segments freely; given, those boundaries are forced and the parser may add others.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .tokens import AnnotatedToken, AnnotatedView

NER_COMPONENTS = ("tok2vec", "transformer", "ner")
#: files of a model that say something about it and change nothing in what it answers
MODEL_DOCUMENTS = ("README.md", "LICENSE", "LICENSES_SOURCES", "accuracy.json")
FREE, FORCED = "FREE", "FORCED_STARTS"


class InstrumentDrift(RuntimeError):
    """The environment is not the pinned instrument. Nothing is annotated with it."""


def model_sha256(name: str) -> str | None:
    """Digest over the files of an installed model that decide its answers. ``None``: not installed."""
    spec = importlib.util.find_spec(name)
    if spec is None or spec.origin is None:
        return None
    root = Path(spec.origin).parent
    rows = []
    for path in root.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".py" and path.name not in MODEL_DOCUMENTS:
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                while chunk := handle.read(1 << 22):
                    digest.update(chunk)
            rows.append(f"{path.relative_to(root).as_posix()} {digest.hexdigest()}")
    return hashlib.sha256("\n".join(sorted(rows)).encode("utf-8")).hexdigest()


def installed(names: Iterable[str]) -> dict[str, str | None]:
    """Installed versions; a build tag (``2.13.0+cpu``) is not part of the version."""
    out: dict[str, str | None] = {}
    for name in names:
        try:
            out[name] = importlib.metadata.version(name).partition("+")[0]
        except importlib.metadata.PackageNotFoundError:
            out[name] = None
    return out


def environment_problems(instrument: Mapping[str, Any], *, files: bool = True) -> list[str]:
    """What keeps this environment from being the instrument. Empty: it is the instrument. A library may have one of its admitted versions."""
    admitted = instrument["libraries"]
    found = installed(admitted)
    out = [f"{name}: admitted {', '.join(admitted[name])}, found {found[name] or 'nothing'}" for name in admitted if found[name] not in admitted[name]]
    for part in ("parser", "entities"):
        want = instrument["components"][part]
        have = installed([want["model"]])[want["model"]]
        if have != want["model_version"]:
            out.append(f"{want['model']}: pinned {want['model_version']}, found {have or 'nothing'}")
        elif files and model_sha256(want["model"]) != want["model_sha256"]:
            out.append(f"{want['model']}: the version is right, the files are not the pinned ones")
    return out


class Parser:
    """The loaded instrument. ``threads`` bounds the CPU threads; it is a matter of execution, not of identity."""

    def __init__(self, instrument: Mapping[str, Any], *, threads: int | None = None) -> None:
        problems = environment_problems(instrument)
        if problems:
            raise InstrumentDrift("this environment is not the pinned instrument: " + "; ".join(problems))
        import spacy   # noqa: PLC0415

        if threads:
            import torch   # noqa: PLC0415

            torch.set_num_threads(threads)
        self.libraries = installed(instrument["libraries"])
        self._nlp = spacy.load(instrument["components"]["parser"]["model"])
        self._ner = spacy.load(instrument["components"]["entities"]["model"])
        self._ner_parts = [name for name in NER_COMPONENTS if name in self._ner.pipe_names]

    def parse(self, text: str, *, name: str = "", sentence_starts: Sequence[int] = ()) -> AnnotatedView:
        """One text. ``sentence_starts``: character offsets where a sentence must begin; the report says how many were kept."""
        report = {"policy": FORCED if sentence_starts else FREE, "requested": len(sentence_starts), "applied": 0, "kept": 0, "added": 0}
        if not text.strip():                                  # the transformer does not survive an empty text
            return AnnotatedView(name, (), text, report)
        if sentence_starts:
            doc = self._nlp.make_doc(text)
            at = {token.idx: token.i for token in doc}
            forced = {0} | {at[offset] for offset in sentence_starts if offset in at}
            for index in forced:
                doc[index].is_sent_start = True
            for _, component in self._nlp.pipeline:
                doc = component(doc)
            starts = {sentence.start for sentence in doc.sents}
            report.update(applied=len(forced), kept=len(forced & starts), added=len(starts - forced))
        else:
            doc = self._nlp(text)
            report["added"] = max(0, sum(1 for _ in doc.sents) - 1)
        return AnnotatedView(name, self._tokens(doc, self._entities(text)), text, report)

    def _entities(self, text: str) -> list[tuple[int, int, str]]:
        with self._ner.select_pipes(enable=self._ner_parts):
            return [(ent.start_char, ent.end_char, ent.label_) for ent in self._ner(text).ents]

    @staticmethod
    def _tokens(doc: Any, entities: Sequence[tuple[int, int, str]]) -> tuple[AnnotatedToken, ...]:
        sentence_of = {token.i: n for n, sentence in enumerate(doc.sents) for token in sentence}
        out = []
        for token in doc:
            # the entity model splits words on its own: joined by offset, and a token outside every name is "O", also in a text without names
            kind, iob = next(((label, "B" if token.idx == start else "I") for start, end, label in entities if start <= token.idx < end), ("", "O"))
            out.append(AnnotatedToken(index=token.i, text=token.text, char_start=token.idx, char_end=token.idx + len(token.text), lemma=token.lemma_,
                                      pos=token.pos_, tag=token.tag_, morph=dict(sorted(token.morph.to_dict().items())), dep=token.dep_,
                                      head_index=token.head.i, sentence_index=sentence_of[token.i], is_punct=bool(token.is_punct), ent_type=kind, ent_iob=iob))
        return tuple(out)


__all__ = ["FORCED", "FREE", "InstrumentDrift", "Parser", "environment_problems", "installed", "model_sha256"]
