# 2026-12-22 — CO.PRE.PAN: consolidation, second CSD release and the current generation in the Observatory (Session D)

```text
Status:              PARTIAL: release 2 is verified on PRESERVATION; the record of the copy is to be written by the task of 2026-12-24 12:00 (section 11). Every other package is PASS.
run_started_at:      2026-12-22 15:44:36 (Europe/Berlin), arrival of the operator's order
run_ended_at:        open (closing work of 2026-12-23 and 24, sections 10 and 11)
timezone:            Europe/Berlin
Kind:                operation (close-out, merge, activation, release) + implementation (Observatory export and views) + measurement
EXTERNAL_API_USAGE = NONE. No publisher request, no intake, no paid provider. External acquisition is disabled.
```

| Package | Status |
|---|---|
| A1 Intake `in9b` closed | PASS, [own report](2026-12-22_coprepan-in9b-48h-wave-and-production-proof.md) |
| A2 CPD-0068 merged and active | PASS for qualification and activation, [own report](2026-12-20_coprepan-local-first-share-outage-resilience.md); a real outage is **not validated** |
| A3 Audit and closure repairs | PASS, [own report](2026-12-22_coprepan-cross-corpus-audit-repairs.md) (Dataset session); proven in operation here (section 3) |
| B1 Stock and country balance | PASS |
| B2 Second binding CSD release | frozen, verified, BACKUP copy verified: PASS; PRESERVATION: the release is verified, the record of the copy follows (section 11) |
| C, D Observatory | PASS: merged, live, checked on real data |

## 1. Start and end

| | CO.PRE.PAN `main` | CO.RA.PAN `main` |
|---|---|---|
| Start | 85ff171 (in9b disarmed, finalizer running) | 896ab36db |
| CPD-0068 | 1469224 | |
| Audit and closure (Dataset session) | 699871c | bc1c0bdd5 |
| Observatory | 5236ed5 (export) | 4b4062722 (views), d42554668 (two display faults) |

Branches: `ops/local-resilience-2026-12-20`, `obs/status-export-2026-12-22`, `ops/consolidation-release2-2026-12-22` (this report) here; `feat/observatory-coprepan-current-2026-12-22` in CO.RA.PAN. The CO.RA.PAN side is
documented there in `docs/registry/CORPUS_OBSERVATORY.md`.

## 2. The 48-hour intake

19,909 requests, 14,612 item pages from 75 outlets, all preserved and processed; +5,864,639 qualified BODY words. Finalizer PASS (nine of nine checks). Figures, comparison with `in8` and findings: own report.

Addition to its finding 5: the FAIL of in5 and in7 in `preservation_readback_and_fixity` is explained. The three packs named there (`pk1-pe_diario_uno-20261213-001`, `pk1-cu_trabajadores-20261218-002`, `pk1-ec_el_comercio-20261217-000`)
each hold a single failed request (timeout, timeout, connection error) and no body. Nothing is missing; the check of that time did not know the case. The receipts stay as written.

## 3. Consolidation, proven in operation

| Item | Evidence |
|---|---|
| CSD backup finishes | 2026-12-22 22:20 to 23:32: 510 of 510 states verified, nothing left out (`copy-7ca0984577d44bdba14ea9177f8ad6fa`). First complete one since 2026-12-17 |
| No new state without new data | 29 cycles in a row `IDLE` since 18:12, usually 1 to 2 s; before that every cycle wrote a state in 77 to 225 s |
| Refusals visible | 2 documents, reason `analysis_contract_violation`, in the cycle status and the Observatory |
| Preservation watch | registered; runs every 15 minutes with result 0; nothing waits, the worker is stopped |
| Unfinished backups 18 to 21 December | kept; the Dataset session found every file covered by the copy of 22 December (SHA-256 on both sides). Deleting them is the operator's decision |
| Not yet seen in operation | the weekly `COPREPAN_CSDReconcile` (first run due 2026-12-23 19:50); the fixity rotation (`protection_status.json`), which runs with the preserve task; everything CPD-0068 does in a real outage |

## 4. Stock and country balance, 2026-Q4

Source: stock snapshot `20261222T204934Z.json`, counting rule `crosscorpus-token-denominator/v2`, text type `body`. A document counts when it is annotated, accepted by CORE (`content-quality/5`), published in the quarter and under no
scientific hold.

* **24,221,986 qualified BODY words in 47,093 articles**, 82 contributing outlets, all 20 countries.
* 60.6 % of 40 million words; **58.4 %** when a country counts at most its target of 2 million. Three countries are at the target; 16,637,257 words are missing in the other 17.
* By month of publication: October 2,815,818 (11.6 %), November 4,187,852 (17.3 %), December 17,218,316 (71.1 %). All of it was fetched in December.

| Country | BODY words | Articles | Outlets (registered) | Attainment | Missing words | Oct | Nov | Dec | Largest outlet |
|---|---|---|---|---|---|---|---|---|---|
| ar | 2,416,649 | 3,944 | 6 (7) | 120.8% | 0 | 205,280 | 202,507 | 2,008,862 | `ar_clarin` 36.0% |
| do | 2,251,715 | 4,841 | 4 (5) | 112.6% | 0 | 439,609 | 439,644 | 1,372,462 | `do_diario_libre` 34.2% |
| py | 2,190,879 | 4,992 | 4 (5) | 109.5% | 0 | 130,392 | 248,338 | 1,812,149 | `py_abc_color` 41.5% |
| es | 1,663,641 | 2,332 | 5 (6) | 83.2% | 336,359 | 291,106 | 349,717 | 1,022,818 | `es_la_vanguardia` 61.9% |
| ec | 1,619,276 | 3,264 | 5 (6) | 81.0% | 380,724 | 138,035 | 239,117 | 1,242,124 | `ec_primicias` 42.1% |
| gt | 1,564,041 | 2,863 | 5 (6) | 78.2% | 435,959 | 267,253 | 335,093 | 961,695 | `gt_prensa_libre` 56.6% |
| hn | 1,508,197 | 3,371 | 5 (8) | 75.4% | 491,803 | 391,002 | 585,766 | 531,429 | `hn_hondudiario` 62.4% |
| ve | 1,376,254 | 2,578 | 4 (8) | 68.8% | 623,746 | 114,641 | 218,117 | 1,043,496 | `ve_el_nacional` 64.1% |
| co | 1,351,849 | 2,052 | 4 (6) | 67.6% | 648,151 | 91,991 | 205,359 | 1,054,499 | `co_elpais` 32.1% |
| pa | 1,289,595 | 3,335 | 6 (9) | 64.5% | 710,405 | 71,022 | 258,981 | 959,592 | `pa_metro_libre` 32.5% |
| cl | 1,190,907 | 2,106 | 3 (5) | 59.5% | 809,093 | 120,952 | 110,434 | 959,521 | `cl_la_tercera` 84.7% |
| pe | 1,079,174 | 2,732 | 6 (9) | 54.0% | 920,826 | 139,791 | 134,128 | 805,255 | `pe_diariocorreo` 51.6% |
| mx | 919,931 | 1,838 | 2 (7) | 46.0% | 1,080,069 | 6,941 | 95,221 | 817,769 | `mx_el_universal` 99.9% |
| pr | 828,493 | 1,748 | 4 (5) | 41.4% | 1,171,507 | 51,136 | 188,079 | 589,278 | `pr_el_nuevo_dia` 49.8% |
| cu | 759,929 | 931 | 3 (9) | 38.0% | 1,240,071 | 174,053 | 237,737 | 348,139 | `cu_havanatimes` 48.4% |
| sv | 571,010 | 1,031 | 3 (4) | 28.6% | 1,428,990 | 81,194 | 68,464 | 421,352 | `sv_el_diario_de_hoy` 84.3% |
| bo | 523,724 | 1,052 | 3 (5) | 26.2% | 1,476,276 | 41,537 | 85,332 | 396,855 | `bo_el_deber` 78.0% |
| cr | 461,107 | 943 | 4 (6) | 23.1% | 1,538,893 | 0 | 18,260 | 442,847 | `cr_crhoy` 40.5% |
| uy | 344,257 | 720 | 3 (6) | 17.2% | 1,655,743 | 33,790 | 59,065 | 251,402 | `uy_montevideo_portal` 84.0% |
| ni | 311,358 | 420 | 3 (6) | 15.6% | 1,688,642 | 26,093 | 108,493 | 176,772 | `ni_confidencial` 78.7% |

Outlets in brackets: registered ones.

**Concentration:** in 11 countries one outlet gives more than half of the words: `mx` 99.9 %, `cl` 84.7 %, `sv` 84.3 %, `uy` 84.0 %, `ni` 78.7 %, `bo` 78.0 %, `ve` 64.1 %, `hn` 62.4 %, `es` 61.9 %, `gt` 56.6 %, `pe` 51.6 %.

**Words (articles) by outlet:**

| Country | Outlets |
|---|---|
| ar | `ar_clarin` 870,102 (1,434); `ar_infobae` 550,305 (790); `ar_rio_negro` 434,278 (759); `ar_el_tribuno` 294,140 (525); `ar_la_nacion` 171,787 (287); `ar_perfil` 96,037 (149) |
| bo | `bo_el_deber` 408,534 (738); `bo_opinion` 70,080 (189); `bo_lostiempos` 45,110 (125) |
| cl | `cl_la_tercera` 1,008,192 (1,685); `cl_cooperativa` 95,966 (250); `cl_la_discusion` 86,749 (171) |
| co | `co_elpais` 433,689 (803); `co_el_espectador` 393,633 (591); `co_semana` 377,406 (467); `co_diario_del_huila` 147,121 (191) |
| cr | `cr_crhoy` 186,866 (530); `cr_delfino_cr` 155,993 (231); `cr_el_mundo` 90,705 (139); `cr_el_observador` 27,543 (43) |
| cu | `cu_havanatimes` 367,977 (362); `cu_14ymedio` 343,913 (509); `cu_trabajadores` 48,039 (60) |
| do | `do_diario_libre` 770,837 (1,602); `do_listin_diario` 704,184 (1,394); `do_hoy` 425,021 (962); `do_el_nacional` 351,673 (883) |
| ec | `ec_primicias` 681,420 (1,317); `ec_el_universo` 552,795 (1,232); `ec_el_comercio` 242,920 (369); `ec_el_mercurio` 81,033 (207); `ec_la_republica_ec` 61,108 (139) |
| es | `es_la_vanguardia` 1,029,366 (1,522); `es_eldiario_es` 487,831 (563); `es_abc` 102,737 (159); `es_el_correo` 43,266 (86); `es_el_mundo` 441 (2) |
| gt | `gt_prensa_libre` 886,042 (1,539); `gt_elsiglo` 275,753 (330); `gt_lahora` 181,107 (366); `gt_publinews` 146,849 (436); `gt_emisoras_unidas` 74,290 (192) |
| hn | `hn_hondudiario` 941,398 (2,350); `hn_el_heraldo` 448,217 (946); `hn_contracorriente` 89,823 (35); `hn_radio_progreso` 21,401 (32); `hn_criterio` 7,358 (8) |
| mx | `mx_el_universal` 919,274 (1,837); `mx_noroeste` 657 (1) |
| ni | `ni_confidencial` 245,114 (271); `ni_nicaragua_investiga` 39,555 (94); `ni_despacho_505` 26,689 (55) |
| pa | `pa_metro_libre` 419,516 (1,127); `pa_la_prensa` 325,795 (557); `pa_critica` 194,906 (607); `pa_midiario` 168,429 (507); `pa_el_siglo` 133,679 (412); `pa_diaadia` 47,270 (125) |
| pe | `pe_diariocorreo` 556,804 (1,652); `pe_elperuano` 266,949 (571); `pe_el_buho` 107,212 (191); `pe_diario_uno` 77,681 (186); `pe_la_republica` 49,252 (74); `pe_diario_los_andes` 21,276 (58) |
| pr | `pr_el_nuevo_dia` 412,707 (747); `pr_metro_puerto_rico` 348,911 (870); `pr_noticel` 60,297 (113); `pr_es_noticia` 6,578 (18) |
| py | `py_abc_color` 908,460 (2,141); `py_la_nacion` 661,035 (1,551); `py_ultima_hora` 619,511 (1,295); `py_noticias_cde` 1,873 (5) |
| sv | `sv_el_diario_de_hoy` 481,302 (886); `sv_diario_co_latino` 81,194 (119); `sv_diario_el_mundo` 8,514 (26) |
| uy | `uy_montevideo_portal` 289,180 (622); `uy_el_telegrafo` 51,444 (95); `uy_ladiaria` 3,633 (3) |
| ve | `ve_el_nacional` 882,409 (1,586); `ve_eldiario` 206,110 (331); `ve_ultimas_noticias` 168,594 (468); `ve_correo_del_caroni` 119,141 (193) |

**Beside the stock** (per fetched document): 16,790 not CORE, 1,374 under a scientific hold (`co_el_nuevo_siglo`, `cr_la_nacion`), 442 without a decidable publication date, 1 escalated, 15 technical duplicates. No processing backlog.

**Textual reuse** in the CSD population (`text-reuse/2`, checked for precision only, so rather a lower bound; nothing is subtracted): 365 documents within one outlet, 2,173 between outlets, 2,518 in all, with 5.0 % of the BODY words.

**Stock against CSD:** 47,093 to 47,091. The two missing documents (1,536 words) have one token each with an empty lemma, which the joint contract does not allow. They were not patched: a replacement would change the annotation rules.

## 5. The second release

| | |
|---|---|
| Release | **`coprepan-csd-2026-12-22.001`**, internal research release |
| Frozen | 2026-12-22 23:34:07 from the verified state `w-20261222T165702` |
| Decision | `OPERATOR-ORDER-2026-12-22-SECTION-6+CPD-0063` |
| Manifest SHA-256 | `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` |
| Membership SHA-256 | `a089522b5a8869951f2e76971eee0f0f5a3c8dd2e28358f508cb8298a9b81a00` |
| Contract | `crosscorpus-scientific-dataset/v1`, revision 4 |
| Size | **47,091 documents, 24,220,450 BODY words**, 82 outlets, 20 countries, published 2026-10-01 to 2026-12-22; 615,068 parts, 1,136 segments, 79,620,765 rows |
| Against release 1 | +17,458 documents, +8,822,808 words, +10 outlets, +1 country |
| Layers | 17, all `ACCEPTED_WITH_LIMITATION`; no layer adopted or raised |
| Verification | `verify --full` PASS (23:34 to 23:42): 1,136 objects, every part read, no finding |
| BACKUP | verified 2026-12-23 01:23, `copy-78c44e1ff3364a3a805a91eecf86af9f`, 511 of 511 states, nothing left out |
| PRESERVATION | on the share and equal to the BACKUP copy (9,896 files); release sealed `PASS` 2026-12-23 17:28 (`copy-c0fdc72c…`, 1,136 objects); **the record of the copy is not yet written** (section 11) |
| Readers | CO.PRE.PAN's own views and reference queries; the Studies reader (`phs_csd_open`, exact pin, the layer versions Quick Exploration expects): counted tokens equal the BODY words in both releases |
| Release 1 | unchanged (seven files compared by SHA-256 before and after); the Studies pins still name it |

**Limitations that go with it:** section labels and agency credit are not usable; reuse is checked for precision only; no component is validated by humans; captions and subheadings are not complete; the country and outlet composition is uneven
(section 4: the release holds the same documents but two). Excluded: the two documents with an empty lemma. The document of `pe_elperuano` that stood ESCALATED when the release was frozen is in no release either (section 10).

## 6. The Observatory

**Source.** CO.PRE.PAN writes a small read-only export (`coprepan-observatory-status/v1`, `coprepan-observatory-composition/v1`; [contract](../architecture/OBSERVATORY_EXPORT_CONTRACT.md)) every 15 minutes (task `coprepan-observatory-export`).
The Observatory shows it and computes no corpus logic.

| Tab | Shows | From |
|---|---|---|
| Overview | stock, CSD working state, latest release and raw items as four separate populations; attainment; signals; age of every basis | all blocks |
| Production | intakes and budgets, worker, processing steps with their own populations, backlogs, refusals | intake receipts and states, worker status, tick log |
| Corpus Composition | one CSD state or release at a time; country, outlet, quarter and month; target marks only per country and quarter; text types; reuse; unknown values; the stock as its own basis below | composition files, stock snapshots |
| Human Review | evidence by kind; says plainly that there is no human review queue and no human validation | `config/observatory/qualification.json`, holds |
| Dataset & Releases | working state, all releases, layers, copies, debts, cycle health | CSD registry, manifests, seals |
| Storage & Protection | raw copies, backups, unfinished copies, fixity, volumes, limits | backup records, resource policy |

The legacy corpus stands only in an archive view. No legacy data was deleted.

**Checked on the real data:** stock figures equal the snapshot (20 countries, 204 rows); each composition equals its manifest and adds up; a second run without changes computed no composition again; the new release appeared without a code change,
with both copies as not verified until they were; all six tabs viewed in light and dark, CO.RA.PAN and HISTORIC sampled.

**Cost:** an export without changes 0.5 to 0.7 s, with a new release 5.4 s, the first live one 26 s; peak working set 402 MB. The page grew from 4.02 to 4.24 MB; writing it takes the same time. One database read per page is gone.

**Limits:** while CO.RA.PAN reads its inventory (about 17 minutes) the page is not rewritten. A change for that was built and taken out again, because the acquisition of CO.RA.PAN depends on the same command. The qualification table and the list
of validation debts are kept by hand in a versioned file. Quarters before the present one appear only from the stock snapshots kept.

## 7. Tests

| Gate | Result |
|---|---|
| CPD-0068 merge: full suite; CSD interpreter | 3,029 passed, 19 skipped; 206 passed |
| Export merge (with audit and closure): full suite; CSD interpreter | 3,139 passed, 25 skipped; 345 passed |
| CO.RA.PAN release gate for the views; for the two display faults | 4,210 passed, 18 skipped; 4,211 passed, 18 skipped |
| CO.RA.PAN real-data tests, production stack, path check | 11 of 11; 0 drift; 0 problems (both times) |

Each merge has the tree that was tested; in CO.RA.PAN `main` had gained only run reports and registry lines meanwhile.

## 8. Recommendation for the next collection (nothing started)

1. **First qualify more outlets, then ask more.** `in9b` used half of its budget because candidates ran out. Priority by missing words and by dependence on one outlet: `ni`, `uy`, `bo`, `sv`, `cr`, then `mx`, `cu`, `cl`, `pr`.
   In all of these, registered outlets exist that give nothing yet; `mx` has seven registered and two contributing.
2. **Costa Rica** needs attention: `cr_la_nacion` is held for its quality and `cr_el_mundo` refuses access since 22 December.
3. **October and November are thin.** An even quarter needs older articles, not a longer live intake.
4. **Review the allocation** to outlets with many requests and little corpus text (`co_semana`, `es_el_correo`, `es_abc`, `ar_la_nacion`).
5. Argentina, the Dominican Republic and Paraguay need no further words for this quarter.

## 9. Open at the end of 2026-12-22

The PRESERVATION copy of release 2, the four unfinished backups and the escalated document: all three are taken up in section 10.

## 10. Closing work of 2026-12-23

**The escalated document** (`ft1:bd4cc4a7…`, `pe_elperuano`, fetched 2026-12-12). The preserved page states a valid publication date, 2026-10-20, three times (JSON-LD, Open Graph, `<time>`); only `dateModified` is the year-1
placeholder that had caused an `OverflowError`, repaired on 2026-12-22 (ded6b31). On the operator's order a retry was recorded and the regular run of 13:49 processed it: **`DONE_NOT_CORE`** (CORE `content-quality/5` REJECT, `too_short`,
145 words). No document is escalated now; stock and releases are unchanged. An acknowledgement recorded by this session at 07:02 gave a wrong reason ("cannot be dated"); the decision log keeps both entries.

**Unfinished CSD backups of 18 to 21 December:** deleted by the Dataset session on 2026-12-23 07:06 on the operator's approval, after `backup-coverage --deep` reported all four `COVERED` by the copy of 22 December (its record:
CO.RA.PAN `docs/agent-runs/2026-12-23_cross-corpus-audit-final-closure.md`). The copies of 17, 22 and 23 December remain. This session deleted nothing.

**Preservation of the CSD.** The run of 12:00 transferred 2.63 GB and compared it with the BACKUP copy without a finding, then ran out of its 40-minute verification budget without having checked one object: the copy was still verified
state by state (`verify_state`), which with 511 states never reaches the end of the first one. Repaired (204002d: `verify_states`, release-pinned, base and head states first, evidence continued; full suite 3,139 passed, 25 skipped, CSD
modules 347 passed). A run with a longer budget then sealed, on the share: release 2, release 1, the two states they were frozen from, `base-1` and the newest working state of the copy, that is **every required tier**. The other 505 working
states take 17 to 32 minutes each over the share; the tool records a copy as preserved only when all are verified. The operator's decision is open (section 11).

**Operating evidence.** CSD cycles since 2026-12-22 18:12: `IDLE` (1 to 2 s) except one `OK` cycle that took up the retried document (`w-20261223T125701`), no failure. CSD backups of 22 and 23 December: every state verified
(510 and 511), nothing left out. Preservation watch: registered, every 15 minutes, result 0, nothing to report. Observatory export: every block available, release 2 listed. **First regular reconcile**, 2026-12-23 19:50: result 0, the whole
ledger read (188,063,176 bytes), bindings and groups equal, 47,091 documents, head `w-20261223T125701`.

**Release identity for Studies:** `coprepan-csd-2026-12-22.001`, manifest `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee`, membership `a089522b5a8869951f2e76971eee0f0f5a3c8dd2e28358f508cb8298a9b81a00`. Sent to the Studies
session; no Studies pin was changed.

## 11. The preservation policy (2026-12-23 and 24)

**Operator decision** (23 December, evening): a policy harmonised with the BACKUP architecture; complete byte integrity of the copy and verification of all required tiers suffice; historical working states are reported separately.

**Against the contract** ([CPD-0070](../decisions/CPD-0070_csd-preservation-what-a-preserved-copy-is.md)): text 4.0 keeps the kinds of verification apart (§9.2) and qualifies a state from the evidence on its own copy (§15.5); it sets no rule for when a copy counts as
protected. Therefore three levels are reported separately and nothing is called verified without its own seal: **file fixity** of every file of the copy, **required states** (release-pinned, base, head), **historical working states** (verified or listed as not verified).

**Built** (merged: bfce4b0, 5a37e7e, 7db4002): a copy counts when the first two levels pass; files already read on it are recorded and not read again; a cut-off transfer or verification is carried on and finished before a newer date is begun; no new copy while releases and current
corpus are unchanged (at most 30 days); the BACKUP retention keeps the source of an unfinished copy; a damaged copy covers nothing; no time budget on the required levels and no time limit on the task `COPREPAN_CSDPreserve` (re-set on this workstation; it now also catches up a missed start).
An independent read-only review found no way to a false PASS and eight other defects; all are fixed.

**Found while finishing the copy, fixed:** fixing the order of verification read every release manifest twice and sized every file of some hundred candidate states (about an hour over the share); nine seals looked at the same thousand objects and catalogues nine times; checking seals did not ask for
the quiet windows. My run was still checking seals when the night window of CO.RA.PAN began at 01:15 on 24 December; it was stopped at once (it had only read). Two test faults of the same night: a test that assumed 25 December to be far ahead, and one that depended on the clock's resolution.

**Gates:** full suite 3,141 passed, 25 skipped, and the CSD modules with the CSD interpreter 356 to 359 passed, before each of the three merges.

**State of the copy at 2026-12-24 01:55:** on the share, all 7,791 files that are not content-addressed compared with the BACKUP copy without a difference and recorded; nine states sealed `PASS`, among them every required one (both releases, the two states they were frozen from, `base-1`,
the newest working state). Still to do: the content-addressed objects no sealed state binds, and the record. The task of 24 December 12:00 does both without a new transfer.

## 12. Open

* The record of the preservation copy (above). Until then the Observatory shows release 2 on PRESERVATION as not yet verified, which is correct for the record it reads.
* After it: report the record to the Dataset session, which keeps `docs/STATUS.md` and `docs/storage/INDEX.md`; close the worktree `coprepan/obs-export`.
* 505 historical working states are not state-verified on PRESERVATION. Their retention, and any later verification, are separate decisions.
* From the research-distribution session (24 December, read-only test package of release 2): `csd/archive.py` stamps a new `frozen_utc` into a PACKAGED or MINIMISED manifest, against contract section 10; package verification takes several times as long as building. Not changed here.
* A real outage of the share, a reboot with pending preservation and a start without the share remain unvalidated (CPD-0068).
* The finalizer re-hashes the masters on the share and took 4.7 h for `in9b`; it will grow.

* Forward pointer, 2026-12-24: the record of the copy was written and the packaging fault repaired; see [that run's report](2026-12-24_coprepan-preservation-closure-and-research-distribution.md).

## Worktrees

Closed: `coprepan/local-resilience`, `coprepan/in9b-closeout`. Open (2026-12-24): `coprepan/obs-export` (this report) and `corapan/obs-coprepan`, which was made with a plain `git worktree add` instead of CO.RA.PAN's tool; that tool therefore does not close it
without an operator authorisation.
