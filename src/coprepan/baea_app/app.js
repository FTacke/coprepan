// CO.PRE.PAN BAEA client (CPD-0045): prepared items only; textContent only; every answer stored by the local server.
"use strict";
const $ = (id) => document.getElementById(id);
const S = { data: null, item: null, marks: {} };
const NAMES = { body: "Artikeltext", subheading: "Zwischenüberschrift", title: "Titel", subtitle: "Untertitel", caption: "Bildunterschrift",
  embed: "Einbettung", foreign: "fremd", unsure: "unsicher", foreign_implicit: "nicht markiert (fremd)" };

async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || r.statusText);
  return d;
}
function el(tag, text, cls) { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; }

async function load() {
  S.data = await api("/api/items");
  const list = $("list");
  list.replaceChildren();
  for (const it of S.data.items) {
    const b = el("button", (S.data.state[it.item_id] && S.data.state[it.item_id].closed ? "✓ " : "") + it.item_id + " (" + (it.kind === "case_check" ? "Fallprüfung" : "Frage") + ")");
    b.addEventListener("click", () => open(it.item_id));
    list.append(b);
  }
  const done = S.data.items.filter((i) => S.data.state[i.item_id] && S.data.state[i.item_id].closed).length;
  $("progress").textContent = done + " / " + S.data.items.length + " beantwortet";
  const sel = $("value");
  if (!sel.childElementCount) for (const v of S.data.labels) { const o = el("option", NAMES[v] || v); o.value = v; sel.append(o); }
}

async function open(id) {
  S.item = await api("/api/item/" + id);
  S.marks = {};
  const it = S.item;
  $("meta").textContent = it.case_id + " · " + it.outlet_id + " · " + it.url;
  $("question").textContent = it.kind === "case_check" ? "Stimmt die Zuordnung der Textteile? Falsche Segmente anklicken und richtiges Label wählen." : it.question;
  $("evidence").textContent = it.evidence ? "Evidenz: " + it.evidence : "";
  $("rationale").textContent = it.rationale ? "Begründung des Agenten: " + it.rationale : "";
  const ol = $("passage");
  ol.replaceChildren();
  for (const s of it.passage) {
    const li = el("li", null, s.disputed ? "disputed" : "");
    li.append(el("small", "[" + (NAMES[s.reference] || s.reference || "–") + "] "), document.createTextNode(s.text));
    li.title = s.tag;
    li.addEventListener("click", () => { S.marks[s.i] = { i: s.i, sha256: s.sha256, label: $("value").value }; li.style.outline = "2px solid red"; });
    ol.append(li);
  }
  $("confirm").textContent = it.kind === "case_check" ? "Alles richtig" : "Empfehlung bestätigen: " + (it.recommendation || "–");
  $("alternative").textContent = "Alternative: " + (it.alternative || "–");
  $("alternative").disabled = !it.alternative;
  const st = S.data.state[it.item_id];
  $("answered").textContent = st ? "Beantwortet: " + st.action + (st.value ? " → " + st.value : "") + (st.note ? " · " + st.note : "") : "";
}

async function answer(action) {
  const it = S.item;
  if (!it) return;
  const body = { item_id: it.item_id, action, note: $("note").value, segments: Object.values(S.marks) };
  if (action === "confirm") body.value = it.recommendation || null;
  if (action === "alternative") body.value = it.alternative;
  if (action === "correct") body.value = $("value").value;
  try { await api("/api/decision", body); $("save").textContent = "gespeichert ✓"; await load(); await open(it.item_id); }
  catch (e) { $("save").textContent = "Fehler: " + e.message; }
}

document.addEventListener("DOMContentLoaded", async () => {
  for (const a of ["confirm", "alternative", "correct", "discuss"]) $(a).addEventListener("click", () => answer(a));
  await load();
  if (S.data.items.length) open(S.data.items[0].item_id);
});
