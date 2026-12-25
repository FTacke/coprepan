# 2026-12-25 — CO.PRE.PAN: audit merge, fixity rotation, access losses, decision basis (Session D)

```text
Status:              PASS_WITH_LIMITATIONS. Not claimed: a production run with the new fixity plan, an independent test of either candidate, a human validation of any value.
run_started_at:      2026-12-25T00:24:02+01:00 (first clock reading, review of the audit branch; the operator's order arrived before 12:23)
run_ended_at:        2026-12-25T13:39:11+01:00
timezone:            Europe/Berlin
Kind:                merge of a reviewed peer branch + operating policy change + read-only analyses + not-adopted candidates + documentation
EXTERNAL_API_USAGE = NONE. No publisher request, no intake, no paid provider, no HPC job, no new release. External acquisition stays disabled.
```

Start: CO.PRE.PAN `main` 4489294, clean. Coordination with HISTORIC (no objection, no blocked window), `Session_D-Storage`, `DISTRIBUTION_Studies`, `DISTRIBUTION_Corapan` and `Cross-Corpus Audit`. No CO.RA.PAN, Studies or legacy file was changed.

## 1. The cross-corpus audit branch: reviewed, gated, merged

The audit session built four guards of the dataset store and golden stores of both writers (`audit/cross-corpus-2026-12-24`). The first review found one failing gate (a test module in no suite) and one write path that left files before refusing; both were repaired by
that session. On 4895463: dataset and observatory modules 351 passed; full suite 3,144 passed, 27 skipped; both releases `verify --full` PASS with the branch code (on the previous head; the later change only refuses earlier in `freeze`). Merged on the operator's
authorisation after the preservation run of 12:00 had ended (13:06, rc 0): `aed3b83`, tree identical to the gated head, pushed. Repository contract on the merged checkout 159 passed; the first dataset cycle on it ended `IDLE`, rc 0.

## 2. Fixity rotation of the preservation backup — CPD-0072

A run re-read 300 of 49,393 objects (97 s of a 90-minute budget). 42,493 objects had not been read since the full run of 2026-11-13 and all fall due on 2027-02-11: the orientation value of about 770 is the steady value without that backlog and would have missed the date.
The run now computes its share from the due dates (300 stays the floor, 5 reserve runs as the calendar's failure level). Simulated on the real journal: 1,466 objects a run until February, then 838; no object older than 83 days; at most 208 MiB a run. A time
budget that ends inside the slice no longer voids the run. **Not observed yet:** the first run with it is 2026-12-28 08:00.

The dataset copies' own rotation is separate and is now proven on the share (preserve run of 12:00: PRESERVATION `PASS`, 64 objects). Observation, not changed: that run spent 3,574 s on the share, almost all of it loading the state; the 300 s budget covers only the re-reading.

## 3. Access losses at leading outlets

[Study and candidates](../intake/quality/access_losses_2026-12-25.md). Of 11,466 pages lost to `access_unclear` or `paid_teaser`: **946** to our own rule (mostly `uy_el_observador`: a hidden template read as a paywall), **9** to extraction, **3,246** with a restriction
the page or publisher shows, **7,265** not decidable from stored pages. Hard news is lost far more than soft sections. Two candidates repair the clear defects, **neither adopted**: `content-quality/8` (969 verdicts change in two outlets; 141 `uy_el_observador` pages
would be accepted, 38 brand documents of `co_semana` that are in the release would be rejected) and `article_html/0.4.4` (257 El Espectador BODY texts gain opening paragraphs, none loses a block; 5 more accepted). No independent test.

## 4. Decision basis for Studies OD-20

[Measured facts](../crosscorpus/CSD_PRESS_OD20_FACTS_coprepan-csd-2026-12-22.001.md) with their script (`scripts/od20_facts.py`, tables reproduced byte for byte; month shares checked independently). Studies owns and edits the paper. Corrections sent: the BODY figures are
agreement with an AI-made reference (2 pages per outlet), not a human validation; only 72 of 82 release outlets are in it, no Costa Rican one; agency texts cannot be left out (only text-match copies); a marked copy can be the longer text; 71.1 % of words were published in
December. Studies took the facts into its paper; a check of that text found two statements to correct (the number of missing outlets; genre differences now measured) and they were sent back. Nothing decided.

## 5. Code book supplements

[`CSD_PRESS_SUPPLEMENTS.json`](../crosscorpus/CSD_PRESS_SUPPLEMENTS.json) records the two code book files of release 2 (size, SHA-256); a test keeps their bytes. The producer's own name and path check accepts both. No offer or package was changed: the test packages stay
as they are until both device acceptances are done, and `DISTRIBUTION_Corapan` attaches the files at the next offer change. Studies builds the client side against the same `supplements` entry. There is no CO.RA.PAN code book.

## 6. Also answered

`DISTRIBUTION_Corapan` proposes an optional manifest key `holding` (contract text 4.2): nothing technical against it here (probe on copies of both golden stores: verify PASS). The contract change is the operator's.

## 7. Gates of this branch

On 06264ba (the branch with `main` aed3b83 merged in): all dataset and observatory modules 353 passed; full suite 3,191 passed, 27 skipped, 1 warning, 0 failed. What follows on the branch is this report only (repository contract re-run on it).

## 8. Open

- Operator: Q1 to Q5 of the access study (section 8 there), Studies OD-20, the retention of historical working states, the 4.2 proposal when it is put.
- First fixity run with the plan: 2026-12-28; `run.fixity.behind_plan` in the run record says whether it kept up.
- Both candidates need an independent test before any adoption.
