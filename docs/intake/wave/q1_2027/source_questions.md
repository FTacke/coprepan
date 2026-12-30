# Offene Quellenfragen: Befunde aus gespeicherter Evidenz (Stand 30.12.2026)

> **Berichtigung (Session D):** Für CiberCuba ist keine Sonderstratum-Frage mehr offen (CPD-0080 lässt Exilmedien regulär zu).

Grundlage: gespeicherte Packs, `scientific/processing.jsonl`, Stock `history/20261230T181931Z.json`, Repo-Dokumente. Keine Netzzugriffe, nichts im Repository oder Workspace geändert. Gelistete Holdout-Läufe und offene Reservierungen ausgelassen; Intake-Läufe nach `protected_from` wurden auftragsgemäß gelesen. Hilfsskripte liegen im selben Ordner (`lib.py`, `t*.py`).

## 1. uy_el_telegrafo

**Befund: echte, serverseitige Paywall. Kein Extraktions- oder Regelfehler.**

Belege (153 Artikelseiten):
- Block `div.lrs-form-container` („Ingresa o suscríbete para leer la noticia completa …“): auf 54 Seiten, auf 99 nicht. Kein verstecktes Template (`lrs-subscription-box` steht auf allen Seiten, ist etwas anderes).
- Der Server kürzt den Text: ein Artikel endet mitten im Satz und im offenen `<p>` („*Trauma de cráneo por “, danach direkt der Block; `dr-ricardo-diez-maltrato-a-personas-mayores-mpm`). Ein zweiter endet mit offenem Zitat (nur Indiz). Viele andere gesperrte Seiten wirken vollständig; belegbar ist das nicht.
- Verteilung: in8 8 akzeptiert/7 Wand, in9b 87/18 (dazu 4 Ablehnungen ohne Wand), in10 0/29.
- **Die Sperre hängt am Alter:** gesperrte Seiten waren beim Abruf 0–14 h alt (Median 2 h). Alle Seiten ab 39 h waren frei, darunter 84 ab etwa 500 h (Okt./Nov.). Frei trotz 0–1 h: nur 3 Seiten (22.12.). Zwischen 14 und 39 h gibt es keine Beobachtung. Dass ein bestimmter gesperrter Artikel später frei wird, ist **nicht belegt** (keine URL zweimal abgerufen).

**Lösung**
- Aus dem Bestand rückgewinnbar: **0 Dokumente**. Regel und Extraktor unverändert lassen; nichts hinter der Wand holen.
- Vorschlag: Artikel erst abrufen, wenn sie seit mindestens 48 h gelistet oder publiziert sind (Abholverzögerung je Quelle). Danach den Wandanteil in der ersten Welle messen.
- Optional: die 54 gesperrten Adressen später einmal neu abrufen (54 Requests, robots `Crawl-delay: 10`).

**Archivkanal 2027**
- `/archivo/` ist laufend (am 30.12. 29 Dezember-Links) und verfällt nicht.
- Für Backfill/Paginierung `https://www.eltelegrafo.com/2027/01/`, `/2027/02/`, `/2027/03/` (je mit `page/2/`, `page/3/`) registrieren; die Monatskanäle 2026/10 und 2026/11 nach Q4 deaktivieren.
- Die Seiten werben `https://www.eltelegrafo.com/feed/` an (noch nie abgerufen) als Kandidat für einen RSS-Kanal.
- Der registrierte Kanal `sitemap_index.xml` antwortete am 17.12. mit **404**, obwohl robots.txt ihn nennt: deaktivieren oder neu prüfen.

**Autorisierung:** Betreiberentscheidung zur Verzögerung (Abwarten der freien Verfügbarkeit, keine Umgehung); Registry-Änderung; ggf. Request-Kontingent.
**Gewinn:** geschätzt fast alle neuen Artikel statt 0 von 29 (in10); Menge pro Woche unbekannt. Akzeptierte/freie Seiten: Median 462 Wörter.

## 2. uy_diario_cambio

**Befund: Datumsevidenz ist vorhanden, und zwar je Eintrag in den gespeicherten Listenseiten.** Das beantwortet den offenen Schritt 1 des Plans vom 19.12.

Belege:
- `<div class="article-teaser-date">21 de Diciembre, 2026</div>` in jedem `article.article-teaser`. 266 Listenabrufe, 304 Adressen, **0 widersprüchliche Daten** je Adresse.
- Von 48 zurückgehaltenen Artikeln haben 29 ein Teaser-Datum (18., 20., 21.12.); davon sind **28 CORE ACCEPT**, 1 REJECT. 19 (v. a. Sport) stehen in keiner der gespeicherten Listen.
- Artikelseite: kein JSON-LD, Meta oder `<time>`. „Viernes 18 de Diciembre … vistas“ ist ein Tageswidget (46/48 gleich dem Abruftag), nicht verwendbar. Bildpfade `/files/2026-12/` geben nur den Monat.
- Listenseiten werben Feeds an: `/taxonomy/term/17/feed`, `/21/feed`, `/22/feed` (dazu `/index.php/taxonomy/term/23/feed`); nie abgerufen.

**Lösung**
1. Offline: neue Datumsbasis „Listen-Teaser, verlagsspezifisch“ für exakt diese Adresse (CPD nötig; `publication_date.py` und der Kontext-Join schließen HTML-Listen heute bewusst aus). Ergibt **28 Dokumente** ohne neuen Abruf (Wortzahl unbekannt).
2. Für neue Artikel alternativ ohne neue Regel: je 1 Request auf die Feeds 17, 21, 22 (3 Requests), bei brauchbarem `pubDate` als RSS-Kanäle registrieren. Für die alten 28 hilft das vermutlich nicht.

robots.txt antwortet 403 (laut QA-Reparatur „nicht verfügbar“, nichts gehalten).
**Autorisierung:** 1) Entscheidung und Code; 2) 3 Requests plus Registry-Änderung.
**Gewinn:** 28 Dokumente für Q4 (Uruguay, Salto); künftig die datierbaren Sektionsartikel.

## 3. ni_agenda_propia_nicaragua

**Befund: Datum vorhanden, wird nur nicht gelesen.**
- Artikelkopf `div.bs-blog-meta > span.bs-blog-date` („diciembre 28, 2026“): 4 von 4 Beiträgen (28., 26., 18., 17.12.). Die 5. Stichprobe ist eine WordPress-*Seite* ohne Datum, kein Beitrag.
- Auf derselben Seite stehen weitere `bs-blog-date` (Widget): nur der Kopf darf zählen.
- Angeworben: `/category/noticias/feed/`. Listenseiten 1–3 reichen bis Anfang November zurück.

**Lösung:** bevorzugt 1 Request auf den Kategorie-Feed und als RSS-Kanal registrieren (bestehende Regel akzeptiert Feed-Datum). Alternativ verlagsgebundene Kopfdatum-Regel (Entscheidung), offline 4 Dokumente.
**Autorisierung:** 1 Request plus Registry, oder CPD. **Gewinn:** Nicaragua; Rate unbekannt (grob wenige Beiträge pro Woche).

## 4. ni_radio_vos

**Befund: in den gespeicherten Seiten ist kein aktueller Nachrichtenkanal sichtbar.**
- Startseite und `/page/2/`, `/page/3/` zeigen dieselben 5 Meldungen (IDs 13026–18159); die neueste ist vom 18.10.2024. Die „Paginierung“ erschließt nichts.
- „30 diciembre 2026“ ist das Tagesdatum im Seitenkopf. Audio-Links ohne Datum; Verweis auf `radiovos.org/audio/` (Aktualität unbekannt).
- Nie abgerufen: `/feed/` (angeworben), `/sitemap.xml` (robots).

**Lösung:** 2 Requests (`https://laradiovos.com/feed/`, `https://laradiovos.com/sitemap.xml`). Nichts Neues → nicht in Q1 einplanen.
**Autorisierung:** 2 Requests. **Gewinn:** unbekannt.

## 5. ni_nicaragua_actual

**Befund: die 500-Antworten enthalten vollständige WordPress-Artikelseiten; sie werden nicht zugelassen.**
- 5 von 5: richtiger Titel, `single-post`, `article:published_time` (z. B. 2026-12-29T15:04:38-06:00), rund 600–1 100 Wörter Seitentext inklusive Navigation.
- Start- und Listenseiten antworten 200; robots.txt 404; kein Feed angeworben.
- Ursache des Status unbekannt. Kein Hinweis auf eine Zugangssperre.

**Lösung:** im Januar 2 Artikel-Requests (davon eine neue Adresse). 200 → Qualifikation normal. Weiter 500 → zurückgestellt lassen; eine Zulassung von 500-Antworten wäre eine eigene Entscheidung (hier nicht empfohlen).
**Autorisierung:** 2 Requests. **Gewinn:** bei 200 eine aktive Nicaragua-Quelle.

## 6. mx_amapola

**Befund: die ganze Website steht, nicht nur eine Sektion.**
- Die Startseite ist der Gesamtblog („Página 2 de 522“); jüngster Beitrag 06.11.2026 (Änderungen bis 10.11.). Keine Uploads aus 2026/12.
- Abruf am 30.12. („29 de diciembre“ im Kopf ist nur das Tagesdatum). Ob der Verlag anderswo publiziert: unbekannt.

**Lösung:** in Q1 nur seltene Kontrolle (`/feed/`, 1 Request, z. B. monatlich); keine Wörter einplanen.
**Autorisierung:** im Quartalskontingent. **Gewinn:** 0 erwartet.

## 7. uy_ladiaria (nur Bestand, keine Requests)

**Befund: kein Erfassungsproblem, sondern eine Zulassungsentscheidung.**
- 1 352 verarbeitet: 3 annotiert, 1 332 UNSURE `access_unclear`, 16 zu kurz, 1 kein Fließtext. Laut Yield-Dokument 19.12. rund 1,33 Mio. Wörter in UNSURE (Leerraum-Zählung).
- Der Verlag deklariert `isAccessibleForFree: False`.
- Neu gemessen: alle **1 422** gespeicherten Artikelseiten tragen `signupwallEnabled: false` und `window.LDArticle.paywall: false` (Kommentar im Code: „true when the signupwall blocked this article“). Der Volltext wurde dem anonymen Abruf ohne Wand geliefert.
- Eine Registrierungswand existiert technisch (credit-basiert); was ein wiederkehrender Browser sieht, ist unbekannt.

**Lösung:** Betreiberentscheidung zu §4.6: „als nicht frei deklariert, aber anonym vollständig und ohne Wand geliefert“. Bei Ja: verlagsgebundene Regel, die beide Flags verlangt, qualifizieren und offline nachverarbeiten. Keine Wand umgehen, keine neuen Requests.
**Autorisierung:** wissenschaftlich-rechtliche Entscheidung. **Gewinn:** bis etwa 1,3 Mio. Wörter. Zum Vergleich Uruguay gesamt: 383 771 (19 % des Ziels). Damit der größte Hebel; die Verteilung über Monate und Konzentration auf eine Quelle sind mitzuentscheiden.

## 8. Kuba (919 Dokumente, 37 % des Ziels; praktisch nur 14ymedio, Havana Times, Trabajadores)

| Quelle | Befund und Beleg | Nächster Schritt | Autorisierung / Gewinn |
|---|---|---|---|
| cu_trabajadores | Funktioniert (rund 760 Wörter je Dokument). Feed hat nur 10 Einträge, meist 1–2 Tage Reichweite; bisher nur in Wellen gelesen. `http://…/feed/` antwortet oft 301 auf https | https-URL registrieren; Feed mindestens alle 12 h lesen | Registry und Quartalsrhythmus / deutlich mehr Dokumente, Menge unbekannt |
| cu_juventud_rebelde | Kanal veraltet: Sitemaps enden 06.12.2021, gesehene Artikel 2007–2012. Artikelseiten verlinken `https://www.juventudrebelde.cu/rss` | 1 Request auf `/rss` (ggf. ein Feed daraus), dann Registry und Qualifikation | 1–2 Requests / mögliche vierte aktive Quelle, unbekannt |
| cu_cibercuba | Sitemap liefert Altbestand (2007). Tagesarchiv `/archivo/2026/MM/TT/` wurde erfolgreich gelesen | Tagesarchiv als Kanal statt Sitemap; Sonderstratum-Frage (Exil, Aggregation) zuerst entscheiden | Entscheidung plus Requests / unbekannt, potenziell groß |
| cu_cubanet | robots.txt 403, Origin gehalten (Bot-Challenge) | nichts anfragen | – |
| cu_diario_de_cuba | `/cuba` und Sitemap 403 (Cloudflare), gehalten | nichts anfragen | – |
| cu_5_de_septiembre, cu_periodico26 | robots.txt liefert Weiterleitung und HTML; `on_parse_error = defer` | nur Betreiberentscheidung zur Politik | Entscheidung / unbekannt |

## Request-Bedarf gesamt (nur nach Autorisierung)

Diario Cambio 3, Agenda Propia 1, Radio Vos 2, Nicaragua Actual 2, Juventud Rebelde 1–2: **9–10 Requests** (ohne robots.txt-Lesungen). Optional El Telégrafo 54 (frühestens 48 h nach Publikation).

## Empfohlene Entscheidungen, nach Gewinn

1. la diaria: §4.6 entscheiden.
2. El Telégrafo: 48-h-Verzögerung und 2027-Kanäle.
3. Diario Cambio: Teaser-Datum zulassen (28 Dokumente) und Feeds prüfen.
4. Trabajadores: Feed-Rhythmus.
5. Kontingent von 9–10 Requests freigeben.
