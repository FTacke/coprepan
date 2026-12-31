# CPD-0094 — One linguistic instrument for both corpora

| Field | Value |
|---|---|
| Date | 2026-12-31 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | as architecture and as pinned code once merged; **no productive step uses it** |
| Decided by | the project lead's order of 31.12.2026 (given in the Studies session): one central, versioned implementation of every shared linguistic step, changed in one place, for the stock and for everything to come |
| Kind | architecture · shared code |
| Scope | `contracts/crosscorpus-linguistic-annotation-v1/`, its pin, `coprepan.shared_annotation`; the tasks of [`MORPH_POST_LAYER.md`](../nlp/MORPH_POST_LAYER.md) |
| Builds on / amends | builds on CPD-0049 (one instrument with CO.RA.PAN), CPD-0061 (pinned bundles); counterpart of CO.RA.PAN D245 and Studies PHS-D041 |
| Does not change | the productive annotator, any stored token, release, plan or gate; the qualification of any rule |
| Evidence | `tests/test_shared_annotation.py`; comparison of 31.12.2026: 457 texts of 60 documents, 20,779 tokens parsed again with the shared parser, 0 differences to the stored annotation |

## Context

Both corpora name the same parser, but two annotators were written separately, and nothing tests that they agree. The correction rules were to be copied from repository to
repository, the verbal complexes existed in the radio only. CO.RA.PAN's image definition installs another `torch` than the version pinned here. So far no difference in the analyses was
found, but one could have arisen without anybody noticing.

## Decision

1. The shared steps (parser, entities, correction and marks, verbal complexes, word count by form, identity, reference cases) come from the bundle
   `crosscorpus-linguistic-annotation/v1`. **Its home is CO.RA.PAN**, as for the other joint contracts. The copy here is byte-identical, pinned by digest and never edited.
2. `coprepan.shared_annotation` is the only way in. It compares the digest with the pin before it imports a line, and holds only what belongs to the press: names of columns and
   where a document states its parser.
3. The local copy of the rules (`contracts/morph-post-v1`) and `nlp_postcorrection.py` are removed: the bundle contains both, unchanged in content, and nothing used them.
4. `nlp_annotation.py` stays the productive annotator until the project lead activates the shared parser (task LA-9).
5. A new version of the bundle is taken here when this corpus is ready for it; until then the pinned copy works on. The press does not wait for the radio.
6. What differs between press and radio by design is registered in the bundle with a reason (its section 5); any other difference is refused.

## Alternatives considered

- **An installed Python package or a repository of its own:** one more thing to install, release and pin in every environment, no gain while two corpora use it. Possible later; only the home changes.
- **Two implementations and a test that compares them:** two places for every rule, which the order excludes.
- **Rules in Studies:** the corpus would depend on its reader.

## Consequences

- A rule is changed in CO.RA.PAN, sealed, copied, pinned. An edit here is refused at the first import and by the tests.
- Each document will name its instrument by content (`annotation_identity`), and a release is stopped when its documents disagree (`layers.release_problems()`).
- Floating-point differences between machines are guarded by reference texts, not excluded.

## Not decided here

Activation, backfill and release (O-13: LA-P3 to LA-P5), the shared parser in production (LA-9), OD-26 of Studies (word count by form).
