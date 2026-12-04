# CORE requalification of `content-quality/5` — precision before the reserve is opened (CPD-0052)

**Status: FROZEN with the commit that adds it, before any reserve page was materialised, annotated or evaluated.** It adds to the
frozen [design](CORE_REQUALIFICATION_DESIGN_2026-12-04.md) and its [freeze record](CORE_REQUALIFICATION_FREEZE_2026-12-04.json),
which stay unchanged; the candidate `content-quality/5` (and `/4`, `access-features/1`, `article_html/0.4.2`) are unchanged.
Digests: [`CORE_REQUALIFICATION_PRECISION_2026-12-04.json`](CORE_REQUALIFICATION_PRECISION_2026-12-04.json). Authorised by the
operator's brief of 2026-12-04 ("Session_E – CO.PRE.PAN_v3: CORE-Nachqualifikation, Metadaten und wissenschaftlicher
Produktionsabschluss", §3), which accepts the design, opens the 154 reserve documents for this question only and asks for this
precision before the opening.

## 1. Differentiated evaluation (added; the frozen rule stays as written)

Every reserve document with a decided reference falls into exactly one class. `/5` can only withdraw what `/4` accepts (it is `/4`
plus rules), so a document `/4` rejects is unchanged by construction and is counted apart.

| Class | Reference | `/4` | `/5` | Meaning |
|---|---|---|---|---|
| **K1** corrected false accept — rejected | `no` | ACCEPT | REJECT | a quality gain |
| **K2** corrected false accept — withheld | `no` | ACCEPT | UNSURE | a quality gain (not admitted) |
| **K3** unsure stays out | `unsure` | ACCEPT | REJECT or UNSURE | **not** counted as a gain: the reference itself cannot say the page is bad |
| **K4** new false reject | `yes` | ACCEPT | REJECT | a harm |
| **K5** correct accept withheld | `yes` | ACCEPT | UNSURE | a cost: a suitable text leaves the population (not a false reject in the narrow sense) |
| **K6** unchanged accept | any | ACCEPT | ACCEPT | `/5` keeps `/4`'s decision (a remaining false accept when the reference is `no`) |
| **K7** unchanged reject | any | REJECT | REJECT | not affected by `/5` |

**Reported for each class:** counts, outlet-equal and document-weighted shares (as CPD-0046), and the cases by outlet and
country. **Effect on the BODY population** (design Q-6, precised): the BODY words of reference-`yes` documents (`article_html/0.4.2`
output, the qualified extractor; §3 below) that stay in positive CORE under `/4` and under `/5`, overall, by outlet and by country;
and the number of outlets and countries whose positive CORE drops to zero.

**Decision rule.** The frozen rule (design §5) is reported **as written** — corrections = reference `no` *or* `unsure` that `/4`
accepts and `/5` does not (K1 + K2 + K3), harms = K4, withheld = K5. Beside it, the **precised reading** the recommendation rests on:
corrections = **K1 + K2 only**; harms = K4; costs = K5 (per outlet and country, and in BODY words); K3 neither. `/5` is recommended
for adoption only if, under the precised reading, corrections exceed harms, no new harm class appears, **and** the K5 cost is
stated with its outlet and country consequences for the operator's weighing. A shift to UNSURE is never by itself a quality gain.

## 2. Reference: the qualified workflow, restricted to the CORE question

The brief asks to avoid a full BODY re-annotation where only an access or CORE question is decided. The reference therefore uses
the qualified workflow of CPD-0046 with one restriction, fixed now:

- **the same packet** (`agent-reference-packet/v2`: the page view, its markup facts, the page's access statements, no machine
  output), **the same codebook** (`gold-body-codebook/2`, CORE definition §3 and access rule §4.6) and **the same CORE and access
  paragraph** of the instructions, word for word: [`agent-annotator-core/1`](AGENT_ANNOTATOR_CORE_1.md);
- annotators answer the case questions (`source_state`, `core`, `access`, the running-text range as a pointer, `page_types`) and
  **write no segment labels**;
- two independent annotators of different models in fresh contexts — A `claude-opus-5-5`, B `claude-sonnet-5-5` (as CPD-0046) —
  each reading only its own input files; a context may take up to four cases in turn (each case read, answered and written on its
  own); adjudication by `claude-opus-5-5` of every case whose two `core.value` differ, one bundle per case;
- the reference CORE value is the agreed value, or the adjudicated one; an escalation becomes a BAEA item.

**Limit, stated now:** a CORE-only reference has not passed the CPD-0046 expert check as a procedure (that check covered the full
workflow). Its own expert check (§4) is therefore the gate of this reference, not an inheritance.

## 3. BODY words for the population effect

Reference `yes` documents are counted with the BODY words of the qualified extractor (`article_html/0.4.2`, CPD-0048: recall
97.2 %, precision 97.0 %), not with a reference BODY (none is built). This is a stated approximation of the population effect, not
a BODY measurement.

## 4. Expert check (the operator; part of the joint review package)

- **Random control:** 20 cases drawn at random (seed `20261204`) among the cases whose two annotators agreed on `core.value`
  (clear cases).
- **Targeted:** every adjudicated case, and every case whose page states `isAccessibleForFree` false or a not-free part.
- **Gate (as CPD-0046):** 0 material errors among the 20 random cases; a material error is any correction of the reference
  `core.value` (yes, no, unsure). Corrections of targeted cases are applied to the reference (`expert_corrected`) and counted, and
  do not decide the gate.
- The reference is **sealed after the expert check** and committed **before** any prediction of `/4` or `/5` on the reserve.

## 5. Consumption

The reserve is spent for this question once the reference is sealed and scored: no later development and no further independent
qualification may be claimed on it.
