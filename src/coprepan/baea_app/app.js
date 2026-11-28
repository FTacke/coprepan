// CO.PRE.PAN BAEA client (CPD-0045, CPD-0046): prepared items only; textContent only; every answer stored by the local server.
"use strict";
const $ = (id) => document.getElementById(id);
const S = { data: null, item: null, marks: {} };
const NAMES = { body: "Artikeltext", subheading: "Zwischenüberschrift", title: "Titel", subtitle: "Untertitel", caption: "Bildunterschrift",
  embed: "Einbettung", foreign: "fremd", unsure: "unsicher", foreign_implicit: "nicht markiert (fremd)", yes: "ja", no: "nein" };
const PARTS = { random_control: "Zufallskontrolle", targeted_audit: "Gezielte Prüfung", exclusion_audit: "Ausschluss-Audit", baea: "BAEA-Frage" };
const TEXT_TYPES = new Set(["body", "subheading", "title", "subtitle", "caption"]);

async function api(path, body) {
  const r = await fetch(path, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || r.statusText);
  return d;
}
function el(tag, text, cls) { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; }
function partOf(it) { return it.part || (it.kind === "decision" ? "baea" : it.kind); }
function closed(id) { const st = S.data.state[id]; return !!(st && st.closed); }

async function load() {
  S.data = await api("/api/items");
  const list = $("list");
  list.replaceChildren();
  let group = null;
  for (const it of S.data.items) {
    const part = partOf(it);
    if (part !== group) { list.append(el("div", PARTS[part] || part, "group")); group = part; }
    const st = S.data.state[it.item_id];
    const b = el("button", (st && st.closed ? "✓ " : st ? "… " : "") + it.item_id, S.item && S.item.item_id === it.item_id ? "current" : "");
    b.addEventListener("click", () => open(it.item_id));
    list.append(b);
  }
  const done = S.data.items.filter((i) => closed(i.item_id)).length;
  $("progress").textContent = done + " / " + S.data.items.length + " beantwortet";
  const sel = $("value");
  if (!sel.childElementCount) for (const v of S.data.labels) { const o = el("option", NAMES[v] || v); o.value = v; sel.append(o); }
}

function questionText(it) {
  if (it.kind === "case_check") return "Fallprüfung: Stimmen die Textteile innerhalb der Artikelregion? Und steht außerhalb der Region (grau) kein übersehener Artikeltext?";
  if (it.kind === "exclusion_audit") return "Ausschluss-Audit: Dieses Segment (gelb) wurde konservativ ausgeschlossen. Ist das richtig, oder ist es Text dieses Artikels?";
  return it.question;
}

async function open(id) {
  S.item = await api("/api/item/" + id);
  S.marks = {};
  const it = S.item;
  $("part").textContent = PARTS[partOf(it)] || partOf(it);
  $("part").className = "part " + partOf(it);
  $("meta").textContent = it.case_id + " · " + it.outlet_id + " · " + it.url;
  $("source").href = "/source/" + encodeURIComponent(it.case_id);
  $("question").textContent = questionText(it);
  $("evidence").textContent = it.evidence ? "Evidenz: " + it.evidence : "";
  $("rationale").textContent = it.rationale ? "Begründung des Agenten: " + it.rationale : "";
  const ol = $("passage");
  ol.replaceChildren();
  let previous = false;
  for (const s of it.passage) {
    const inside = !!s.disputed;
    if (it.kind === "case_check" && inside !== previous) ol.append(el("li", inside ? "— Beginn der Artikelregion —" : "— Ende der Artikelregion —", "marker"));
    previous = inside;
    const cls = [inside ? (it.kind === "case_check" ? "region" : "disputed") : "outside"];
    if (s.reference && TEXT_TYPES.has(s.reference)) cls.push("t-" + s.reference);
    const hidden = (s.flags || []).includes("hidden");
    if (hidden) cls.push("hidden");
    const li = el("li", null, cls.join(" "));
    li.append(el("small", "#" + s.i + " [" + (NAMES[s.reference] || s.reference || "–") + "]" + (hidden ? " (verborgen)" : "") + " "),
      document.createTextNode(s.text));
    li.title = "Segment " + s.i + " · " + s.tag + " — Klick markiert es mit dem gewählten Korrektur-Label (erneuter Klick hebt auf)";
    li.addEventListener("click", () => {
      if (S.marks[s.i]) { delete S.marks[s.i]; li.classList.remove("marked"); }
      else { S.marks[s.i] = { i: s.i, sha256: s.sha256, label: $("value").value }; li.classList.add("marked"); }
      const n = Object.keys(S.marks).length;
      $("marks").textContent = n ? n + " Segment(e) markiert → mit „Korrigieren“ speichern" : "";
    });
    ol.append(li);
  }
  $("marks").textContent = "";
  $("outside-row").hidden = it.kind !== "case_check";
  $("outside").checked = false;
  $("confirm").textContent = it.kind === "case_check" ? "Alles richtig" : "Empfehlung bestätigen: " + (NAMES[it.recommendation] || it.recommendation || "–");
  $("alternative").textContent = "Alternative: " + (NAMES[it.alternative] || it.alternative || "–");
  $("alternative").disabled = !it.alternative;
  syncConfirm();
  const st = S.data.state[it.item_id];
  $("answered").textContent = st ? "Bisherige Antwort: " + st.action + (st.value ? " → " + st.value : "")
    + (st.segments && st.segments.length ? " · " + st.segments.length + " Segment(e)" : "") + (st.note ? " · " + st.note : "") : "";
  await load();
  window.scrollTo(0, 0);
}

function syncConfirm() {
  const it = S.item;
  $("confirm").disabled = !!it && it.kind === "case_check" && !$("outside").checked;
}

async function answer(action) {
  const it = S.item;
  if (!it) return;
  const body = { item_id: it.item_id, action, note: $("note").value, segments: Object.values(S.marks), outside_checked: $("outside").checked };
  if (action === "confirm") body.value = it.recommendation || null;
  if (action === "alternative") body.value = it.alternative;
  if (action === "correct") body.value = $("value").value;
  try {
    await api("/api/decision", body);
    $("save").textContent = "gespeichert ✓ " + new Date().toLocaleTimeString();
    $("note").value = "";
    await load();
    const next = S.data.items.find((i) => !closed(i.item_id) && i.item_id !== it.item_id);
    await open(next ? next.item_id : it.item_id);
  } catch (e) { $("save").textContent = "Fehler: " + e.message; }
}

document.addEventListener("DOMContentLoaded", async () => {
  for (const a of ["confirm", "alternative", "correct", "discuss"]) $(a).addEventListener("click", () => answer(a));
  $("outside").addEventListener("change", syncConfirm);
  await load();
  const first = S.data.items.find((i) => !closed(i.item_id)) || S.data.items[0];
  if (first) open(first.item_id);
});
