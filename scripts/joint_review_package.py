"""The operator's joint expert review (CPD-0052): one local, self-contained HTML page with the CORE check of the reserve reference and
the metadata checks (M2 cases, M1 table entries, M3 pairs) -- each part with its own gate. It holds publisher text: written outside
the repository, opened locally in a browser, no server, no network. The answers are saved by the page as one JSON file.

    python scripts/joint_review_package.py build --core <reserve package> --metadata <metadata package> --out <review dir>
    python scripts/joint_review_package.py split --answers <downloaded answers.json> --out-dir <dir>

``split`` writes the answers per part in the form ``core_requalification.py seal`` and ``metadata_qualification.py seal`` read.
"""

from __future__ import annotations

import argparse
import html as _html
import json
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import agent_reference as AR, gold_review as G  # noqa: E402

PAGE = """<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Joint expert review 2026-12-04</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;display:flex;height:100vh}
#nav{width:260px;overflow:auto;border-right:1px solid #ccc;padding:8px;font-size:13px}
#nav div{cursor:pointer;padding:2px 4px}#nav div.done{color:#080}#nav div.cur{background:#ddf}
#main{flex:1;overflow:auto;padding:12px 18px}
.seg{font-family:ui-monospace,monospace;font-size:12px;white-space:pre-wrap;margin:0;padding:1px 4px}
.seg.hidden{color:#a00}.seg.rt{background:#efe}
.box{border:1px solid #bbb;padding:8px;margin:8px 0;background:#fafafa}
.ans{position:sticky;top:0;background:#ffd;padding:8px;border:1px solid #cc9;z-index:2}
textarea{width:100%;height:40px} pre{white-space:pre-wrap}
</style></head><body><div id="nav"></div><div id="main"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);const A=JSON.parse(localStorage.getItem('jr2026')||'{}');
let cur=0;const items=D.items;
function save(){localStorage.setItem('jr2026',JSON.stringify(A));nav();}
function nav(){const n=document.getElementById('nav');n.innerHTML='<b>'+Object.keys(A).length+' / '+items.length+' answered</b><br><button onclick="dl()">save answers file</button><hr>'+
 items.map((it,i)=>'<div class="'+(A[it.item_id]?'done ':'')+(i==cur?'cur':'')+'" onclick="show('+i+')">'+it.component+' · '+it.part.replace('_',' ')+' · '+(it.case_id||it.pair_id||it.entry)+'</div>').join('');}
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
function choice(it,opts){const a=A[it.item_id]||{};return opts.map(o=>'<label><input type=radio name=c value="'+o+'" '+(a.expert_answer==o?'checked':'')+'> '+o+'</label> ').join('')+
 '<br>note / correction:<textarea id=note>'+esc(a.note||'')+'</textarea><button onclick="ok(\\''+it.item_id+'\\')">save &amp; next</button>';}
function ok(id){const c=document.querySelector('input[name=c]:checked');if(!c){alert('choose an answer');return}
 const it=items.find(x=>x.item_id==id);A[id]={item_id:id,component:it.component,part:it.part,case_id:it.case_id,pair_id:it.pair_id,entry:it.entry,expert_answer:c.value,note:document.getElementById('note').value,at:new Date().toISOString()};save();if(cur<items.length-1)show(cur+1);}
function show(i){cur=i;const it=items[i];let h='<h3>'+it.component+' — '+it.part+' — '+(it.case_id||it.pair_id||it.entry)+'</h3><div class=ans><b>Agent reference:</b> <pre>'+esc(JSON.stringify(it.agent_answer,null,1))+'</pre>';
 if(it.component=='CORE'){h+='Is the page CORE (codebook §3, access rule §4.6)? Confirm the reference or give the correct value.<br>'+choice(it,['confirm','yes','no','unsure'])}
 else if(it.component=='M2'){h+='Do the page\\'s statements support every answer (section, types, genre, AI, agencies)? If not, correct it in the note (which question, what is right).<br>'+choice(it,['confirm','correct'])}
 else if(it.component=='M1'){h+='Is the reviewers\\' verdict on this table entry right?<br>'+choice(it,['confirm','correct'])}
 else {h+='Is the class right? A correction between same text / not the same text is material.<br>'+choice(it,['confirm','exact','near_identical','contained','shared_source_partial','topical_only','unrelated'])}
 h+='</div><div class=box>'+it.evidence_html+'</div>';document.getElementById('main').innerHTML=h;nav();document.getElementById('main').scrollTop=0;}
function dl(){const b=new Blob([JSON.stringify({schema:'joint-review-answers/v1',package:D.package,items:Object.values(A)},null,1)],{type:'application/json'});
 const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='joint_review_answers_2026-12-04.json';a.click();}
show(0);
</script></body></html>"""


def _view_html(case, running=None) -> str:
    rows = []
    for s in case["view"]["segments"]:
        cls = "seg" + (" hidden" if "hidden" in s["flags"] else "") + (" rt" if running and running[0] is not None and running[0] <= s["i"] <= running[1] else "")
        rows.append(f'<p class="{cls}">{s["i"]:>4} {_html.escape(s["tag"])} {_html.escape(",".join(s["flags"]))} | {_html.escape(s["text"])}</p>')
    return "".join(rows)


def build(arguments) -> int:
    core_pkg = G.Package(Path(arguments.core))
    meta_dir = Path(arguments.metadata)
    items = []
    core_items = json.loads((core_pkg.directory / "agent" / "core_expert_items.json").read_text(encoding="utf-8"))
    for it in core_items["items"]:
        case = core_pkg.cases[it["case_id"]]
        ev = AR.stated_evidence(case)
        head = (f"<p><b>{_html.escape(case['outlet_id'])}</b> — <a href='{_html.escape(case['url'])}'>{_html.escape(case['url'])}</a><br>"
                f"stated isAccessibleForFree: {_html.escape(', '.join(ev['is_accessible_for_free']) or 'not stated')}; parts marked not free: "
                f"{_html.escape(', '.join(ev['not_free_parts']) or 'none')}; stated body {ev['article_body_words']} words, "
                f"{ev['words_in_no_segment']} of them in no segment of the view (red: hidden segments)</p>")
        items.append({**it, "component": "CORE", "evidence_html": head + _view_html(case)})
    meta_items = json.loads((meta_dir / "metadata_expert_items.json").read_text(encoding="utf-8"))
    for it in meta_items["items"]:
        if it["component"] == "M2":
            text = (meta_dir / "inputs" / f"{it['case_id']}.md").read_text(encoding="utf-8").split("\n---\n", 1)[-1]
            items.append({**it, "evidence_html": "<pre>" + _html.escape(text) + "</pre>"})
        elif it["component"] == "M3":
            text = (meta_dir / "reuse_inputs" / f"{it['pair_id']}.md").read_text(encoding="utf-8").split("\n---\n", 1)[-1]
            items.append({**it, "evidence_html": "<pre>" + _html.escape(text) + "</pre>"})
        else:
            head = (meta_dir / "table_input.md").read_text(encoding="utf-8").split("---", 1)[-1].split("## entries")[0]
            entry = json.loads((meta_dir / "table_entries.json").read_text(encoding="utf-8"))[it["entry"]]
            items.append({**it, "evidence_html": "<b>entry</b><pre>" + _html.escape(json.dumps(entry, ensure_ascii=False, indent=1))
                          + "</pre><b>table semantics and IPTC topics</b><pre>" + _html.escape(head) + "</pre>"})
    data = {"package": "joint review 2026-12-04 (CPD-0052)", "items": items}
    out = Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    page = PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (out / "review.html").write_text(page, encoding="utf-8", newline="\n")
    counts = {}
    for it in items:
        counts[f"{it['component']}:{it['part']}"] = counts.get(f"{it['component']}:{it['part']}", 0) + 1
    print(json.dumps({"items": len(items), "by_part": counts, "page": str(out / "review.html")}))
    return 0


def split(arguments) -> int:
    answers = json.loads(Path(arguments.answers).read_text(encoding="utf-8"))
    out = Path(arguments.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    core = [a for a in answers["items"] if a["component"] == "CORE"]
    meta = [a for a in answers["items"] if a["component"] != "CORE"]
    (out / "core_expert_answers.json").write_text(json.dumps({"items": core}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (out / "metadata_expert_answers.json").write_text(json.dumps({"items": meta}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"core": len(core), "metadata": len(meta)}))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build")
    p.add_argument("--core", type=Path, required=True)
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("split")
    p.add_argument("--answers", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"build": build, "split": split}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
