#!/usr/bin/env python
"""Measured facts for OD-20 (press studies). Read-only on the store.

Usage:  python od20_facts.py <store_root> <scratch_dir> [--repo <coprepan repo>]
Needs duckdb and pyarrow (corapan_csd_v1 env). Writes into <scratch_dir>:
  od20_numbers.md   all tables
  od20_numbers.json the same figures
The readable file is docs/crosscorpus/CSD_PRESS_OD20_FACTS_<release>.md (these tables with their explanation).
The store's copy state (COPY_ID, evidence) is redirected to <scratch_dir>/copy_state; nothing is written into the store.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

RELEASE = "coprepan-csd-2026-12-22.001"
HOLDOUT = "docs/intake/validation/holdout_2026-11-28"
MANIFEST = "d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee"   # sha256 of the release CSD_RELEASE.json (verified below)
DATES = "publication date rule: agent reference (0/60, one day); BODY words: agent reference, not for 10 outlets; the counts themselves: not validated"
REUSE = "reuse marks: agent reference, precision only on small samples; recall not validated"
CORE = "CORE rule: agent reference on the reserve, no human validation; per-outlet shares: not validated"
BASIS = {**{k: DATES for k in ("T1", "T2", "T3", "T4")}, "T5": "not validated (processing records)",
         "T6": DATES, "T6b": DATES, "T7": "BODY words: agent reference; outlet and country attribution: not validated (registry review partial)",
         **{k: REUSE for k in ("T8", "T9", "T10", "T11", "T12")},
         "T13": "list and counts: not validated (computed from the release and the qualification record)",
         "T14": "agent reference, 2 pages per outlet; MEASURED ON THE QUALIFICATION PAGES of 2026-11-28, not on the release (the release columns are release counts)",
         **{k: CORE for k in ("T15", "T16", "T17")}, "T18": "publication date rule: agent reference (0/60, one day); counts: not validated",
         "A1": "mixed, per column as in T2, T7, T8-T12, T13, T16; registry column: not validated",
         "C1": "text types: agent reference (title and subtitle with stated quality; subheading and caption not qualified); word counts: not validated"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("store")
    ap.add_argument("scratch")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    a = ap.parse_args()
    repo, scratch = Path(a.repo), Path(a.scratch)
    (scratch / "copy_state").mkdir(parents=True, exist_ok=True)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repo / "src"))
    import duckdb
    from coprepan.csd import views
    from coprepan.csd.store import Store

    import hashlib
    digest = hashlib.sha256((Path(a.store) / "releases" / RELEASE / "CSD_RELEASE.json").read_bytes()).hexdigest()
    assert digest == MANIFEST, f"manifest digest differs: {digest}"
    store = Store(a.store, copy_state=scratch / "copy_state")
    con = duckdb.connect()
    con.execute("SET threads=4")
    con.execute("SET memory_limit='4GB'")
    con.execute("SET temp_directory='%s'" % (scratch / "duck_tmp").as_posix())
    for stmt in views.view_sql(store, RELEASE):
        con.execute(stmt)

    def q(sql):
        return con.execute(sql).fetchall()

    out, nums = {}, {}

    def table(key, header, rows, note):
        prov = f"*{key} · release `{RELEASE}` · manifest sha256 `{MANIFEST}` · validated against: {BASIS[key]} · aggregate, safe to quote in Studies: yes (no article text or titles)*"
        lines = [prov, "", note, "", "| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
        lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
        out[key] = "\n".join(lines)
        nums[key] = {"note": note, "header": header, "rows": [list(r) for r in rows]}

    def pct(x, y, d=1):
        return "-" if not y else f"{100 * x / y:.{d}f} %"

    def n(x):
        return f"{x:,}"

    docs = [dict(zip(("id", "outlet", "country", "date", "words", "prec", "fetched"), r)) for r in q(
        "SELECT document_id, outlet_id, country_id, date, tokens_counted, pd_precision, substr(fetch_started_at,1,10) FROM documents")]
    N, W = len(docs), sum(d["words"] for d in docs)
    by_country, by_outlet = defaultdict(list), defaultdict(list)
    for d in docs:
        by_country[d["country"]].append(d)
        by_outlet[d["outlet"]].append(d)
    country_of = {o: ds[0]["country"] for o, ds in by_outlet.items()}
    words = lambda ds: sum(d["words"] for d in ds)

    def conc(ds, key="date"):
        w, c = Counter(), Counter()
        for d in ds:
            w[d[key]] += d["words"]
            c[d[key]] += 1
        mw, mc = Counter(), Counter()
        for d in ds:
            mw[d[key][:7]] += d["words"]
            mc[d[key][:7]] += 1
        top_m = mw.most_common(1)[0]
        return {"first": min(w), "last": max(w), "days": len(w), "top_month": top_m[0], "top_month_w": top_m[1],
                "top_month_d": mc[top_m[0]], "top7_w": sum(v for _, v in w.most_common(7)),
                "top7_d": sum(v for _, v in c.most_common(7)), "top_day": w.most_common(1)[0][0],
                "top_day_w": w.most_common(1)[0][1], "W": sum(w.values()), "N": sum(c.values()), "mw": mw, "mc": mc}

    # ---------------------------------------------------------------- temporal
    all_c = conc(docs)
    nums["overall"] = {k: v for k, v in all_c.items() if k not in ("mw", "mc")}
    months = sorted(all_c["mw"])
    table("T1", ["Publication month", "Documents", "share", "BODY words", "share"],
          [(m, n(all_c["mc"][m]), pct(all_c["mc"][m], N), n(all_c["mw"][m]), pct(all_c["mw"][m], W)) for m in months],
          f"All members. Denominators: {n(N)} documents, {n(W)} counted (BODY) words. Month = first 7 characters of `date`.")
    rows = []
    for c in sorted(by_country):
        x = conc(by_country[c])
        rows.append((c, n(x["N"]), n(x["W"]), *[pct(x["mw"].get(m, 0), x["W"]) for m in months],
                     pct(x["top7_w"], x["W"]), pct(x["top7_d"], x["N"]), x["days"], x["first"], x["last"]))
    table("T2", ["Country", "Docs", "BODY words", *[f"words {m}" for m in months], "top 7 days (words)", "top 7 days (docs)",
                 "days with a doc", "first date", "last date"], rows,
          "Per country. Month shares and top-7 shares are of the country's own words (documents for the docs column). "
          "Top 7 days = the seven calendar dates with most words (docs: most documents), not necessarily consecutive.")
    rows = []
    for c in sorted(by_country):
        lead = max((o for o in by_outlet if country_of[o] == c), key=lambda o: words(by_outlet[o]))
        x = conc(by_outlet[lead])
        rows.append((c, lead, n(x["N"]), n(x["W"]), pct(x["W"], words(by_country[c])), x["top_month"],
                     pct(x["top_month_w"], x["W"]), pct(x["top7_w"], x["W"]), pct(x["top7_d"], x["N"]), x["days"], x["first"], x["last"]))
    table("T3", ["Country", "Leading outlet", "Docs", "BODY words", "of country words", "top month", "share (words)",
                 "top 7 days (words)", "top 7 days (docs)", "days", "first", "last"], rows,
          "Leading outlet = largest by BODY words in the country. Shares are of the outlet's own words / documents.")
    dayw, dayd = Counter(), Counter()
    for d in docs:
        dayw[d["date"]] += d["words"]
        dayd[d["date"]] += 1
    table("T4", ["Publication date", "Docs", "BODY words", "share of all words"],
          [(k, n(dayd[k]), n(v), pct(v, W)) for k, v in dayw.most_common(10)],
          f"The ten publication dates with most words, all members. {all_c['days']} distinct dates from {all_c['first']} to "
          f"{all_c['last']}; top 7 dates = {pct(all_c['top7_w'], W)} of words, {pct(all_c['top7_d'], N)} of documents.")
    fw, fd = Counter(), Counter()
    for d in docs:
        fw[d["fetched"]] += d["words"]
        fd[d["fetched"]] += 1
    table("T5", ["Fetch date (UTC)", "Docs", "BODY words", "share of all words"],
          [(k, n(fd[k]), n(fw[k]), pct(fw[k], W)) for k in sorted(fw)],
          "When the members' pages were fetched (`fetch_started_at`). This is collection time, not publication time.")
    lag = q("SELECT count(*) FILTER (WHERE datediff('day', CAST(date AS DATE), CAST(substr(fetch_started_at,1,10) AS DATE))<=1),"
            " count(*) FILTER (WHERE datediff('day', CAST(date AS DATE), CAST(substr(fetch_started_at,1,10) AS DATE))<=7),"
            " median(datediff('day', CAST(date AS DATE), CAST(substr(fetch_started_at,1,10) AS DATE))) FROM documents")[0]
    nums["lag"] = {"le1": lag[0], "le7": lag[1], "median_days": lag[2]}
    prec = q("SELECT pd_precision, count(*), sum(tokens_counted) FROM documents GROUP BY 1 ORDER BY 2 DESC")
    missing = q("SELECT count(*) FILTER (WHERE date IS NULL OR date=''), count(*) FILTER (WHERE date<>pd_date) FROM documents")[0]
    table("T6", ["Date precision (`pd_precision`)", "Docs", "share", "BODY words"],
          [(p, n(c), pct(c, N, 2), n(w)) for p, c, w in prec],
          f"Missing `date`: {missing[0]} of {n(N)}; `date` differs from `pd_date`: {missing[1]}.")
    nums["offsetless_by_outlet"] = Counter(d["outlet"] for d in docs if d["prec"] != "datetime_with_offset").most_common()
    table("T6b", ["Outlet", "Docs without offset (or day only)", "of the outlet's docs"],
          [(o, n(c), pct(c, len(by_outlet[o]))) for o, c in nums["offsetless_by_outlet"]],
          "Where the dates without a UTC offset come from.")
    held = q("SELECT outlet_id, count(*) FROM decisions WHERE state='HELD_PUBLICATION_DATE' GROUP BY 1 ORDER BY 2 DESC")
    nums["date_held_total"] = sum(c for _, c in held)

    # ---------------------------------------------------------------- concentration
    rows, shares = [], []
    for c in sorted(by_country):
        os_ = sorted((o for o in by_outlet if country_of[o] == c), key=lambda o: -words(by_outlet[o]))
        cw = words(by_country[c])
        top = os_[0]
        shares.append(words(by_outlet[top]) / cw)
        hhi = sum((words(by_outlet[o]) / cw) ** 2 for o in os_)
        rows.append((c, len(os_), n(len(by_country[c])), n(cw), pct(cw, W), top, pct(words(by_outlet[top]), cw),
                     pct(len(by_outlet[top]), len(by_country[c])), f"{1 / hhi:.1f}",
                     sum(1 for o in os_ if words(by_outlet[o]) / cw >= 0.05)))
    nums["median_largest_share"] = median(shares)
    table("T7", ["Country", "Outlets", "Docs", "BODY words", "of all words", "largest outlet", "its share (words)",
                 "its share (docs)", "effective number of outlets", "outlets >= 5 %"], rows,
          f"Denominator: the country's words / documents. Effective number = 1 / sum of squared word shares. "
          f"Median over the {len(shares)} countries of the largest outlet's word share: {100 * median(shares):.1f} %.")
    top_all = sorted(by_outlet, key=lambda o: -words(by_outlet[o]))
    nums["n_outlets"], nums["n_countries"] = len(by_outlet), len(by_country)
    nums["top10_outlet_share"] = sum(words(by_outlet[o]) for o in top_all[:10]) / W

    # ---------------------------------------------------------------- reuse
    info = {d["id"]: d for d in docs}
    rel = q("SELECT document_id, relation, target_document_id, text_match, target_in_state, words FROM relations")
    marked = defaultdict(set)
    bigger_later = Counter()
    for did, r, tgt, m, inside, w in rel:
        marked[did].add(r)
        ww = json.loads(w) if isinstance(w, str) else w
        if m == "contained":
            bigger_later["longer" if ww[0] > ww[1] else "not longer"] += 1
    mw = sum(info[i]["words"] for i in marked)
    nums["reuse"] = {"relations": len(rel), "marked_docs": len(marked), "marked_words": mw,
                     "target_not_member": sum(1 for r in rel if not r[4]), "contained_later_longer": dict(bigger_later)}
    kinds = Counter((r[1], r[3]) for r in rel)
    table("T8", ["Relation", "exact", "near_identical", "contained", "total"],
          [(name, *[n(kinds[(k, m)]) for m in ("exact", "near_identical", "contained")],
            n(sum(kinds[(k, m)] for m in ("exact", "near_identical", "contained"))))
           for k, name in (("syndicated_copy_of", "across outlets (`syndicated_copy_of`)"),
                           ("duplicate_of", "within one outlet (`duplicate_of`)"))],
          f"Relations (pairs, later document -> earlier one), members only; {n(len(rel))} in total. A document can have several.")
    grp = {"across only": [], "within only": [], "both": []}
    for i, k in marked.items():
        g = "both" if len(k) == 2 else ("across only" if "syndicated_copy_of" in k else "within only")
        grp[g].append(i)
    table("T9", ["Marked documents", "Docs", "of all docs", "BODY words", "of all words"],
          [(g, n(len(v)), pct(len(v), N, 2), n(sum(info[i]["words"] for i in v)), pct(sum(info[i]["words"] for i in v), W, 2))
           for g, v in list(grp.items()) + [("all marked", list(marked))]],
          "A marked document is the later one of at least one relation (the `text_reuse_copy` of the Studies adapter).")
    per = []
    for o, ds in by_outlet.items():
        m = [d for d in ds if d["id"] in marked]
        if not m:
            continue
        acr = [d for d in m if "syndicated_copy_of" in marked[d["id"]]]
        per.append((o, len(m), words(m) / words(ds), len(m) / len(ds), words(acr) / words(ds),
                    words([d for d in m if "duplicate_of" in marked[d["id"]]]) / words(ds), words(m), len(ds)))
    per.sort(key=lambda r: -r[2])
    table("T10", ["Outlet", "Outlet docs", "Marked docs", "of docs", "marked words", "of outlet words", "across", "within"],
          [(o, n(nd), n(c), pct(c, nd), n(w), pct(ws, 1), pct(ac, 1), pct(wi, 1)) for o, c, ws, ds_, ac, wi, w, nd in per[:15]],
          "The 15 outlets with the largest share of their own words marked. `across` / `within` can overlap (a document with both).")
    nums["outlets_with_marks"] = len(per)
    rows = []
    for c in sorted(by_country):
        m = [d for d in by_country[c] if d["id"] in marked]
        rows.append((c, n(len(m)), pct(len(m), len(by_country[c])), n(words(m)), pct(words(m), words(by_country[c]))))
    table("T11", ["Country", "Marked docs", "of docs", "marked words", "of words"], rows, "Per country.")
    cross = Counter()
    for did, r, tgt, *_ in rel:
        if r == "syndicated_copy_of":
            cross[(info[did]["outlet"], info[tgt]["outlet"])] += 1
    pairs = Counter()
    for (x, y), c in cross.items():
        pairs[tuple(sorted((x, y)))] += c
    total_across = sum(cross.values())
    table("T12", ["Outlet pair", "Relations", "of all across-outlet relations"],
          [(f"{x} / {y}", n(c), pct(c, total_across)) for (x, y), c in pairs.most_common(8)],
          "The outlet pairs with most across-outlet relations (either direction).")

    # ---------------------------------------------------------------- validation
    sample = json.loads((repo / HOLDOUT / "sample.json").read_text(encoding="utf-8"))
    drawn = sample["realised"]["drawn_by_outlet"]
    result = json.loads((repo / HOLDOUT / "qualification_result_2026-11-28.json").read_text(encoding="utf-8"))
    cases = Counter(c["outlet_id"] for c in result["per_case"])
    nums["qualification"] = {"outlets": len(cases), "cases": sum(cases.values()), "cases_per_outlet": sorted(Counter(cases.values()).items()),
                             "drawn_outlets": len(drawn)}
    outside = sorted((o for o in by_outlet if o not in cases), key=lambda o: -words(by_outlet[o]))
    ow = sum(words(by_outlet[o]) for o in outside)
    od = sum(len(by_outlet[o]) for o in outside)
    nums["outside"] = {"outlets": outside, "docs": od, "words": ow}
    table("T13", ["Outlet (no page in the qualification)", "Country", "Docs", "BODY words", "of all words", "of country words"],
          [(o, country_of[o], n(len(by_outlet[o])), n(words(by_outlet[o])), pct(words(by_outlet[o]), W, 2),
            pct(words(by_outlet[o]), words(by_country[country_of[o]]))) for o in outside],
          f"Release outlets without any case among the {sum(cases.values())} qualification pages: {len(outside)} outlets, "
          f"{n(od)} docs, {n(ow)} words = {pct(ow, W, 2)} of {n(W)}.")
    nums["sample_not_in_release"] = sorted(o for o in cases if o not in by_outlet)
    soft = []
    for o in sorted(cases):
        cs = [c for c in result["per_case"] if c["outlet_id"] == o]
        cand = [c["candidate"] for c in cs]
        g = sum(c["gold_body_words"] for c in cand)
        miss = sum(c["missed_body_words"] for c in cand)
        cont = sum(c["contamination_words"] for c in cand)
        inc = sum(c["included_body_words"] for c in cand)
        soft.append((o, g, (g - miss) / g if g else None, inc / (inc + cont) if inc + cont else None))
    low = [r for r in soft if (r[2] is not None and r[2] < 0.9) or (r[3] is not None and r[3] < 0.9)]
    low.sort(key=lambda r: min(x for x in r[2:] if x is not None))
    table("T14", ["Outlet", "reference BODY words (2 pages)", "recall", "precision", "in release", "of all release words"],
          [(o, n(g), "-" if rc is None else f"{100 * rc:.1f} %", "-" if pr is None else f"{100 * pr:.1f} %",
            "yes" if o in by_outlet else "no", pct(words(by_outlet.get(o, [])), W, 2)) for o, g, rc, pr in low],
          "Outlets whose two qualification pages together fall below 90 % recall or precision (pooled words, descriptive, computed "
          "from `per_case` of the result file; precision = included / (included + contamination)). Two pages say little about an outlet.")
    ext = q("SELECT x_extractor, core_ruleset, count(*) FROM documents GROUP BY 1,2")
    nums["versions_in_release"] = ext

    # ---------------------------------------------------------------- per-outlet limits
    led = q("SELECT outlet_id, state, core, hold FROM decisions")
    led_n, states, reasons = Counter(), defaultdict(Counter), defaultdict(Counter)
    for o, s, core, hold in led:
        led_n[o] += 1
        states[o][s] += 1
        if s == "DONE_NOT_CORE":
            if core:
                j = json.loads(core)
                for r in set((j.get("unsure") or []) + (j.get("reasons") or [])):
                    reasons[o][r] += 1
            else:
                reasons[o]["(no CORE record)"] += 1
    allr = Counter()
    for r in reasons.values():
        allr.update(r)
    nums["core_reasons_total"] = allr.most_common()
    table("T15", ["Reason (CORE, not admitted)", "Fetches"], [(k, n(v)) for k, v in allr.most_common()],
          f"`DONE_NOT_CORE` ledger rows by CORE reason (a row can have several). All ledger rows: {n(sum(led_n.values()))}.")

    def loss_rows(reason, limit=8):
        items = sorted(((o, reasons[o][reason]) for o in reasons if reasons[o][reason]), key=lambda x: -x[1])[:limit]
        return [(o, n(v), n(led_n[o]), pct(v, led_n[o]), n(len(by_outlet.get(o, []))), n(words(by_outlet.get(o, []))))
                for o, v in items]

    head = ["Outlet", "Fetches with the reason", "All ledger rows", "share", "Member docs", "Member BODY words"]
    table("T16", head, loss_rows("access_unclear"), "`access_unclear` (page declares itself not free, no wall visible): the 8 largest.")
    table("T17", head, loss_rows("paid_teaser"), "`paid_teaser` (rejected as truncated by a paywall): the 8 largest.")
    table("T18", ["Outlet", "Fetches held for the date", "share of its ledger rows"],
          [(o, n(c), pct(c, led_n[o])) for o, c in held[:8]],
          f"`HELD_PUBLICATION_DATE` (outside the quarter, unknown or contradictory): {n(nums['date_held_total'])} rows; 8 largest.")
    sh = q("SELECT outlet_id, count(*) FROM decisions WHERE state='HELD_SCIENTIFIC' GROUP BY 1")
    nums["scientific_holds"] = sh
    reg = json.loads((repo / "config/outlet_registry.json").read_text(encoding="utf-8"))["outlets"]
    status = {x["outlet_id"]: x["registration_status"] for x in reg}
    nums["registry_release_status"] = Counter(status.get(o, "not_in_registry") for o in by_outlet)

    # ---------------------------------------------------------------- appendix: every outlet
    rows = []
    for o in sorted(by_outlet, key=lambda o: (country_of[o], -words(by_outlet[o]))):
        x = conc(by_outlet[o])
        m = [d for d in by_outlet[o] if d["id"] in marked]
        rows.append((o, n(x["N"]), n(x["W"]), pct(x["W"], words(by_country[country_of[o]])), pct(x["top7_w"], x["W"]),
                     x["first"], pct(words(m), x["W"]), "yes" if o in cases else "**no**",
                     pct(reasons[o]["access_unclear"], led_n[o]), status.get(o, "?")))
    table("A1", ["Outlet", "Docs", "BODY words", "of country", "top 7 days", "first date", "marked words", "in qualification",
                 "access_unclear (of ledger)", "registry"], rows, "All release outlets. Shares as defined in sections 1-5.")

    # ---------------------------------------------------------------- checks of the OD-20 figures
    tt = q("SELECT text_type, sum(tokens_words), count(*), count(DISTINCT document_id) FROM units WHERE text_type IS NOT NULL GROUP BY 1 ORDER BY 2 DESC")
    table("C1", ["Text type", "Words (`tokens_words`)", "Units", "Documents"], [(t, n(w), n(u), n(d)) for t, w, u, d in tt],
          "Recomputed from `units`.")
    u = q("SELECT count(*), count(*) FILTER (WHERE coalesce(tokens_words,0)=0), count(*) FILTER (WHERE text_type IS NULL) FROM units")[0]
    nums["units"] = {"all": u[0], "no_words": u[1], "untyped": u[2]}
    v = q("SELECT count(*), count(DISTINCT editorial_id), count(DISTINCT document_id), sum(tokens_counted) FROM documents")[0]
    nums["versions"] = {"rows": v[0], "articles": v[1], "versions": v[2], "words": v[3]}
    nulls = {}
    for t, cols in (("documents", ["document_id", "editorial_id", "outlet_id", "country_id", "date", "production_mode"]),
                    ("units", ["unit_kind"]), ("tokens", ["lemma", "upos", "morph"])):
        for c in cols:
            nulls[f"{t}.{c}"] = q(f"SELECT count(*) FILTER (WHERE {c} IS NULL) FROM {t}")[0][0]
    nums["nulls"] = nulls
    nums["lemma"] = {f: q(f"SELECT lemma, count(*) FROM tokens WHERE lower(form)='{f}' GROUP BY 1 ORDER BY 2 DESC LIMIT 3")
                     for f in ("ustedes", "vosotros", "vos")}
    nums["lemma_two_words"] = q("SELECT count(*) FROM tokens WHERE upos IN ('VERB','AUX') AND lemma LIKE '% %'")[0][0]
    nums["release_words_types"] = tt

    (scratch / "od20_numbers.json").write_text(json.dumps(nums, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (scratch / "od20_numbers.md").write_text("\n\n".join(f"### {k}\n\n{v}" for k, v in out.items()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
