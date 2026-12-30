# CO.PRE.PAN 2027-Q1: Erhebungsrhythmus und Abdeckung (quantitative Grundlage)

> **Berichtigung (Session D):** CiberCuba ist registriert und im Fensterplan; die Schätzung hier (89 Medien) enthält es nicht, ebenso wenig Claridad und Chiapas Paralelo. Die Quartalsfreigabe ist inzwischen als Code gebaut (CPD-0090).

Stand 30.12.2026, offline aus vorhandenen Dateien. Nichts geplant, autorisiert oder abgerufen.
**G** = gemessen, **A** = abgeleitet aus Messungen, **S** = Schätzung/Annahme. Einzelwerte: `outlet_measures.csv`, `channel_measures.csv`.

## 1. Empfehlung in Kürze

- **Zwei 72-h-Fenster je Woche** (längstes erprobtes Format: in9b, in10): **A** Mo 08:00 → Do 08:00, **B** Do 20:00 → So 20:00. Lücken 2 × 12 h.
- Alle Medien in jedem Fenster. **Seltener wird nicht besucht, sondern seltener abgefragt** (Abfrageintervall je Kanal nach Rückreichweite).
- Obergrenzen: **40.000 je Fenster, 20.000 je 24 h, 750.000 je Quartal**.
- Vor dem 04.01. zu klären: (a) Drosselung ab 2 Mio. Wörtern je Land, (b) Platz auf `C:`, (c) Tagesgrenze 400 Artikel je Medium.

### Kalender

| Woche | Fenster A | Block | Fenster B |
|---|---|---|---|
| 1 | Mo 04.01.–Do 07.01. | **Do 07.01. Welle 2** (24 h) | Fr 08.01. 08:00 → So 10.01. 20:00 |
| 2 | Mo 11.01.–Do 14.01. | **Do 14.01. Welle 3** (24 h) | Fr 15.01. 08:00 → So 17.01. 20:00 |
| 3 | Mo 18.01.–Do 21.01. | **Do 21.01. Welle 4** (24 h) | Fr 22.01. 08:00 → So 24.01. 20:00 |
| 4–11 | Mo 08:00 → Do 08:00 | 12 h (Wartung, Portfolioprüfung Anfang Febr./März) | Do 20:00 → So 20:00 |
| 12 | Mo 22.03.–Do 25.03. | 12 h | Do 25.03. 20:00 → So 28.03. 20:00 (Ostern) |
| 13 | **Mo 29.03. 08:00 → Do 01.04. 08:00** | Quartalsabschluss | – |

- Ein Qualifikationsschritt dauert 2–4 h, eine Welle hat zwei (a, b) plus Regeln, Merge, Tests: in 12 h nicht sicher, daher in Woche 1–3 ein 24-h-Block. Kosten (A): die 30 Medien mit Rückreichweite < 1 Tag verlieren an diesen drei Tagen einen Teil eines Tages.
- Neue Medien aus einer Welle kommen ab dem nächsten Plan hinein.
- **Personen/Termine:** Jeder Fensterstart braucht eine Agentensitzung am laufenden Rechner; die Quartalsfreigabe muss vorher vorliegen. 01.01. (Fr): nichts starten, aber Rechner an (Bestand 2027-Q1 muss entstehen, sonst verweigert der Start). 06.01. (Mi, teils Feiertag): kein Handgriff nötig. **29.03. ist Ostermontag:** jemand muss starten, sonst vorab ein längeres Fenster ab 25.03. freigeben (> 72 h ist unerprobt). 22.–28.03. Karwoche, 08./09.02. Karneval: weniger Publikationen (S).
- **Quartalsende:** Ab Ortsmitternacht 31.03. holt der Controller nichts mehr aus Q1. Was nach der letzten Abfrage des 31.03. erscheint, geht verloren; deshalb läuft das letzte Fenster bis 01.04. früh.
- **Start erst 04.01.:** Vom 1.–3.1. sind rund 9.000 Artikel zu erwarten, davon **rund 5.600 am 4.1. nicht mehr gelistet** (S; ≈ 1,5 % der Quartalsseiten). Ein Start am Sa 02.01. vermiede den größten Teil, braucht aber eine Person am Wochenende.

## 2. Rückreichweite

Maß: Einträge je Antwort ÷ neue URLs je Tag (Umschlag, A; in7, in8, in9b, in10), beim vollständigsten Kanal des Mediums. Das Alter der Einträge (p90, G) steht je Kanal in der CSV; Feeds mit angehefteten Altartikeln verfälschen es (z. B. `do_hoy`, `cu_14ymedio`), darum zählt der Umschlag. Tagesmittel: in Spitzenstunden ist die Reichweite kürzer.

| Reichweite | Medien | Welche |
|---|--:|---|
| < 12 h | 13 | ar_el_tribuno, ar_perfil, ar_rio_negro, bo_el_deber, cl_cooperativa, co_diario_del_huila, ec_el_mercurio, es_abc, gt_lahora, hn_hondudiario, mx_el_universal, ve_correo_del_caroni, ve_ultimas_noticias |
| 12–24 h | 17 | cl_la_discusion, cl_la_tercera, co_el_espectador, co_semana, do_el_nacional, do_hoy, ec_el_universo, ec_la_republica_ec, es_la_vanguardia, pa_critica, pa_diaadia, pe_diario_uno, pe_diariocorreo, py_la_nacion, sv_diario_co_latino, uy_montevideo_portal, mx_nvi_noticias |
| 1–2 Tage | 22 | u. a. ar_la_nacion, cr_crhoy, es_eldiario_es, hn_el_heraldo, py_abc_color, py_ultima_hora, mx_aristegui_noticias, mx_diario_de_yucatan |
| 2–4 Tage | 14 | u. a. ar_clarin, ar_infobae, do_diario_libre, gt_prensa_libre, uy_el_observador |
| ≥ 4 Tage | 16 | u. a. ni_confidencial, cu_14ymedio, bo_lostiempos, gt_elsiglo, mx_am, ni_divergentes, ni_la_lupa_feminista, ni_onda_local |
| **unbekannt** | 7 | pa_panama_america, mx_el_imparcial, mx_pulso, mx_vanguardia, mx_zeta, ni_100_noticias, ni_dario_medios |

Die 12-h-Lücken sind nur für die erste Zeile kritisch: dort geht je Lücke ein Teil verloren. Abhilfe brächten nur kürzere Lücken, nicht zusätzliche Fenster.

### Die 14 neuen Medien (eine Listenseite, zwei Lesungen am 30.12. im Abstand von 2 h: **kein Umschlag messbar**)

| Medium | Artikel-URLs je Lesung(en) | Beleg für Reichweite | Artikel/Tag (S: niedrig/mittel/hoch) | Wörter/Seite (A: Zeichen ÷ 6,2; n = 5) |
|---|--:|---|---|--:|
| mx_am | 63 | URL-Daten 24.–30.12.: ≥ 5 Tage (G) | 7/12/19 | 720 |
| mx_amapola | 48 | URL-Daten bis 06.11., nichts Neueres: ≥ 30 Tage, evtl. ruhend | 0/0,4/0,8 | 1.130 |
| mx_aristegui | 70 | 35 vom 29./30.12.: ≈ 1 Tag | 10/20/30 | 620 |
| mx_diario_de_yucatan | 32 | 31 vom 28.–30.12.: ≈ 1,5 Tage | 12/18/30 | 370 |
| mx_el_imparcial | 7 datiert | unbekannt | 5/15/30 | 750 |
| mx_nvi | 44 | 39 vom 30.12.: < 1 Tag | 30/40/50 | 380 |
| mx_pulso | 58 | unbekannt | 10/30/60 | 630 |
| mx_vanguardia | 41 | unbekannt | 10/30/60 | 630 |
| mx_zeta | 75 | unbekannt (URL nur Monat) | 3/8/15 | 980 |
| ni_100_noticias | 25 | unbekannt | 5/12/20 | 710 |
| ni_dario_medios | 15 | Stichprobe Aug.–Dez.: sehr selten | 0,05/0,2/0,5 | 870 |
| ni_divergentes | 36 | Stichprobe 23.–28.12. (≥ 5 Tage) | 0,5/1/2 | 900 |
| ni_la_lupa_feminista | 37 | URL-Daten 28.10.–28.12. | 0,15/0,3/0,5 | 1.140 |
| ni_onda_local | 20 | Stichprobe 19.–29.12. (≥ 10 Tage) | 0,3/0,6/1,5 | 680 |

## 3. Publikationsfrequenz, Ertrag, Annahme

- Werktag/Wochenende (G: URL mit Publikationsdatum, 17./18./21. und 19./20.12.; sonst neue URLs in in9b): je Medium in der CSV. Vorweihnachtswoche; Januar ist vermutlich ruhiger (Faktor 0,9 mittel, S).
- Ertrag je verarbeiteter Seite und Annahmeanteil (G, Bestand Q4, Stand 30.12. 18:19 UTC): je Medium in der CSV. Gesamt: 48.933 angenommen, 8.289 abgelehnt, 8.888 unsicher (74 % angenommen).
- Sehr niedrig trotz viel Volumen (G): ar_la_nacion 13 %, es_el_correo 7 %, es_abc 17 %, ar_perfil 19 %, uy_el_observador 8 % (alte gespeicherte Seiten; künftiger Ertrag unbekannt). `uy_el_telegrafo` mittel mit 0 (Paywall).
- Registriert mit Bestand, aber nicht in der Plan-Basis (u. a. `bo_opinion`, Domain gesperrt; `ni_despacho_505`, gesperrt): kein Ersatz.

## 4. Kapazität (gemessen)

| Größe | Wert | Quelle |
|---|---|---|
| Anfragen je Stunde | 791 (in8), 640 (in9b): **jeweils vom Takt begrenzt, keine Leistungsgrenze** | Zyklen im State |
| Anfragen je 24 h, Höchstwert | 11.668 (in9b); 7.700 (in7) | receipt |
| Verbrauch je Welle | in8 3.815 (abgebrochen), in9b 19.909/40.000, in10 942/3.000 | receipt |
| Wissenschaftliche Verarbeitung | 0,89 s/Dok. (66.113 Dok.), seit 20.12. 1,03 s; höchstens 2.000/h, 13.186/Tag | ticks.jsonl |
| Bedarf Q1 (S) | rund 4.100 Seiten/Tag ≈ 1–1,5 h Rechenzeit/Tag: unkritisch | Modell |
| Abschluss nach Fenster | in10 19 min (mit closing-check), in9b rund 6 h (alte Vollprüfung). Für ein Fenster mit ~23.000 Anfragen **ungemessen** | receipt, log |

Grenze je Medium in den bisherigen Plänen: 400 Artikelabrufe/24 h, 60/h. `ar_la_nacion` (~470/Tag), `py_abc_color` (~380) und `ar_clarin` (~380) stoßen daran. Anheben geht nur durch Editieren der Plandatei (`derive_intake_plan.py` behält die Basiswerte).

## 5. Wiederholungsabrufe und Abfrageintervalle

in9b (48 h), Abfragen ohne einen einzigen neuen Kandidaten (G; ohne erste Abfrage):

| Kanalklasse | Abfragen | ohne Neues | Anteil | Dokumentabrufe ohne Neues |
|---|--:|--:|--:|--:|
| Feed (59) | 2.106 | 823 | 39 % | 823 |
| Sitemap (30) | 1.017 | 380 | 37 % | 380 |
| Liste (12) | 215 | 116 | 54 % | 267 von 524 |
| Sitemap-Index (11) | 76 | 14 | 18 % | 41 von 269 |
| große Sitemap, Archiv (6) | 33 | 5 | 15 % | 5 |

Zusammen rund 1.500 von 3.960 Kanaldokumenten (38 %), 8 % aller Anfragen. in10 (ruhige Tage): 50 %. Artikelseiten werden nicht erneut geholt (ein Fehlschlag einmal).

**Vorgeschlagene Intervalle** (≈ Reichweite ÷ 4 oder kürzer): < 12 h Reichweite → 1 h; 12–24 h → 2 h; 1–2 Tage → 4 h; 2–4 Tage → 8 h; ≥ 4 Tage → 12 h; Sitemap-Index/Archiv → 12 h; unbekannt → 2 h.
Wirkung (A): Kanaldokumente nominell 3.020 → 1.390 je Tag, real etwa 2.040 (gemessen in9b) → 1.100–1.390. Ersparnis **650–950 Anfragen/Tag, rund 60.000–85.000 je Quartal**, und weniger Wachstum von `discovery/events.jsonl`.

**Was der Controller heute kann:**
- Intervall je Kanal (`poll_seconds` im Plan) wird befolgt und von `validate_plan` nicht eingeschränkt. `derive_intake_plan.py` hat dafür **keine Option** → kleine Skriptergänzung (Code) oder Plandatei vor dem Commit editieren.
- Automatisch: ×2 nach zwei leeren Abfragen; ×2 für Länder im Überschuss. Selbst beide zusammen (×4) bleiben die Intervalle oben unter der Reichweite (bei < 12 h knapp: 4 h).
- Nicht vorhanden: Intervall automatisch nach Reichweite; Gedächtnis über Fenster hinweg (jedes Fenster fragt anfangs alles ab).

## 6. Obergrenzen und Herleitung

Je Tag, mittlerer Fall (A/S): Artikel 4.570 × 1,08 (Weiterleitungen, Datumsklärung, Wiederholung) ≈ 4.900; Kanaldokumente ≤ 1.400; robots u. a. ≈ 390 (in9b). **Zusammen ≈ 6.700** (niedrig 5.800, hoch 7.400; mit heutigen Intervallen + rund 1.000).

| Grenze | mittel | hoch | **Vorschlag** |
|---|--:|--:|--:|
| reguläres Fenster (72 h + 12 h Nachholen) | 23.000 | 26.000 | **40.000** |
| erstes Fenster (plus 1.–3.1.) | 27.000 | 31.000 | 40.000 |
| je 24 h (erster Tag am höchsten) | 7.000–12.000 | 14.000 | **20.000** |
| Quartal (13 Wochen) | 580.000 | 650.000 | **750.000** |
| je Medium / Domain je 24 h (Transport) | – | – | 900 / 1.000 wie in9b |
| Artikel je Medium je 24 h | – | – | 720 statt 400 (Planänderung) |

Quartal = Artikel ≈ 445.000 + Kanäle ≈ 108.000 + robots ≈ 30.000. 26 Fenster × 40.000 wären 1,04 Mio.; die Quartalsgrenze ist die engere. **Der Code kennt keine Quartalsfreigabe:** ein Freigabeprotokoll gilt für genau einen Plan (`intake_id`, Digest). Entweder die Operator-Quartalsfreigabe als Auftrag, auf den sich jedes Fensterprotokoll beruft (ohne Code, die 750.000 zählt dann niemand automatisch), oder Codeänderung.

Qualifikationswellen zusätzlich: Welle 2 ≤ 432, Wellen 3+4 ≤ 612 Anfragen (eigene Autorisierung).

## 7. Erwartete Abdeckung 13 Wochen (S)

Annahmen: Publikationsmenge × 0,75/0,9/1,0; erfasster Anteil 0,75/0,92/0,98 (Reichweite < 12 h: 0,55/0,75/0,9); Wörter je Seite = Bestandsertrag × 0,9/1/1,05; neue Medien nach Tabelle in 2, Annahme 60/82/95 %; 400er-Grenze; Dubletten **nicht** abgezogen.
**„frei“** = keine Drosselung. **„gedrosselt“** = heutiges Verhalten mit Ziel 2 Mio. im Plan.

Mio. Wörter. „Größtes“ und „eff.“ (effektive Medienzahl, 1/HHI): mittlerer Fall, frei.

| Land | Medien | niedrig | mittel | hoch | mittel gedrosselt | größtes Medium | eff. | Ziel erreicht in Woche |
|---|--:|--:|--:|--:|--:|---|--:|--:|
| ar | 6 | 13,1 | 21,9 | 27,6 | 9,8 | clarin 56 % | 2,8 | 2 |
| bo | 2 | 1,6 | 2,8 | 3,8 | 2,8 | el_deber **78 %** | 1,5 | 10 |
| cl | 3 | 4,0 | 6,6 | 8,3 | 4,5 | la_tercera **82 %** | 1,5 | 4 |
| co | 4 | 7,3 | 12,0 | 15,1 | 7,4 | semana 52 % | 2,8 | 3 |
| cr | 3 | 2,1 | 3,4 | 4,3 | 3,3 | crhoy 43 % | 2,8 | 8 |
| **cu** | 3 | **0,9** | **1,5** | **1,9** | 1,5 | 14ymedio 57 % | 2,4 | nie |
| do | 4 | 7,6 | 12,4 | 15,4 | 8,3 | diario_libre 38 % | 3,6 | 3 |
| ec | 5 | 6,0 | 9,9 | 12,4 | 8,0 | el_universo 36 % | 3,5 | 3 |
| es | 4 | 5,2 | 8,6 | 10,7 | 5,2 | la_vanguardia 63 % | 2,1 | 4 |
| gt | 5 | 2,5 | 4,1 | 5,3 | 4,1 | prensa_libre 53 % | 2,8 | 7 |
| hn | 4 | 1,9 | 3,2 | 4,1 | 3,0 | el_heraldo 59 % | 2,1 | 9 |
| mx | 10 | 3,7 | 10,3 | 20,7 | 8,6 | el_universal 40 % | 4,8 | 3 |
| mx ohne die 9 neuen | 1 | – | 4,1 | – | – | 100 % | 1 | – |
| **ni** | 6 | **0,4** | **1,0** | **2,0** | 1,0 | 100_noticias 51 % (S) | 2,4 | nie |
| ni ohne die 5 neuen | 1 | – | 0,39 | – | – | confidencial 100 % | 1 | – |
| pa | 7 | 3,8 | 6,2 | 7,7 | 5,6 | metro_libre 31 % | 4,6 | 5 |
| pe | 6 | 2,4 | 3,8 | 4,8 | 3,4 | diariocorreo 62 % | 2,3 | 7 |
| pr | 4 | 1,7 | 2,9 | 3,6 | 2,9 | noticel 44 % | 2,5 | 10 |
| py | 3 | 11,1 | 18,1 | 22,5 | 6,9 | abc_color 61 % | 2,2 | 2 |
| sv | 3 | 1,4 | 2,3 | 2,9 | 2,3 | diario_de_hoy 66 % | 2,0 | 12 |
| **uy** | 3 | **1,1** | **1,9** | **2,9** | 1,9 | montevideo_portal **95 %** | 1,1 | nie (96 %) |
| ve | 4 | 3,1 | 5,2 | 6,8 | 4,8 | el_nacional 57 % | 2,6 | 5 |
| **Summe** | 89 | **81** | **138** | **183** | **95** | | | 17 von 20 |

Angenommene Dokumente: niedrig 175.000, mittel 269.000, hoch 336.000 (gedrosselt 142.000 / 187.000 / 216.000). Je Medium in der CSV.

### Drosselung: Konflikt mit „keine Obergrenzen“
Ab 100 % des Planziels holt der Controller je Medium nur noch 5 neue Artikel je Zyklus (~120/Tag), ab 115 % nur 2 (~48/Tag), keinen Rückstand und fragt halb so oft ab (`adaptive.py`). Das träfe 17 Länder, die ersten schon in Woche 2. **Empfehlung:** im Plan `target_body_words_per_country` sehr hoch setzen (z. B. 100.000.000); die Reihenfolge „am weitesten zurück zuerst“ bleibt, das Berichtsziel 2 Mio. steht unabhängig im Bestand. Nur Planänderung (kein CLI-Argument: Skriptergänzung oder Edit). Ob gedrosselt werden soll, entscheidet der Operator; bei knappem `C:` ist Drosselung der starken Länder die einfachste Bremse.

## 8. Verbleibende Lücken

- **Nicaragua:** mittel 51 % des Ziels, davon zwei Drittel aus Medien ohne messbare Frequenz (vor allem 100% Noticias). Sicher belegt ist nur ≈ 19 % (Confidencial). Wellen 2–4 enthalten **keine** nicaraguanischen Kandidaten; offen bleiben Mosaico CSI (Zugangsweg fehlt), Agenda Propia (kein Datum), Nicaragua Actual (500).
- **Kuba:** ≈ 75 %. Wellen 2–4 enthalten **keinen** kubanischen Kandidaten. Vorhanden in der Recherche: Diario de Cuba, CiberCuba (nicht registriert), Juventud Rebelde, Granma (registriert, ohne Ertrag). Empfehlung: in Welle 2 oder 3 aufnehmen (Obergrenze 24 je Welle: dafür T4-Kandidaten aus Welle 4 oder T3 verschieben).
- **Uruguay:** Menge fast erreicht, aber ein Medium. 5 Kandidaten in Welle 2, 6 in Wellen 3/4; diese früh auswerten.
- **Konzentration:** bo (6 Kandidaten Welle 2, 2 in Welle 4), cl (5 in Welle 2, 6 in Welle 3), mx (6 in Welle 2; die 9 neuen lösen das Ein-Medium-Problem, falls sie liefern). Außerdem > 60 %: es, pe, py, sv (bei hoher Gesamtmenge weniger dringlich).

## 9. Speicher

Je 1.000 angenommene Dokumente (A aus G): Packs ≈ 0,11 GB (80 KB je Artikelabruf inkl. Kanäle), Schichten ≈ 0,35 GB (16,8 GB/48.500), CSD-Speicher ≈ 0,08 GB (3,7 GB/48.500); **≈ 0,55 GB**, mit Tabellen (Discovery, Ledger, Index; ganzer Workspace 35,9 GB/48.500) **bis 0,74 GB**.

| Fall | angen. Dok. | Zuwachs `C:` | 
|---|--:|--:|
| niedrig, frei | 175.000 | 96–130 GB |
| mittel, gedrosselt | 187.000 | 103–138 GB |
| mittel, frei | 269.000 | **148–199 GB** |
| hoch, frei | 336.000 | **185–249 GB** |

- `C:` hat 220 GiB frei (G, 30.12.); unter 60 GiB fragt ein Intake nichts mehr. **Spielraum ≈ 170 GB**, den auch CO.RA.PAN nutzt. Frei gesammelt kann `C:` **im März stehen**. Vor oder im Januar: Schichten/Tabellen verlagern oder Aufbewahrung regeln; wöchentlich messen.
- `discovery/events.jsonl` (3,0 GB): in in9b mindestens +0,44 GB in 48 h (G, untere Grenze) ≈ +20 GB je Quartal beim heutigen Takt. Speicherbedarf der Prüfläufe wächst mit (heute ~5 GB Commit).
- `D:` (1,5 TiB frei): tägliche CSD-**Vollkopien** wachsen von 3–4 auf rund 25 GB je Kopie, über das Quartal rund 1,3 TB (S): `D:` wäre um das Quartalsende voll. Mit der angeordneten inkrementellen Sicherung (andere Sitzung) rund 20–30 GB neu; deren Aktivstand hier nicht geprüft.
- Freigabe (Master): rund +30 GB (mittel).

## 10. Schwächste Annahmen

1. **Neue Medien:** Frequenz von 100% Noticias, Pulso, Vanguardia, El Imparcial, Zeta ist geraten; Reichweite von 7 Medien unbekannt; Wörter aus 5 Seiten und Zeichenzahl. Die neuen Medien tragen ≈ 6 der 10 Mio. (mx) und 0,6 von 1,0 Mio. (ni).
2. **Ein Messzeitraum** (17.–22.12., Vorweihnacht) für Frequenz und Umschlag; Januar, Karneval, Karwoche unbekannt.
3. **Umschlag als Reichweite** nimmt gleichmäßiges Erscheinen und eine Liste in Zeitfolge an.
4. **Erfasster Anteil** (0,92) ist gesetzt, nicht gemessen; keine Ausfälle, neuen Sperren oder Rechnerstillstände eingerechnet.
5. **Ertrag je Seite** = Q4-Mischung (inklusive Rückstand); Dubletten nicht abgezogen; El Observador offen.
6. **Speicher** aus Gesamtgrößen geteilt durch Dokumente, nicht als Zuwachs gemessen.
7. Ein Abschluss eines 72-h-Fensters dieser Größe in 12 h ist nicht erprobt.

**Nach Fenster 1 nachmessen:** Reichweite der 7 unbekannten, Umschlag der 14 neuen, Abschlussdauer, GB je 1.000 Dokumente, Anteil erfasst (neue Listungen je Lücke).
