"""Build ``body-templates/3`` (the pinned template table of ``article_html/0.4.5``) from the processed stored pages. Offline.

Usage:
  python scripts/build_body_templates.py --runtime <workspace> [--out <table.json>] [--review <tsv>] [--workers N]

Population: the item pages of the processing ledger (runs admitted to processing), newest fetch per address, without the listed
runs of the validation holdout and without documents of an open reservation. Extractor: ``article_html/0.4.5`` with an empty
template table. A block's digest enters the table when one outlet prints it in at least ``MIN_GROUPS`` unrelated articles
(articles sharing more than ``SAME_STORY_JACCARD`` of their other 8-word shingles count as one story -- the rule of
``body-templates/1``) **and** in at least ``MIN_SHARE`` of its articles. A text shorter than ``SHORT_WORDS`` words is left out
when another outlet prints it too without being its template: the table is one for all outlets, and a label such as a section
name must not remove a list item elsewhere. Text that the CORE rule sets read as evidence about a page (wall, page frame,
machine text, paid label, ticker time stamp) is never entered, and neither is a bare amount, number or date
(``extraction_widgets.is_bare_figure``): a figure an outlet prints often is still a fact of the article that holds it.
``body-templates/2`` is kept complete. The table holds digests, never texts; the review file (not versioned) holds the texts for
a reader.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import content_quality as Q, core_pipeline, extraction as E, extraction_body as B  # noqa: E402
from coprepan import extraction_widgets as W, pack, reservations, scientific_processing as SP, text_reuse as R  # noqa: E402
from coprepan.validation_holdout import holdout_runs  # noqa: E402

RULE = W.TEMPLATE_RULE_4
MIN_GROUPS, MIN_GROUPS_RECURRING, SAME_STORY_JACCARD = 5, 3, 0.2
MIN_SHARE, SHORT_WORDS = 0.01, 4

_STATE: dict = {}


def population(workspace: core_pipeline.Workspace) -> set[str]:
    return {row["fetch_id"] for row in SP.ledger_rows(workspace)}


def _init(runtime: str, wanted: set[str]) -> None:
    _STATE.update(workspace=core_pipeline.Workspace(Path(runtime)), wanted=wanted, listed=frozenset(holdout_runs(REPOSITORY)),
                  register=reservations.load(REPOSITORY))


def stored(identifiers: list[str], workspace, wanted, listed, register):
    """``(record, body)`` of every wanted page of these sealed packs that development may read."""
    for identifier in identifiers:
        path = workspace.packs / f"{identifier}.warc.gz"
        for entry in pack.read_index(workspace.packs, identifier):
            if entry.fetch_id not in wanted or entry.body_sha256 is None:
                continue
            record = pack.read_fetch_record(path, entry)
            if record["run_id"] in listed or reservations.reserved(record, register):
                continue
            yield record, pack.read_body(path, entry)


def _blocks(identifiers: list[str]) -> list[dict]:
    out = []
    for record, body in stored(identifiers, _STATE["workspace"], _STATE["wanted"], _STATE["listed"], _STATE["register"]):
        x = W.ARTICLE_4_5.function(body, body_sha256=record["body_sha256"], templates=frozenset(),
                                   **core_pipeline._extraction_arguments(record))
        out.append({"outlet": record["outlet_id"], "url": record["request"]["requested_url"], "at": record["fetch_started_at"],
                    "body": x.body_text_sha256,
                    "blocks": [(B.template_digest(b["text"]), len(b["text"].split()), b["kind"], b["text"])
                               for b in x.record["blocks"] if b["role"] == E.ROLE_BODY]})
    return out


#: text the CORE rule sets read in the BODY as evidence about the page (a wall, a page frame, a machine text, paid content, a
#: ticker's time stamp): the table never removes it, or a page CORE rejects would pass without its evidence
CORE_EVIDENCE = (Q.PAYWALL, Q.FRAME, Q.MACHINE, Q.SPONSORED, Q._TIMESTAMP_LED)


def is_core_evidence(text: str) -> bool:
    return any(rule.search(text) if rule not in (Q.SPONSORED, Q._TIMESTAMP_LED) else rule.match(text) for rule in CORE_EVIDENCE)


def table_of(pages: list[dict]) -> tuple[dict[str, str], set[str], list[tuple]]:
    """``({digest: outlet}, recurring, review rows)`` from the pages' BODY blocks."""
    by_outlet = defaultdict(dict)
    for page in sorted(pages, key=lambda p: (p["at"], p["url"])):
        by_outlet[page["outlet"]][page["url"]] = page
    found: dict[str, str] = {}
    info: dict[str, tuple] = {}
    printed: dict[str, set[str]] = defaultdict(set)             # digest -> outlets that print it
    owners: dict[str, set[str]] = defaultdict(set)              # digest -> outlets whose template it is
    recurring: set[str] = set()
    review = []
    for outlet, pages_of in sorted(by_outlet.items()):
        articles = list({p["body"]: p for p in pages_of.values()}.values())
        where = defaultdict(list)
        for page in articles:
            for digest, words, kind, text in {b[0]: b for b in page["blocks"]}.values():
                where[digest].append(page)
                info[digest] = (words, kind, text)
                printed[digest].add(outlet)
        grams: dict[str, dict[str, set]] = {}

        def rest(page, digest):
            if page["body"] not in grams:
                grams[page["body"]] = {d: R.shingles(R.words(t)) for d, _, _, t in page["blocks"]}
            return set().union(*(g for d, g in grams[page["body"]].items() if d != digest))

        for digest, members in where.items():
            if len(members) < MIN_GROUPS_RECURRING:
                continue
            seeds: list[set] = []                               # one shingle set per story, the first article's
            for member in members:
                if len(seeds) >= MIN_GROUPS:                    # enough to decide: no further comparison
                    break
                shingles = rest(member, digest)
                if not any(shingles and s and len(shingles & s) / len(shingles | s) > SAME_STORY_JACCARD for s in seeds):
                    seeds.append(shingles)
            groups = len(seeds)
            share = len(members) / len(articles)
            words, kind, text = info[digest]
            is_template = groups >= MIN_GROUPS and share >= MIN_SHARE
            evidence = is_template and is_core_evidence(text)
            # "groups" is counted up to MIN_GROUPS only
            review.append((outlet, groups, len(members), len(articles), words, kind,
                           "core_evidence" if evidence else "bare_figure" if is_template and W.is_bare_figure(text)
                           else "template" if is_template else "kept", text))
            if evidence or W.is_bare_figure(text):
                continue
            if is_template:
                owners[digest].add(outlet)
                found[digest] = outlet
            elif groups >= MIN_GROUPS_RECURRING:
                recurring.add(digest)
    for digest in list(found):
        if info[digest][0] < SHORT_WORDS and printed[digest] - owners[digest]:
            del found[digest]
            review = [r if not (B.template_digest(r[7]) == digest and r[6] == "template") else (*r[:6], "short_shared", r[7])
                      for r in review]
    return found, recurring - set(found), review


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=REPOSITORY / W.TEMPLATES_PATH_4)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--date", required=True, help="the day of the build, YYYY-MM-DD")
    arguments = parser.parse_args(argv)
    workspace = core_pipeline.Workspace(arguments.runtime)
    wanted = population(workspace)
    identifiers = sorted(p.name[: -len(".warc.gz")] for p in workspace.packs.glob("*.warc.gz"))
    shards = [identifiers[i::64] for i in range(64)]
    with Pool(arguments.workers, initializer=_init, initargs=(str(arguments.runtime), wanted)) as pool:
        pages = [page for part in pool.imap(_blocks, shards) for page in part]
    found, recurring, review = table_of(pages)
    before = json.loads((REPOSITORY / B.TEMPLATES_PATH_3).read_text(encoding="utf-8"))
    digests = set(before["digests"]) | set(found)
    table = {
        "schema": B.TEMPLATES_SCHEMA, "rule": RULE,
        "built_from": {"base": f"{before['rule']} ({B.TEMPLATES_PATH_3}), unchanged and complete",
                       "population": "the item pages of the processing ledger, newest fetch per address, without listed holdout "
                                     "runs and open reservations",
                       "pages": len(pages), "outlets": len({p["outlet"] for p in pages}),
                       "extractor": "article_html/0.4.5 without templates", "date": arguments.date},
        "parameters": {"min_unrelated_articles": MIN_GROUPS, "min_share_of_the_outlets_articles": MIN_SHARE,
                       "min_unrelated_articles_recurring": MIN_GROUPS_RECURRING, "same_story_jaccard": SAME_STORY_JACCARD,
                       "short_words_left_out_when_shared": SHORT_WORDS,
                       "digest": before["parameters"]["digest"]},
        "candidates": dict(sorted(Counter(f"{r[0]}|{r[6]}" for r in review if r[6] != "kept").items())),
        "digests": sorted(digests),
        "added_digests": sorted(set(found) - set(before["digests"])),
        "recurring_kept": sorted((recurring | set(before.get("recurring_kept", []))) - digests),
    }
    arguments.out.write_bytes((json.dumps(table, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    if arguments.review:
        with arguments.review.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write("outlet\tgroups\tarticles_with\tarticles\twords\tkind\tdecision\ttext\n")
            for row in sorted(review, key=lambda r: (r[6], r[0], -r[2])):
                handle.write("\t".join(str(v).replace("\t", " ").replace("\n", " ") for v in row) + "\n")
    print(json.dumps({"pages": len(pages), "digests": len(digests), "added": len(set(found) - set(before["digests"]))}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
