# The independent BODY/CORE validation (CPD-0044, CPD-0045) — operator guide

> **2026-11-28 (CPD-0046):** the holdout is acquired and its agent reference built; the **initial expert check** is ready — start
> command and guide in [§13 of the run report](../../agent-runs/2026-11-28_coprepan-holdout-qualification-and-expert-check.md#13-expert-check-guide-the-operators-next-step);
> evidence in [`holdout_2026-11-28/`](holdout_2026-11-28/); the frozen design in [`HOLDOUT_FREEZE_2026-11-28.json`](HOLDOUT_FREEZE_2026-11-28.json).

> **2026-11-28 (CPD-0045):** the reference is now built by agents — [qualification plan v2](QUALIFICATION_PLAN_v2_2026-11-28.md),
> [codebook v2](GOLD_CODEBOOK_2.md), [annotator instructions](AGENT_ANNOTATOR_INSTRUCTIONS_1.md), the [development trial](agent_trial_2026-11-28/).
> The operator's part is the initial expert check and BAEA (`python scripts/agent_reference.py serve-baea --package <package>
> --reference <reference.json>`), not the full annotation described in §2 below, which stays for human gold where wanted.

> **2026-12-07 (CPD-0057, CPD-0058):** `content-quality/5` is adopted. New references use [codebook v3](GOLD_CODEBOOK_3.md). Fixed
> before the next intake: the [`content-quality/6` test](CORE6_QUALIFICATION_DESIGN_2026-12-07.md), the
> [publication-date check](DATE_VALIDATION_DESIGN_2026-12-07.md), the [second metadata control](METADATA2_AND_REUSE_DESIGN_2026-12-07.md);
> done: the [`section-map/2` check](SECTION_MAP_2_CHECK_2026-12-07.md).

> **2026-12-30 (operator order, for all three projects):** new BAEA reviews follow the common rules BAEA/v1.1, kept once in CO.RA.PAN:
> `docs/methodology/BAEA_COLLECTED_REVIEW_RULES_v1_1.md` (decision D242 there). In short: a view may show any useful number of cases and answers may be
> given together; every case keeps its own evidence, uncertainty, correction and record; control cases are answered before any recommendation is
> shown; the number of messages is no measure of quality. The role of BAEA here (CPD-0045) and all finished reviews stay as they are.

| Document | What it is |
|---|---|
| [Plan v1](BODY_CORE_VALIDATION_PLAN_2026-11-16.md) | the pre-registration: population, design, sample size, measures, independence (`PROPOSED`) |
| [Codebook `gold-body-codebook/1`](GOLD_CODEBOOK_1.md) | what to mark and how (`PROPOSED`) |
| [Acquisition preparation](holdout_acquisition_PREPARATION_2026-11-16.md) | the holdout to acquire and the commission to issue (`BLOCKED`) |
| [Development population](development_population_2026-11-16.json) | every page development has read (ids and address digests) — excluded from any holdout |
| [Effort](gold_effort_2026-11-16.json) | the structure a reviewer works through, measured on 200 development pages |

**Local packages** (publisher text; never in the repository), in the runtime workspace
`C:\dev\panhispanic_media_corpora\coprepan_workspace\review\`:

| Package | Kind | Use |
|---|---|---|
| `practice_2026-11-16` (`d206afc1789208b0a32def29`, 5 cases) | `PRACTICE` | to learn the tool; never gold |
| `body_final_review_2026-11-16_a24462c3c84a7691b2ab12d7` (120 cases) | v1 package, `DEVELOPMENT_DIAGNOSTIC` | optional error diagnosis with the old reviewer (`scripts/body_review.py`); not independent |
| the holdout package | `HOLDOUT` | built after the acquisition |

## 1. Try the tool (practice, 10–20 minutes)

```
python scripts/gold_review.py serve --package "C:\dev\panhispanic_media_corpora\coprepan_workspace\review\practice_2026-11-16"
```

The browser opens `http://127.0.0.1:8766/` (loopback only; no network). Press `?` for the codebook and the keys. A practice package
is never frozen and never scored; play freely.

## 2. Annotate a case

1. **G** jumps to the main heading. Click the first article paragraph, **Shift+click** the last one, press **B** (article text).
2. Inside that range, overwrite what is not article text: click (or Shift+click a run) and press **F** (foreign), **C** (caption)
   or **E** (embed). Mark the headline **T** and a standfirst **V**.
3. A segment that mixes article text and something else: select the deviating part with the mouse, press its key (a span). To
   remove a span, select inside it and press **X**.
4. **N** walks every longer segment you have not labelled — no article text is overlooked. Folded navigation and footer lines open
   on a double click.
5. To locate something you see in the original: select it on the left and press **S**.
6. **Q** goes to the case questions: the source, text missing from the view, **CORE** (yes / no / unsure; a reason or note for no and
   unsure), page types, a comment. Tick "Alle nicht markierten Segmente sind kein Artikeltext" and close with **Ctrl+Enter**.

Every answer is saved at once (`judgments/events.jsonl` in the package). Stop with Ctrl+C in the terminal whenever you like; the
next start opens where you were. A closed case is locked; "Wieder öffnen" records the correction.

## 3. Along the way

```
python scripts/gold_review.py status   --package <package>
python scripts/gold_review.py snapshot --package <package> --out docs/intake/validation/<package_id>/events_snapshot.jsonl
```

A snapshot copies the event log (labels, offsets and digests — no publisher text) into the repository; committing it keeps a
backup of the work in progress. It holds no prediction and leaks nothing.

## 4. Freeze the gold, then — and only then — the machine

```
python scripts/gold_review.py freeze  --package <package> --out docs/intake/validation/<package_id>/gold.json --by "<name>" [--replicate 1]
git add -- docs/intake/validation/<package_id>/gold.json ; git commit -F <message file> ; git push
python scripts/gold_review.py predict --package <package> --gold docs/intake/validation/<package_id>/gold.json --runtime <workspace>
python scripts/gold_review.py score   --package <package> --gold <gold> --predictions <package>\predictions\predictions_<…>.json --out <result.json>
```

`freeze` accepts no open case of its scope (all, or replicates 1..N); afterwards the package takes no answer. `predict` refuses
unless the gold is the frozen one, tracked and unchanged against `HEAD`. Nothing here decides acceptance; the result is weighed
by the operator (plan §7).

## 5. The human check of the rules changed on 2026-12-25/26 (prepared 2026-12-27, not yet reviewed)

Do `content-quality/9`–`/11` (CPD-0073, CPD-0076) and `article_html/0.4.4` remove, admit and keep what they should? **No answer
exists yet.** Only a person's judgments count here; no model output may be entered as one. The result changes no rule and not the
sealed release.

**Package** (publisher text, outside the repository):
`C:\dev\panhispanic_media_corpora\coprepan_workspace\review\rules_check_2026-12-27`. What was drawn, with every stratum's frame
size N and sample size n: [`RULES_CHECK_2026-12-27/design.json`](RULES_CHECK_2026-12-27/design.json) (seed 20261227).

| Part | Cases | What is sampled (pages in the frame → cases) |
|---|---|---|
| `core`: removed | 95 | service page 333 → 14, paid label 192 → 18, reader contribution 184 → 18, paid section 106 → 14, commercial 86 → 10, company release 36 → 10, paid notice 20 → 5, support line 18 → 6 |
| `core`: newly admitted | 28 | relaxed access rule 1,892 → 18, corrected false exclusion 51 → 10 |
| `core`: control | 40 | kept by both the earlier and the adopted rules, 46,014 → 40 |
| `core`: doubtful or marked | 26 | brand mark kept 13 → 5, candidate rules not adopted 51 → 15, archive mark 47 → 6 |
| `core`: too short | 10 | 4,000 → 10 (not a changed rule) |
| `body` (`0.4.4` against `0.4.2`) | 18 | text changed 24 → 12, unchanged 569 → 6 |

The frame is the processing ledger up to 2026-12-27 00:00 UTC (not release membership). A page is counted under the **first**
change that removed it, so the split by family differs from the release limitations §6; the total of 975 removals is the same.
Within a stratum the draw is a seeded hash order, so each case has a known inclusion probability n/N.

**Start** (from a checkout that contains `scripts/rules_check.py`; an older `body_review` cannot show these cases):

```
python scripts/body_review.py serve --package "C:\dev\panhispanic_media_corpora\coprepan_workspace\review\rules_check_2026-12-27\core"
python scripts/body_review.py serve --package "C:\dev\panhispanic_media_corpora\coprepan_workspace\review\rules_check_2026-12-27\body" --port 8767
python scripts/rules_check.py status --check "C:\dev\panhispanic_media_corpora\coprepan_workspace\review\rules_check_2026-12-27"
```

- **`core`** (`http://127.0.0.1:8765/`), per page: **category** (keys 1–7), **completeness** (V = complete), **CORE** (Y / N / U)
  and a short note unless the answer is "editorial" and CORE "yes". No blocks are marked. `?` opens the instructions.
- **`body`** (`http://127.0.0.1:8767/`): mark blocks and answer the case questions as in the BODY reviewer (`?` shows the keys).
- **Blind:** no rule or machine decision is shown until every case of that part is closed. Do not open `sealed\`, `manifest.json`,
  `frame.jsonl` or `design.json` before finishing, and do not look up pages in the corpus. Do not use `--diagnostic`.
- Answers are saved at once; stop with Ctrl+C at any time. A case judged after its labels were shown counts as not blind.

**Effort (estimate, not measured):** 199 pages × 1.5–3 min ≈ 5–10 h, plus 18 BODY cases × 3–6 min ≈ 1–2 h; together about
**6–12 hours**, best in several sittings. (The 199 pages hold about 117,000 article words; the median is 447.)

**Score**, once every case of **both** parts is closed; before that the command refuses and writes nothing:

```
python scripts/rules_check.py score --check "C:\dev\panhispanic_media_corpora\coprepan_workspace\review\rules_check_2026-12-27" --reviewer "<name>" --out docs/intake/validation/RULES_CHECK_2026-12-27/result.json
```

**What it can and cannot show.** Estimates are weighted by stratum, with 95 % intervals. Small samples give wide intervals: even
with no error found, the 95 % upper bound on the error rate is still about 5 % for the 95 removed pages together (unequal
weights, effective n ≈ 69), 18 % for a family of 18 cases, 28 % for one of 10, and 14 % for the 40 kept pages (effective n ≈ 24).
A miss rate of up to that size among the kept pages can therefore not be ruled out. One reviewer gives no agreement measure. The
rules were developed on this corpus, so this is not an independent holdout.
