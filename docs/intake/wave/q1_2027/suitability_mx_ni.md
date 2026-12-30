# Wissenschaftliche Eignung der neu technisch qualifizierten Medien (Mexiko, Nicaragua)

Stand 30.12.2026. Offline-Prüfung; es wurde nichts im Repository oder Workspace geändert. **Empfehlungen, keine Zulassung** (Zulassung entscheidet die Projektleitung, CPD-0019).
Maßstab: CPD-0080 (breit, professionell redigierte journalistische Eigenleistung; Orientierung, Eigentum, Thema, Frequenz, geringes Volumen sind Metadaten, kein Ausschlussgrund). Agentur- und KI-Texte sind nach CPD-0039 erwünschtes Korpusmaterial und werden nur dokumentiert.

## Belege und Grenzen

- **[S]** gespeicherte Artikelseiten des Laufs `acq1-20261230T160827277770Z-218e2a89d82d` (je Medium 5 Abrufe; Diario de Yucatán: nur 4 verschiedene Seiten, eine Adresse leitete auf dieselbe Seite um).
- **[E]** `docs/intake/qualification/q1_mxni_b_evaluation_…json` und `q1_mxni_b_publication_dates_…json`.
- **[R]** Fremdrecherche `config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json` (nicht live geprüft).
- **[Reg]** `config/outlet_registry.json`.
- Alle Anteile gelten **nur für diese 5 Seiten**: wenige Tage, meist ein Ressort bzw. eine Liste. Sie sagen nichts über den Anteil beim Medium insgesamt.
- Impressums-, „Quiénes somos“- und Transparenzseiten wurden nicht abgerufen; Aussagen dazu stammen aus Fußzeilen, Metadaten und Artikeltexten.
- Orte = Ort des berichteten Ereignisses, von mir von Hand zugeordnet.

## Übersicht

| Medium | Eigenleistung in der Stichprobe | Berichtsraum (Stichprobe) | Datierung | Empfehlung |
|---|---|---|---|---|
| mx_am | 3 namentlich, 2 „Redacción AM“, 0 Agentur | León 5 | JSON-LD, 29.–30.12. | **Aufnehmen** |
| mx_amapola | **4 von 5 Übernahmen** (Zona Docs 3, Chiapas Paralelo 1) | Guadalajara 3, Guerrero 1, national 1 | JSON-LD, 30.10.–06.11. | **Mit Einschränkung:** nur eigenes Material (Bedingung wie Chiapas) |
| mx_aristegui_noticias | 5× „Redacción AN“; 1 Reuters-Text, 1 mit AFP-typischem Kürzel, 1 Sendungsübersicht | CDMX/national, Mexiko–Kuba, Kolumbien | JSON-LD (UTC), 29.–30.12. | **Mit Einschränkung:** Agenturanteil |
| mx_diario_de_yucatan | 2 journalistische Texte, 1 Karikatur, 1 Spiel (Bezahlschranke) | Yucatán/Mérida 2, ohne Ort 2 | JSON-LD, 30.12. | **Mit Einschränkung:** gemischte Liste |
| mx_el_imparcial | 4 namentlich, 1 „Redacción GH“, 0 Agenturtext | Sonora 2, national 2, Rom 1 | **unsicher**, s. u. | **Mit Einschränkung:** Datierung |
| mx_nvi_noticias | 3 namentlich, 2 „Redacción“, 0 Agentur | Oaxaca 2, national/CDMX 2, ohne Ort 1 | JSON-LD, 24.–30.12. | **Aufnehmen** |
| mx_pulso_diario_de_san_luis | 5 namentlich, 0 Agentur | San Luis Potosí 5 | JSON-LD, 27.–30.12. | **Mit Einschränkung:** KI-Hinweistext im BODY |
| mx_vanguardia | 5 namentlich; AP nur als Fotocredit (2) | Coahuila 2, Monterrey 1, international 2 | JSON-LD, 30.12. | **Aufnehmen** |
| mx_zeta | 5 namentlich, 0 Agentur | Tijuana 3, national 2 | JSON-LD, 29.–30.12. | **Aufnehmen** |
| ni_100_noticias | 5 namentlich; 1 auf Basis Infobae | Nicaragua 3, Costa Rica 1, USA 1 | JSON-LD, 29.–30.12. | **Aufnehmen** |
| ni_dario_medios_internacional | 5× Organisationsbyline; 1 Interview aus fremder Sendung, 1 Meldung in eigener Sache | Nicaragua 2, Costa Rica 2, ohne Ort 1 | JSON-LD, 09.08.–09.12. (1 vor dem Quartal) | **Mit Einschränkung** |
| ni_divergentes | **4 von 5 „publicación de Fundación del Río“**; 1 eigene (Böll-gefördert) | Nicaragua 5 | JSON-LD, 23.–28.12. | **Mit Einschränkung:** Fremdbeiträge |
| ni_la_lupa_feminista | 5× Organisationsbyline (bewusst anonym), 0 Agentur | Nicaragua 5 | JSON-LD, 29.11.–28.12. | **Aufnehmen** (Autorschaft als „nicht namentlich“ vermerken) |
| ni_onda_local | 5× „Onda Local“, 0 Agentur gekennzeichnet | Nicaragua 1, USA 2, Kuba 1, Costa Rica 1 | HTML-Meta, 19.–29.12. | **Aufnehmen** |

Zurückhalten empfehle ich bei keinem der 14.

## Kurznotizen je Medium

Für alle gilt: `access_model`, `city`, `medium`, `outlet_group`, `outlet_type` stehen in [Reg] auf **unbekannt** (bei Aristegui und den Nicaragua-Medien auch `region`, `scope`). Politische Ausrichtung der mexikanischen Medien: **unbekannt** (nicht aus Namen abgeleitet).

### Mexiko

**mx_am** – Regionale Tageszeitung (Web), Guanajuato/León [R, Reg]. Eigentum/Verlag **unbekannt** [R]; Seiten: „© Copyright AM“, `foundingDate` 1978 im JSON-LD [S]. Stichprobe nur Ressort León. Datierung: JSON-LD; die Seiten zeigen zwei Daten, das erste stimmt überein.

**mx_amapola** – Digitale Regionalredaktion, „Periodismo Transgresor“ [S]. Die Übernahmen sind auf der Seite erklärt: „texto original de … un medio independiente de Territorial-Alianza de Medios, de la cual formamos parte, y lo reproducimos con su autorización“ [S, 4×]. Die fünfte Seite (Fotobeitrag Cuajinicuilapa) trägt keine Fremdangabe. Folge: Dubletten mit Chiapas Paralelo möglich, und dessen Texte kämen an seiner Eigenmaterial-Prüfung vorbei ins Korpus. Registry-Region „Guerrero“ passt zu den Übernahmen nicht. Neuester Artikel 06.11.: Frequenz oder Liste ungeklärt. Eigentum/Finanzierung **unbekannt** (Link „Transparencia“ vorhanden, Seite nicht gespeichert).

**mx_aristegui_noticias** – Nationales Digitalmedium [R]. „Aristegui Noticias Network“ [S]; Eigentümer **unbekannt** [R]. Agenturtext: „México consideraría ofrecer refugio …: Reuters“ (vollständig auf Reuters-Bericht gestützt). Der Kolumbien/ELN-Text endet auf „pld/lbf“ – **meine Deutung**: AFP-Autorenkürzel, keine Agenturangabe auf der Seite. Zwei Texte sind Redaktionsfassungen offizieller Mitteilungen (SRE, Bischofskonferenz). Zeitstempel mit `-0000` werden nach CPD-0088 als UTC gelesen.

**mx_diario_de_yucatan** – Regionale Tageszeitung, Mérida [R]; Verlag Grupo Megamedia [R; Autorangabe „Grupo Megamedia“ in S]; `foundingDate` 1925 [S]. Reporterstück von der hauseigenen Agencia Informativa Megamedia. Karikatur (0 Wörter) und Spielseite (88 Wörter, „exclusivo para suscriptores“) liegen unter der 150-Wort-Schwelle, landen also nicht in CORE. Bezahlschranke existiert; ob sie Nachrichtenartikel trifft, ist **unbekannt**.

**mx_el_imparcial** – Regionale Tageszeitung, Sonora [R]; „Un sitio de Grupo Healy © Impresora y Editorial S.A. de C.V.“, „Diario Independiente de Sonora“ [S]. **Datierung:** Bei 4 von 5 Seiten liegt `datePublished` nach dem Datum im Adresspfad (bis zu 7 Tage: Pfad 23.12., JSON-LD 30.12.); Änderungs- und Veröffentlichungsstempel sind praktisch identisch – offenbar Neuveröffentlichungsstempel. Über eine Quartalsgrenze greift die Regel (`CONTRADICTORY` bei früherem Pfaddatum), innerhalb des Quartals kann das Tagesdatum falsch sein. Mehrere Regionalausgaben unter einem Host; die Stichprobe enthält auch nationale Ressorts.

**mx_nvi_noticias** – Regionale Tageszeitung, Oaxaca [R]; „Grupo Noticias Voz e Imagen“ [S]; Gesellschaft Editorial Golfo Pacífico [R]. Eine Seite ist ein Weihnachtsgruß (15 Wörter, fällt unter die Schwelle). Die zwei „Redacción“-Texte sind nationale Meldungen.

**mx_pulso_diario_de_san_luis** – Regionale Tageszeitung [R]; „DR © Editora Mival S.A. de C.V.“ [S]. Eine Seite stammt aus der Gesellschaftsrubrik „STATUS“ (124 Wörter). **4 von 5:** Der Hinweis „Este resumen y los análisis automáticos fueron generados por inteligencia artificial …“ steht im BODY des adoptierten Extraktors `article_html/0.4.2`. Die Zusammenfassungen selbst habe ich im gespeicherten HTML nicht gesehen. Vor größerer Erhebung als Extraktionsmangel behandeln (Eignung unberührt).

**mx_vanguardia** – Regionale Tageszeitung, Saltillo [R]; „© Vanguardia“ [S]; Grupo Editorial Coahuila [R]. [R] nennt Beiträge von Reforma; in der Stichprobe keine. Internationale Texte ohne Agenturangabe im Text – ob agenturbasiert: **unbekannt**.

**mx_zeta** – Regionale Wochen-/Investigativzeitung, Tijuana [R]; „Semanario ZETA“ mit Anschrift in Tijuana [S]. Eigentümer **unbekannt** [R].

### Nicaragua (Sitz / redaktioneller Bezug / Berichtsraum getrennt)

| Medium | Sitz bzw. Arbeitsland | Redaktioneller Bezug | Berichtet in der Stichprobe über |
|---|---|---|---|
| 100 % Noticias | Leitung in Costa Rica [R]; auf den Seiten **nicht belegt** (Ortsmarken wie „Managua“ bezeichnen den Ereignisort) | Nicaragua | NI 3, CR 1, USA 1 |
| Darío Medios | Kontaktblock „Dirección: Exiliados en todo el mundo“; Direktor und Mitglieder mit Schutzmaßnahmen in Costa Rica [S]; historisch León [R] | Nicaragua | NI 2, CR 2, ohne Ort 1 |
| Divergentes | **unbekannt**; Exil nach RSF [R]; Seiten nennen Zensur durch das Regime | Nicaragua und Zentralamerika | NI 5 |
| La Lupa Feminista | Exil, Land **unbekannt**: „informamos desde el exilio sin siquiera firmar“ [S] | Nicaragua („bajo dictadura“) | NI 5 |
| Onda Local | **unbekannt**; Exilstatus auf den Seiten **nicht belegt** | Nicaragua (Selbstbeschreibung im Meta-Text) | NI 1, USA 2, Kuba 1, CR 1; 4 von 5 erwähnen Nicaragua |

Alle fünf gehören nach CPD-0080 Punkt 1 zu `ni`. Alle zeigen auf den gespeicherten Seiten eine **regierungskritische** Haltung (Wortwahl „dictadura“, „codictadora“ bzw. Selbstdarstellung) – Metadatum, kein Ausschlussgrund.

- **ni_100_noticias:** ehemaliger TV-Sender, digitales Exilmedium [R]; Spendenaufruf „El Canal del Pueblo“ [S]. Eigentum **unbekannt**. Ein Text nennt Infobae als Quelle.
- **ni_dario_medios_internacional:** Radio-Webredaktion [R]; Direktor Aníbal Toruño [S]. Eigentum/Finanzierung **unbekannt**. Stark kommentierender Nachrichtenstil; Kontrollstruktur an eine Person gebunden. Nur 5 Artikel über 4 Monate in der Liste: Frequenz gering oder Liste unvollständig.
- **ni_divergentes:** investigatives Medium [R]. Vier Seiten sind eine Serie, „publicación de Fundación del Río, con el apoyo de Civil Rights Defenders“ – Autor ist eine NGO (JSON-LD), das Meta-Feld `author` nennt irreführend eine Person der Redaktion. Die fünfte ist eigene Recherche, gefördert von der Heinrich-Böll-Stiftung. Die zweite Liste (`/reportaje/`) lieferte keinen Artikelabruf. Eine Serie über Weihnachten ist keine Aussage über den Anteil insgesamt.
- **ni_la_lupa_feminista:** feministisches Themenprofil [S, R]. Femizid-Daten aus CONTRADATA, gemeinsam mit Despacho 505 [S]: Überschneidungen möglich. In einem Verweisblock steht ein Beitrag „Por EFE“: Agenturmaterial kommt vor.
- **ni_onda_local:** hervorgegangen aus einer Radiosendung (CINCO) [R]; ein Text von der Heinrich-Böll-Stiftung gefördert [S]. Eigentum **unbekannt**.

## Die vier technisch Gescheiterten (Profil, keine Aufnahme möglich)

| Medium | Technisch | Wissenschaftliches Profil | Weg |
|---|---|---|---|
| mx_imagen_del_golfo | 403 beim Artikel | Regionales Digitalmedium Veracruz; „Imagen del Golfo Multimedios, S.A. de C.V.“ [S, R]; ein Betreiber für drei Seiten [R]; geeignet, Eigenleistung **unbekannt** | Zugangsverweigerung, nicht umgehen |
| ni_nicaragua_actual | HTTP 500 (mit WordPress-Fehlerhinweis) bei 5/5 | Exilmedium, 2019 gegründet [R]; 5/5 mit Ortsmarke „San José, Costa Rica“, Spendenaufruf [S]; voraussichtlich gut geeignet | Die 500-Antworten nicht verwenden; spätere neue Qualifikation braucht Autorisierung |
| ni_agenda_propia_nicaragua | kein maschinenlesbares Datum | Narrativ-feministische Redaktion, Exil (Selbstbeschreibung) [R]; eigene Sendung mit Patricia Orozco [S]; 1/5 (Kolumbien-Text) „Con Información de El Espectador y Los Tiempos“ | 4 von 5 Seiten zeigen ein sichtbares Datum: eine medieneigene Datumsregel ließe sich offline an den gespeicherten Seiten entwickeln |
| ni_radio_vos | nur Seiten von 2020–2024 | Community-Radio Matagalpa, Themen Frauen/Kinder [S, R] | Verweisblöcke zeigen Artikel aus Nov./Dez. 2026: Kanalwahl ist das Problem; neuer Kanal und Autorisierung nötig |
