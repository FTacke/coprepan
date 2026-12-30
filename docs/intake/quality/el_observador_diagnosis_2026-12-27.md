# El Observador (UY): why no words are counted (offline diagnosis, 2026-12-27)

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Status | **finding and proposal; no rule, registry or plan changed** |
| Method | replay of the 1,087 stored item pages under the adopted `content-quality/11` and `article_html/0.4.2`, in memory; no request, no write to the workspace |
| Measured by | a subagent of the run; the hidden wall template on stored pages and the advertorial counts were re-run by the main session |

## State

- Registered; no scientific or access hold recorded.
- 1,087 fetches processed: 1,083 `DONE_NOT_CORE`, 4 `HELD_PUBLICATION_DATE`, **0 counted words**.
- Left out of the wave plans since `in9` because it yielded nothing.

## Cause

The pages carry a paywall template in `<div class="article-body stopper-notLogued stopper" hidden>`. The adopted rules read the hidden
text as a shown wall. With hidden subtrees removed, none of the 1,027 pages that contain the wall phrase still does. The visible-prompt
reading of [the paywall diagnosis of 2026-12-04](paywall_diagnosis_2026-12-04.md) does not agree with the stored bytes.

The publisher marks each page with `window.objectType` in a script, which the rules do not read. The value `PubliNota` overlaps with the
advertorials found by the CQ9 review (7 "no" and 3 "unsure" of its 11 judged `PubliNota` pages). That `PubliNota` means paid content is
an inference from the name and this overlap; no definition by the publisher is stored.

## Measured effect on the stored pages

| Variant | Accepted pages | BODY whitespace tokens |
|---|---:|---:|
| adopted `content-quality/11` | 0 | 0 |
| hidden elements ignored (this host) | 141 | 72,884 |
| the same, and `PubliNota` rejected | 105 | 45,440 |

These are tokens of the extracted BODY, not counted corpus words. Future yield is not measurable from this. A further 768 pages declare
themselves not free; the stored page does not show whether an anonymous reader may read them, so they stay excluded.

## Proposal (needs the operator)

A new rule version limited to `www.elobservador.com.uy`: ignore hidden subtrees when searching for the wall phrase, treat `PubliNota` as
sponsored, and keep declared-not-free pages unresolved. It changes what counts as CORE, so it needs its own version, a frozen design with
a sample of 30 from the 86 accepted pages the CQ9 review has not judged, and adoption by the operator (`AGENTS.md` §11). Two of the 19
judged non-`PubliNota` pages were service listings (lottery results, water cuts); decide their treatment before the design is frozen,
because CQ9's criterion allowed at most one failure in 30.

The operator's order of 2026-12-27 on the in10 wave asked for no further scientific rule changes. Nothing is implemented.
