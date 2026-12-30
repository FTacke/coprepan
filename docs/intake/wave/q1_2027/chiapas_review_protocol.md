# Prüfprotokoll Eigenleistung: mx_chiapas_paralelo (KI-gestützt)

Entwurf vom 30.12.2026. Es wurde **kein Urteil festgehalten** und keine Datei geändert. Grundlagen: CPD-0064 Punkt 3, CPD-0080 Punkt 8, CPD-0081, CPD-0084; `src/coprepan/own_material.py`, `scripts/record_own_material_verdict.py`.

## 1. Was der Mechanismus verlangt

- Ein Dokument zählt nur mit dem Urteil `own_editorial` für genau dieses Dokument **und diesen BODY** (`body_canonical_sha256`). Ohne Urteil: `UNSURE / own_authorship_unproven`.
- Vokabular im Register: **nur** `own_editorial` und `not_own_editorial`. „Unsicher“ wird **nicht eingetragen** (Dokument bleibt zurückgehalten).
- Herausgeberkennzeichen (Pfad `/opinion/`, Klassen `category-opinion`, `category-invitados`) schließen aus; kein Urteil hebt das auf.
- Eintrag: `outlet_id, fetch_id, document_id, body_canonical_sha256, verdict, reviewed_by, reviewed_at, evidence`. Nur anhängen; es gilt der letzte Eintrag, ein Personenurteil wird von keinem Agentenurteil überstimmt.
- `reviewed_by` muss in `config/validation/reviewers.json` stehen (`human` oder `agent`). **Das Register ist leer**: heute kann niemand urteilen.
- Wirkung erst durch gezielte Neuverarbeitung; Export, CSD und Bestand wenden das Gate bei ihrem nächsten Lauf an.
- Ein laufender Intake wird durch die Urteilsdatei nicht blockiert, **wohl aber durch `reviewers.json` und die Registry**: beides vor dem Scharfstellen erledigen. Vor dem nächsten Start müssen die Urteile committet sein.

## 2. Ausgangslage

- Im Verarbeitungs-Ledger gibt es **keine Zeile** des Mediums (30.12., gelesen): Prüfbar wird erst, was erhoben und verarbeitet ist. Menge je Fenster: unbekannt.
- Sechs gespeicherte Seiten der Qualifikation vom 17.12.: 2 Meinungstexte (durch Kennzeichen ausgeschlossen), 3 Nachrichtentexte (244 bis 3104 Wörter), **1 literarische Erzählung unter `/noticias/2026/12/` ohne jedes Kennzeichen**. Pfad und Ressort beweisen also nichts; eine Byline auch nicht.

## 3. Eingaben je Dokument (Fallpaket)

Nur aus gespeicherten Bytes und Ledger, ohne Netz:

1. `fetch_id`, `document_id`, `body_canonical_sha256`, Adresse, Titel, Veröffentlichungsdatum;
2. vollständiger BODY;
3. Autorzeile/Byline, Kategorieklassen des Beitrags, Vor- und Nachspann des Artikels (Quellen-, Kooperations-, Förderhinweise);
4. Treffer der Dublettenprüfung gegen andere Medien des Korpus (identisch/enthalten, mit Datum und dortiger Quellenangabe) – falls nicht erzeugt: „nicht geprüft“ vermerken.

Die Prüfer sehen nur Fallpaket und dieses Protokoll, weder Repository noch das Urteil des anderen. Fallnummern statt Vorurteile.

## 4. Kriterien

**`own_editorial` – alle drei:**

- **A. Journalistisch:** Nachricht, Reportage, Interview, Chronik oder redaktionelle Analyse.
- **B. Kein Fremdsignal** (Abschnitt unten).
- **C. Mindestens ein positiver Beleg:**
  - P1: die Redaktion spricht selbst („Chiapas Paralelo constató/entrevistó/solicitó …“);
  - P2: erkennbar eigene Recherche (eigene Interviews, Vor-Ort-Beobachtung, eigene Dokumentenauswertung) **zusammen** mit Byline der Redaktion oder einer Person;
  - P3: ein anderes Medium weist den Text als Original von Chiapas Paralelo aus (so bei mx_amapola beobachtet).

Byline oder Nachrichtenressort allein genügen nicht.

**`not_own_editorial` – eines genügt:**

- N1: Übernahmehinweis („texto original de …“, „tomado de“, „publicado originalmente en“);
- N2: Autor ist ein anderes Medium, eine NGO, Behörde oder Organisation;
- N3: Pressemitteilung/Kommuniqué weitgehend im Wortlaut ohne eigene Zutat;
- N4: Literatur, Fiktion, persönlicher Essay, Meinung, Gastbeitrag;
- N5: Agenturtext;
- N6: bezahlter oder Markeninhalt.

**Unsicher (nicht eintragen):** nur Byline, kein Beleg; kurze Meldung ohne erkennbare eigene Zutat; Koproduktion, bei der der Anteil von Chiapas Paralelo nicht genannt ist; Text erkennbar unvollständig. Ist Chiapas Paralelo als Mitautor einer Koproduktion genannt, gilt vorbehaltlich Entscheidung 4 `own_editorial`.

## 5. Antwortformat je Fall

```json
{"case": "C001", "verdict": "own_editorial | not_own_editorial | unsure",
 "codes": ["P2"], "quote": "höchstens 25 Wörter aus dem Fallpaket", "note": "höchstens 20 Wörter"}
```

`evidence` im Register: `"<Codes>; „<Zitat>“; Fall <ID>, Durchgang <A|B|Entscheid>"`.

## 6. Ablauf

1. **Durchgang A** (Agent 1): alle Fälle.
2. **Durchgang B** (Agent 2, blind): zu Beginn **alle** Fälle, mindestens die ersten 30; danach 20 % Zufallsstichprobe **plus** jeder Fall mit A=`own_editorial` und Warnmerkmal (keine Personenbyline, „comunicado/boletín“, Kooperationshinweis, unter 250 Wörter, Dublettentreffer).
3. Abweichung: Entscheid durch dritten Durchgang oder eine Person.
4. **Erst danach** eintragen, nur Endurteile (sonst gilt zufällig das zuletzt Eingetragene):
   `python scripts/record_own_material_verdict.py --ledger <ws>/scientific/processing.jsonl --fetch <fetch_id> --verdict <…> --by "<reviewer_id>" --evidence "<…>"`
5. Neuverarbeitung zuerst mit `--dry-run`:
   `scripts/scientific_processing.py reprocess --runtime … --store … --only <Datei> --core content-quality/12 --expect mx_chiapas_paralelo=article_html/0.4.2 --decision CPD-0081`
6. Fallurteile A/B/Entscheid (ohne Seitentext) als Beleg unter `docs/intake/validation/` ablegen; Bericht mit Zahlen je Urteil und Abweichungen.

## 7. Fehlerauslöser (vorgeschlagene Schwellen, nicht gemessen)

| Auslöser | Folge |
|---|---|
| B oder Entscheid verwirft ≥ 2 A-Annahmen unter den ersten 30, später > 5 % | Eintragen stoppen, Kriterien ändern, Charge neu prüfen |
| „Unsicher“ > 25 % einer Charge | Kriterien oder Fallpaket überarbeiten |
| Ein angenommener Text erweist sich als Übernahme | `not_own_editorial` nachtragen, neu verarbeiten, gleichen Autor/Muster vollständig nachprüfen |
| Geänderter BODY | neuer Fall |
| Neues Seiten-, Byline- oder Kategorienformat | B wieder auf 100 % |
| Register unlesbar (`VerdictError`) | anhalten, nichts umgehen |

Zwei Agenten desselben Modells sind nicht unabhängig: Ergebnis als **KI-Prüfung, nicht als menschliche Validierung** ausweisen. Stichproben durch eine Person sind möglich und gehen dem Agentenurteil vor.

## 8. Entscheidungen der Projektleitung

1. **Prüfer registrieren.** Vorschlag, je ein Eintrag in `reviewers.json`:
   `{"reviewer_id": "agent-own-material-a", "kind": "agent", "registered_by": "<Name>", "registered_at": "<ISO-Zeit>"}` (ebenso `…-b`).
2. Wer entscheidet Abweichungen, und gibt es eine Stichprobe durch eine Person?
3. Rhythmus: nach jedem Erhebungsfenster (so der Q1-Planentwurf) oder gebündelt?
4. Zählt eine Koproduktion mit genannter Mitautorschaft als eigenes Material?
5. Reicht CPD-0081 als `--decision` für die Neuverarbeitung neu beurteilter Dokumente? (Ich lese den Mechanismus so; ausdrücklich steht es dort nur für El Observador.)
6. Soll dieselbe Bedingung für mx_amapola gelten (siehe `SUITABILITY.md`)? Dann wäre vorab zu klären, dass die Herausgeberkennzeichen bisher nur für Chiapas hinterlegt sind.
