# Qualifikationswellen 2–4: Vorbereitung zur Freigabe (Stand 30.12.2026)

> **Nachtrag (Session D):** CiberCuba ist in den Fensterplan aufgenommen. Die Vorschlagsdateien liegen in diesem Ordner.

**Nur offline erstellt. Nichts angefragt, registriert, autorisiert oder im Repository geändert.** Alle Angaben zu Medien sind ungeprüfte Behauptungen der Recherche vom 27.12. (Deep Discovery) bzw. 17.12. (Kuba). Sprache: in der Recherche je Medium nicht belegt, also „unbekannt (Annahme Spanisch)“. Nutzungsbedingungen: für keines der Medien aus den Wellen 2–4 liegt ein Text im Repository; kein Ausschluss aus diesem Grund, aber auch keine Prüfung. Identität und Impressum (G_IDENT) sind bei allen offen, wie bei Welle 1.

## 1. Vorschlag zur Reihenfolge

Die gelistete Reihenfolge (Welle 2: MX 6, CL 5, UY 5, SV 1, BO 6, CR 1) bedient die Lücken schlecht: Uruguay ist auf drei Wellen verteilt, Mexiko steht vorn, obwohl Welle 1 dort gerade neue Medien qualifiziert hat (Zulassung zum Plan steht aus). Empfehlung:

| Welle | Bereit | Zusammensetzung | Grund |
|---|---:|---|---|
| 2 | 24 | UY 10, BO 7, SV 7 | Uruguay (größtes Medium ~100 %), Bolivien (80 %), El Salvador (67 %) |
| 3 | 24 | MX 6, CL 9, SV 3, BO 2, CR 4 | Chile (59–81 %), Rest SV/BO, Mexiko |
| 4 | 6 | CR 6 | Costa Rica (42 %), geringste Konzentration |

Anteile: Schätzung aus dem Fenster-1-Vorschlag, Abschnitt 2 (ohne Welle-1-Neuzugänge). Die gelistete Variante liegt ebenfalls bei (`listed_order\`, 23 / 22 / 9).

**Was die Wellen 2–4 nicht leisten:**

- **Kuba:** kein einziger Kandidat in den Wellen (Abschnitt 5).
- **Nicaragua:** ebenfalls keiner (Abschnitt 6).
- **Guatemala (69 %), Honduras (65 %):** keine Kandidaten in den Wellen 2–4.

## 2. Zahlen und Budgets

| Welle (empfohlen) | Bereit | Schritt a: Transport / Artikel | Schritt b: Transport / Artikel | Summe Transport / Artikel |
|---|---:|---|---|---|
| 2 | 24 | 144 / 0 | 288 / 96 | 432 / 96 |
| 3 | 24 | 144 / 0 | 288 / 96 | 432 / 96 |
| 4 | 6 | 36 / 0 | 72 / 36 | 108 / 36 |
| gesamt | 54 | 324 | 648 / 228 | **972 / 228** |

- Obergrenzen wie Welle 1: 18 Transportanfragen je Medium über beide Schritte, davon 6 in a. Artikel je Medium in b: 4 (24 Medien), 6 (bis 16 Medien). Der Plan erlaubt 8 (192 je Welle); dafür bräuchte b zwei Canaries mit je ≤ 12 Medien.
- Schritt b läuft nur für Medien mit Regel, real also weniger.
- Gelistete Reihenfolge: 414 / 92, 396 / 88, 162 / 54.
- Schritt a liest höchstens zwei Kanäle je Medium; weitere registrierte bleiben ungelesen.

**Unvollständig (4, in keiner Vorschlagsdatei):**

| ID | Medium | Land | Geplante Welle | Was fehlt |
|---|---|---|---:|---|
| BO-R03 | Brújula Digital | bo | 2 | schon registriert; Kanal-Requalifikation mit eigener Freigabe (3 Artikel HTTP 500) |
| CL-R01 | BioBioChile | cl | 3 | schon registriert; News-Sitemap veraltet, Feed auf fremdem Host, Robots-Parsefehler |
| CL-R20 | Interferencia | cl | 3 | Zugangsmodell (Subskriptionskampagne) |
| UY-R04 | Búsqueda | uy | 4 | Zugangsmodell (kostenpflichtiger Gesamtzugang) |

Mit Hinweis „bereit“, aber Risiko: CL-R03, UY-R17, CR-R17 (Direktabruf im Recherchetool scheiterte; eine Challenge beendet den Pfad), CL-R18 CIPER (Mitgliederangebot), SV-R03 El Faro (nur `elfaro.net`, `beta.`-Adressen nicht registriert), SV-R05 (Staatsmedium, als solches zu führen).

**Ausgeschlossen bzw. zurückgestellt (nicht in den Wellen):**

| Land | Kein belegter Zugangsweg | Vorbedingung offen | Hold, Paywall, Identität, sonstiges |
|---|---|---|---|
| UY | El Acontecer, El Pueblo | – | El País (Bot-Challenge), La diaria (Abo-Schranke), LARED21 (Identität), La Mañana |
| NI | Mosaico CSI | – | siehe Abschnitt 6 |
| BO | El País (Tarija), La Palabra del Beni, Red Uno, Revista Nómadas | – | La Razón, Opinión (Challenge), Ahora El Pueblo, El Diario, Página Siete, ANF (Agentur) |
| SV | El Salvador Times, Voz Pública | – | La Prensa Gráfica (Hold), ARPAS, Disruptiva |
| CL | El Día, El Observador (Quillota), El Divisadero, 24 Horas | – | The Clinic (Challenge), El Mercurio, El Morrocotudo |
| CR | Teletica | – | El Mundo CR, Diario Extra (Hold), La Nación (wiss. Hold), La Voz de Guanacaste, El Financiero, PZ Noticias |
| MX | El Heraldo de México, La Silla Rota, Proceso, SinEmbargo, El Economista, Pie de Página | La Jornada Maya (Hold-Reichweite La Jornada), El Diario de Chihuahua (Überschneidung Juárez) | – |

## 3. Runbook-Delta gegenüber Welle 1

Grundlage: `docs\intake\wave\QUALIFICATION_WAVE1_RUNBOOK_2026-12-30.md`. Ablauf und Stoppregeln bleiben. Anders ist:

1. **Der Builder ist auf Welle 1 fest verdrahtet und muss vor der ersten Freigabe angepasst werden** (`scripts\build_wave_qualification_proposal.py`, mit Test): Er zitiert die Operator-Klausel und den Auftrag vom 28.12., schreibt „Mexico and Nicaragua“, nennt Animal Político und `in10` und kennt nur MX-/NI-Zeitzonen. Ein damit erzeugtes Protokoll für Welle 2 wäre inhaltlich falsch. Die Vorschlagsdateien hier stammen aus `make_proposals.py` (nutzt `entry_for` des Builders, ergänzt Zeitzonen außerhalb des Repositorys).
2. **Vorschlagsdatei bytegleich nach `config\registry_review\` kopieren** (das Protokoll verlangt den Pfad im Repository und pinnt den Digest), dann Holds neu ableiten, `check-holds`, Trockenlauf.
3. **Tests:** `test_readiness.py`, `test_canary_findings.py`, `test_registry_profile.py` lesen nur `q1_mx_ni_registration_*.json`. Die neuen Stämme `q1_w2/3/4` müssen ergänzt werden, sonst schlagen die festen Registry-Zählungen fehl; `test_discovery_portfolio` vorher prüfen (neue Portfolio-Version ist eigene Arbeit).
4. **Zwei Schritte je Welle, zwei Protokolle:** a liest nur Listen (0 Artikel). Danach auswerten, **Allow-Regeln aus den gespeicherten Listenseiten schreiben** (erst jetzt), testen, committen, pushen, Holds neu ableiten, dann Protokoll b mit `--outlet` je Medium mit Regel.
5. **Kein Canary während eines Erhebungsfensters** (Schalter muss aus sein; `main` ändert sich im Fenster nur unter `docs\`). Fenster 1: 04.01. bis 07.01. Vorschlag: Welle 2 im Block 07./08.01., Welle 3 im Block der Folgewoche, Welle 4 danach. Braucht b mehr Zeit als der Block, verschiebt sich b in den nächsten; die Gültigkeit beider Protokolle danach wählen.
6. **Laufendes Quartal ist dann 2027-Q1.** Das Kriterium vom 17.12. (datierte, extrahierbare Artikel des laufenden Quartals) trifft Anfang Januar Wochen- und Regionalmedien hart (vgl. Welle 1: Radio Vos nur alte Artikel). Vor Welle 2 entscheiden.
7. Nicht zwischen 01:15 und 07:45 scharfstellen. Volle Testsuite je Canary zweimal einplanen. `preserve-deferred` später an einem Werktag. Qualifikation ist keine Zulassung zum Plan.

## 4. Was der Operator freigeben muss

- **Welle 2:** „Ich genehmige die Registrierung der 24 Medien aus `q1_wave2_proposal_2026-12-30.json` und je einen Canary a und b mit höchstens 432 Transport- und 96 Artikelanfragen, keine Erhebung.“
- **Welle 3:** „Ich genehmige die Registrierung der 24 Medien aus `q1_wave3_proposal_2026-12-30.json` und je einen Canary a und b mit höchstens 432 Transport- und 96 Artikelanfragen, keine Erhebung.“
- **Welle 4:** „Ich genehmige die Registrierung der 6 Medien aus `q1_wave4_proposal_2026-12-30.json` und je einen Canary a und b mit höchstens 108 Transport- und 36 Artikelanfragen, keine Erhebung.“

Zu jeder Freigabe gehören Gültigkeitszeitraum und die Anpassung aus Delta 1 und 3.

## 5. Kuba (außerhalb der Wellen; schon registriert, daher keine Registrierungsvorschläge)

| Medium | Status | Stand und nötiger Schritt |
|---|---|---|
| CiberCuba | **ohne neue Qualifikation nutzbar (prüfen)** | am 17.12. technisch qualifiziert, Allow-Regel vorhanden; damals als Sonderstratum nicht im Intake. CPD-0080 lässt Exilmedien regulär zu. Fehlt im geprüften Probeplan für Fenster 1: Aufnahme entscheiden |
| Juventud Rebelde | unvollständig | registriert (Sitemap); belegte Rubrik `https://www.juventudrebelde.cu/cuba` als Kanal-Ergänzung, Regel, Qualifikation |
| Granma | unvollständig | registriert ohne Kanal, Zeitzone „unknown“; belegt: `https://www.granma.cu/archivo` |
| 14ymedio, Havana Times | optional | im Plan; zusätzliche Kuba-Rubriken recherchiert, geringer Mehrwert |
| Diario de Cuba, CubaNet | ausgeschlossen | Hold (Bot-Challenge) |
| elTOQUE | ausgeschlossen | Bedingungen schließen Datenbankaufnahme aus |

Juventud Rebelde und Granma bräuchten einen Änderungsvorschlag (`scripts\amend_registration.py`), nicht vorbereitet.

## 6. Nicaragua

Offene Reste aus Welle 1: Agenda Propia (kein Datum gefunden; **offline an den gespeicherten Seiten prüfbar**), Radio Vos (nur alte Artikel; Listenwahl), Nicaragua Actual (HTTP 500), La Mesa Redonda (Hold). Mosaico CSI ohne Zugangsweg; Canal 4, TN8, República 18 zurückgestellt; La Prensa, Artículo 66, Despacho 505, Nicaragua Investiga, El 19 Digital gesperrt. Ein zweiter Canary für Welle-1-Medien bräuchte einen neuen Auftrag.

## 7. Prüfstand

`check-holds` gegen `holds_after_b.json`: für alle sechs Vorschlagsdateien keine Treffer. Trockenlauf `apply_registration_proposal.py` ohne `--write`: alle sechs angenommen, Policy-Version unverändert, nichts geschrieben. Testsuite nicht gelaufen. Die Autorisierungsprotokolle wurden nicht erzeugt (Delta 1); die Budgets sind nach der Rechenregel des Builders von Hand gerechnet.

## Anhang: Forschungsdaten der bereiten Kandidaten (empfohlene Wellen)

### Welle 2 (24 bereit)

| Land | ID / Medium | Startseite | Kanaladressen | Zeitzone | Verlag (Behauptung) | Beleg | Hinweis |
|---|---|---|---|---|---|---|---|
| uy | UY-R02 Caras y Caretas | https://www.carasycaretas.com.uy | https://www.carasycaretas.com.uy/politica<br>https://www.carasycaretas.com.uy/interior/<br>https://www.carasycaretas.com.uy/ | America/Montevideo | unbekannt | https://www.carasycaretas.com.uy/ (+1) | opinion mix; not CARAS lifestyle |
| uy | UY-R10 Diario Atlas | https://atlasdiario.com.uy | https://atlasdiario.com.uy/category/melo/ | America/Montevideo | unbekannt | https://atlasdiario.com.uy/category/melo/ (+4) | owner unknown |
| uy | UY-R11 Diario Crónicas (Mercedes) | https://diariocronicas.com.uy | https://www.diariocronicas.com.uy/ | America/Montevideo | Editorial Diario Crónicas (Publisher-Footer; Rechtsperson offen) | https://www.diariocronicas.com.uy/ (+4) | not the business weekly Cronicas; press releases |
| uy | UY-R13 Hoy Canelones | https://hoycanelones.com.uy | https://hoycanelones.com.uy/?cat=2&page=2 | America/Montevideo | unbekannt | https://hoycanelones.com.uy/?cat=11 (+3) | owner unknown |
| uy | UY-R14 La Prensa | https://laprensa.com.uy | https://laprensa.com.uy/ | America/Montevideo | unbekannt | https://laprensa.com.uy/ (+2) | dates and authors to be seen on articles |
| uy | UY-R15 Correo de Punta del Este | https://correopuntadeleste.com | https://correopuntadeleste.com/category/culturales/ | America/Montevideo | unbekannt | https://correopuntadeleste.com/diario-correo-de-punta-del-este-cumple-33-anos/ (+2) |  |
| uy | UY-R16 Diario La Noticia | https://diariolanoticia.com.uy | https://diariolanoticia.com.uy/ | America/Montevideo | unbekannt | https://diariolanoticia.com.uy/ (+1) |  |
| uy | UY-R17 Diario Norte | https://diarionorte.com.uy | https://diarionorte.com.uy/destacados | America/Montevideo | unbekannt | https://diarionorte.com.uy/ (+2) | Zugangsrisiko: Direktabruf im Recherchetool scheiterte |
| uy | UY-R19 Subrayado | https://subrayado.com.uy | https://www.subrayado.com.uy/subrayado-a6228 | America/Montevideo | unbekannt | https://www.subrayado.com.uy/subrayado-a6228 (+1) |  |
| uy | UY-R20 Telenoche | https://telenoche.com.uy | https://www.telenoche.com.uy/gobierno-a136 | America/Montevideo | unbekannt | https://www.telenoche.com.uy/gobierno-a136 (+1) |  |
| bo | BO-R07 El Potosí | https://elpotosi.net | https://elpotosi.net/local/<br>https://elpotosi.net/?tpl=64110<br>https://elpotosi.net/hemeroteca/local/20190226 | America/La_Paz | unbekannt | https://elpotosi.net/cultura/20200329_el-potosi-le-ofrece-su-primera-edicion-digital-completa.html (+1) | same publisher as Correo del Sur |
| bo | BO-R04 Correo del Sur | https://correodelsur.com | https://correodelsur.com/local | America/La_Paz | unbekannt | https://correodelsur.com/local/20261101/sucre-honra-a-sus-difuntos.html (+4) | Editora del Sur: counts once with El Potosi |
| bo | BO-R05 La Patria | https://lapatria.bo | https://lapatria.bo/enfoque-nacional/<br>https://lapatria.bo/categoria/enfoque-nacional/page/55/<br>https://lapatria.bo/tag/oruro/<br>https://lapatria.bo/categoria/cultura-viva/eventos/ | America/La_Paz | unbekannt | https://lapatria.bo/cultura-viva/tradiciones/oruro-conmemora-anos-revolucion-octubre/ (+1) | print edition and HTML to keep apart |
| bo | BO-R08 Urgente.bo | https://www.urgente.bo | https://www.urgente.bo/tendencias<br>https://www.urgente.bo/ | America/La_Paz | Multimedia Urgentebo S.R.L. | https://www.urgente.bo/noticia/senamhi-el-pais-entra-temporada-de-lluvias-se-intensificaran-entre-noviembre-y-diciembre (+1) | supplier relation: deduplicate |
| bo | BO-R11 Visión 360 | https://vision360.bo | https://www.vision360.bo/ | America/La_Paz | Periodismo Digital Visiomun360 S.A. (TSE-Akkreditierung 2025) | https://www.vision360.bo/preview/portada/1 (+4) | owner unknown; partner content |
| bo | BO-R12 El Alteño | https://elalteno.com.bo | https://www.elalteno.com.bo/ | America/La_Paz | unbekannt | https://www.elalteno.com.bo/ (+2) |  |
| bo | BO-R14 El Día | https://eldia.com.bo | https://www.eldia.com.bo/ | America/La_Paz | Editorial Día a Día S.A. | https://eldia.com.bo/files/docs/779120b6777c945146fd132abfc9358b.pdf#page=1 (+5) |  |
| sv | SV-R07 Periódico El País (Santa Ana) | https://elpais.com.sv | https://elpais.com.sv/feed<br>https://elpais.com.sv/page/2/?Itemid=39&id=402&option=com_content&task=view<br>https://elpais.com.sv/category/actualidad/ | America/El_Salvador | unbekannt | https://elpais.com.sv/?Itemid=39&id=402&option=com_content&task=view (+1) | press-release and event texts |
| sv | SV-R09 ContraPunto | https://contrapunto.com.sv | https://www.contrapunto.com.sv/ | America/El_Salvador | unbekannt | https://www.contrapunto.com.sv/ (+2) | strong share of government notices; independence to be checked |
| sv | SV-R05 Diario El Salvador | https://diarioelsalvador.com | https://diarioelsalvador.com/seccion/depais?after=YXJyYXljb25uZWN0aW9uOjg3MDc5NQ%3D%3D<br>https://diarioelsalvador.com/seccion/depais?after=YXJyYXljb25uZWN0aW9uOjg3MTg3NA%3D%3D | America/El_Salvador | El Diario Nacional S.A. de C.V. | https://cms.diarioelsalvador.com/acerca-de-nosotros (+1) |  |
| sv | SV-R08 Diario La Huella | https://diariolahuella.com | https://diariolahuella.com/feed<br>https://diariolahuella.com/nacionales/<br>https://diariolahuella.com/blog/<br>https://diariolahuella.com/ | America/El_Salvador | unbekannt | https://diariolahuella.com/ (+3) |  |
| sv | SV-R14 Diario La Página | https://lapagina.com.sv | https://lapagina.com.sv/<br>https://lapagina.com.sv/2026/12/ | America/El_Salvador | unbekannt | https://lapagina.com.sv/ (+1) |  |
| sv | SV-R16 FOCOS | https://focostv.com | https://focostv.com/actualidad/ | America/El_Salvador | unbekannt | https://focostv.com/sobre-focos/ (+1) |  |
| sv | SV-R17 GatoEncerrado | https://gatoencerrado.news | https://gatoencerrado.news/ | America/El_Salvador | Asociación Juvenil GatoEncerrado Media | https://gatoencerrado.news/ (+2) |  |

### Welle 3 (24 bereit)

| Land | ID / Medium | Startseite | Kanaladressen | Zeitzone | Verlag (Behauptung) | Beleg | Hinweis |
|---|---|---|---|---|---|---|---|
| bo | BO-R17 Unitel | https://unitel.bo | https://unitel.bo/ultimas-noticias | America/La_Paz | unbekannt | https://unitel.bo/noticias/sociedad/unitel-lleva-las-noticias-de-bolivia-y-el-mundo-directamente-a-tu-whatsapp-OG25546019 (+1) |  |
| bo | BO-R15 ERBOL | https://erbol.com.bo | https://www.erbol.com.bo/ | America/La_Paz | unbekannt | https://www.erbol.com.bo///// (+1) |  |
| sv | SV-R12 TCS Ahora | https://tcsahora.com | https://www.tcsahora.com/ | America/El_Salvador | unbekannt | https://www.tcsahora.com/ | broadcaster: original written body to be shown |
| sv | SV-R03 El Faro | https://elfaro.net | https://elfaro.net/es/archivo<br>https://elfaro.net/es/el_salvador | America/El_Salvador | Fundación Periódica | https://elpais.com/internacional/2023-04-14/el-faro-traslada-a-costa-rica-su-estructura-legal-y-administrativa-ante-el-acoso-del-gobierno-de-nayib-bukele.html (+1) |  |
| sv | SV-R06 Revista Factum | https://www.revistafactum.com | https://www.revistafactum.com/tag/el-salvador/<br>https://www.revistafactum.com/ | America/El_Salvador | unbekannt | https://www.revistafactum.com/el-retorno-de-los-funes-bukele/ (+2) |  |
| mx | MX-R07 Ríodoce | https://riodoce.mx | https://riodoce.mx/category/estatal/<br>https://riodoce.mx/category/noticias/<br>https://riodoce.mx/inicio/ | America/Mazatlan | unbekannt | https://riodoce.mx/2026/11/12/de-la-crisis-a-la-rutina-la-alerta-permanente-en-sinaloa/ (+1) | overlap with Noroeste material |
| mx | MX-R24 Por Esto! | https://poresto.com | https://www.poresto.com/ultima-hora/ | America/Merida | unbekannt | https://www.poresto.com/media/2026/12/26/impreso-chetumal_MASTER.pdf#page=2 (+1) | agency and press-release share |
| mx | MX-R22 Excélsior | https://excelsior.com.mx | https://www.excelsior.com.mx/ | America/Mexico_City | unbekannt | https://www.excelsior.com.mx/ (+1) | own and foreign reports to separate |
| mx | MX-R06 ZonaDocs | https://www.zonadocs.mx | https://www.zonadocs.mx/category/medio-ambiente/page/2/<br>https://www.zonadocs.mx/<br>https://www.zonadocs.mx/2026/ | America/Mexico_City | unbekannt | https://www.zonadocs.mx/quienes-somos/ (+2) | partner reprints and opinion marked |
| mx | MX-R30 El Financiero | https://elfinanciero.com.mx | https://www.elfinanciero.com.mx/nacional/ | America/Mexico_City | unbekannt | https://www.elfinanciero.com.mx/tags/mexico/ (+2) | access model to be seen; business register |
| mx | MX-R32 Perimetral | https://perimetral.net | https://perimetral.net/ | America/Mexico_City | unbekannt | https://perimetral.net/authors/ (+3) | audio share; founder funding |
| cl | CL-R05 Diario Concepción | https://diarioconcepcion.cl | https://www.diarioconcepcion.cl/?lang=es | America/Santiago | Empresa Periodística Diario Concepción S.A. (UdeC) | https://www.diarioconcepcion.cl/?lang=es (+5) | institutional ownership: confirm that it is a general daily |
| cl | CL-R04 Diario Chañarcillo | https://chanarcillo.cl | https://www.chanarcillo.cl/ | America/Santiago | Sociedad Editorial y Periodística Chañarcillo Limitada (öffentliche Beschaffungsangabe; November 2026 Änderungshinweis) | https://www.chanarcillo.cl/ (+5) | ownership open; press releases |
| cl | CL-R08 El Pingüino | https://elpinguino.com | https://www.elpinguino.com/ | America/Punta_Arenas | Patagónica Publicaciones S.A. (Impressum 2025) | https://www.elpinguino.com/cultura/masiva-jornada-navidena-en-punta-arenas-municipio-entrega-mas-de-4-200-regalos-y-viejito-pascuero-de-coca-cola-reune-a-miles-en-la-plaza-de-armas/ (+4) | BioBioChile cooperation |
| cl | CL-R09 El Rancagüino | https://elrancaguino.cl | https://www.elrancaguino.cl/ | America/Santiago | Sociedad Informativa Regional S.A. (Legales) | https://www.elrancaguino.cl/2026/12/17/mural-raices-del-cachapoal-transforma-la-fachada-de-el-rancaguino-en-un-recorrido-por-la-historia-de-la-capital-regional/ (+4) | paper and digital offers differ |
| cl | CL-R03 El Mostrador | https://www.elmostrador.cl | https://www.elmostrador.cl/noticias/pais/<br>https://www.elmostrador.cl/claves/chile/page/1/<br>https://www.elmostrador.cl/categoria/tendencias/page/1/<br>https://www.elmostrador.cl/categoria/noticias/page/2/ | America/Santiago | unbekannt | https://www.elmostrador.cl/noticias/ | Zugangsrisiko: Direktabruf im Recherchetool scheiterte; cause of the failure unknown; a challenge ends it |
| cl | CL-R12 El Desconcierto | https://eldesconcierto.cl | https://eldesconcierto.cl/ultimas-noticias | America/Santiago | El Buen Aire SpA | https://eldesconcierto.cl/quienes-somos (+1) |  |
| cl | CL-R15 La Prensa Austral | https://lpa.cl | https://www.lpa.cl/ | America/Punta_Arenas | unbekannt | https://www.lpa.cl/ (+3) |  |
| cl | CL-R10 ADN Radio | https://adnradio.cl | https://www.adnradio.cl/noticias/p1/ | America/Santiago | unbekannt | https://www.adnradio.cl/noticias/ (+1) |  |
| cl | CL-R18 CIPER | https://ciperchile.cl | https://www.ciperchile.cl/page/5/ | America/Santiago | unbekannt | https://www.ciperchile.cl/ (+1) |  |
| cr | CR-R07 AmeliaRueda.com | https://ameliarueda.com | https://ameliarueda.com/noticias-costa-rica | America/Costa_Rica | unbekannt | https://ameliarueda.com/noticias-costa-rica/ (+1) | agency items and galleries |
| cr | CR-R12 Guana Noticias | https://guananoticias.com | https://guananoticias.com/latest-news/ | America/Costa_Rica | unbekannt | https://guananoticias.com/latest-news/ (+1) | promotional mix; newsroom to be identified |
| cr | CR-R16 PZ Actual | https://pzactual.com | https://pzactual.com/ | America/Costa_Rica | unbekannt | https://pzactual.com/category/regionales/pacifico-central/ (+2) | identity against PZ Noticias; press releases |
| cr | CR-R17 San Carlos Digital | https://sancarlosdigital.com | https://sancarlosdigital.com/ | America/Costa_Rica | unbekannt | https://sancarlosdigital.com/ (+1) | Zugangsrisiko: Direktabruf im Recherchetool scheiterte |

### Welle 4 (6 bereit)

| Land | ID / Medium | Startseite | Kanaladressen | Zeitzone | Verlag (Behauptung) | Beleg | Hinweis |
|---|---|---|---|---|---|---|---|
| cr | CR-R13 La Región | https://laregion.cr | https://laregion.cr/categorias/noticias-costa-rica/ | America/Costa_Rica | unbekannt | https://laregion.cr/categorias/noticias-costa-rica/ (+1) |  |
| cr | CR-R14 La República | https://larepublica.net | https://www.larepublica.net/nacionales/ | America/Costa_Rica | unbekannt | https://www.larepublica.net/nacionales/ (+1) |  |
| cr | CR-R11 El Guardián | https://elguardian.cr | https://elguardian.cr/ | America/Costa_Rica | unbekannt | https://elguardian.cr/acerca-de/ (+1) |  |
| cr | CR-R05 Semanario Universidad | https://semanariouniversidad.com | https://semanariouniversidad.com/pais/page/49/<br>https://semanariouniversidad.com/pais/page/19/<br>https://semanariouniversidad.com/ultima-hora/<br>https://semanariouniversidad.com/page/202/ | America/Costa_Rica | Universidad de Costa Rica (UCR) | https://mediapolis.ucr.ac.cr/medios/semanario-universidad/ (+2) | institutional publisher; campus and press texts; weekly volume |
| cr | CR-R10 Monumental | https://monumental.co.cr | https://www.monumental.co.cr/category/nacionales/politica/ | America/Costa_Rica | unbekannt | https://www.monumental.co.cr/category/nacionales/politica/ (+3) | count once with Noticias Repretel |
| cr | CR-R15 Noticias Repretel | https://repretel.com | https://www.repretel.com/noticias-de-costa-rica-repretel/noticias/ | America/Costa_Rica | unbekannt | https://www.repretel.com/noticias-de-costa-rica-repretel/noticias/ (+2) |  |
