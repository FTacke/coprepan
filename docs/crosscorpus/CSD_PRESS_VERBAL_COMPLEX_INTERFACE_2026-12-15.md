# Press verbal complexes and `corapan3-verbal-complex/v2` — interface note (2026-12-15)

**Status:** documentation only. Nothing is implemented, inferred or backfilled here. The goal (confirmed in the Phase III
closure brief, §12) is a press layer compatible with CO.RA.PAN's `corapan3-verbal-complex/v2`. Sources:
- CO.RA.PAN, read only: `docs/nlp/VERBAL_COMPLEX_V2.md` (status `PRODUCTION_AUTHORISED`, decision D36), the rules in
  `src/corapan_playground/nlp/verbal_complex.py`, and the consumer extension `docs/export/RELEASE_ANALYSIS_CONSUMER_SPEC.md`
  §10 (D154);
- Studies' interface requirements (message of 2026-12-15).

## 1. What transfers directly

- **The unit and the rules.** One row is one verbal complex: one per predicate or copula. Member tokens are not observations.
  The rule set (`RULES_VERSION`) reads only UD-style token annotation: UPOS, dependency relation (`aux`, `aux:pass`, `cop`),
  lemma, and the morphological features Tense, Mood and VerbForm. CO.PRE.PAN's NLP instrument (CPD-0049) produces these
  per token. The rules need no speaker, station or recording.
- **The closed value sets.** Paradigm (including `PRESENT_PERFECT` and `PRETERITE`, which Studies' PT-D1 reuses), roles, tense,
  mood, voice, `default_reference` and `perfect_scope`. The press layer takes the v2 vocabularies unchanged. A press-only value
  would be a new version, never an extension in place.
- **Stand-off anchoring.** A complex names its member tokens by token id, and the document by `document_id`. In the CSD this is a
  per-document layer of its own: table `verbal_complexes` (or a layer on `tokens`), `on:` the token layer it was computed on,
  and pinned to the NLP artefact (contract §8 rules 3 and 4).

## 2. What the press needs differently

1. **Population unit.** Each complex links to the press BODY unit and to the counted-token denominator v2 (Studies' point 1).
   Radio uses turns and contribution units; in the press the anchor chain is token → sentence → unit (BODY) → document.
   `complex_id` is built from the press token or sentence id, not from a turn id.
2. **No speaker, no CD.** Press has no speaker identity and no CD/CORE v3 classification. Balancing is by document and outlet only
   (Studies' point 3). The D154 joins to speaker and CD do not apply.
3. **Outlet only.** Agency credit and section labels are not usable (CPD-0060); `outlet_id` is the only source label (Studies'
   point 4).
4. **No parsing of morphology strings by the consumer.** Press morphology is stored as JSON, radio's as pipe-separated text.
   The complex layer carries the derived fields as columns, so a consumer never parses either form (Studies' point 5). The
   adapter that feeds the rules turns the press JSON features into the value lists the rules expect. That is the one
   press-specific piece of code.
5. **Text kind.** Written press has headlines, captions and quotations. Whether complexes outside BODY are produced is a
   scientific decision. This note assumes BODY only.

## 3. What has to be qualified before use

- An instrument identity for the press layer (rules version + adapter version + NLP artefact pin) and an admission status.
  The status is `PROVISIONAL` until qualified, and contract rule 6 keeps it out of any release until then.
- A press gold set in the manner of TENSE-GOLD (298 radio cases, PAST F1 0.9766, FUTURE F1 1.0000, negative-control precision
  1.000; CO.RA.PAN's figures). Radio gates do not carry over to written press: the parser, the register and the text kind all
  differ. Who draws and annotates it is an operator and scientific decision, not taken here.
- The press token layer the rules would read (`upos`, `deprel`, `head_token_id`, `lemma`, `morph` in the CSD `tokens` table)
  is `ACCEPTED_WITH_LIMITATION` and carries the open reproducibility deficit S8. A complex layer inherits that limitation
  until S8 is closed.
- The adjacency fallback that CO.RA.PAN lists as open (`VERBAL_COMPLEX_V2.md` §5.1) is open for the press too.
- Equivalence: the same rules on the same token input give the same complexes in both corpora's code (a shared conformance
  vector set, not a shared runtime library).

## 4. Not done here

No implementation, no model run, no inference over the press stock, no backfill, and no change to CO.RA.PAN's specification.
