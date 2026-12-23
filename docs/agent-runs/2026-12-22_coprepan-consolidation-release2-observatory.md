# 2026-12-22 — CO.PRE.PAN: consolidation, second CSD release and the current generation in the Observatory (Session D)

```text
Status:              PARTIAL: the PRESERVATION copy of the new release is still to come (section 9). Every other package is PASS.
run_started_at:      2026-12-22 15:44:36 (Europe/Berlin), arrival of the operator's order
run_ended_at:        open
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
| B2 Second binding CSD release | frozen, verified, BACKUP copy verified: PASS; PRESERVATION copy: open |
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
| PRESERVATION | open |
| Readers | CO.PRE.PAN's own views and reference queries; the Studies reader (`phs_csd_open`, exact pin, the layer versions Quick Exploration expects): counted tokens equal the BODY words in both releases |
| Release 1 | unchanged (seven files compared by SHA-256 before and after); the Studies pins still name it |

**Limitations that go with it:** section labels and agency credit are not usable; reuse is checked for precision only; no component is validated by humans; captions and subheadings are not complete; the country and outlet composition is uneven
(section 4: the release holds the same documents but two). Excluded: the two documents with an empty lemma and the escalated one with a placeholder date (`pe_elperuano`).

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

## 9. Open

* PRESERVATION copy of release 2: task `COPREPAN_CSDPreserve`, 2026-12-23 12:00; needs the share.
* **Operator decisions:** (a) delete the four unfinished CSD backups of 18 to 21 December (recommended once the new release has both copies); (b) close the escalated `pe_elperuano` document as an exclusion (recommended).
* A real outage of the share, a reboot with pending preservation and a start without the share remain unvalidated.
* The finalizer re-hashes the masters on the share and took 4.7 h for `in9b`; it will grow.

## Worktrees

Closed: `coprepan/local-resilience`, `coprepan/in9b-closeout`. Open: `coprepan/obs-export` (this report) and `corapan/obs-coprepan`, which was made with a plain `git worktree add` instead of CO.RA.PAN's tool; that tool therefore does not close it
without an operator authorisation.
