# Check of the two corrected entries of `section-map/2` (CPD-0058) — criterion fixed before the check

- **What changed against `section-map/1`:** `nuestra palabra` is a genre placement `editorial` (was `opinion`);
  `infraestructura` maps to `medtop:04000000` (economy, business and finance) as `broadMatch` (was `medtop:20000337`, transport).
  Both are the corrections of the sealed M1 reference (CPD-0055). Nothing else changed.
- **Taxonomy:** IPTC places `infrastructure projects` (`medtop:20001245`) under construction and property, under products and
  services, under `medtop:04000000`; `transport` is one part of the same branch and is not broader than "infrastructure".
- **Check:** one reviewer in a new context (Sonnet), under `agent-reviewer-section-map/1`, on eight entries: the two corrected
  ones among six unchanged ones, in random order, with the infrastructure concepts of the taxonomy listed. Input SHA-256
  `6b6013aa3716b141e3671334cc2afadbf778d840082aa8673576fd60884ec383` (outside git).
- **Criterion:** each of the two corrected entries is classed `correct` or `defensible`. If one is not, an adjudicator in a new
  context decides between the entry and the reviewer's correction; an entry judged `incorrect` there keeps `section-map/2`
  unqualified.
- **Scope of a pass:** the correctness of the mapping table (what a published label stands for), by agent review — 311 entries
  from the review of `/1`, 2 from this check. It does not qualify the section label a page publishes (M2), so the mapped layers
  stay provisional.

## Result (recorded after the check; the criterion above is unchanged since commit `768e086`)

`nuestra palabra`: `correct`. `infraestructura`: `defensible` (the reviewer would also accept `medtop:20001245`, infrastructure
projects, as a closer reading). The six unchanged entries: `correct`. **Criterion met; no adjudication.** `section-map/2` is the
mapping table of regular processing (`coprepan.adoption.SECTION_MAP_QUALIFIED`); `section-map/1` stays as it is. One reviewer,
agent-based, no human reference.
