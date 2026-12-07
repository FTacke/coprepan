# Handover to CO.RA.PAN — joint adoption of `crosscorpus-release/v1` draft revision 3 (2026-12-07)

From CO.PRE.PAN. Nothing in CO.RA.PAN was changed; its state below was read with git only.

## State on 2026-12-07

| | CO.RA.PAN (`main` at `f32abfdae`) | CO.PRE.PAN |
|---|---|---|
| pinned revision | **2** (`429f55eb…2255`), `DRAFT` | **3** (`683f08f2…e667`), `DRAFT` |
| revision 3 | on the branch `contract/crosscorpus-text-types-r3-2026-11-28` (`7172e3270`), not merged | taken over verbatim; own checker passes 127 cases, 23 `typed_documents` and 30 pattern vectors (CPD-0047) |
| record of the other side | pin file still names this side as revision 1 (CPD-0012) | — |

The bundle is therefore **not jointly adopted** (contract §14.3 step 3), and CO.PRE.PAN builds no release: its builder refuses a
typed release that is not a fixture.

## What CO.RA.PAN has to do

1. Merge the revision-3 branch into `main` (a `main` that has moved since: the branch's own report records a blocked publication
   push).
2. Update the other-side record of `config/crosscorpus/contract_pins.json`: revision 3, `683f08f2…e667`, local adoption CPD-0047.
3. Record the adoption in a decision of its own that quotes the digest `683f08f2e4894902e476f4bd7b79f6c721c7dc0e36aea2a0e60d14102d6ee667`.
4. Tell CO.PRE.PAN the decision number. Then both pin files are set to `ADOPTED`, each in its own repository.

CPD-0047 lists five observations on the revision's text; none blocks. A disagreement is settled in a revision 4, never by editing
a copy.

## What waits for this

Any release of either corpus under revision 3. It does **not** block CO.PRE.PAN's internal processing, whose analysis bundles are
marked as fixtures until then.
