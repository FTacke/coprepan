# CO.PRE.PAN – Vorschlag für die erste produktive Erhebungswelle 2027 (Entwurf)

> **Ersetzt** durch [Q1_2027_PLAN_2026-12-30.md](Q1_2027_PLAN_2026-12-30.md) (30.12.2026, abends).

Stand 30.12.2026. **Nur ein Vorschlag:** Nichts ist geplant, autorisiert, scharfgestellt oder abgerufen. Die Freigabe liegt beim Operator.

Quellen (Kürzel): **[Reg]** `config/outlet_registry.json`, `candidate_rules.json`, `acquisition_policy.json`; **[Holds]** `config/source_discovery/access_holds_2026-12-27.json`; **[Port]** `PORTFOLIO_AND_QUALIFICATION_PLAN_2026-12-27.2.md`; **[Stock]** `scientific/stock/history/20261230T111937Z.json` (Datenstand 09:20 UTC); **[in8/in9b/in10]** `receipt.json` und `measurement.json` der Wellen; **[RB]** `Q1_2027_WINDOW1_RUNBOOK_2027-01-04.md`. Repository-Stand: Integrationszweig, Commit 60b1071.

## Kurzfassung

- **Start frühestens Mo 04.01.2027, 72 Stunden**, mit 75 bereits registrierten Medien in 20 Ländern (Probelauf der Planableitung vom 30.12., 114 Kanäle, gültig gegen 40 Sperren).
- **Geschätzter Ertrag: 4,4 bis 8,9 Mio. Wörter**, 18.000 bis 30.000 Anfragen. Beantragt: höchstens 40.000, davon höchstens 20.000 je 24 h.
- **Nicaragua bleibt unterversorgt** (hochgerechnet 18 % des Quartalsziels). Dahinter folgt nur Kuba (72 %).
- **Uruguay** hätte rechnerisch genug Volumen, hängt aber praktisch an **einem** Medium (Montevideo Portal).
- Ohne neue Autorisierung gibt es für beide Länder **keine zusätzliche nutzbare Alternative** über die bereits eingeplanten Medien hinaus (Ausnahme: für Nicaragua die laufende Qualifikationswelle 1).

## 1. Uruguay und Nicaragua: tatsächlicher Zustand

Q4-Stand [Stock]: Nicaragua 323.174 Wörter (16,2 %), Uruguay 344.257 (17,2 %) von je 2.000.000. „Ertrag“ = Textkörper-Wörter je abgerufenem, verarbeitetem Dokument.

### Uruguay, registrierte Medien

| Medium | Zustand | Ertrag | Was zur Nutzung nötig ist |
|---|---|---|---|
| Montevideo Portal | registriert, RSS, in in8/in9b; keine Sperre | 398 | nur die Freigabe; **im Plan** |
| El Observador | registriert, Sitemaps, in in8 (100 Seiten mit 200); Q4: 1.087 Seiten, 0 Wörter (Regelfehler) | 0 (alte Regel) | Zusammenführung mit `content-quality/12`, gezielte Neuverarbeitung; **im Plan**. Probelauf CQ12: 91 Dokumente kommen hinzu (CPD-0081), künftiger Ertrag unbekannt |
| El Telégrafo | registriert, Allow-Regel; in10: **29 von 29 Paywall-Text**; davor in Q4 95 von 153 angenommen, 54 als Paywall verworfen | 336 (Q4) | für 2027 faktisch 0, siehe unten |
| Diario Cambio | registriert, Allow-Regel; Seiten ohne Datumsangabe (in9b: 44 von 44 zurückgehalten); robots.txt 403, nach CPD-0027 keine Sperre | 0 | eigene Autorisierung für Datumsnachweis (Feed-Prüfung), danach ggf. Registry-/Regelentscheidung |
| La Diaria | registriert; Registrierungs-/Abo-Schranken | 2,7 | keine neuen Abrufe; höchstens Prüfung des vorhandenen Bestands |
| El País | registriert (RSS, Sitemaps), nie erhoben; RSS-Adresse wegen Bot-Challenge gesperrt; [Port]: „keine Probes“ | keiner | Entscheidung des Hold-Inhabers; nicht nutzbar |
| LARED21/La República | nur „proposed“; Identität und Kanal offen | keiner | Identitätsklärung |

**El Telégrafo:** Nach Abzug der abgelaufenen Monatsarchive (Okt./Nov. 2026) bleibt nur `/archivo/`. Aus diesem Kanal kam weder in in9b noch in in10 ein einziger Artikelabruf [measurement]. Für Januar 2027 wäre ein neuer Archivkanal in der Registry nötig. Die 29 gespeicherten Seiten lassen sich **ohne Abruf** prüfen: echte Schranke oder erneut eine fehlgelesene versteckte Vorlage wie bei El Observador? Das Ergebnis ist offen.

### Uruguay, recherchiert, aber nicht registriert [Port]

Keines davon wurde je abgerufen oder getestet; Ertrag und Zugang sind unbekannt. Jedes braucht Identitätsprüfung, Registrierung, **neue Autorisierung** für die Live-Qualifikation, Allow-Regel, Plan und Erhebungsfreigabe.

- Welle 2 (5): Caras y Caretas, Diario Atlas, Hoy Canelones, Diario Crónicas (Mercedes), La Prensa (Salto).
- Wellen 3 und 4 (6): Correo de Punta del Este, Diario Norte, Diario La Noticia, Subrayado, Telenoche, Búsqueda.
- Ohne belegten Zugangsweg: El Acontecer, El Pueblo. Zurückgestellt: La Mañana.

### Nicaragua

| Medium | Zustand | Ertrag | Nutzbar? |
|---|---|---|---|
| Confidencial | registriert, RSS und Sitemap, produktiv | 796 | **ja, im Plan, derzeit das einzige** |
| Nicaragua Investiga | **429-Hold** auf der ganzen Domain seit 29.12. (in10) | 411 | nein |
| Despacho 505 | 429-Hold seit 13.12. | 485 | nein |
| Artículo 66, La Prensa | Bot-Challenge, ganze Domain gesperrt | keiner | nein |
| El 19 Digital | Bot-Challenge auf der einzigen Kanaladresse | keiner | nein |

**Qualifikationswelle 1 (30./31.12., bereits autorisiert), Ergebnis noch unbekannt:** Divergentes, 100% Noticias, Agenda Propia Nicaragua, Darío Medios Internacional, La Lupa Feminista, La Mesa Redonda, Onda Local, Nicaragua Actual, Radio Vos. Alle neu, nur HTML-Listen, ohne Allow-Regel. Wer besteht und eine Regel erhält, kann mit `--add` in Welle 1. Die Autorisierung gilt nur bis 31.12. Ohne belegten Zugangsweg: Mosaico CSI. Zurückgestellt: Canal 4, TN8, República 18.

## 2. Erste produktive Welle 2027

### Rahmen

| Punkt | Vorschlag |
|---|---|
| Start / Dauer | Mo 04.01.2027, 72 h (bis Do 07.01.), Plan `q1w1-20270104-72h` |
| Medien | 75 = Basis in8 (78) ohne `cr_el_mundo`, `uy_diario_cambio`, `ni_nicaragua_investiga`; zusätzlich die Bestandenen der Qualifikationswelle 1 |
| Budget | 40.000 Anfragen, 20.000 je 24 h; Grenzen je Medium und Domain wie in9b |
| Inhalt | nur Artikel mit Veröffentlichung in 2027-Q1 |

`la diaria`, `es_el_mundo` und `mx_noroeste` bleiben wie bisher wegen des gemessenen Ertrags draußen. Chiapas Paralelo nur, wenn jemand nach der Welle die Eigenleistung je Dokument festhält (CPD-0081).

**La Hora (Guatemala) ist im Plan** (berichtigt am 30.12.): Gesperrt sind nur zwei Sitemap-Adressen, abgefragt wird der Feed. In der Schätzung unten ist das Medium nicht eingerechnet (rund +21.000 Wörter je Tag, Schätzung). Diario Cambio hat keinen Zugangs-Hold; es bleibt wegen des fehlenden Datums draußen.

### Geschätzter Ertrag (Schätzung, keine Messung)

**Methode:** je Medium neu erschienene Seiten in in9b (48 h, ÷ 2 = Tageswert) × Ertrag je Dokument [Stock]; Welle 1 = 3 bis 6 Publikationstage (nur das 72-h-Fenster bis zurück zum 1.1.). Hochrechnung Quartal = Tageswert × 91. El Telégrafo mit 0.

| Land | Medien | Welle 1, Tsd. Wörter | 13 Wochen, % von 2 Mio. | größtes Medium | Q4-Stand |
|---|--:|--:|--:|--:|--:|
| ni | 1 | 12–24 | **18** | 100 % | 16 % |
| cu | 3 | 47–94 | **72** | 74 % | 37 % |
| uy | 3 | 73–146 | 111 | ~100 % | 17 % |
| sv | 3 | 89–178 | 135 | 67 % | 30 % |
| cr | 3 | 109–219 | 166 | 42 % | 23 % |
| bo | 2 | 117–234 | 177 | 80 % | 28 % |
| gt | 4 | 126–251 | 190 | 69 % | 78 % |
| hn | 4 | 129–258 | 195 | 65 % | 75 % |
| pr | 4 | 134–268 | 203 | 54 % | 40 % |
| pe | 6 | 183–366 | 278 | 50 % | 54 % |
| mx | 1 | 214–428 | 325 | 100 % | 41 % |
| pa, ve | 7, 4 | 227–483 | 344–366 | 27–49 % | 65–68 % |
| cl, es | 3, 4 | 286–675 | 434–512 | 59–81 % | 62–73 % |
| ar, ec | 6, 5 | 372–756 | 564–574 | 27–36 % | 80–115 % |
| py, do, co | 3, 4, 4 | 439–972 | 665–737 | 33–51 % | 109–113 % |
| **Summe (ohne La Hora)** | **74** | **4.400–8.900** | rund 135 Mio. Wörter | | 24,7 Mio. (48.382 Dok.) |

**Unsicherheit (groß):** Die Raten stammen aus einem einzigen Zeitraum vor Weihnachten (So–Di); Anfang Januar kann ruhiger sein. Wie weit Listen und Feeds zurückreichen, ist nicht gemessen. Dubletten sind nicht abgezogen. El Observador, `pa_panama_america` und neue Medien aus Welle 1 sind nicht eingerechnet. Größenvergleich: in9b brachte in 48 h +5,86 Mio. Wörter einschließlich Rückstand (Laufbericht 22.12.).

**Nicaragua:** Für das Ziel wären rund 22.000 Wörter je Tag nötig, vorhanden sind etwa 4.000. Ob neun kleine neue Redaktionen die Lücke füllen, ist unbekannt; nach meiner Einschätzung nicht vollständig.

### Anfragen im Vergleich

| Welle | Budget | genutzt | Ergebnis |
|---|--:|--:|---|
| in8 (72 h geplant, nach rund 5,5 h gestoppt) | 60.000 | 3.815 | 2.868 Seiten mit 2xx |
| in9b (48 h) | 40.000 | 19.909 | 14.612 Seiten; +5,86 Mio. Wörter |
| in10 (72 h, 7 Medien) | 3.000 | 942 | +316 Dok., +144.358 Wörter |
| **Welle 1 (Schätzung)** | **40.000** | **18.000–30.000** | 4,4–8,9 Mio. Wörter |

Rechnung: Artikelabrufe 3.770/Tag × 3 bis 6 Tage = 11.000–23.000, dazu Kanal-/robots-Abrufe wie in9b (4.707 je 48 h, also rund 7.000 je 72 h).

### Wissenschaftliche Abdeckungsziele

1. Jedes der 20 Länder liefert angenommene Dokumente; Wörter je Land, Medium und Publikationstag werden gemessen.
2. Wochenziel je Land 154.000 Wörter (2 Mio. ÷ 13); für Nicaragua nicht erreichbar, für Kuba derzeit nicht (rund 110.000).
3. Prüfauslöser (keine Stopps): größtes Medium über 60 %, weniger als 2 effektive Medien, Werktag ohne Dokument. Voraussichtlich betroffen: ni, mx, uy, cl, bo, cu, gt, sv, hn. Breite geht vor Menge.
4. Je Kanal messen, wie viele Tage er zurückreicht; davon hängt der Rhythmus ab.

### Ausschlüsse und Zugangsbeschränkungen

19 gesperrte Domains und 20 gesperrte Einzeladressen [Holds], neu dazu `nicaraguainvestiga.com` (in10). Keine Umgehung, kein Verlagskontakt (CPD-0075); Paywall-, Login- und Challenge-Seiten bleiben draußen. Die Lücke 30.12., 11:44, bis Jahresende ist akzeptiert (CPD-0082).

### Technische Voraussetzungen (Stand 30.12., nach der Zusammenführung)

Erledigt: Zusammenführung nach `main` mit Testlauf und Push; content-quality/12 aktiv; El Observador nachverarbeitet; Qualifikation Welle 1, Schritte a und b.

Offen:

1. Entscheidung, welche der 14 technisch qualifizierten Outlets aus Mexiko und Nicaragua (Qualifikation Welle 1, 30.12.) in den Plan kommen; die Mengen oben enthalten sie nicht.
2. Rechner ab 01.01. an, damit der Bestand 2027-Q1 geschrieben wird (sonst verweigert der Start).
3. Aufgaben für Zustandssicherung, Konservierung und CSD aktiv, Netzfreigabe erreichbar. Die CSD-Sicherung entfernt nichts (CPD-0083; 14/8 ausgesetzt, eine inkrementelle Sicherung wird entworfen).
4. Holds frisch ableiten, Plan schreiben, Freigabeprotokoll einmal schreiben, sauberer Stand auf `origin/main`.

## 3. Weg zur kontinuierlichen, ausgewogenen Erhebung

- **Konflikt im bisherigen Zeitplan:** Der Q1-Planentwurf setzt Qualifikationswelle 2 auf den 04.–08.01. Während einer Erhebung darf `main` sich aber nur unter `docs/` ändern, und der Canary verlangt einen ausgeschalteten Schalter. Beides kann **nicht gleichzeitig** laufen.
- **Vorschlag Wochenrhythmus:** zwei 72-h-Fenster je Woche (Mo–Do, Do/Fr–So/Mo), dazwischen ein fester Block für Abschluss, Registry, Qualifikation und neuen Plan. Welle 2 (inkl. 5× Uruguay) in den Block um den 07./08.01. Ohne Quartalsfreigabe braucht jedes Fenster ein eigenes Protokoll.
- Reichen die Kanäle nach Messung sicher eine Woche zurück, genügt je Kanal ein Fenster pro Woche.
- **Kapazität:** Lückenlos mit allen Medien wären es grob 6.100 Anfragen/Tag, **rund 560.000 im Quartal** (3.770 + 2.350 je Tag × 91) und rund 135 Mio. Wörter, etwa das 5,5-Fache des heutigen Bestands. Ob Verarbeitung, CSD und Sicherung das tragen, ist **nicht geprüft**; der Speicherbedarf ist nicht berechnet.
- **Ausgewogenheit** entsteht durch mehr Redaktionen in den schwachen Ländern, nicht durch längeres Sammeln bei den starken. Reihenfolge: ni, cu, dann Konzentrationsfälle mx, uy, bo, cl.

## 4. Entscheidungen, die nur du treffen kannst

1. **Freigabe Welle 1** (Termin, Medienliste, 40.000/20.000), oder gleich eine Quartalsfreigabe mit Obergrenze (Größenordnung 600.000; Schätzung oben plus Reserve).
2. **Starke Länder:** vollständig weitersammeln oder seltener/als Stichprobe? CPD-0080 sieht keine Obergrenzen vor; es wäre eine Kapazitätsentscheidung.
3. **Qualifikationswellen 2 bis 4 autorisieren** (Uruguay ab Welle 2) und klären, ob vor der Identitätsprüfung registriert werden darf.
4. **El Telégrafo:** nach Offline-Prüfung behalten (mit neuem Archivkanal) oder streichen. Meine Empfehlung: erst prüfen, bis dahin mit 0 rechnen.
5. **Diario Cambio:** Abrufe für den Datumsnachweis erlauben oder liegen lassen.
6. **Nicaragua:** Unterversorgung im Quartal akzeptieren und in Analysen ausweisen (Empfehlung: ja; Holds bleiben).
7. **Chiapas Paralelo:** Wer hält die Eigenleistungs-Urteile fest (Agentenprüfung oder eine Person)?
