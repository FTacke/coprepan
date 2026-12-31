# One linguistic instrument for both corpora: pinned bundle and adapter — 2026-12-31

```text
run_started_at:      unknown
run_ended_at:        unknown
```

The work is part of one run over three repositories; its times were not taken separately.

**Status: `PASS`** — kind: implementation, prepared and not active.

`EXTERNAL_API_USAGE = NONE`

**Brief.** Order of the project lead of 31.12.2026, given in the Studies session: one central, versioned implementation of every shared linguistic step. Decision: [CPD-0094](../decisions/CPD-0094_one-linguistic-instrument-for-both-corpora.md). Analysis and alternatives: CO.RA.PAN D245.

**Repository state at start.** `147cb59`, later brought to the state of `origin/main`; own worktree, no foreign changes in it. CO.RA.PAN and Studies: own worktrees.

## Changes

| | |
|---|---|
| added | `contracts/crosscorpus-linguistic-annotation-v1/` (copy from CO.RA.PAN, pinned), `src/coprepan/shared_annotation.py`, `tests/test_shared_annotation.py`, CPD-0094 |
| removed | `contracts/morph-post-v1/`, `src/coprepan/nlp_postcorrection.py`, `tests/test_nlp_postcorrection.py`: contained in the bundle, used by nothing productive |
| changed | pin file, one suite line, pages on the correction layer, indexes, O-13 |

No stored data, release, plan, authorisation or productive path was changed; nothing was moved or deleted outside Git.

## Measured

- The shared parser on 457 stored texts of 60 documents (20,779 tokens): 0 differences to the stored annotation in form, lemma, part of speech, morphology, dependency, head and entities.
- The rules of the bundle on the same tokens against the R implementation of Studies: 539 rows, 0 differences; a second run is identical.
- `nlp_annotation.py` and the shared parser agree on the 15 made-up texts of the press profile.

A sample on one workstation; nothing here is a statement about linguistic quality.

## Checks

- Merge gate on the state integrated with `origin/main` (`c541b8a`): GREEN, exit code 0. 1133 passed, 0 failed, 0 skipped in 446.3 s with 8 worker(s). Later commits change pages only.
- **Found on the way:** the adapter's first start left a Python cache in the pinned folder, and the second start would have refused the bundle. Repaired;
  `test_a_second_start_is_not_refused_because_of_a_cache_of_the_first` fails without the repair.

## Working tree and gates

Clean after the commit; gates of the corpus untouched. O-13 stays open.

## Recommended next run

LA-P2: writer of `morph_post` on the adapter, tested on 100 documents. It waits for nothing.
