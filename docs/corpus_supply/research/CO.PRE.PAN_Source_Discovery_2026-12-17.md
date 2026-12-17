# CO.PRE.PAN_v3 – Source Discovery und Präqualifikation 2026-12-17

**Status: RESEARCH_ONLY · NOT_REGISTERED · NOT_LIVE_VALIDATED.**

Git-Basis: `FTacke/coprepan@d10d0cd3b3d782380edafd7f6ef315cf3b06c831`, Welle `in5-20261214-72h`; wissenschaftlicher Bestand `20261214T140430Z`, Datenstand 2026-12-14T11:54:44Z. Beim Wiederaufnehmen überprüfter `main`: `b9eb43d7879a9c81fd5599ecefaa015350e2e0f2` (CSD-Baseline bereits fortgeschritten). Alle neun für Discovery relevanten geprüften Git-Dateien (Register, Dispositionen, Readiness, Wellenplan, Rohreport, wissenschaftliches Ergebnis, Holds, Acquisition-Policy und Corpus-Supply-Index) haben an beiden Ständen identische Blob-SHAs. Die Forschungsbasis bleibt unverändert. Keine Live-Messung des Bestands am 17.12. Keine Aussage über lokale unpublizierte Änderungen.

Auftrag: alle 20 Länderzellen hinsichtlich wissenschaftlicher Ausbeute und Quellenbreite untersuchen; für schwache Quellen konkrete alternative Discovery-Routen sowie zusätzliche redaktionell geeignete Zeitungen ermitteln. Die Recherche ist passiv: Git lesend, öffentliche Suchindex-/Drittquellen; keine Publisher-Probes, kein Crawling, keine Anmeldung, keine Umgehung, keine Änderungen an Repositories, keine Registrierung oder Produktionsfreigabe. Die JSON-Datei ist ein Rechercheinventar, kein direkt importierbares Register.

## 1. Ergebnis in Kürze

- 145 bekannte Hypothesen (126 Registereinträge, davon 114 registriert), vollständig mit Oktober-Qualifikationen, IN5-Plan, IN5-Rohmessung und wissenschaftlichem Q4-Bestand abgeglichen. **37 registrierte Quellen waren nicht im letzten Plan.** 74 von 77 geplanten Quellen lieferten mindestens eine 2xx-Artikelseite; 72 Quellen tragen BODY-Wörter zum Bestand bei.
- 15.397.848 qualifizierte BODY-Wörter (29.634 Dokumente; 38,5 % des Ziels von 40 Mio.). Es fehlen rechnerisch 24.602.152 Wörter. Oktober: 2.499.248 (16,2 %), November: 3.618.198 (23,5 %), Dezember: 9.280.402 (60,3 %).
- **13 Länderzellen** mit mehr als 50 % ihrer Wörter aus einer einzigen Zeitung. Costa Rica ohne Bestand; keine Repräsentativitätsbehauptung.
- Costa Rica: 847 2xx-Artikelseiten von La Nación, alle wissenschaftlich gehalten. Kolumbien: 292 von El Nuevo Siglo gehalten. Uruguay: El Observador 728 2xx-Seiten, null BODY-Wörter; La diaria 1.144 2xx, nur 3.633 BODY-Wörter im Bestand. Die Reparatur von Quellen- und Zugangsqualifikation hat hier Vorrang vor zusätzlichem Volumen.
- Nicaragua, Bolivien und El Salvador: geringe beobachtete Ausbeute, in der Welle nur 3/2/2 Quellen. Mexiko: ausschließlich El Universal im Stock; Oktober-Anteil 1,3 %. Neue oder bessere Kanäle sind hier besonders wichtig.
- 102 priorisierte Rechercheeinträge: **70 bereits bekannte Quellenhypothesen, 30 neue Kandidaten und zwei zusätzlich recherchierte, ausdrücklich zurückgestellte neue Hypothesen** (elTOQUE, 20minutos). 99 Einträge enthalten konkrete Route(n). 203 Route-Objekte (164 first-party indexiert/dokumentiert, 8 Drittquellen, 31 nur Registerevidenz); dies sind keine deduplizierten, live getesteten Endpunkte.
- Prioritäten: 25 P0, 53 P1, 24 P2; 23 P0-Kanalvorschläge nach Vorprüfung und gesonderter Autorisierung grundsätzlich prüfbar. P0 bedeutet nicht „sofort abrufen“. Held/Deferred und wissenschaftliche Holds bleiben gesperrt bzw. in ihrem engeren Scope.

## 1a. Konkrete erste Arbeitsliste (Empfehlung, keine Freigabe)

**Session E in vorhandenen Daten:** La Nación CR und El Nuevo Siglo (wissenschaftliche Holds), la diaria und El Observador UY (CORE/Zugang) sowie bei Gelegenheit El Mundo ES (297 2xx, nur 441 gezählte BODY-Wörter im Bestand). Die Holds bleiben bestehen, bis eine passende Qualifikation abgeschlossen ist.

**Session D – zuerst ein kleines Review-Panel von zwölf Quellen**, nicht sämtliche 203 Adressen gleichzeitig. Die folgenden IDs bezeichnen Rechercheeinträge im JSON, keine Registry-IDs für neue Quellen.

| Länderzelle | Quellen | Vorteil / Prüfbedarf |
|---|---|---|
| Costa Rica | CRHoy (`CR-R02`), Delfino.cr (`CR-R03`), El Observador (`CR-R04`), El Mundo CR (`CR-R06`) | Vorhandene Kanalprobleme von CRHoy klären; drei weitere allgemeine Digitalredaktionen und ältere News-Listen; El Observador CR nicht mit UY verwechseln. |
| Uruguay | El Telégrafo (`UY-R01`), Diario Cambio (`UY-R03`) | Zwei Regionalzeitungen aus Paysandú und Salto; Verlagsunabhängigkeit und tatsächliche offene Volltexte prüfen. El Telégrafo hat direkt nach Monaten adressierbare Archive. |
| Nicaragua | La Prensa (`NI-R01`), Nicaragua Investiga (`NI-R02`) | Identität und Domainwechsel sauber belegen, vorhandenes Listing erweitern und dort im Exil redigierte Nicaragua-Texte abgrenzen. |
| Bolivien | La Razón (`BO-R01`), Los Tiempos (`BO-R02`) | Nationale/regionale Pressetitel mit bisher nicht genutzten Kanälen. Identität und Zugangs-Historie zuerst klären; keine Umgehung früherer Sperren. |
| El Salvador | Diario El Mundo (`SV-R01`), La Prensa Gráfica (`SV-R02`) | Zwei landesweite Pressetitel. Datierte Listen, Pagination und tatsächlich frei zugängliche Redaktionstexte qualifizieren. |

**Danach die Quellenbreite verbessern:** Semanario Universidad, AmeliaRueda.com, Caras y Caretas, Divergentes, La Patria, El País (Santa Ana), Diario La Huella; in den drei weiteren schwachen Ländern unter anderem Diario de Cuba, CiberCuba (Originalanteil/Länderbezug besonders prüfen), Noroeste, Chiapas Paralelo, Claridad und Es Noticia PR. Wochenpresse, investigative und transnationale Quellen ergänzend einordnen, nicht stillschweigend wie allgemeine Tageszeitungen behandeln. Für neue Quellen stets Impressum, Redaktion, Verlagsgruppe und Presseprofil sowie unabhängigen Beitrag prüfen.

**Besonders aussichtsreiche historische Routen (Beispiele, nicht live validiert):**

| Route | Expliziter Nachweis | Warum relevant |
|---|---|---|
| El Telégrafo, UY | [Oktober](https://www.eltelegrafo.com/2026/10/) · [November](https://www.eltelegrafo.com/2026/11/) | Datumsadressierung in einem Land mit nur 8,9 % Zielerfüllung. |
| Diario El Mundo, SV | [Indexbeispiel Oktober](https://diario.elmundo.sv/nacionales?page=29) · [Indexbeispiel November](https://diario.elmundo.sv/Nacionales?page=18) | LISTING_NEEDS_RULE über datierte Ressort-Pagination angehen; Seiteninhalte können sich verschieben. |
| El Comercio, Ecuador | [Monatsarchiv November](https://www.elcomercio.com/2026/11/) · [Tagesarchiv Oktober](https://www.elcomercio.com/2026/10/01/) | Im IN5-Plan, aber null ausgewählte Items. Der Suchindex weist im November über 1.880 Archivdatensätze aus: erhebliches Prüfpotenzial, keine Aussage über einzigartige qualifizierte Volltexte. |
| El Comercio, Peru | [Tagesarchiv Oktober](https://elcomercio.pe/archivo/todas/2026-10-29/) · [November](https://elcomercio.pe/archivo/todas/2026-11-15/) | Bekannte Quelle außerhalb IN5 und klarer datumsgebundener Weg. |
| Noroeste, Mexiko | [Verlagsseitige RSS-Dokumentation](https://www.noroeste.com.mx/canales-rss) | Mehrere ausgewiesene Ressortfeeds einer regionalen Zeitung; neue unabhängige Quelle gegenüber El Universal. |

Nach Prioritätsliste und autorisiertem kleinem Test entscheidet der Betreiber über die produktive Aufnahme. Alle Panels im JSON sind Empfehlungen; auch die historisch sinnvollen Routen werden erst nach Preflight/Policy-/Hold-Prüfung tatsächlich angefragt.

## 2. Ausgangsmatrix aller 20 Länder

Plan = IN5 geplante Outlets; 2xx = Outlets mit mind. einem 2xx-Item in IN5; BODY+ = Outlets mit positivem gezählten Bestand. Reg. = registrierte Outlets, nicht alle Registereinträge. Okt/Nov/Dez sind gerundete Anteile am finalen wissenschaftlichen Bestand, nicht Anteile am Anfragebudget. Bei null Bestand keine Monatsanteile. Max. = Anteil des größten Outlets am Länderbestand.

| Land | BODY-Wörter | % Ziel | Reg./Plan/2xx/BODY+ | Okt/Nov/Dez | Größtes Outlet (Anteil) | Recherche |
|---|---:|---:|---:|---:|---|---|
| Costa Rica | 0 | 0,0 % | 3/1/1/0 | – | – | A |
| Uruguay | 178.244 | 8,9 % | 4/3/3/2 | 8,8 % / 18,9 % / 72,3 % | `uy_montevideo_portal` (98,0 %) | A |
| Nicaragua | 248.934 | 12,4 % | 5/3/3/3 | 10,5 % / 43,6 % / 45,9 % | `ni_confidencial` (78,8 %) | A |
| Bolivien | 331.149 | 16,6 % | 4/2/2/2 | 10,9 % / 24,9 % / 64,2 % | `bo_el_deber` (78,8 %) | A |
| El Salvador | 349.846 | 17,5 % | 3/2/2/2 | 23,2 % / 19,6 % / 57,2 % | `sv_el_diario_de_hoy` (85,7 %) | A |
| Kuba | 477.994 | 23,9 % | 7/3/3/3 | 17,1 % / 42,6 % / 40,3 % | `cu_14ymedio` (54,7 %) | B |
| Mexiko | 540.537 | 27,0 % | 5/1/1/1 | 1,3 % / 17,6 % / 81,1 % | `mx_el_universal` (100,0 %) | B |
| Puerto Rico | 580.407 | 29,0 % | 3/3/3/3 | 8,8 % / 31,9 % / 59,3 % | `pr_el_nuevo_dia` (50,0 %) | B |
| Peru | 710.429 | 35,5 % | 9/6/6/6 | 18,9 % / 18,9 % / 62,3 % | `pe_diariocorreo` (52,5 %) | C |
| Chile | 726.058 | 36,3 % | 5/3/3/3 | 16,7 % / 15,2 % / 68,1 % | `cl_la_tercera` (87,3 %) | C |
| Panama | 803.989 | 40,2 % | 9/7/6/6 | 8,8 % / 32,2 % / 59,0 % | `pa_metro_libre` (32,1 %) | C |
| Kolumbien | 833.050 | 41,7 % | 6/5/5/4 | 11,0 % / 24,7 % / 64,3 % | `co_semana` (31,1 %) | C |
| Ecuador | 907.791 | 45,4 % | 6/5/4/4 | 15,2 % / 20,0 % / 64,8 % | `ec_primicias` (50,9 %) | C |
| Venezuela | 915.341 | 45,8 % | 8/4/4/4 | 12,3 % / 23,2 % / 64,5 % | `ve_el_nacional` (69,4 %) | C |
| Honduras | 990.089 | 49,5 % | 8/5/4/5 | 38,3 % / 37,5 % / 24,2 % | `hn_hondudiario` (63,4 %) | C |
| Spanien | 995.576 | 49,8 % | 6/5/5/5 | 24,6 % / 25,1 % / 50,4 % | `es_la_vanguardia` (62,9 %) | C |
| Guatemala | 1.103.097 | 55,2 % | 6/5/5/5 | 24,2 % / 30,4 % / 45,4 % | `gt_prensa_libre` (53,3 %) | C |
| Paraguay | 1.333.449 | 66,7 % | 5/4/4/4 | 7,9 % / 18,1 % / 73,9 % | `py_abc_color` (43,2 %) | C |
| Dominikanische Republik | 1.430.576 | 71,5 % | 5/4/4/4 | 24,6 % / 23,8 % / 51,6 % | `do_diario_libre` (35,2 %) | C |
| Argentinien | 1.941.292 | 97,1 % | 7/6/6/6 | 9,4 % / 10,3 % / 80,3 % | `ar_clarin` (36,4 %) | C |

A: fünf schwächste Länder (bis 17,5 %); B: Kuba, Mexiko, Puerto Rico (23,9–29,0 %); C: alle weiteren Länder, ebenfalls gezielt auf Unterversorgung im Oktober/November und Konzentration prüfen. Puerto Rico bleibt die bestehende Projekt-Länderzelle, keine politische Klassifikationsaussage.

## 3. Wissenschaftliches Profil und Evidenzregeln

- Primär allgemein berichtende spanischsprachige journalistische Redaktionen (überregionale Referenzzeitungen, Regionalzeitungen, eigenständige digitale Nachrichtenmedien), eigenständige redaktionelle Beiträge und nachvollziehbare Länderzuordnung. Kein pauschales Qualitätsurteil über politische Ausrichtung. Nicht allein wegen technischer Abrufbarkeit aufnehmen.
- Eigentum/Verlagsgruppe und Syndikation getrennt erfassen: mehrere Titel eines Verlags bedeuten nicht mehrere unabhängige Stimmen. Agenturübernahmen und Dubletten gesondert behandeln. Staatliche Presse, Presse im Exil, investigative Wochenmedien und Rundfunk-Websites gesondert kennzeichnen; Reichweite/Regelmäßigkeit und Pressedefinition prüfen. Nischenanbieter nicht als Ersatz für allgemeine Nachrichten zählen.
- Corpus-Supply-Index nennt als Orientierung mindestens drei unabhängige Outlets, mindestens zwei Verlagsgruppen, einen nationalen Referenztitel und einen anderen Typ; über 50 % eines Outlets sollen bei einer balancierten Release-View vermieden werden. Diese Orientierungswerte sind keine bereits verabschiedeten neuen Acquisition-Gates; CPD-0059 und aktuelle Policy bleiben bindend.
- Evidenz: `publisher_indexed` = indexierte Verlagsseite, Liste oder dokumentierter Kanal; `third_party_evidenced` = Dritthinweis, separat bestätigen; `registry_only` = bekannte URL, nicht neu nachgewiesen. Artikel- oder Portalseite zeigt Existenz, nicht zwingend Kanal/Funktion. Keine CMS-Pfadvermutung als belegter Feed.
- `oct_nov_evidence` dokumentiert indexierte Artikel-/Listendaten, nicht tatsächliche Erreichbarkeit oder Volltext. Relative Datumsangaben, Archive und dynamische Seitennummern können altern; zur Artikelzulassung gilt Original-Publikationsdatum gemäß geltender Regel. Suchindizes sind keine Bulk-Acquisition-Quelle.
- Jede Quelle bleibt `RESEARCH_ONLY` (inkl. scheinbar offener Artikel). Ein technisches 2xx der experimentellen Extraktion ist kein wissenschaftliches CORE-PASS. Historische Holds nie durch spätere Suchtreffer aufheben. Verlags-/Zugangsbedingungen separat prüfen.

## 4. Priorisierte Recherche je Land

P0 = zuerst prüfen, P1 = danach, P2 = zurückstellen oder Sonderprofil. `CHANNEL_CANDIDATE...` bedeutet nur, dass URLs zur autorisierten Vorprüfung übergeben werden; `HOLD_REVIEW_ONLY...`/`SCIENTIFIC_REVIEW...` haben Vorrang. Kandidaten mit `new_outlet` sind neu gegenüber dem abgeglichenen Stand, nicht automatisch zur Aufnahme geeignet. Sämtliche bekannten Quellen einschließlich Nichttreffern sind im JSON enthalten.

### Costa Rica (CR) – A

0 BODY-Wörter. La Nación war die einzige in in5 eingeplante Costa-Rica-Quelle. Alle 847 erfolgreich geholten Seiten blieben wissenschaftlich gesperrt. CRHoy fehlte nach früherem CHANNEL_HTTP_ERROR, Diario Extra hatte einen URL-Hold.

**Strategie:** La Nación am vorhandenen Material wissenschaftlich requalifizieren. Parallel CRHoy-Kanaldiagnose und kleines Panel aus Delfino.cr, El Observador CR, Semanario Universidad und El Mundo CR priorisieren. Die unterschiedlichen Trägerschaften und Publikationsformen in der Quellenbalance führen. Oktober und November vorrangig über nachgewiesene Verlagslisten.

#### P0 · El Mundo CR (CR-R06)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Spanischsprachige nationale Digitalzeitung mit politischem Schwerpunkt und Wirtschaftsberichterstattung
**Befund/Begründung:** Im geprüften Inventar noch ohne Quellen-ID. Datierte redaktionelle Nationalmeldungen aus beiden Zielmonaten und erstparteiliches aktuelles Listing.
**Eigentum/Unabhängigkeit:** Rechtliche Verlagsgruppe offen.
**Zugang:** Öffentlich indexierte Beispielseiten. Drittbeleg für RSS ohne konkrete URL und ohne Live-Nachweis.
**Konkret recherchierte Adressen:**
- [section_listing](https://elmundo.cr/costa-rica/) – `publisher_indexed`; Erstparteiliche datierte Nationalrubrik mit Autorennamen. ([Beleg](https://elmundo.cr/costa-rica/)).
**Okt/Nov:** Beide Monate mit Originalseiten belegt. Eine stabile ältere Listing-Route oder XML-Endpunkt bleibt offen.
**Nächster Qualifikationsschritt:** D qualifiziert die Rubrik und verifiziert, ob der Verlag einen Standardfeed oder datumsadressierbares Archiv dokumentiert. E prüft den Anteil eigener Texte und schließt Video und Pressemitteilungen aus.
**Grenzen:** Politikschwerpunkt bei der Balance ausweisen. Keine Veröffentlichungs- oder Yield-Prognose aus Suchtreffern.
**Weitere Quellen:** [Datierter Nationalartikel vom 5. Oktober 2026](https://elmundo.cr/costa-rica/gobierno-inaugurara-el-cacco-este-14-de-octubre/) · [Eigenbeitrag vom 9. November 2026](https://elmundo.cr/costa-rica/sala-iv-ordena-al-congreso-detener-la-discusion-del-presupuesto-2027-no-solo-la-votacion/) · [Drittbeleg für RSS](https://www.prisma-noticias.com/medios)

#### P0 · CRHoy (CR-R02)

**Bestandsbezug:** `cr_crhoy` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Digitales nationales Nachrichtenmedium mit Politik, Wirtschaft und eigener Berichterstattung
**Befund/Begründung:** Registriert, Oktoberstatus CHANNEL_HTTP_ERROR, in in5 nicht eingeplant. Aktuelle redaktionelle Aktivität und datierte Q4-Artikel belegt.
**Eigentum/Unabhängigkeit:** Rechtliche Eigentümerstruktur offen.
**Zugang:** Inkline führt CRHoy als frei lesbar und im Oktober feed-geprüft. Drittbeleg ohne Feed-URL und ohne Aussage zur CO.PRE.PAN-Abrufbarkeit.
**Konkret recherchierte Adressen:**
- [news_sitemap](https://crhoy.com/sitemaps/sitemap-news.xml) – `registry_only`; Im Register vorhandener Kanal. Prisma dokumentiert Sitemap-Discovery ohne die konkrete URL zu nennen. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [sitemap_index](https://crhoy.com/sitemap.xml) – `registry_only`; Im Register vorhandener alternativer Standardkanal ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [author_listing](https://crhoy.com/autor/redaccion-cr-hoy/) – `publisher_indexed`; Datierte redaktionelle Artikelliste. Nachrangiger kleiner Test, da Autorenselektion. ([Beleg](https://crhoy.com/autor/redaccion-cr-hoy/)).
**Okt/Nov:** Ein Nationalartikel vom 1. November belegt. Ein datumssteuerbares Archiv wurde hier nicht nachgewiesen.
**Nächster Qualifikationsschritt:** D ordnet den alten Fehler dem konkreten Kanal zu und qualifiziert nach Freigabe den registrierten News-Sitemap-Kanal und den Sitemap-Index. Erst danach redaktionelle Listing-Alternativen prüfen.
**Grenzen:** Die Autorenseite deckt die Redaktion selektiv ab. Keine Prognose zum Oktober-/November-Ertrag.
**Weitere Quellen:** [Alte Readiness CHANNEL_HTTP_ERROR](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json) · [Drittbeobachtung der Sitemap-Discovery](https://www.prisma-noticias.com/medios) · [Drittbeleg mit Feed-Angabe ohne Feed-URL](https://inklinenews.com/publications/crhoy/) · [Datierter Nationalartikel vom 1. November 2026](https://crhoy.com/nacionales/marcha-en-defensa-del-agro-sigue-en-pie-pese-a-archivo-del-acuerdo-transpacifico/)

#### P0 · Delfino.cr (CR-R03)

**Bestandsbezug:** `cr_delfino_cr` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Eigenständiges digitales Medium mit Eigenbeiträgen, Landespolitik und Tagesnachrichten
**Befund/Begründung:** Bekannte, bisher unregistrierte Hypothese ohne belegten Kanal. Das native datierte, paginierte Hoy-Listing schließt die Evidenzlücke für einen Listing-Kandidaten.
**Eigentum/Unabhängigkeit:** Publiziert als Delfino.cr. Eigentumsverflechtungen offen.
**Zugang:** D+ bietet exklusive Inhalte. Öffentliche Datums- und Textbeispiele getrennt von redaktionellem Reporte und Abonnentenmaterial behandeln.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://delfino.cr/hoy?pagina=2) – `publisher_indexed`; Hoy-Listing mit datierten nationalen Meldungen, eigener Redaktion und Navigation ([Beleg](https://delfino.cr/hoy?pagina=2)).
- [paginated_listing](https://delfino.cr/hoy?pagina=16) – `publisher_indexed`; Tiefere indexierte Listingseite belegt die Pagination, die Datumsreichweite ändert sich mit Neuzugängen. ([Beleg](https://delfino.cr/hoy?pagina=16)).
**Okt/Nov:** Oktober-Artikel und November-Listen belegt. Datumsbasierte Pagination auf dem Hoy-Listing wäre separat zu testen.
**Nächster Qualifikationsschritt:** D prüft Listing-Regel, Query-Pagination und kanonische Artikel-URLs. E trennt Hoy-Nachrichten von Kommentar, D+ und Reporte.
**Grenzen:** Eine RSS-URL ist nicht belegt. Tiefe paginierte Seiten sind bewegliche Momentaufnahmen.
**Weitere Quellen:** [Datierter redaktioneller Beleg aus Oktober](https://delfino.cr/2026/10/sesion-solemne-termino-en-bochorno) · [Datierte Hoy-Meldungen aus November im Index](https://delfino.cr/hoy?pagina=8) · [D+ und exklusiver Inhalt](https://delfino.cr/politicas-de-privacidad) · [Redaktion, Ressorts und Selbstbeschreibung als unabhängiges Medium](https://delfino.cr/)

#### P0 · El Observador CR (CR-R04)

**Bestandsbezug:** `cr_el_observador` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Nationales spanischsprachiges Digitalmedium, Politik, Wirtschaft und Gesellschaft
**Befund/Begründung:** Bislang ausgeschlossene Hypothese wegen fehlender nachgewiesener Discovery. Verlagsseitige politische Listen und Q4-Artikel gefunden.
**Eigentum/Unabhängigkeit:** Eigentumsverflechtungen offen. Eigenständige Identität gegenüber dem gleichnamigen uruguayischen Medium.
**Zugang:** Prisma nennt RSS und ohne Paywall, NexaPolitics nennt zwei Feeds ohne öffentlich sichtbare konkrete URL. Artikelumfang am Original prüfen.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://observador.cr/seccion/actualidad/todo-politica/page/625/) – `publisher_indexed`; Indexierter Beleg für tief navigierbare Politik-Ressortliste ([Beleg](https://observador.cr/seccion/actualidad/todo-politica/page/625/)).
- [paginated_listing](https://observador.cr/seccion/todo-politica/page/114/) – `publisher_indexed`; Zweite beobachtete Ressortpfadform, kanonischen Pfad und Überlappung prüfen ([Beleg](https://observador.cr/seccion/todo-politica/page/114/)).
**Okt/Nov:** Originalbeiträge für beide Monate belegt. Paginierte Ressortarchive vorhanden. Exakte heute erreichbare Q4-Seiten müssen noch bestimmt werden.
**Nächster Qualifikationsschritt:** D qualifiziert die offizielle Listing-Route samt kanonischem Pfad, dedupliziert Alias-Listen. E prüft eigene Fließtexte und Repräsentation weiterer Ressorts.
**Grenzen:** Die beobachteten hohen Seitenzahlen sind Strukturbelege und keine vorgegebenen Startseiten für Q4. Keine exakte RSS-URL belegt.
**Weitere Quellen:** [Eigener datierter Politikbericht vom 14. Oktober](https://observador.cr/diputados-definen-integrantes-de-comision-que-investigara-financiamiento-de-campanas-politicas/) · [Eigener Politikbericht vom 30. November](https://observador.cr/cancilleria-sobre-albanese-dice-que-respalda-institucionalidad-de-la-onu-y-que-no-afectara-candidatura-de-grynspan/) · [Nationales digitales Medium, beobachtete Feed-Hypothesen ohne Endpunkt](https://nexapolitics.com/source/observador-cr/) · [Drittbeleg RSS, kein XML-Endpunkt](https://www.prisma-noticias.com/medios)

#### P0 · Semanario Universidad (CR-R05)

**Bestandsbezug:** `cr_semanario_universidad` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Universitätsgetragenes journalistisches Wochenmedium, nationale Eigenberichterstattung in Politik und Gesellschaft
**Zusätzliche Scope-Prüfung:** university-supported weekly; supplementary publisher-type stratum.
**Befund/Begründung:** Bekannte Hypothese ohne belegte Route. Paginierte País-Archive mit Oktoberbelegen und datierte November-Nachrichten.
**Eigentum/Unabhängigkeit:** Universidad de Costa Rica. Trägerschaft als eigenes Quellenmerkmal festhalten.
**Zugang:** Öffentlich indexierte Nachrichtenlisten. Abonnementportal und laufende Webredaktion separat behandeln.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://semanariouniversidad.com/pais/page/49/) – `publisher_indexed`; País-Archiv mit datiertem Treffer am 16. Oktober 2026 im Index ([Beleg](https://semanariouniversidad.com/pais/page/49/)).
- [paginated_listing](https://semanariouniversidad.com/pais/page/19/) – `publisher_indexed`; Paginierte Ressortseite mit Oktober im beobachteten Indexstand ([Beleg](https://semanariouniversidad.com/pais/page/19/)).
- [section_listing](https://semanariouniversidad.com/ultima-hora/) – `publisher_indexed`; Datierte aktuelle Meldungen, November im beobachteten Indexstand ([Beleg](https://semanariouniversidad.com/ultima-hora/)).
**Okt/Nov:** Oktober über País-Archiv, November über redaktionelle Liste belegt. Historische Datumszuordnung erfordert Artikelprüfung.
**Nächster Qualifikationsschritt:** D prüft die País-Pagination und Stop bei früheren Artikelterminen. E kontrolliert nach Ressort die eigene Berichterstattung und Fremdübernahmen.
**Grenzen:** Wochenmedium mit anderer Struktur als Tagespresse. Institutionelles Profil im Sampling kennzeichnen.
**Weitere Quellen:** [Trägerschaft und Redaktion](https://mediapolis.ucr.ac.cr/medios/semanario-universidad/) · [Oktober-Datumsbeleg](https://semanariouniversidad.com/pais/page/49/) · [November-Meldungen zum Indexzeitpunkt](https://semanariouniversidad.com/ultima-hora/)

#### P0 · La Nación (CR-R01)

**Bestandsbezug:** `cr_la_nacion` – 0 BODY; 847 2xx
**Disposition:** `scientific_review` · `SCIENTIFIC_REVIEW_EXISTING_BYTES_FIRST`
**Profil:** Landesweite allgemeine Tagespresse
**Befund/Begründung:** Einzige Costa-Rica-Quelle in in5. 847 von 847 Item-Seiten mit 2xx, davon 261 neu und datiert. Alle 847 im wissenschaftlichen Hold, 0 BODY-Wörter.
**Eigentum/Unabhängigkeit:** Grupo Nación laut Prisma-Medienübersicht, mit La Teja und El Financiero gruppieren.
**Zugang:** Digitale Abonnements und bekannte Teaser. SH-2026-12-04-2 nach CORE-Falschannahmen von Bezahlanreißern und 84,2 % BODY-Präzision in zwei Fällen.
**Konkret recherchierte Adressen:**
- [news_sitemap](https://www.nacion.com/arc/outboundfeeds/news-sitemap/?outputType=xml) – `registry_only`; Vorhandener in5-Kanal ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [rss](https://www.nacion.com/rss) – `registry_only`; Vorhandener in5-Kanal ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
**Okt/Nov:** Vorhandene gesicherte Q4-Seiten für die Qualifikation auswerten. Durchsuchbare Rücklaufroute für Oktober und November hier offen.
**Nächster Qualifikationsschritt:** E prüft CORE-Zugangsregel und Teaser an vorhandenen Sicherungen mit unabhängigen Belegen. Hold bis dokumentierter Requalifikation beibehalten.
**Grenzen:** Die vorhandenen URLs belegen wiederverwendbare Discovery, der 2xx-Erfolg allein belegt keine Volltextqualität.
**Weitere Quellen:** [Wissenschaftlicher Hold und Aufhebungsbedingungen](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/monitoring/source_holds.json) · [847 Item-Seiten, 261 neu und datiert](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md) · [Verlagsseite mit Abonnementhinweis](https://www.nacion.com/autores/redaccion-nacion/) · [Drittbeleg zur Eigentümergruppierung](https://www.prisma-noticias.com/medios)

#### P1 · AmeliaRueda.com (CR-R07)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Costa-ricanische digitale Nachrichtenredaktion mit Eigenrecherche und Reportagen
**Zusätzliche Scope-Prüfung:** digital multimedia newsroom; original text only.
**Befund/Begründung:** Neuer publizistischer Zugang für allgemeine Nachrichten, datiertes eigenständiges Listing und eigene Q4-Befragung der Justizpressestelle.
**Eigentum/Unabhängigkeit:** Selbstauskunft als unabhängiger Journalismus. Rechtliche Verlagsgruppe offen.
**Zugang:** Indexierte Originalseite mit Fließtext. Maschineller Abruf und freier Volltextanteil offen.
**Konkret recherchierte Adressen:**
- [section_listing](https://ameliarueda.com/noticias-costa-rica) – `publisher_indexed`; Datierte Nachrichten und mehrere Ressorts. Mischliste enthält auch internationale Nachrichten. ([Beleg](https://ameliarueda.com/noticias-costa-rica)).
**Okt/Nov:** November-Originalartikel belegt. Oktober-Archive sowie RSS-Endpunkt offen.
**Nächster Qualifikationsschritt:** D prüft Artikelverlinkung und historische Pagination. E trennt Textreportagen von Video, Agenturtexten und fremden Themenrubriken.
**Grenzen:** Profil als textjournalistisches Angebot prüfen, ergänzende Medienformate sind auf der Seite reichlich vertreten.
**Weitere Quellen:** [Redaktionelle Selbstdarstellung und datierte Nachrichtensammlung](https://ameliarueda.com/noticias-costa-rica/) · [Eigene Rechtsberichterstattung im November 2026](https://ameliarueda.com/noticia/por-primera-vez-en-la-historia-sala-iv-emitir-medidas-cautelares-resolver-consultas-constitucionalidad-presupuesto-noticias-costa-rica)

#### P2 · Diario Extra (CR-R08)

**Bestandsbezug:** `cr_diario_extra` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Nationales Boulevardblatt und eigenständige Alltagsberichterstattung
**Befund/Begründung:** Registriert und in in5 nicht berücksichtigt. Readiness hat einen bot_challenge-Hold für den dokumentierten RSS-Pfad.
**Eigentum/Unabhängigkeit:** Grupo Extra laut UCR-Mediapolis. Deren TV- und Radiokanäle zählen nicht als unabhängige Pressequellen.
**Zugang:** Dokumentierter URL-Hold https://www.diarioextra.com/rss/. Öffentliche Webindizierung ändert dessen Status nicht.
**Konkret recherchierte Adressen:**
- [section_listing](https://www.diarioextra.com/categoria/espectaculos/GrupoExtra/DiarioExtra/Nacionales/) – `publisher_indexed`; Öffentlich indexiertes Nacionales-Listing. Historischer Beleg, keine Abrufempfehlung während des Holds. ([Beleg](https://www.diarioextra.com/categoria/espectaculos/GrupoExtra/DiarioExtra/Nacionales/)).
**Okt/Nov:** Artikel aus Oktober und November-Listing im Index. Archivtiefe offen.
**Nächster Qualifikationsschritt:** Zuständigen Hold-Eigentümer um reguläre Statusprüfung bitten. Eine technische Qualifikationsprüfung erst nach expliziter Freigabe.
**Grenzen:** Sonderthemen, Boulevard, Videos und gemischte GrupoExtra-Navigation erfordern eine eigene Stichprobe. Kein Wechsel auf alternative Pfade zur Umgehung.
**Weitere Quellen:** [Readiness-Hold am RSS-URL](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json) · [Verlagsgruppe und publizistisches Profil](https://mediapolis.ucr.ac.cr/grupos-medios/grupo-extra/) · [Verlagsbeitrag vom 6. Oktober 2026](https://www.diarioextra.com/noticia/nuevo-grupo-extra-celebra-su-primer-aniversario/)

#### P2 · La Voz de Guanacaste (CR-R09)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Sprachlich zweigeteiltes Regionalmedium der Provinz Guanacaste, regionale Eigenrecherche
**Zusätzliche Scope-Prüfung:** bilingual regional newsroom; Spanish editorial articles only.
**Befund/Begründung:** Neuer Kandidat für geographische Breite, fachlich als Ergänzung zur nationalen Tagespresse.
**Eigentum/Unabhängigkeit:** Selbstbeschreibung als regionales und zweisprachiges Medium. Exakte Verlagsidentität noch offen.
**Zugang:** Öffentlich indexierte Regionalartikel. Zugriff des Projektclients offen.
**Konkret recherchierte Adressen:**
- [section_listing](https://vozdeguanacaste.com/category/noticias/regional/) – `publisher_indexed`; Originales spanischsprachiges regionales Artikel-Listing. ([Beleg](https://vozdeguanacaste.com/category/noticias/regional/)).
**Okt/Nov:** Ein November-Indexbeleg dokumentiert Aktivität, jedoch kein Nachweis breiter Q4-Nachrichtenausbeute.
**Nächster Qualifikationsschritt:** Bei Bedarf kleine Spanisch-Stichprobe auf Regionalrubrik, Beiträge nach Sprache und Texttyp klassifizieren.
**Grenzen:** Bilinguale Parallelversionen und Ergänzungsprofil. Keine Volumenquelle ohne eigene Messung.
**Weitere Quellen:** [Redaktionsprofil](https://vozdeguanacaste.com/quienes-somos/) · [Selbstbeschreibung als zweisprachiges Regionalmedium](https://vozdeguanacaste.com/paute-con-nosotros/) · [Datiertes Veröffentlichungsbeispiel November 2026, Eigenwerbung/Video vom CORE-Text abgrenzen](https://vozdeguanacaste.com/un-pedacito-de-lo-que-somos-el-detras-de-camaras-de-se-busca-la-voz/)

### Uruguay (UY) – A

178.244 BODY-Wörter, 8,91 % des Landesziels. 174.611 (98,0 %) aus Montevideo Portal. 2.197 Item-Seiten in in5 und 2.195 Antworten mit 2xx. Zugangs-/CORE-Verluste bei la diaria und El Observador. Monatsanteile 8,8 % Oktober, 18,9 % November und 72,3 % Dezember.

**Strategie:** Regionalarchiv El Telégrafo und nationales Digitalangebot Caras y Caretas zuerst untersuchen, dann Diario Cambio und Búsqueda. In E getrennt die Zugangsentscheidung und Teaser an vorhandenen Artikeln von la diaria/El Observador prüfen. Montevideo Portal als Kontrollquelle verwenden und zusätzliche Mengen nach der Balance priorisieren.

#### P0 · Caras y Caretas (UY-R02)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Uruguayisches Nachrichtenmagazin mit täglicher digitaler Politik- und Landesberichterstattung
**Zusätzliche Scope-Prüfung:** news magazine; verify daily general-news vs opinion/TV mix.
**Befund/Begründung:** Neuer nationaler Ergänzungskandidat zum dominanten Montevideo Portal. Publizistischer Beitrag vorrangig in Politik und Interior.
**Eigentum/Unabhängigkeit:** Rechtliche Verlagsgruppe im Recherchelauf nicht gesichert.
**Zugang:** Öffentlich indexierte Artikel und Ressorts. Mögliche Teilangebote mit Anmeldung bleiben ungeklärt.
**Konkret recherchierte Adressen:**
- [section_listing](https://www.carasycaretas.com.uy/politica) – `publisher_indexed`; Originale nationale Politik-Rubrik mit Artikelverknüpfungen ([Beleg](https://www.carasycaretas.com.uy/politica)).
- [section_listing](https://www.carasycaretas.com.uy/interior/) – `publisher_indexed`; Originale Interior-Rubrik, Verlinkungen nach Texttyp und Datumsmerkmal trennen ([Beleg](https://www.carasycaretas.com.uy/interior/)).
**Okt/Nov:** Datierter November-Nationalbeitrag. Festes Oktober-Archiv oder RSS-URL in dieser Stichprobe nicht belegt.
**Nächster Qualifikationsschritt:** D prüft Ressortnavigation, Datum und Entnahme älterer Seiten. E vergleicht ausgewählte eigenredaktionelle Fließtexte mit Kommentar, redaktionellen Fremdtexten und TV-Material.
**Grenzen:** Aus dem aktuellen Listing folgt keine messbare historische Vollständigkeit. Corporate- und TV-Inhalte separat behandeln.
**Weitere Quellen:** [Redaktionsprofil, Ressortbreite und Mischformate](https://www.carasycaretas.com.uy/) · [Datiertes nationales Politikbeispiel vom 25. November 2026](https://www.carasycaretas.com.uy/politica/secretaria-nacional-drogas-presento-su-estrategia-fortalecimiento-n101380)

#### P0 · El Telégrafo (Paysandú) (UY-R01)

**Bestandsbezug:** `uy_el_telegrafo` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Spanischsprachige regionale Tageszeitung aus Paysandú, Lokal- und Nationalgeschehen
**Befund/Begründung:** Bereits bekannte Hypothese ohne nachgewiesene Route. Jetzt Verlagsarchiv mit beiden Zielmonaten und beobachteter tiefer Pagination.
**Eigentum/Unabhängigkeit:** Betreibergruppe nicht geklärt. Distinkte Quellenidentität gegenüber dem gleichnamigen ecuadorianischen Medium.
**Zugang:** Gemischtes Angebot. In den Archiven stehen frei lesbar wirkende Artikelanfänge neben Kennzeichnungen, die Volltext Abonnenten und Printausgabe vorbehalten.
**Konkret recherchierte Adressen:**
- [archive_index](https://www.eltelegrafo.com/archivo/) – `publisher_indexed`; Verlagseigenes Archiv mit Kalender und Datumsnavigation ([Beleg](https://www.eltelegrafo.com/archivo/)).
- [month_archive](https://www.eltelegrafo.com/2026/10/) – `publisher_indexed`; Oktober-Archiv mit datierten Artikeln ([Beleg](https://www.eltelegrafo.com/2026/10/)).
- [month_archive](https://www.eltelegrafo.com/2026/11/) – `publisher_indexed`; November-Archiv mit datierten Artikeln ([Beleg](https://www.eltelegrafo.com/2026/11/)).
- [paginated_listing](https://www.eltelegrafo.com/2026/11/page/26/) – `publisher_indexed`; Erstparteilicher Beleg für tiefes Paging im November-Archiv ([Beleg](https://www.eltelegrafo.com/2026/11/page/26/)).
**Okt/Nov:** Konkrete Oktober- und Novemberarchive nachgewiesen. Umfang in publizierten Artikeln und tatsächlich freigegebenen Volltexten ist offen.
**Nächster Qualifikationsschritt:** D qualifiziert im vorgesehenen Rahmen die Monatslisten und stoppt bei Datums- oder Scopegrenze. E überprüft Teasererkennung und zusammenhängende BODY-Texte mit nach Monaten und Ressorts getrennter Stichprobe.
**Grenzen:** Regionaler Schwerpunkt und Mischzugang. Explizite Abonnententexte aussortieren.
**Weitere Quellen:** [Oktoberartikel und ausdrücklich für Abonnenten reservierte Volltexte](https://www.eltelegrafo.com/2026/10/) · [Novemberartikel und Konsistenz des Monatspfads](https://www.eltelegrafo.com/2026/11/) · [Region, Ressorts und aktuelle Veröffentlichung](https://www.eltelegrafo.com/)

#### P0 · La diaria (UY-R05)

**Bestandsbezug:** `uy_ladiaria` – 3.633 BODY; 1.144 2xx
**Disposition:** `scientific_review` · `SCIENTIFIC_REVIEW_EXISTING_BYTES_FIRST`
**Profil:** Überregionale Tagespresse mit eigener Berichterstattung
**Befund/Begründung:** 1.144 Item-Seiten mit 2xx, 3 annotierte Dokumente und 3.633 BODY-Wörter im Bestand. 1.139 Gründe access_unclear in der Auswertung.
**Eigentum/Unabhängigkeit:** Redaktion und Markenidentität belegt. Rechtliche Verlagsgruppe im Lauf nicht erhoben.
**Zugang:** Der Verlag unterscheidet Registrierung, kostenpflichtige Angebote und exklusive Print-Digital-Ausgaben. Ausschließlich erlaubte öffentlich zugängliche Texte einplanen.
**Konkret recherchierte Adressen:**
- [rss](https://ladiaria.com.uy/feeds/articulos/) – `registry_only`; Registrierte und in in5 eingesetzte Route ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [sitemap_index](https://ladiaria.com.uy/sitemap.xml) – `registry_only`; Registrierter Sitemap-Index ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
**Okt/Nov:** Q4-Originale über gesicherte Bestandsbelege abgleichen. Digitales Printarchiv und Radio-Programmseiten sind kein neuer Pressekanal.
**Nächster Qualifikationsschritt:** E schichtet vorhandene Belege in offene Volltexte, Teaser und unklare Fälle und testet die Zugangsregel unabhängig. D erhält eine belastbare Schätzung pro bereits zugelassener Route.
**Grenzen:** Der Flaschenhals ist im vorliegenden Lauf wissenschaftliche Nutzbarkeit. Alte Verlagsangaben zur Anzahl von Gratis-Artikeln nicht als aktuelle Policy behandeln.
**Weitere Quellen:** [Wissenschaftliche Entscheidungen und BODY-Ertrag](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/validation/WAVE_IN5_SCIENTIFIC_RESULT_2026-12-14.json) · [Item-Seiten und 2xx](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md) · [Publisher-Hinweise auf Registrierung und kostenpflichtige Angebote](https://ladiaria.com.uy/politica/articulo/2012/7/sin-defensa/) · [Separates kostenpflichtiges digitales Editionsangebot](https://papel.ladiaria.com.uy/legals/terms-and-conditions)

#### P1 · Diario Cambio (UY-R03)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionale Tageszeitung aus Salto, lokale Politik, Gesellschaft und Agrarberichterstattung
**Befund/Begründung:** Neuer Titel im geprüften Projektbestand. Datierte lokale und ländliche Listen ergänzen die Hauptstadtperspektive.
**Eigentum/Unabhängigkeit:** Rechtliche Verlagsgruppe offen. Eigenständigkeit gegenüber El Telégrafo auf Verlagsebene noch abgleichen.
**Zugang:** Indexierte Artikellisten. Tatsächlicher offener Volltextanteil im Pilot festzustellen.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://diariocambio.com.uy/locales?page=14) – `publisher_indexed`; Locales-Listing mit datierten Artikeln aus November ([Beleg](https://diariocambio.com.uy/locales?page=14)).
- [paginated_listing](https://diariocambio.com.uy/index.php/rurales?page=2) – `publisher_indexed`; Rurales-Listing mit Oktoberbelegen im beobachteten Index ([Beleg](https://diariocambio.com.uy/index.php/rurales?page=2)).
**Okt/Nov:** Beide Monate als beobachtete Seitenstände vorhanden. Pagination verschiebt sich mit weiteren Veröffentlichungen.
**Nächster Qualifikationsschritt:** D prüft Pagination und kanonische Artikelpfade auf dem Hauptorigin. E validiert Lokalnachrichten, redaktionelle Eigenanteile und Themenmix.
**Grenzen:** Salto und Paysandú verbreitern die Regionalabdeckung. Eine Staffelung nach Quellenumfang verhindert einen neuen regionalen Schwerpunkt.
**Weitere Quellen:** [Medium und aktuelles Ressortangebot](https://diariocambio.com.uy/) · [November-Lokalmeldungen und Query-Pagination](https://diariocambio.com.uy/locales?page=14) · [Datierte Oktoberbeiträge im Archiv](https://diariocambio.com.uy/index.php/rurales?page=2)

#### P1 · Búsqueda (UY-R04)

**Bestandsbezug:** `uy_busqueda` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Uruguayisches Wochenmedium mit eigener Politik-, Gesellschafts- und Wirtschaftsberichterstattung
**Zusätzliche Scope-Prüfung:** weekly; supplementary rather than daily-volume replacement.
**Befund/Begründung:** Bekannte unregistrierte Hypothese. Erstparteiliche RSS-Dokumentationsseite mit Rubrikfeeds gefunden.
**Eigentum/Unabhängigkeit:** Rechtliche Verlagsgruppe offen.
**Zugang:** Verlag bietet kostenpflichtigen digitalen Gesamtzugang. RSS-Listung als Auffindbarkeitsnachweis behandeln. Stichprobe offener und geschützter Seiten erforderlich.
**Konkret recherchierte Adressen:**
- [rss_directory](https://www.busqueda.com.uy/contenidos/rss.html) – `publisher_indexed`; Verlag verlinkt u. a. Información, Economía und Actualidad. Dies ist die Dokumentationsseite, noch keine XML-URL. ([Beleg](https://www.busqueda.com.uy/contenidos/rss.html)).
**Okt/Nov:** Artikel beider Monate nachgewiesen. RSS-Katalog beweist keine Tiefe zurück bis Oktober.
**Nächster Qualifikationsschritt:** D entnimmt erstparteilich verlinkte Endpunkte bei autorisierter Prüfung. E schätzt frei verfügbare redaktionelle Fließtexte mit separater Teaserstichprobe.
**Grenzen:** Angaben zu RSS sind durch den Verlag dokumentiert. Feedfunktion, Backfill und Volltextmenge offen.
**Weitere Quellen:** [Abonnement für vollständigen digitalen Zugang](https://www.busqueda.com.uy/planes) · [Datiertes Wirtschaftsbeispiel vom 15. Oktober](https://www.busqueda.com.uy/economia/la-tuberia-obstruida-del-financiamiento-hay-limitada-transformacion-los-depositos-credito-n5418134) · [Datiertes Beispiel nationaler Berichterstattung vom 21. November](https://www.busqueda.com.uy/informacion/elecciones-el-bps-el-pit-cnt-busca-evitar-perder-votos-y-el-frente-amplio-se-mueve-invisibilidad-estrategica-n5419607)

#### P1 · El Observador Uruguay (UY-R06)

**Bestandsbezug:** `uy_el_observador` – 0 BODY; 728 2xx
**Disposition:** `scientific_review` · `SCIENTIFIC_REVIEW_EXISTING_BYTES_FIRST`
**Profil:** Nationale allgemeine Tagespresse und Wirtschaft
**Befund/Begründung:** 728 Item-Seiten mit 2xx, 727 DONE_NOT_CORE und 0 BODY-Wörter. paid_teaser 560 und access_unclear 126 als Gründe in der Auswertung.
**Eigentum/Unabhängigkeit:** Uruguayischer Verlag. Kein Zusammenhang mit dem gleichnamigen Medium in Costa Rica unterstellt.
**Zugang:** Das Verlagshaus dokumentiert Member-Angebot und Hinweise beim Erreichen der Gratisgrenze. Keine alternativen Darstellungen zur Umgehung erwägen.
**Konkret recherchierte Adressen:**
- [sitemap](https://www.elobservador.com.uy/sitemap.xml) – `registry_only`; Registrierter in5-Kanal ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [news_sitemap](https://www.elobservador.com.uy/sitemap-news.xml) – `registry_only`; In in5 ergänzter vorhandener News-Sitemap-Kanal. Discovery trotz niedriger CORE Nutzbarkeit nachgewiesen. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
**Okt/Nov:** Neue Meldungen im in5-Zeitfenster nachgewiesen. Für Oktober und November zuerst vorhandene Sicherung und Datumsverteilung prüfen.
**Nächster Qualifikationsschritt:** E qualifiziert Teasererkennung und misst den realen Anteil frei verfügbarer redaktioneller Originaltexte. Zusätzliche Requests erst bei tragfähigem Ergebnis erwägen.
**Grenzen:** Technisch usable im Wellenbericht steht für Experimentextraktor und belegt bei diesem Outlet keine wissenschaftliche Nutzbarkeit.
**Weitere Quellen:** [0 BODY-Wörter und qualifizierende wissenschaftliche Entscheidungen](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/validation/WAVE_IN5_SCIENTIFIC_RESULT_2026-12-14.json) · [728 Item-Seiten, 127 neu und datiert](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md) · [Verlagsangaben für Member und begrenztes Gratisangebot](https://www.elobservador.com.uy/nota/paso-a-paso-como-ser-parte-de-el-observador-member-2019314174345)

#### P2 · LARED21 / La República (UY-R08)

**Bestandsbezug:** `uy_larepublica` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `defer` · `DEFER_NO_ACQUISITION`
**Profil:** Uruguayischer digitaler Nachrichtentitel mit historischen La-República-Bezügen
**Befund/Begründung:** Vorgeschlagener Registereintrag ohne Kanal. Die historische /republica-Rubrik enthält ältere Bestände. Aktuelle Website und redaktionelle Identität bedürfen der Klärung.
**Eigentum/Unabhängigkeit:** Abgleich heutiger Betreiber, Titelkontinuität und eigenredaktionelle Herkunft steht aus.
**Zugang:** Öffentlich indexierte Startseite, kein belastbarer Befund zu stabiler Q4-Volltextausbeute.
**Konkret recherchierte Adressen:**
- [homepage_listing](https://www.lr21.com.uy/) – `publisher_indexed`; Aktuelle Original-Startseite mit jüngeren Überschriften. Noch kein Vorschlag zur Aufnahme oder als historischer Kanal. ([Beleg](https://www.lr21.com.uy/)).
- [section_listing](https://www.lr21.com.uy/categoria/exclusivos) – `publisher_indexed`; Beobachtete Exklusivos-Rubrik, laufende Aktualität und Eigenanteil prüfen. ([Beleg](https://www.lr21.com.uy/categoria/exclusivos)).
**Okt/Nov:** Hinweise auf laufende digitale Inhalte. Konsistenter datierter Oktober-/November-Rücklauf wurde nicht gezeigt.
**Nächster Qualifikationsschritt:** Zuerst Redaktion/Origin und Q4-Eigenbeiträge klären. Nur bei belegtem eigenständigem Angebot einen Intake-Kandidaten bilden.
**Grenzen:** Historischen Titel und heutige Markennutzung nicht automatisch gleichsetzen. Mögliches partizipatives oder fremdes Material gesondert kennzeichnen.
**Weitere Quellen:** [Selbstauskunft der digitalen und partizipativen Plattform](https://www.lr21.com.uy/publica) · [Historische Rubrik mit deutlich älteren Artikeln](https://www.lr21.com.uy/republica)

#### P2 · El País Uruguay (UY-R07)

**Bestandsbezug:** `uy_el_pais` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Landesweite allgemeine Tageszeitung mit Politik, Gesellschaft, Wirtschaft
**Befund/Begründung:** Registriert und in in5 nicht eingeplant. bot_challenge am RSS-Pfad dokumentiert.
**Eigentum/Unabhängigkeit:** Uruguayischer Titel. Eigenständige Identität gegenüber spanischem El País.
**Zugang:** Hold für https://www.elpais.com.uy/rss. Die offizielle FAQ dokumentiert einen kostenpflichtigen digitalen Vollzugang.
**Konkret recherchierte Adressen:**
- [rss](https://www.elpais.com.uy/rss) – `registry_only`; Bekannte und gesperrte Route. Nur Bestandsdokumentation. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json)). Bereits im Register.
**Okt/Nov:** Datiertes Novemberbeispiel belegt. Ein belastbarer Oktober-/November-Kanal ist beim aktuellen Hold nachrangig.
**Nächster Qualifikationsschritt:** Hold-Status ausschließlich nach Projektverfahren überprüfen. Bei autorisierter Neubewertung frei zugängliche redaktionelle Texte separat prüfen.
**Grenzen:** Suchindizierung und die Technologie eines Sitemap-Endpunkts ändern weder Hold noch den Umfang der frei lesbaren Artikel.
**Weitere Quellen:** [URL-spezifischer bot_challenge-Hold](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json) · [Zahlungsmodell und digitaler Vollzugang](https://registro.elpais.com.uy/regfaq.asp) · [Datierte Politikseite vom 12. November](https://www.elpais.com.uy/informacion/politica/juridica-de-presidencia-contradice-a-lustemberg-no-hubo-hechos-nuevos-y-bajar-sancion-a-anestesista-fue-arbitrario)

#### P2 · Montevideo Portal (UY-R09)

**Bestandsbezug:** `uy_montevideo_portal` – 174.611 BODY; 323 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Uruguayisches allgemeines digitales Nachrichtenportal
**Befund/Begründung:** 174.611 von 178.244 BODY-Wörtern in Uruguay. Gut funktionierende Kontrollquelle, Schwerpunkt bei fehlender Quellenbalance.
**Eigentum/Unabhängigkeit:** Montevideo COMM nennt das Portal im Vermarktungsmaterial. Verhältnis zu anderen Rechtsträgern offen.
**Zugang:** Der Verlag beschreibt den RSS-Service als kostenlos und als Artikeldeskription mit Link. Der Feed selbst ist kein BODY.
**Konkret recherchierte Adressen:**
- [rss](https://www.montevideo.com.uy/anxml.aspx?59) – `publisher_indexed`; Verlag dokumentiert Kanal Noticias. Bereits im Register und in in5. ([Beleg](https://www.montevideo.com.uy/Utiles/Las-noticias-de-Montevideo-Portal-en-formato-RSS-uc27383)). Bereits im Register.
- [rss](https://www.montevideo.com.uy/anxml.aspx?58) – `publisher_indexed`; Verlag dokumentiert Información destacada. Bereits im Register und in in5. ([Beleg](https://www.montevideo.com.uy/Utiles/Las-noticias-de-Montevideo-Portal-en-formato-RSS-uc27383)). Bereits im Register.
- [section_listing](https://www.montevideo.com.uy/ultimas-noticias) – `publisher_indexed`; Erstparteiliche Liste, Historientiefe ungeklärt. ([Beleg](https://www.montevideo.com.uy/ultimas-noticias)).
**Okt/Nov:** Novemberartikel belegt. Aktuelle RSS-Kanäle sind keine historischen Archive.
**Nächster Qualifikationsschritt:** Als Kontrollquelle behalten. Deduplizierung der zwei Feeds sowie Eigenbeitrag und Agenturmaterial prüfen. Eine historische Route nur für konkrete noch fehlende Zeitabschnitte prüfen.
**Grenzen:** Mehr Ressortfeeds würden ohne Prüfung bei der Länderbilanz die starke Konzentration verstärken.
**Weitere Quellen:** [174.611 wissenschaftlich gezählte BODY-Wörter](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/validation/WAVE_IN5_SCIENTIFIC_RESULT_2026-12-14.json) · [Verbindet Montevideo COMM und Portal auf Vermarktungsebene](https://www.montevideo.com.uy/publicidad/brochure.pdf#page=15) · [November-Nationalbeitrag im Index](https://www.montevideo.com.uy/Noticias/Mocion-de-censura-contra-Lustemberg-como-es-el-procedimiento-y-cuantos-votos-se-precisan-uc983419)

### Nicaragua (NI) – A

12,45 % des Länderziels (248.934 Wörter, 339 Artikel). Confidencial trägt 78,8 % des Stocks. Oktoberanteil 10,5 %. Despacho 505 hatte einen Origin-Hold. La Prensa fehlt mit Domainwechsel, obwohl auf neuem Host Artikel aus beiden Zielmonaten indexiert sind.

**Strategie:** P0 La Prensa als vorgeschlagene ID auf aktuellem Origin und das paginierte Nación-Listing von Nicaragua Investiga prüfen. Ergänzend Divergentes und Onda Local als gezielte publizistische Ergänzung. Dokumentierte Holds nur über das zugehörige Verfahren klären.

#### P0 · La Prensa (NI-R01)

**Bestandsbezug:** `ni_la_prensa` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Überregionale nicaraguanische Tageszeitung mit Politik, Wirtschaft und Landesnachrichten.
**Befund/Begründung:** Die vorgeschlagene ID hat den alten .com.ni-Origin und keinen Wellenbeitrag. Auf dem neuen Domainnamen erscheinen redaktionelle Artikel mit Datumsangaben aus beiden Zielmonaten.
**Eigentum/Unabhängigkeit:** Der Anbieter seiner digitalen Abonnements ist laut eigener Angabe Grupo Editorial LA PRENSA.
**Zugang:** Digitale Abonnements dokumentiert. Anteil der regulär zugänglichen Volltexte offen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.laprensani.com/2026/10/13/nacionales) – `publisher_indexed`; Indexiertes Ressortlisting. Datum im Listingpfad garantiert keine historische Auswahl. ([Beleg](https://www.laprensani.com/2026/10/13/nacionales)).
- [section_page](https://www.laprensani.com/2026/11/11/nacionales) – `publisher_indexed`; Im Novemberpfad zeigt der Index auch Dezembertexte. Als Discovery-Seed prüfbar, als Monatsarchiv unbestätigt. ([Beleg](https://www.laprensani.com/2026/11/11/nacionales)).
**Okt/Nov:** Einzelartikel für Oktober und November konkret belegt. Abrufbare historische Listings und ihr Ertrag bleiben offen.
**Nächster Qualifikationsschritt:** Fortführung derselben Marken-ID mit dokumentierter Origin-Änderung prüfen. Nach Freigabe öffentlichen Discovery-Kanal und Volltextstichprobe pro Zielmonat bei regulärem Zugriff qualifizieren.
**Grenzen:** Keine neue Outlet-ID für denselben Verlagstitel. Ressort- oder URL-Datum nicht blind als Publikationsdatum übernehmen.
**Weitere Quellen:** [Abonnements und Verlagsangabe](https://www.laprensani.com/terminos-y-condiciones) · [Artikel mit Publikationsdatum 16.10.](https://www.laprensani.com/2026/10/16/economia/3800065-dictadura-ordena-congelar-el-gasto-publico-en-el-2027-aunque-espera-mas-recaudacion-de-impuestos) · [Datierter Landesartikel vom 10.11.](https://www.laprensani.com/2026/11/10/nacionales/3810349-brote-chikungunya-muertes-casos-nicaragua) · [Erstquelle zur eigenen Domainmigration seit 2023](https://www.laprensani.com/2025/03/14/nacionales/3447327-dictadura-bota-los-dominios-ni-de-medios-independientes-en-nicaragua)

#### P0 · Nicaragua Investiga (NI-R02)

**Bestandsbezug:** `ni_nicaragua_investiga` – 26.172 BODY; 50 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Digitales Nachrichtenmedium mit breiter Landesberichterstattung und eigenen Recherchetexten.
**Befund/Begründung:** Der RSS-Kanal lieferte in der Welle nur 50 Artikelanfragen. Das indexierte Nación-Listing ist eine zusätzliche Rücklaufroute für eine bereits produktive Redaktion.
**Eigentum/Unabhängigkeit:** Herausgebergruppe offen.
**Zugang:** Indexierte Artikelbeispiele belegen redaktionelle Inhalte. Live-Volltextquoten der Listenroute sind offen.
**Konkret recherchierte Adressen:**
- [paginated_section](https://nicaraguainvestiga.com/nacion/page/6/) – `publisher_indexed`; Paginierte Ressortliste. Extraktion und tatsächliche Seitentiefe in einer Stichprobe prüfen. ([Beleg](https://nicaraguainvestiga.com/nacion/page/6/)).
**Okt/Nov:** Oktober- und Novemberartikel belegt. Suchergebnisse tieferer Seiten wiederholen teilweise aktuelle Inhalte.
**Nächster Qualifikationsschritt:** Paginierungsfortschritt und neue eindeutige Item-URLs gegenüber Feed messen. Datum aus Artikel und Metadaten abgleichen.
**Grenzen:** Monatsanteil aus Listingseiten ist unbekannt. Wiederholte Inhalte dürfen nicht als neue Seiten gezählt werden.
**Weitere Quellen:** [Artikel vom 26.10.](https://nicaraguainvestiga.com/nacion/175232-ineter-fin-invierno-2026-nicaragua/) · [Indexierter Artikel aus November](https://nicaraguainvestiga.com/nacion/175896-al-menos-35-mujeres-y-ninas-asesinadas-en-nicaragua-en-2026-el-66-de-los-casos-sigue-sin-justicia/) · [50 Item Requests und 50 reguläre 2xx in der Welle](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md)

#### P1 · Artículo 66 (NI-R03)

**Bestandsbezug:** `ni_articulo66` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Digitales Nachrichtenmedium mit nicaraguanischer Landesberichterstattung.
**Befund/Begründung:** Sichtbare datierte Archive sind besonders interessant, falls sich die ursprüngliche Zugriffssperre im vorgesehenen Verfahren klären lässt.
**Eigentum/Unabhängigkeit:** Eigentümergruppe offen. Die Archive zeichnen eigene und Agenturbeiträge aus.
**Zugang:** Oktober-Readiness verzeichnete einen Hold. Passive Suchindexeinstufung ändert ihn nicht.
**Konkret recherchierte Adressen:**
- [archive](https://www.articulo66.com/2026/) – `publisher_indexed`; Indexiertes Jahresarchiv mit Pagination, bereits registrierter Kandidat. ([Beleg](https://www.articulo66.com/2026/)). Bereits im Register.
- [date_archive](https://www.articulo66.com/2026/10/) – `publisher_indexed`; Explizites Oktoberarchiv. ([Beleg](https://www.articulo66.com/2026/10/)).
- [date_archive](https://www.articulo66.com/2026/11/19/) – `publisher_indexed`; Explizites Tagesarchiv für 19.11. ([Beleg](https://www.articulo66.com/2026/11/19/)).
**Okt/Nov:** Oktoberarchiv und November-Tagesarchiv belegt.
**Nächster Qualifikationsschritt:** Ursache und aktuellen Geltungsbereich des Holds intern prüfen. Qualifikation der datierten Archive erst bei formaler Freigabe.
**Grenzen:** Agenturanteil und eindeutige Redaktionstexte sind Stichprobenfragen.
**Weitere Quellen:** [Technischer Hold](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json) · [Eigene November-Berichterstattung](https://www.articulo66.com/2026/11/09/8-noviembre-elecciones-que-nicaraguenses-no-celebraron/)

#### P1 · Despacho 505 (NI-R04)

**Bestandsbezug:** `ni_despacho_505` – 26.689 BODY; 39 2xx
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Digitales nicaraguanisches Medium mit Nachrichten, Recherche und Faktenchecks.
**Befund/Begründung:** 39 Anfragen lieferten 39 2xx. Mindestens ein Origin erhielt in der Welle einen Hold. Gute Artikelqualität eines Teilbestands allein legitimiert keine Erweiterung.
**Eigentum/Unabhängigkeit:** Bezeichnet sich selbst als unabhängig. Gruppenzuordnung nicht weiter abgesichert.
**Zugang:** Wellen-Hold dokumentiert, genaue Ursache und Geltungsbereich intern prüfen.
**Konkret recherchierte Adressen:**
- [rss](https://despacho505.com/feed/) – `registry_only`; Bereits registrierter und in der Welle verwendeter Feed. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
**Okt/Nov:** Novemberartikel sichtbar. Belastbarer alternativer Archivkanal offen.
**Nächster Qualifikationsschritt:** Nur freigegebene Origin-/Kanalpfade ansehen. Wenn kein Hold mehr gilt, einen öffentlichen, publisherseitig verlinkten Rücklaufkanal qualifizieren.
**Grenzen:** Kein zusätzlicher Kanal mit belastbarem Archivnachweis gefunden.
**Weitere Quellen:** [39 Item Requests, 39 2xx und Origin-Hold](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md) · [Datierte redaktionelle Eigenanalyse vom 16.11.](https://despacho505.com/nacionales/71170-barrida-estado-suma-casi-38000-empleos-eliminados-nicaragua/) · [Eigene Darstellung des Redaktionsprofils](https://despacho505.com/nacionales/24999-despacho-505-sexto-aniversario-libertad-de-prensa/)

#### P1 · Divergentes (NI-R06)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Zentralamerikanisches digitales Recherchemedium mit eigenem Ressort Nicaragua.
**Zusätzliche Scope-Prüfung:** investigative, cross-country newsroom; Nicaragua article attribution and genre.
**Befund/Begründung:** Erweitert langformatige Recherche und Hintergrundtexte. Nicaragua-Themen geografisch am Artikel prüfen.
**Eigentum/Unabhängigkeit:** Eigentümergruppe offen.
**Zugang:** Öffentliche Indexbefunde. Zugriff und CORE-Anteil in einer späteren Stichprobe prüfen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.divergentes.com/centroamerica/nicaragua/) – `publisher_indexed`; Länderressort als erster Auswahlkanal. ([Beleg](https://www.divergentes.com/centroamerica/nicaragua/)).
- [section_page](https://www.divergentes.com/reportaje/) – `publisher_indexed`; Datierte Reportagen mit regionaler Themenmischung. ([Beleg](https://www.divergentes.com/reportaje/)).
**Okt/Nov:** Reportagen aus Oktober und November in Listenansicht belegt.
**Nächster Qualifikationsschritt:** Inhaltsprofil und Verlagsbezug präzisieren, Originaltitel und den Nicaragua-Bezug je Artikel erfassen, spanischsprachige Texte von englischen Fassungen trennen.
**Grenzen:** Thematisch enger und längere Formate, daher Ergänzung zum täglichen Nachrichtenangebot.
**Weitere Quellen:** [Liste belegt Nicaragua-Beiträge vom 16.10. und 02.11.](https://www.divergentes.com/reportaje/) · [Verlagseigenes Archiv](https://www.divergentes.com/historias-recientes/)

#### P1 · Confidencial (NI-R05)

**Bestandsbezug:** `ni_confidencial` – 196.073 BODY; 244 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Nicaraguanisches digitales Nachrichten- und Recherchemedium.
**Befund/Begründung:** Einzelquelle mit 196.073 der 248.934 Länderwörter. Rücklauf kann Oktoberabdeckung erhöhen. Mehr Diversität erfordert andere Redaktionen.
**Eigentum/Unabhängigkeit:** Herausgebergruppe in diesem Lauf nicht vollständig geprüft.
**Zugang:** In der Welle beobachtet. Realer Volltextzugang zusätzlicher Routen offen.
**Konkret recherchierte Adressen:**
- [section_page](https://confidencial.digital/nacion/) – `publisher_indexed`; Verlinkt Landesnachrichten mit Datumsangaben. ([Beleg](https://confidencial.digital/nacion/)).
- [section_page](https://confidencial.digital/reportajes/) – `publisher_indexed`; Eigene Rubrik für Recherchetexte mit Beiträgen aus November. ([Beleg](https://confidencial.digital/reportajes/)).
**Okt/Nov:** November-Stichprobe aus Reportajes. Die Sammlung der Druckausgaben trägt keine Q4-Evidenz.
**Nächster Qualifikationsschritt:** Feed und News-Sitemap als Baseline verwenden. Zusatzliste hinsichtlich einzigartiger datierter Q4-Artikel und Quellengewicht prüfen.
**Grenzen:** Nur zusätzlicher Ertrag aus Zielmonaten ist hier priorisiert. Bestehende Dominanz nicht weiter erhöhen.
**Weitere Quellen:** [Indexierte datierte Beiträge am 25.11.](https://confidencial.digital/reportajes/) · [Archiv alter Druckausgaben ist gesondertes Angebot](https://confidencial.digital/nacion/confidencial-inaugura-un-archivo-digital-con-400-ediciones-de-su-revista-impresa/) · [Wellenmessung](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md)

#### P2 · El 19 Digital (NI-R08)

**Bestandsbezug:** `ni_el_19_digital` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Nicaraguanisches Nachrichtenportal mit starker Sichtbarkeit amtlicher Kommunikation.
**Befund/Begründung:** Registrierter Kandidat mit Hold und ohne Wellenbeitrag. Beiträge sollten erst nach klarer Einordnung des Herausgebers und Genres für CORE bewertet werden.
**Eigentum/Unabhängigkeit:** Eigentümergruppe offen. Website verlinkt amtliche Kommunikation und Regierungsdokumente.
**Zugang:** Oktober-Readiness verzeichnete einen Hold.
**Konkret recherchierte Adressen:**
- [homepage_listing](https://www.el19digital.com/) – `publisher_indexed`; Registrierte Startseite, indexiert. ([Beleg](https://www.el19digital.com/)). Bereits im Register.
**Okt/Nov:** Kein belastbarer eigener Artikelrücklauf in beiden Zielmonaten nachgewiesen.
**Nächster Qualifikationsschritt:** Hold prüfen. Im Fall einer Freigabe die Trennung von redaktioneller Berichterstattung und amtlichen Originaltexten dokumentieren.
**Grenzen:** Behördliche PDFs und Pressemitteilungen sind keine geeigneten Ersatzartikel.
**Weitere Quellen:** [Technischer Hold](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json) · [Profil und Rubriken](https://www.el19digital.com/)

#### P2 · Onda Local (NI-R07)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Nicaraguanisches digitales Medium mit lokalem Fokus und Vorgeschichte als Radiosendung.
**Zusätzliche Scope-Prüfung:** radio-origin local digital newsroom; distinguish written articles from audio.
**Befund/Begründung:** Neue regionale Perspektiven. Eigenbeschreibung nennt Menschenrechtsfokus und ein multimediales Profil.
**Eigentum/Unabhängigkeit:** Laut Selbstbeschreibung ursprünglich eine Sendung unter Produktion des CINCO. Heutige Herausgebergruppe offen.
**Zugang:** Suchindex belegt öffentlich sichtbare Artikelseiten. Volltexte und Kanalabdeckung offen.
**Konkret recherchierte Adressen:**
- [homepage_listing](https://ondalocalni.com/) – `publisher_indexed`; Verlagsseite mit Nachrichtenliste. Publikationsdatum und Klickpfade prüfen. ([Beleg](https://ondalocalni.com/)).
**Okt/Nov:** November-Artikelindex; stabiles Oktoberarchiv nicht belegt.
**Nächster Qualifikationsschritt:** Textbeiträge als Artikelkandidaten isolieren. Hörfunk-/Multimediaformat nur nach separater Einordnung berücksichtigen.
**Grenzen:** Niedrigere Priorität für große Mengen allgemeinpolitischer Tagesmeldungen.
**Weitere Quellen:** [Eigenbeschreibung und Mediengeschichte](https://ondalocalni.com/pagina/acerca/) · [Beispiel für einen datiert indexierten eigenen Nachrichtentext aus November](https://ondalocalni.com/noticias/3462-cidh-medidas-cautelares-periodista-presos-politicos-incomunicados/)

### Bolivien (BO) – A

16,56 % des Länderziels (331.149 Wörter, 645 Artikel) aus El Deber und Opinión; 78,8 % der Wörter von El Deber, 10,9 % Oktober. Vorgeschlagene La Razón mit Domainwechsel, bekannte Los Tiempos mit Listing-Regelbedarf, Brújula mit Kanal-/HTTP-Fehler.

**Strategie:** P0 La Razón (aktuelle Domain) und Los Tiempos (allgemeine Paginierung) als fehlende Kernquellen. La Patria (Oruro) und Correo del Sur (Sucre/Chuquisaca) erhöhen regionale Abdeckung. El Potosí und Correo del Sur nicht als zwei unabhängige Verlagsgruppen werten.

#### P0 · La Razón (BO-R01)

**Bestandsbezug:** `bo_la_razon` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Bolivianische nationale Zeitung mit Sitzbezug La Paz und Publikationen in Politik, Wirtschaft und Landesnachrichten.
**Befund/Begründung:** Neue Domain hat indexierte Artikel und redaktionelle Listen aus beiden Zielmonaten. Vorgeschlagene Alt-ID fehlt im Wellenplan.
**Eigentum/Unabhängigkeit:** Herausgeberschaft und Übergang im Register neu belegen.
**Zugang:** Öffentliche Artikelindizierung. Einschränkungen am früheren Host bleiben davon unberührt.
**Konkret recherchierte Adressen:**
- [section_page](https://larazon.bo/categoria/lr-article/) – `publisher_indexed`; Indexiertes Nachrichtenlisting, u. a. 18.11. ([Beleg](https://larazon.bo/categoria/lr-article/)).
- [section_page](https://larazon.bo/lr-article/) – `publisher_indexed`; Indexiertes Nachrichtenlisting, u. a. 16.10. ([Beleg](https://larazon.bo/lr-article/)).
- [sitemap_index](https://larazon.bo/sitemap_index.xml) – `registry_only`; Kandidat für aktuellen Origin bereits im Register. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [rss](https://larazon.bo/feed/) – `third_party_evidenced`; Bereits im Register. Externer Suchindex listet den exakten Feed als Attribution für Beiträge. Live-Funktion unbelegt. ([Beleg](https://echonews.io/news/36779-santa-cruz-teachers-end-hunger-strike-discuss-further-actions)). Bereits im Register.
**Okt/Nov:** Ressortlisten und Einzelartikel mit Oktober-/Novemberbezug. Die Archivabdeckung ist noch ungemessen.
**Nächster Qualifikationsschritt:** Identität und Origin-Wechsel für dieselbe ID bestätigen. Bereits registrierte Feed-/Sitemap-Kandidaten nach Freigabe bevorzugt qualifizieren, öffentliche Ressortlisten als Backup prüfen.
**Grenzen:** Kommentarfeed und alte Domains getrennt behandeln. Keine Aktivierung abgeleitet.
**Weitere Quellen:** [Datiertes Publikationsbeispiel La Paz, 07.11.](https://larazon.bo/nacional/2026/11/07/primer-ano-de-gestion-tras-la-hegemonia-del-mas-paz-movio-el-mapa-politico/) · [Domainwechsel als Reifehindernis](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json)

#### P0 · Los Tiempos (BO-R02)

**Bestandsbezug:** `bo_lostiempos` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Cochabambiner Zeitung mit lokaler und landesweiter Berichterstattung.
**Befund/Begründung:** Registriert und bislang LISTING_NEEDS_RULE. Öffentlich indexierte allgemeine Aktualitätsliste ist breiter als der registrierte Página-Siete-Tag.
**Eigentum/Unabhängigkeit:** Herausgebergruppe offen.
**Zugang:** Indexierte Listen. Volltext und Kanalzugriff nach dem bestehenden Verfahren prüfen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.lostiempos.com/ultimas-noticias) – `publisher_indexed`; Indexierte aktuelle Meldungen. ([Beleg](https://www.lostiempos.com/ultimas-noticias)).
- [paginated_section](https://www.lostiempos.com/actualidad?page=1) – `publisher_indexed`; Index Page 2 mit Datum und Cochabamba-Meldungen. ([Beleg](https://www.lostiempos.com/actualidad?page=1)).
- [paginated_section](https://www.lostiempos.com/actualidad?hellip%3B=&page=21) – `publisher_indexed`; Index Page 22 zeigt Navigation und November. Artefakt-Parameter nicht als Voraussetzung reproduzieren. ([Beleg](https://www.lostiempos.com/actualidad?hellip%3B=&page=21)).
- [rss](https://www.lostiempos.com/rss.xml) – `registry_only`; Feed im Register, aktuelle Funktion nicht verifiziert. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
**Okt/Nov:** Novemberlisten vorhanden. Tiefere Klickfolge und Oktoberabdeckung zu prüfen.
**Nächster Qualifikationsschritt:** Kandidatenregel für öffentliches Aktualitätslisting prüfen. Navigation vom regulären Link aus verfolgen. Titel, Datum und Eigentext auf kleiner Stichprobe erproben.
**Grenzen:** Aktuelle Seitennummern können sich verändern. Suchindexwerte sind keine stabilen Cursor.
**Weitere Quellen:** [Novemberdatum 12.11.](https://www.lostiempos.com/actualidad?page=1) · [LISTING_NEEDS_RULE](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json)

#### P1 · Opinión (BO-R06)

**Bestandsbezug:** `bo_opinion` – 70.080 BODY; 170 2xx
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Cochabamba-Zeitung mit Lokal- und nationaler Berichterstattung.
**Befund/Begründung:** Registrierte RSS-Feeds lieferten 170 Antworten 2xx. Ein Origin erhielt Hold. Verlagshemerothek weist datierte Tageslisten für beide Monate aus.
**Eigentum/Unabhängigkeit:** Herausgeberschaft offen. Hemerothek weist u. a. URGENTE.BO als Zulieferer aus.
**Zugang:** Origin-Hold dokumentiert. Archiv nur nach Klärung und Freigabe testen.
**Konkret recherchierte Adressen:**
- [date_archive](https://www.opinion.com.bo/archive/content/2026/10/10/) – `publisher_indexed`; Indexierte Hemerothek für den 10.10. ([Beleg](https://www.opinion.com.bo/archive/content/2026/10/10/)).
- [date_archive](https://www.opinion.com.bo/archive/content/2026/11/16/) – `publisher_indexed`; Indexierte Hemerothek für den 16.11. ([Beleg](https://www.opinion.com.bo/archive/content/2026/11/16/)).
**Okt/Nov:** Tageslisten für beide Monate belegt.
**Nächster Qualifikationsschritt:** Ursache und Geltungsbereich des Holds intern klären. Nur im zulässigen Rahmen Hemerothek auf Datumsübereinstimmung, Volltexte und Agenturanteil prüfen.
**Grenzen:** Hold bleibt maßgeblich; kein zusätzlicher unabhängiger Korpusertrag aus syndizierten Kopien.
**Weitere Quellen:** [2xx und Origin-Hold für Opinión](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md) · [Zweiter Oktober-Archivtag](https://www.opinion.com.bo/archive/content/2026/10/14/)

#### P1 · La Patria (BO-R05)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Bolivianische Regionalzeitung mit Schwerpunkt Oruro, zugleich nationaler Nachrichtenteil.
**Befund/Begründung:** Neue geografische Abdeckung. Redaktionelle Oktoberartikel und eine verlagseigene Paginierung liegen vor.
**Eigentum/Unabhängigkeit:** Herausgebergruppe offen.
**Zugang:** Indexierte Texte und Rubrikseiten. Technische oder rechtliche Zugänglichkeit unqualifiziert.
**Konkret recherchierte Adressen:**
- [section_page](https://lapatria.bo/enfoque-nacional/) – `publisher_indexed`; Verlagsrubrik mit landesweitem redaktionellen Inhalt. ([Beleg](https://lapatria.bo/enfoque-nacional/)).
- [paginated_section](https://lapatria.bo/categoria/enfoque-nacional/page/55/) – `publisher_indexed`; Paginierungsbeispiel der Rubrik. ([Beleg](https://lapatria.bo/categoria/enfoque-nacional/page/55/)).
- [section_page](https://lapatria.bo/tag/oruro/) – `publisher_indexed`; Regionale Artikelroute für Oruro. ([Beleg](https://lapatria.bo/tag/oruro/)).
**Okt/Nov:** Oktober-Webartikel belegt. Novemberartikel und Archivtiefe noch zu prüfen.
**Nächster Qualifikationsschritt:** Eigenproduzierte redaktionelle Texte in der Webausgabe zählen, Print-/PDF- und Audioelemente getrennt behandeln.
**Grenzen:** Herkunft und eventuelle Gruppenzugehörigkeit noch erfassen.
**Weitere Quellen:** [Oruro-Bericht veröffentlicht 04.10.](https://lapatria.bo/cultura-viva/tradiciones/oruro-conmemora-anos-revolucion-octubre/) · [Separate Druckausgaben mit Oktoberterminen](https://lapatria.bo/seccion/edicion-impresa/page/4/)

#### P1 · Brújula Digital (BO-R03)

**Bestandsbezug:** `bo_brujula_digital` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Nach Eigenbeschreibung unabhängige generalistische bolivianische Digitalzeitung.
**Befund/Begründung:** Registrierte Standardkanäle waren im Oktober nicht einsatzbereit. Politikseiten geben eine alternative redaktionelle Liste.
**Eigentum/Unabhängigkeit:** Selbstdarstellung als unabhängig. Eigentümergruppe nicht weiter abgesichert.
**Zugang:** CHANNEL_HTTP_ERROR laut Readiness. Indexierter Text ist kein Beleg, dass der registrierte Kanal vom Bot erreichbar ist.
**Konkret recherchierte Adressen:**
- [section_page](https://brujuladigital.net/politica/) – `publisher_indexed`; Öffentlich indexierte Politikliste mit Zeitangaben. ([Beleg](https://brujuladigital.net/politica/)).
- [rss](https://brujuladigital.net/rss.xml) – `registry_only`; Im Register, Oktober-HTTP-Fehler der Kanalqualifizierung beachten. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [sitemap](https://brujuladigital.net/sitemap-news.xml) – `registry_only`; Im Register, Oktober-HTTP-Fehler der Kanalqualifizierung beachten. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
**Okt/Nov:** Konkrete redaktionelle Artikel an 11.10. und 02.11. Index enthält auch EFE-Artikel.
**Nächster Qualifikationsschritt:** Erst Fehlerursache ohne Annahme eines Zugriffsumwegs überprüfen. Standardkanäle und zusätzliche Rubrikliste nach Freigabe bewerten, Byline-/Syndikationsanteil messen.
**Grenzen:** Erreichbarkeit, Archive und Umfang des Eigenmaterials sind offen.
**Weitere Quellen:** [Redaktionsprofil](https://brujuladigital.net/acerca-de-nosotros/) · [Eigener Oktoberartikel](https://brujuladigital.net/sociedad/2026/10/11/dia-de-la-mujer-boliviana-solo-el-9-de-los-municipios-tiene-una-alcaldesa-y-la-democracia-pierde-legitimidad-67609) · [Eigener Novemberartikel](https://brujuladigital.net/sociedad/2026/11/02/emergencia-por-el-nino-la-sequia-ya-golpea-a-63-municipios-y-el-gobierno-preve-otros-desastres-climaticos-68595)

#### P1 · Correo del Sur (BO-R04)

**Bestandsbezug:** `bo_correo_del_sur` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionalzeitung für Sucre und Chuquisaca mit lokaler, nationaler und internationaler Berichterstattung.
**Befund/Begründung:** Früher ohne belegten Kanal erfasst. Verlagsseitiges Local-Listing plus datierte Eigenproduktion identifiziert.
**Eigentum/Unabhängigkeit:** Verlagshinweis Editora del Sur S.R.L. Gemeinsames Vermarktungsdokument mit El Potosí. Nicht als zwei unabhängige Verlagsgruppen rechnen.
**Zugang:** Indexierter redaktioneller Text. Flyout-Abos, technische Erreichbarkeit und Rechtefreigabe offen.
**Konkret recherchierte Adressen:**
- [section_page](https://correodelsur.com/local) – `publisher_indexed`; Verlagsliste Sucre/Chuquisaca als öffentliche Route. ([Beleg](https://correodelsur.com/local)).
**Okt/Nov:** Redaktionelle Artikel für Oktober und November konkret belegt. Q4-2026-Archivkanal bleibt offen.
**Nächster Qualifikationsschritt:** Paginierung und Redaktionstext prüfen, dann neue regionale Quelle mit sauberem Canonical- und Datumsprofil qualifizieren.
**Grenzen:** Bekannter Kandidat außerhalb des Registers. Archivtiefe und Quellenmix offen.
**Weitere Quellen:** [Datiertes Lokalmaterial 01.11.](https://correodelsur.com/local/20261101/sucre-honra-a-sus-difuntos.html) · [Redaktionelle Gesellschaftsmeldung 27.11.](https://correodelsur.com/sociedad/20261127/lluvias-superan-en-40-la-media-de-noviembre.html) · [Gemeinsame Vermarktung Correo del Sur/El Potosí](https://simpe.oep.org.bo/storage/medios/m-77/acreditaciones/785/492a923d__tarifas-correo-2.pdf#page=1) · [Artikel vom 15.10.](https://correodelsur.com/politica/20261015/campesinos-ratifican-marcha-hacia-la-paz.html) · [Ein indexierter Verlagskalender hat für Oktober/November in der gefundenen Ansicht keine Tageslinks und belegt keinen Q4-2026-Archivkanal.](https://hemeroteca.correodelsur.com/)

#### P2 · El Potosí (BO-R07)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Bolivianische Regionalzeitung mit Schwerpunkt Potosí und nationalen Meldungen.
**Befund/Begründung:** Geografische Ergänzung zur Sucre-Berichterstattung, allerdings möglicher gemeinsamer Verlag mit Correo del Sur.
**Eigentum/Unabhängigkeit:** Editora del Sur S.R.L. in der Eigendarstellung. Gemeinsame Vermarktung mit Correo del Sur dokumentiert.
**Zugang:** Homepage und einzelne Seiten sind indexiert. Verlagsdarstellung zeigt, dass manche Seiten nur Anrisse enthalten können.
**Konkret recherchierte Adressen:**
- [section_page](https://elpotosi.net/local/) – `publisher_indexed`; Regionale, indexierte Liste. ([Beleg](https://elpotosi.net/local/)).
- [date_archive](https://elpotosi.net/hemeroteca/local/20260615) – `publisher_indexed`; Historischer Pfad zeigt im Index neuere Artikel. Datumsfilterfunktion unbestätigt. ([Beleg](https://elpotosi.net/hemeroteca/local/20260615)).
**Okt/Nov:** Kein belastbares Q4-Archivbeispiel für Oktober/November in dieser Stichprobe.
**Nächster Qualifikationsschritt:** Verlagsidentität und eigenständige Redaktion klären. Öffentliche Listen auf eigene Volltexte und Q4-Abruf prüfen.
**Grenzen:** Mit Correo del Sur gruppieren, solange Verlagsunabhängigkeit nicht belegt ist.
**Weitere Quellen:** [Verlagsangabe und Beispiel für Web-/Druckabgrenzung](https://elpotosi.net/cultura/20200329_el-potosi-le-ofrece-su-primera-edicion-digital-completa.html) · [Gemeinsame Vermarktung](https://simpe.oep.org.bo/storage/medios/m-77/acreditaciones/785/492a923d__tarifas-correo-2.pdf#page=1)

#### P2 · Urgente.bo (BO-R08)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Bolivianische Digitalnachrichten mit nationaler Tagesberichterstattung.
**Befund/Begründung:** Zusätzlicher Ursprung unabhängiger News-Beiträge möglich. Beiträge erscheinen auch in der Hemerothek von Opinión; Dopplungen beachten.
**Eigentum/Unabhängigkeit:** Eigentümergruppe offen. Zulieferung bei Opinión als Überschneidung sichtbar.
**Zugang:** Indexbefunde, Regeln und reguläre Extraktion noch offen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.urgente.bo/tendencias) – `publisher_indexed`; Verlagsliste indexiert. Themenmix prüfen. ([Beleg](https://www.urgente.bo/tendencias)).
**Okt/Nov:** Oktoberartikel belegt, Novemberarchiv offen.
**Nächster Qualifikationsschritt:** Reguläre allgemeine Nachrichtenroute und Verlagsbezug klären, syndizierte Überschneidung mit Opinión messen.
**Grenzen:** Belegte Rubrik ist noch kein vollständiges Nachrichtenarchiv.
**Weitere Quellen:** [Eigener Artikel vom 21.10.](https://www.urgente.bo/noticia/senamhi-el-pais-entra-temporada-de-lluvias-se-intensificaran-entre-noviembre-y-diciembre) · [Attribution URGENTE.BO bei Opinión](https://www.opinion.com.bo/archive/content/2026/10/10/)

### El Salvador (SV) – A

17,49 % des Länderziels (349.846 Wörter, 629 Artikel). El Diario de Hoy trägt 85,7 %, daneben Diario Co Latino. Nur diese beiden waren im Wellenplan. Novemberanteil 19,6 %.

**Strategie:** P0 Diario El Mundo und La Prensa Gráfica für weitere Tagesredaktionen. Co Latino über ein alternatives Ressortlisting erweitern, El Faro und Factum als eigenständige Recherchen mit ausgewiesener Textsorte. Diario El Salvador vorwiegend als Profil- und Eigentümerprüfung behandeln.

#### P0 · Diario El Mundo (SV-R01)

**Bestandsbezug:** `sv_diario_el_mundo` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Salvadorianische Tageszeitung mit nationalen Politik-, Wirtschafts- und Gesellschaftsnachrichten.
**Befund/Begründung:** Bekannt, registriert, LISTING_NEEDS_RULE. Datum und ältere paginierte Landesrubrik auf mehreren indexierten Seiten konkret belegt.
**Eigentum/Unabhängigkeit:** Herausgebergruppe offen.
**Zugang:** Öffentlich indexierte Rubrik mit datierten Artikeln. Aktuelle Abrufregeln und Volltextzugang offen.
**Konkret recherchierte Adressen:**
- [section_page](https://diario.elmundo.sv/nacionales) – `publisher_indexed`; Bereits registriertes Startlisting für Landesnachrichten. ([Beleg](https://diario.elmundo.sv/nacionales)). Bereits im Register.
- [paginated_section](https://diario.elmundo.sv/nacionales?page=29) – `publisher_indexed`; Indexierte Beispielseite mit Artikel vom 16.10. ([Beleg](https://diario.elmundo.sv/nacionales?page=29)).
- [paginated_section](https://diario.elmundo.sv/Nacionales?page=18) – `publisher_indexed`; Indexierte Beispielseite mit Artikel vom 10.11.; Groß-/Kleinschreibung als Alias prüfen. ([Beleg](https://diario.elmundo.sv/Nacionales?page=18)).
**Okt/Nov:** Oktober und November auf konkreten paginierten Seiten indexiert. Aktuelle Seitenpositionen können sich seit Indexierung verschoben haben.
**Nächster Qualifikationsschritt:** Begrenzte neue Kandidatenregel mit Paginierungsfortschritt, Canonical-Dedupe und Publikationsdatum testen. CORE-Volltextstichproben in beiden Monaten.
**Grenzen:** Listing-Auswahl ordnet Artikel nur anhand verifizierbarer Datumsfelder zu.
**Weitere Quellen:** [LISTING_NEEDS_RULE](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json) · [Hauptseite zeigt unterschiedliche Ressorts und datierte Nachrichten](https://diario.elmundo.sv/)

#### P0 · La Prensa Gráfica (SV-R02)

**Bestandsbezug:** `sv_la_prensa_grafica` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Nationale salvadorianische Zeitung mit allgemeiner Landesberichterstattung.
**Befund/Begründung:** Vorgeschlagene ID bisher ohne Erwerbskanal. Redaktionelle Rubrik und thematisches Listing mit Oktober- und Novemberbelegen.
**Eigentum/Unabhängigkeit:** Grupo LPG laut eigenem Newsletterangebot. Marken des Gruppenangebots getrennt kennzeichnen.
**Zugang:** Kiosko- und Newsletterzugang getrennt vom öffentlichen Artikelweb behandeln. Reguläre Artikelbezugskonditionen offen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.laprensagrafica.com/seccion/elsalvador) – `publisher_indexed`; Indexierte allgemeine Landesrubrik. ([Beleg](https://www.laprensagrafica.com/seccion/elsalvador)).
- [section_page](https://www.laprensagrafica.com/gobierno-de-el-salvador-t302750) – `publisher_indexed`; Belegtes Themenlisting mit Artikel vom 08.10. Eingeschränkte Themenabdeckung. ([Beleg](https://www.laprensagrafica.com/gobierno-de-el-salvador-t302750)).
- [section_page](https://www.laprensagrafica.com/seccion/cultura) – `publisher_indexed`; Kulturrubrik mit Novemberdatum, ergänzend. ([Beleg](https://www.laprensagrafica.com/seccion/cultura)).
**Okt/Nov:** 08.10. über Politik-Tag, 06.11. über Kultur und 29.11. über Verlags-Byline sichtbar. Ein vollständiges öffentliches Monatsarchiv ist offen.
**Nächster Qualifikationsschritt:** Öffentliche Hauptressorts qualifizieren, datierte Artikellinks und Fulltext-Zugänglichkeit messen. Verlagsgruppe und Syndikation erfassen.
**Grenzen:** Keine öffentliche RSS-/Sitemap-URL als verifiziert aufgefunden. Kiosko ist kein Ersatz für öffentliche Artikellinks.
**Weitere Quellen:** [Indexierte Verlags-Byline mit Artikel vom 29.11.](https://www.laprensagrafica.com/staff/lpg) · [Eigenbezeichnung Grupo LPG und Titelangebot](https://boletines.laprensagrafica.com/registro)

#### P1 · Diario La Huella (SV-R08)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Salvadorianisches digitales Tagesnachrichtenmedium mit nationalen Politik- und Gesellschaftsmeldungen.
**Befund/Begründung:** Zusätzliche allgemeine Berichterstattung und konkrete Weblisten aus beiden Zielmonaten. Vor einer Empfehlung für den CORE-Bestand redaktionelle Eigenleistung und Herausgeber prüfen.
**Eigentum/Unabhängigkeit:** Herausgebergruppe offen. Unabhängigkeit von bestehenden Gruppen nicht als belegt gewertet.
**Zugang:** Öffentliche Indexbefunde. Zugriff und CORE-Volltextstichprobe noch offen.
**Konkret recherchierte Adressen:**
- [rss](https://diariolahuella.com/feed) – `third_party_evidenced`; Exakter Feed am Publikationshost von Drittverzeichnis genannt. ([Beleg](https://rss.feedspot.com/el_salvador_news_rss_feeds/)).
- [section_page](https://diariolahuella.com/nacionales/) – `publisher_indexed`; Verlagsrubrik mit Datumsangaben, im Index z. B. 19.11. ([Beleg](https://diariolahuella.com/nacionales/)).
- [section_page](https://diariolahuella.com/blog/) – `publisher_indexed`; Aktualitätsliste mit Indexbeispiel 13.10. ([Beleg](https://diariolahuella.com/blog/)).
**Okt/Nov:** Datiertes Material aus beiden Monaten in getrennten Indexansichten. Navigierbarkeit des vollständigen Zeitraums offen.
**Nächster Qualifikationsschritt:** Impressum und redaktionelle Arbeitsweise prüfen. Nach Freigabe den Feed und ein öffentliches Rubriklisting auf eindeutige datierte Artikel, CORE und Syndikation testen.
**Grenzen:** Eigenproduktion, Verlagsbezug, Überschneidung mit politischen und amtlichen Meldungen sowie Volltextquote noch nicht quantifiziert.
**Weitere Quellen:** [Verlagshauptseite mit datierten Rubriken](https://diariolahuella.com/) · [Datiertes Novemberlisting](https://diariolahuella.com/nacionales/) · [Datiertes Oktoberlisting](https://diariolahuella.com/blog/) · [Drittbeleg für Feed](https://rss.feedspot.com/el_salvador_news_rss_feeds/)

#### P1 · Periódico El País (Santa Ana) (SV-R07)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Salvadorianische Zeitung mit ausgeprägter Regionalberichterstattung aus Santa Ana und dem Westen.
**Befund/Begründung:** Ergänzt Hauptstadt- und Landesmedien um namentlich gezeichnete Regionalmeldungen. Öffentlich belegtes Feed-Signal.
**Eigentum/Unabhängigkeit:** Herausgebergruppe offen. Identität über Ort, kanonischen Host und Redaktion überprüfen, um gleichnamige Zeitungen zu unterscheiden.
**Zugang:** Index und Drittverzeichnis vorhanden. Autorisierte reguläre Zugriffsstichprobe ausstehend.
**Konkret recherchierte Adressen:**
- [rss](https://elpais.com.sv/feed) – `third_party_evidenced`; Drittverzeichnis nennt exakte Feed-Route am Publikationshost. ([Beleg](https://rss.feedspot.com/el_salvador_news_rss_feeds/)).
- [paginated_section](https://elpais.com.sv/page/2/?Itemid=39&id=402&option=com_content&task=view) – `publisher_indexed`; Indexiertes Paginierungsbeispiel. Alte Queryparameter als mögliche Aliasse behandeln. ([Beleg](https://elpais.com.sv/page/2/?Itemid=39&id=402&option=com_content&task=view)).
**Okt/Nov:** November und namentliche Eigenberichterstattung belegt. Stabiler Rücklauf im Oktober noch offen.
**Nächster Qualifikationsschritt:** Feed zuerst prüfen, anschließend eventuelle verlagseigene Paginierung. Regionale Berichte und Wiederveröffentlichungen unterscheiden.
**Grenzen:** Feedverzeichnis allein belegt weder Publikationshistorie noch Live-Funktion. Thematische Breite und Volumen ungemessen.
**Weitere Quellen:** [Indexierte Verlagsliste mit datierten Beiträgen und Bezug Santa Ana am 25.11.](https://elpais.com.sv/?Itemid=39&id=402&option=com_content&task=view) · [Drittbeleg für Feed-URL](https://rss.feedspot.com/el_salvador_news_rss_feeds/)

#### P1 · Revista Factum (SV-R06)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Salvadorianisches digitales Recherche- und Hintergrundmagazin.
**Zusätzliche Scope-Prüfung:** investigative magazine; supplementary genre.
**Befund/Begründung:** Geografische und verlegerische Diversifizierung möglich. Eigene Reportagen und namentliche Bylines belegt.
**Eigentum/Unabhängigkeit:** Herausgeber-/Verlagsgruppe und Partnerpublikationen vor Registrierung dokumentieren.
**Zugang:** Indexierte öffentliche Texte. Volltextausbeute und Zugang reglementiert zu prüfen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.revistafactum.com/tag/el-salvador/) – `publisher_indexed`; Indexiertes Landestag-Archiv. ([Beleg](https://www.revistafactum.com/tag/el-salvador/)).
- [homepage_listing](https://www.revistafactum.com/) – `publisher_indexed`; Öffentlich indexierte redaktionelle Liste aktueller Recherchen. ([Beleg](https://www.revistafactum.com/)).
**Okt/Nov:** Datierte redaktionelle Webartikel aus beiden Zielmonaten. Ein lückenloses Q4-Archiv ist offen.
**Nächster Qualifikationsschritt:** Reportagegenre und Attribution einschließlich Co-Publikation erfassen. Gezielt als ergänzenden Teil des Landesprofils qualifizieren.
**Grenzen:** Andere Publikationsfrequenz und Textsorten als bei einer Tageszeitung.
**Weitere Quellen:** [Namentlich gezeichneter Artikel 19.11.](https://www.revistafactum.com/el-retorno-de-los-funes-bukele/) · [Novemberpublikation mit Partner-Byline zur Abgrenzung möglicher Co-Publikation](https://www.revistafactum.com/opacidad-chaparral/) · [Datiertes Eigenprofil vom 19.10.](https://www.revistafactum.com/cecibel-romero-la-maestra-del-periodismo-de-datos-que-no-dejo-de-reportear/)

#### P1 · El Faro (SV-R03)

**Bestandsbezug:** `sv_el_faro` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Salvadorianisch-zentralamerikanische digitale Investigativzeitung mit Hintergrundtexten, Kommentaren, Podcasts und Interviews.
**Zusätzliche Scope-Prüfung:** investigative/region-wide; country attribution and genre.
**Befund/Begründung:** Früher ohne belegten Erwerbskanal. Verlagsarchiv und konkrete Monatseditionen sind indexiert.
**Eigentum/Unabhängigkeit:** Verwaltungs- und Rechtsstruktur seit 2023 laut Berichterstattung in Costa Rica. Inhaltlichen Länderbezug am Artikel prüfen.
**Zugang:** Zugriffsregeln für beide offiziellen Hosts zu klären. Suchindex zeigt gemischte Beitragsformate.
**Konkret recherchierte Adressen:**
- [archive](https://elfaro.net/es/archivo) – `publisher_indexed`; Verlagseigenes spanischsprachiges Archiv. ([Beleg](https://elfaro.net/es/archivo)).
- [date_archive](https://beta.elfaro.net/edicion/edicion-2026-oct-01) – `publisher_indexed`; Konkrete Oktoberausgabe. ([Beleg](https://beta.elfaro.net/edicion/edicion-2026-oct-01)).
- [date_archive](https://beta.elfaro.net/edicion/edicion-2026-nov-01) – `publisher_indexed`; Konkrete Novemberausgabe. ([Beleg](https://beta.elfaro.net/edicion/edicion-2026-nov-01)).
**Okt/Nov:** Beide Monatseditionen konkret belegt. Editionseintrag und Publikationsdatum des Artikels auseinanderhalten.
**Nächster Qualifikationsschritt:** Länder- und Sprachfilter getrennt anwenden. Alt- und Beta-Canonical-Dedupe, Artikeltypen und institutionelle Herkunft prüfen.
**Grenzen:** Als journalistische Ergänzung wertvoll. Kommentare, Medienpakete und Podcasts separat behandeln. Niedrigere Eignung als Quelle für Tagesausbeute.
**Weitere Quellen:** [Verwaltungsumzug 2023](https://elpais.com/internacional/2023-04-14/el-faro-traslada-a-costa-rica-su-estructura-legal-y-administrativa-ante-el-acoso-del-gobierno-de-nayib-bukele.html) · [Archiv und Landesressorts](https://elfaro.net/es/archivo)

#### P1 · Diario Co Latino (SV-R04)

**Bestandsbezug:** `sv_diario_co_latino` – 49.875 BODY; 51 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Salvadorianische Tageszeitung mit eigenständiger landesweiter Berichterstattung.
**Befund/Begründung:** Die Welle stellte 51 Item Requests über den RSS-Kanal mit zehn Einträgen. Das Webressort offeriert einen ergänzenden Kandidatenkanal.
**Eigentum/Unabhängigkeit:** Herausgebergruppe offen.
**Zugang:** 2xx-Erfahrungswerte für vorhandenen Feed. Listenroute gesondert prüfen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.diariocolatino.com/category/nacionales/) – `publisher_indexed`; Indexierte HTML-Kategorie mit datierten Meldungen. ([Beleg](https://www.diariocolatino.com/category/nacionales/)).
**Okt/Nov:** 14.11. im HTML-Ressort sichtbar. November-PDF-Druckausgaben vorhanden, für diesen Weg keine Ersatzevidenz für HTML-Artikel.
**Nächster Qualifikationsschritt:** Navigations-/Paginierungsregel gegen Feed testen, HTML-Texte und PDF-, Multimedia- und Printduplikate auseinanderhalten.
**Grenzen:** Oktoberabdeckung und Mehrertrag gegenüber Feed ungemessen.
**Weitere Quellen:** [Datiertes Rubrikbeispiel zeigt auch Multimedia](https://www.diariocolatino.com/resumen-de-la-primera-semana-de-noviembre-2026/) · [51 Item Requests und 51 Antworten 2xx](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md)

#### P2 · Diario El Salvador (SV-R05)

**Bestandsbezug:** `sv_diario_el_salvador` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Tageszeitung mit nationalem Ressort und Erklärprofil für Berichterstattung über Salvador.
**Zusätzliche Scope-Prüfung:** state-backed title; separate publisher stratum.
**Befund/Begründung:** Bekannte Hypothese außerhalb des Registers bisher ohne belegten Kanal. Der öffentliche kanonische Host hat indexierte Selektion mit Cursor-Navigation.
**Eigentum/Unabhängigkeit:** Herausgeber-/Finanzierungsstruktur offen. Das eigene Profil betont die Transformation des Landes; Proben auf eigenständig redigierte Texte und Behördenmaterial ausrichten.
**Zugang:** Indexbelege auf öffentlichem Host. Für die spätere Prüfung ausschließlich reguläre Route des öffentlichen Hosts.
**Konkret recherchierte Adressen:**
- [paginated_section](https://diarioelsalvador.com/seccion/depais?after=YXJyYXljb25uZWN0aW9uOjg3MDc5NQ%3D%3D) – `publisher_indexed`; Datiertes Listing mit Einträgen vom 30.10. Cursor ist ein Beispiel, kein stabiler Seed. ([Beleg](https://diarioelsalvador.com/seccion/depais?after=YXJyYXljb25uZWN0aW9uOjg3MDc5NQ%3D%3D)).
- [paginated_section](https://diarioelsalvador.com/seccion/depais?after=YXJyYXljb25uZWN0aW9uOjg3MTg3NA%3D%3D) – `publisher_indexed`; Datiertes Listing mit Einträgen vom 02.11. Cursor ist ein Beispiel. ([Beleg](https://diarioelsalvador.com/seccion/depais?after=YXJyYXljb25uZWN0aW9uOjg3MTg3NA%3D%3D)).
**Okt/Nov:** Oktober und November am öffentlichen Host belegt.
**Nächster Qualifikationsschritt:** Zurückgestellte Kandidatur nach Klärung von Eigentümergruppe und originärer journalistischer Produktion. Eventuell freigegebene öffentliche Navigation abschnittsweise erproben.
**Grenzen:** CMS-/Dev-Spiegel sind keine routbaren Akquisitionsquellen.
**Weitere Quellen:** [Selbstauskunft zum publizistischen Profil](https://cms.diarioelsalvador.com/acerca-de-nosotros) · [Öffentliche Eigendarstellung](https://diarioelsalvador.com/depais/cuatro-anos-contando-el-otro-lado-de-la-historia/583175)

### Kuba (CU) – B

477.994 BODY-Wörter bei 622 Dokumenten (23,9 %). 14ymedio und Havana Times tragen 456.883 Wörter (95,6 %). Nur drei Quellen in der Welle und die übrig bleibende Quelle Trabajadores lieferte 22 Abrufe, null frisch datierte und null Flag-freie Ergebnisse. Monatsschnitt 17,1 % Oktober, 42,6 % November, 40,3 % Dezember.

**Strategie:** Zuerst Diario de Cuba auf belastbarer Origin und das datierte CiberCuba-Archiv prüfen. 14ymedio und Havana Times nach Datum, Genre und Originalbeitrag auswerten. Offizielle Presse in einem eigenen Quellenstratum prüfen. Kuba-Bezug, Redaktions-/Trägersitz, Artikel-Dateline und Diasporathemen getrennt dokumentieren. CubaNet-Hold und elTOQUE-Nutzungsbedingungen respektieren.

#### P0 · CiberCuba (CU-R02)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Digitales Nachrichtenportal zu Kuba und kubanischen Communities, gegründet im Exil
**Zusätzliche Scope-Prüfung:** exile/transnational portal; original reporting, aggregation/agency share and country attribution before admission.
**Befund/Begründung:** Tagesarchive adressieren die Monatslücke direkt. Redaktionelle Herkunft und Wiederverwendung je Artikel prüfen.
**Eigentum/Unabhängigkeit:** Eigentümer nach Verlagsangabe Malecón Media Group S.L., Valencia, Spanien. Für CU nur geeignete Artikel nach expliziter Sprach- und Kuba-Zuordnung.
**Zugang:** Archiv und Artikel waren indexiert. Zugriff, Nutzung und Volltextquote technisch offen.
**Konkret recherchierte Adressen:**
- [archive](https://www.cibercuba.com/archivo/2026/) – `publisher_indexed`; Jahrgang mit Monatsnavigation inklusive Oktober und November. ([Beleg](https://www.cibercuba.com/archivo/2026/)).
- [archive](https://www.cibercuba.com/archivo/2026/10/03/) – `publisher_indexed`; Datierte Tagesliste 3. Oktober. ([Beleg](https://www.cibercuba.com/archivo/2026/10/03/)).
- [archive](https://www.cibercuba.com/archivo/2026/11/01/) – `publisher_indexed`; Datierte Tagesliste 1. November. ([Beleg](https://www.cibercuba.com/archivo/2026/11/01/)).
**Okt/Nov:** Datierte Tageslisten aus beiden Monaten. Tiefe und Vollständigkeit des Archivs noch zu messen.
**Nächster Qualifikationsschritt:** Kleine Archivstichprobe je Monat, Byline-/Primärquellenkontrolle, Texte gegen Diario de Cuba, CubaNet und offizielle Kommuniqués deduplizieren.
**Grenzen:** Die Redaktion beschreibt einen Mix aus eigenen Beiträgen und Bezugnahmen auf andere Medien. Artikel des Auslands- und Unterhaltungsmixes separat bewerten.
**Weitere Quellen:** [Gründungsort, Eigentümer, Redaktion und Beschreibung der Quellenvielfalt](https://www.cibercuba.com/quienes-somos) · [Datiertes Beispiel mit Redaktionsbyline](https://www.cibercuba.com/noticias/2026-11-18-u1-e74-s27061-nid346023-regimen-cubano-aprueba-plan-introducir-inteligencia) · [Impressum nennt Malecón Media Group SL und enthält Nutzungsbedingungen](https://www.cibercuba.com/politica-de-privacidad)

#### P0 · Diario de Cuba (CU-R01)

**Bestandsbezug:** `cu_diario_de_cuba` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Spanischsprachige digitale Redaktion, Kuba-Berichterstattung aus und über Kuba
**Zusätzliche Scope-Prüfung:** exile/transnational; publisher seat and editorial country separate.
**Befund/Begründung:** Die Hauptdomain und Nachrichtenrubrik sind belegt. Im Oktober-Inventar fehlte die Origin.
**Eigentum/Unabhängigkeit:** Betreiber laut eigenen Bedingungen Diario de Cuba unter spanischem Rechtsrahmen. Redaktionelle Kuba-Zuordnung, Standort und Artikel-Dateline getrennt führen.
**Zugang:** Nutzungsbedingungen sind veröffentlicht. Rechte- und Zugangsprüfung vor einer Liveprobe.
**Konkret recherchierte Adressen:**
- [section_page](https://diariodecuba.com/cuba) – `publisher_indexed`; Ressort mit mehreren redaktionellen Beiträgen sowie Videoformaten. ([Beleg](https://diariodecuba.com/cuba)).
**Okt/Nov:** November am 18.11. durch einen Artikel belegt. Oktober und Rückwärtspaginierung offen.
**Nächster Qualifikationsschritt:** Identität und Origin im Review ergänzen. Autorisierte kleine Probe der Cuba-Rubrik mit Spanish-Text-, Video- und Dateline-Trennung.
**Grenzen:** Frequenz und historische Tiefe der Rubrik sind offen. Auslands- und Videoanteil im selben Ressort sichtbar.
**Weitere Quellen:** [Betreiber, Domain und Bedingungen](https://diariodecuba.com/terminos-y-condiciones.html) · [Kuba-Bericht vom 18. November mit Dateline La Habana](https://diariodecuba.com/cuba/1795021257_69911.html)

#### P0 · 14ymedio (CU-R03)

**Bestandsbezug:** `cu_14ymedio` – 261.373 BODY; 377 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Unabhängige digitale Kuba-Zeitung mit Nachrichten, Reportagen und Analysen
**Befund/Begründung:** 261.373 Wörter und 391 Dokumente im Quartalsbestand. 104 von 377 2xx-Seiten ohne Flag im Wellenreport, darunter 377 experimentell nutzbar. Neue route nur gegen den Bestand testen.
**Eigentum/Unabhängigkeit:** Unabhängige Redaktion laut Verlagsprofil, Gründungs-/Redaktionsrolle Yoani Sánchez. Dateline auf den Artikel beziehen.
**Zugang:** Beobachtete Quelle laut Wellenreport. Bestehende Regeln der überwachten Quelle gelten.
**Konkret recherchierte Adressen:**
- [section_page](https://www.14ymedio.com/localizacion/cuba/) – `publisher_indexed`; Verlagsseitige Ortsliste als Kandidat gegen bestehende /cuba-Rubrik. ([Beleg](https://www.14ymedio.com/localizacion/cuba/)).
- [tag_listing](https://www.14ymedio.com/temas/noticias-sobre-cuba/) – `publisher_indexed`; Themenliste mit Nachrichten über Kuba. ([Beleg](https://www.14ymedio.com/temas/noticias-sobre-cuba/)).
**Okt/Nov:** Ausgaben vom 16.10. und 13.11. in PDF-Auswahl. Diese dienen als Datumsbelege.
**Nächster Qualifikationsschritt:** Bestehende RSS-/Cuba-Routen im Replay neben Ortsliste vergleichen. Flag-Ursachen stratifizieren und Video-, Podcast- sowie PDF-Einträge separat zählen.
**Grenzen:** Inkrementelle Reichweite der Listen und historische HTML-Artikelabdeckung offen.
**Weitere Quellen:** [An Sichtstichtag beide Monate in redaktioneller PDF-Auswahl angezeigt](https://www.14ymedio.com/blogs/edicion-impresa-de-14ymedio/) · [Beispiel für Video-/Podcast-Klasse im Cuba-Pfad](https://www.14ymedio.com/cuba/video-ext-cafecito-informativo-viernes-13-noviembre_7_1133148.html)

#### P1 · Granma (CU-R05)

**Bestandsbezug:** `cu_granma` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Offizielles Organ des Zentralkomitees des PCC, spanischsprachige Inlandsberichterstattung
**Zusätzliche Scope-Prüfung:** official party newspaper; separate state/party stratum.
**Befund/Begründung:** Konkretes Verlagsarchiv korrigiert NO_EVIDENCED_CHANNEL auf Rechercheebene. Ausgewiesene institutionelle Gegenstimme für die Quellenbalance.
**Eigentum/Unabhängigkeit:** Offizielles Parteiorgan laut Masthead. Als eigene Quellenart führen, Übernahmen prüfen.
**Zugang:** Archiv im Suchindex, Aktualität und Stellung zu Nutzung offen.
**Konkret recherchierte Adressen:**
- [archive](https://www.granma.cu/archivo) – `publisher_indexed`; HTML-Archiv mit datierten Treffern. Im ausgewerteten Index Auszüge aus August 2026. ([Beleg](https://www.granma.cu/archivo)).
**Okt/Nov:** Oktober/November 2026 im abgefragten Index ohne belastbaren Beleg.
**Nächster Qualifikationsschritt:** Bei autorisierter Probe Datumsbestand und Formularnavigation prüfen. CC/PCC-Übernahmen, offizielle Meldungen und redaktionelle Artikel getrennt erfassen.
**Grenzen:** Ein altes Index-Snapshot kann eine veraltete oder technologisch geänderte Route anzeigen.
**Weitere Quellen:** [Verlagsseite zur Druckausgabe](https://www.granma.cu/impreso) · [Datierter HTML-Beitrag mit institutioneller Byline](https://www.granma.cu/cuba/2026-02-27/informacion-sobre-ajustes-en-la-edicion-impresa-y-circulacion-de-periodicos-nacionales-y-provinciales-27-02-2026-22-02-15)

#### P1 · Juventud Rebelde (CU-R06)

**Bestandsbezug:** `cu_juventud_rebelde` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Kubanische Jugendzeitung mit Rubrik Cuba und datierten Ausgaben
**Zusätzliche Scope-Prüfung:** party/state-related publisher stratum; verify editorial identity.
**Befund/Begründung:** Bereits registriert und in früherem Readiness-Profil, außerhalb der Welle. HTML-Liste als Ergänzung zur registrierten Sitemap.
**Eigentum/Unabhängigkeit:** Eigenes Marken- und Themenprofil als Jugendzeitung. Institutionelle Beziehung zu kubanischen Organisationen im Review verifizieren und als Stratum erfassen.
**Zugang:** Beobachtete Listen-Snapshots im Suchindex waren mehrere Monate alt.
**Konkret recherchierte Adressen:**
- [section_page](https://www.juventudrebelde.cu/cuba) – `publisher_indexed`; Kuba-Ressort im Index ([Beleg](https://www.juventudrebelde.cu/cuba)).
- [edition_listing](https://www.juventudrebelde.cu/edicion-impresa/2026-05-17) – `publisher_indexed`; Belegte datierte Ausgabenseite, Mai 2026. ([Beleg](https://www.juventudrebelde.cu/edicion-impresa/2026-05-17)).
**Okt/Nov:** Kein verifizierter Beleg für Oktober/November in den ausgewerteten Suchresultaten.
**Nächster Qualifikationsschritt:** Registrierte Sitemap in autorisierter Prüfung mit Rubrik und historischen Ausgabenseiten vergleichen. Ursache des Auslassens aus Wellenplan nachvollziehen.
**Grenzen:** Kein Inventar über redaktionelle Eigenbeiträge oder Übernahmen; Monatsroute saisonal unklar.
**Weitere Quellen:** [Selbstbeschreibung der Jugendzeitung und Rubriken](https://www.juventudrebelde.cu/)

#### P1 · Havana Times en Español (CU-R04)

**Bestandsbezug:** `cu_havanatimes` – 195.510 BODY; 207 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Digitales journalistisches Gemeinschaftsprojekt zu Kuba mit Nachrichten, Kommentaren, persönlichen Tagebüchern und Fotos
**Zusätzliche Scope-Prüfung:** transnational; Spanish original/translation attribution.
**Befund/Begründung:** 195.510 Wörter, 197 Quartalsdokumente und 207 aus 207 2xx-Seiten ohne Flag. Cuba-Rubrik bietet zusätzliche Zielgruppenabgrenzung.
**Eigentum/Unabhängigkeit:** Nach Darstellung der Redaktion arbeitet ein Großteil der Autoren und Fotografen auf Kuba. Mehrländer- und Genrebezug auf Artikelebene ausweisen.
**Zugang:** Bestehenden projektierten Zugang beibehalten, Erweiterung nur nach Freigabe.
**Konkret recherchierte Adressen:**
- [section_page](https://havanatimesenespanol.org/cuba/) – `publisher_indexed`; Kuba-Liste mit Oktober-Datierungen ([Beleg](https://havanatimesenespanol.org/cuba/)).
**Okt/Nov:** Oktober-Liste mit datierten Beiträgen, November-Autorenbrief vom 18.11. Archive für Nachrichten und Tagebücher getrennt bewerten.
**Nächster Qualifikationsschritt:** Gegen den Sitemap-/RSS-Bestand deduplizieren und auf Kuba, Originalredaktion und Genre filtern. Seitentiefe in begrenzter Probe messen.
**Grenzen:** Tagebuch, Kommentar und Fotoserien haben eigene Textprofile. Aus dem Nov.-Autorenbrief folgt keine durchsuchbare Monatsliste.
**Weitere Quellen:** [Redaktionsangaben zur täglichen Publikation, geografischer Herkunft und zum Genremix](https://havanatimesenespanol.org/diarios/una-carta-de-havana-times/)

#### P2 · elTOQUE (CU-R08)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `defer` · `DEFER_NO_ACQUISITION`
**Profil:** Unabhängige multimediale Redaktion für Kuba und kubanische Communities
**Zusätzliche Scope-Prüfung:** rights review, no acquisition.
**Befund/Begründung:** Starke redaktionelle und zeitliche Evidenz. Veröffentlichte Bedingungen schließen Datenbankaufnahme und massenhafte Reproduktion aus der erteilten Nutzerlizenz aus.
**Eigentum/Unabhängigkeit:** Bedingungen vom August 2026 nennen Mas Voces Foundation, Inc., Florida. Gründungsgeschichte nennt frühere polnische Stiftung. Kuba-Fokus unabhängig vom Trägerstandort erfassen.
**Zugang:** Nutzungsbedingungen mit ausdrücklicher Einschränkung für Datenbankaufnahme. Vor jeglicher Projektprüfung Entscheidung zu Erlaubnis oder anwendbarem Projektrahmen einholen.
**Konkret recherchierte Adressen:** kein hinreichend belegter Discovery-Kanal; kein Probe-Auftrag.
**Okt/Nov:** Datierte Einzeltexte in beiden Monaten. Kein Archiv- oder RSS-Kanal belegt.
**Nächster Qualifikationsschritt:** Vorerst als redaktionellen Kandidaten halten. Erlaubnislage im Rahmen der Projektregeln klären.
**Grenzen:** Wechselkurs-API dient einem gesonderten Datenangebot. Für Artikel liegt kein belegter Inhaltsfeed vor.
**Weitere Quellen:** [Redaktionelles Profil](https://eltoque.com/sobre-nosotros/) · [Betreiber und Nutzungsbedingungen](https://eltoque.com/condiciones-de-uso) · [Artikel vom 03.10.](https://eltoque.com/titulo-trump-y-cuba-traicion-un-acuerdo-y-mas-comercio) · [Artikel vom 24.11.](https://eltoque.com/cuba-dinero-privado-control-ideologico-nueva-ley-de-educacion)

#### P2 · CubaNet (CU-R07)

**Bestandsbezug:** `cu_cubanet` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Gemeinnütziges digitales Medium mit unabhängiger Kuba-Berichterstattung
**Zusätzliche Scope-Prüfung:** exile/transnational; hold remains.
**Befund/Begründung:** Redaktionell relevante bekannte Quelle mit aktivem Prüfungshindernis. Wiedervorlage über bestehendes Hold-Verfahren.
**Eigentum/Unabhängigkeit:** Eigene Verlagsangaben: gemeinnützig, Förderung unabhängiger Berichterstattung über Kuba. Redaktionssitz und Autorensitz getrennt erfassen.
**Zugang:** Oktober-Readiness enthält Hold. Keine alternative Domain oder Route als Ausweg empfehlen.
**Konkret recherchierte Adressen:** kein hinreichend belegter Discovery-Kanal; kein Probe-Auftrag.
**Okt/Nov:** In vorliegender Auswahl kein konkreter Oktober/November-Beleg.
**Nächster Qualifikationsschritt:** Hold bei zuständiger Session anhand der bestehenden Gründe und zulässiger Freigabe prüfen.
**Grenzen:** RSS und Archiv stehen im Register. Historische technische Nutzbarkeit und Hold-Aufhebung bleiben offen.
**Weitere Quellen:** [Selbstbeschreibung und Mission](https://www.cubanet.org/sobre-cubanet/) · [Indexierter redaktioneller Auftritt](https://www.cubanet.org/inicio/)

### Mexiko (MX) – B

540.537 BODY-Wörter und 994 Dokumente (27,0 %) vollständig von El Universal. Oktober 1,3 %, November 17,6 %, Dezember 81,1 %. Drei registrierte Alternativen mit früheren Holds und Animal Político mit Kanalfehler im Oktober. Für El Universal 1.047 2xx, davon 4 ohne Flag in der experimentellen Wellenansicht, Median 163 Zeichen.

**Strategie:** Noroeste (Sinaloa) und Chiapas Paralelo zuerst. Regionale Jalisco-, Yucatán- und CDMX-Angebote ergänzen, nach Gruppenbeziehungen und übernommenen Artikeln deduplizieren. El Universal nach Kanal- und Flagtypen überprüfen und Q4-Archivwege separat testen. Holds bei La Jornada, Milenio und El Siglo de Torreón bestehen weiter.

#### P0 · Chiapas Paralelo (MX-R02)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionale Digitalredaktion mit Nachrichten aus Chiapas und Schwerpunkten bei indigenen Gemeinschaften, Gesellschaft und Kultur
**Zusätzliche Scope-Prüfung:** regional/community focus; own editorial content vs partner articles.
**Befund/Begründung:** Paginierte regionale HTML-Listen liefern konkrete Kandidaten aus Oktober und November.
**Eigentum/Unabhängigkeit:** Eigenständiger publizistischer Titel. Der Index zeigt sowohl eigene Beiträge als auch Partnerbylines, z. B. Raíchali.
**Zugang:** Artikel/Listen indexiert. Zugangs- und Nutzungsprüfung offen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.chiapasparalelo.com/chiapas/) – `publisher_indexed`; Regionalrubrik mit Einträgen 11. November. ([Beleg](https://www.chiapasparalelo.com/chiapas/)).
- [paginated_listing](https://www.chiapasparalelo.com/chiapas/page/2/) – `publisher_indexed`; Paginierte Rubrik mit datierten Oktobereinträgen. ([Beleg](https://www.chiapasparalelo.com/chiapas/page/2/)).
- [paginated_listing](https://www.chiapasparalelo.com/secciones/noticias/page/4/) – `publisher_indexed`; Paginierte Nachrichtenliste mit Oktobereinträgen und Partnerbylines. ([Beleg](https://www.chiapasparalelo.com/secciones/noticias/page/4/)).
**Okt/Nov:** Oktober und November in Listen und Einzelartikeln belegt.
**Nächster Qualifikationsschritt:** Authorisierte paginierte Stichprobe, Artikel- gegenüber Partnerbyline und Originaltext trennen. Stabilität der Cursor/Paginierung prüfen.
**Grenzen:** Seitenzahlen bewegen sich mit Neupublikationen. Eigentümerdetails sind offen.
**Weitere Quellen:** [Datierter Beispielbeitrag vom 17.10.](https://www.chiapasparalelo.com/noticias/2026/10/desplazados-marchan-para-exigir-retorno-y-proteccion-en-chenalho-chiapas-insisten-que-cartel-los-expulso/) · [Datierter Beispielbeitrag vom 11.11.](https://www.chiapasparalelo.com/noticias/chiapas/2026/11/dos-asesinatos-y-una-bomba-en-la-zona-indigena-donde-familias-acusan-estar-bajo-la-presencia-del-crimen-en-chiapas/)

#### P0 · Noroeste (MX-R01)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Allgemeine spanischsprachige Regionalzeitung in Sinaloa mit Redaktionen für Culiacán und Mazatlán
**Befund/Begründung:** Direkt dokumentierte Standard-Feeds plus datierte Originalberichte aus beiden Monaten. Hoher Diversitätsgewinn gegenüber allein El Universal.
**Eigentum/Unabhängigkeit:** Grupo Editorial Noroeste laut eigenem Profil. Nutzungsbedingungen nennen Servicios de Impresiones de Sinaloa als Diensteanbieter. Pressemarke und rechtlichen Betreiber getrennt prüfen.
**Zugang:** Verlagsseitiges RSS-Angebot vorhanden. Artikelzugang, robots und Volltextquote sind Gegenstand der Probe.
**Konkret recherchierte Adressen:**
- [rss](https://www.noroeste.com.mx/rss/culiacan.xml) – `publisher_indexed`; Verlagsverzeichnis nennt den relativen Pfad für Culiacán. ([Beleg](https://www.noroeste.com.mx/canales-rss)).
- [rss](https://www.noroeste.com.mx/rss/mazatlan.xml) – `publisher_indexed`; Verlagsverzeichnis nennt den Pfad für Mazatlán. ([Beleg](https://www.noroeste.com.mx/canales-rss)).
- [rss](https://www.noroeste.com.mx/rss/portada.xml) – `publisher_indexed`; Verlagsverzeichnis nennt den Pfad der Titelseite. ([Beleg](https://www.noroeste.com.mx/canales-rss)).
- [section_page](https://www.noroeste.com.mx/culiacan) – `publisher_indexed`; Regionale Artikelübersicht ([Beleg](https://www.noroeste.com.mx/culiacan)).
**Okt/Nov:** Artikel 26.10. und 08.11. bestätigt. Tiefe der laufenden Feeds für Rückerfassung ungeklärt.
**Nächster Qualifikationsschritt:** Culiacán und Mazatlán als zwei Routen eines Mediums qualifizieren. Texte, Duplikate, Videoanteil, Datumsfelder messen.
**Grenzen:** RSS-Protokoll beschreibt Titelsyndikation. Historischer Zugang muss über einen separat bestätigten Archivweg erfolgen.
**Weitere Quellen:** [Selbstbeschreibung der Sinaloa-Redaktion](https://www.noroeste.com.mx/entretenimiento/gente/noroeste-celebra-53-anos-y-mira-hacia-el-futuro-BH25552571) · [Textbeispiel 26.10.](https://www.noroeste.com.mx/culiacan/ofrecen-reconstruccion-mamaria-gratuita-a-sobrevivientes-de-cancer-en-sinaloa-OO26821528) · [Textbeispiel 08.11.](https://www.noroeste.com.mx/culiacan/presas-de-sinaloa-estan-al-55-esperan-mas-lluvias-para-su-recuperacion-BM27184603) · [Aktuell indexierte Nutzungsbedingungen nennen Servicios de Impresiones de Sinaloa als Anbieter](https://www.noroeste.com.mx/terminos-condiciones)

#### P0 · El Universal (MX-R04)

**Bestandsbezug:** `mx_el_universal` – 540.537 BODY; 1.047 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Nationale allgemeine Zeitung, alleinige mexikanische Quelle der Welle
**Befund/Begründung:** 540.537 Wörter und 994 Quartalsdokumente, jedoch Median 163 Zeichen in der experimentellen Wellenmessung und nur 4 Seiten ohne Flag bei 1.047 2xx. Ertrag vor weiteren Anfragen nach Ressort und Artikelklasse messen.
**Eigentum/Unabhängigkeit:** Bestehende etablierte Marke. Weitere Ausgaben derselben Marke tragen zur geographischen Abdeckung bei, nicht zur Verlagsdiversität.
**Zugang:** Die Quelle ist überwacht. Websuche meldete für Pfad /estados eine robots-Sperre im Suchwerkzeug. Projektprüfung nur nach bestehendem Regelwerk.
**Konkret recherchierte Adressen:**
- [sitemap](https://www.eluniversal.com.mx/arc/outboundfeeds/sitemap/category/estados/?outputType=xml) – `registry_only`; Ressort-Sitemap im Outlet-Register, gegenüber Wellenroutes prüfen. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [rss](https://www.eluniversal.com.mx/arc/outboundfeeds/rss/?outputType=xml) – `third_party_evidenced`; Drittanbieter nennt den allgemeinen RSS-Feed und gibt an, ihn im November geprüft zu haben. ([Beleg](https://feedshow.com/es/2026/11/prensa-mexicana-por-rss/)).
**Okt/Nov:** Digitalausgabe im November belegt. Deren offene Erschließung als HTML-Artikel ist nicht belegt.
**Nächster Qualifikationsschritt:** Provenienz der 72h-Flagtypen nach Kanal und per Artikeladmission aufklären. Neue Routen nur nach Check oder Replay einplanen.
**Grenzen:** Die experimentelle Wellenmessung und der gesamte wissenschaftliche Bestand messen unterschiedliche Dinge. Die beobachtete Linkroute des Drittanbieters ist kein Verlagsbeleg.
**Weitere Quellen:** [Verlagsseite belegt grundsätzlich ein Syndikationsangebot, mit älteren Routen](https://archivo.eluniversal.com.mx/disenio/servicios/EU_rss.htm) · [Digitalausgabe vom 12.11. als Datumsnachweis](https://ediciondigital.eluniversal.com.mx/estadodemexico/?edicion=20261112)

#### P1 · La Jornada Maya (MX-R05)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionalzeitung für die Halbinsel Yucatán, spanische Artikel und Beiträge auf Maya
**Zusätzliche Scope-Prüfung:** verify parent publisher and scope of existing La Jornada hold before any probe; Spanish vs Maya.
**Befund/Begründung:** Paginierter regionaler Nachrichten- und Ausgabenbestand, geeignet zum gezielten Yucatán-Ausbau.
**Eigentum/Unabhängigkeit:** Verlagseditorial verweist auf eine Mutterzeitung. Marke getrennt erfassen, Beziehung zu La Jornada klären und nicht als unabhängige Verlagsgruppe zählen, solange offen.
**Zugang:** Eigene Domain indexiert. Hold von La Jornada im Repo unberührt, Scope und zugelassene Herkunft gesondert klären.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://www.lajornadamaya.mx/yucatan/6) – `publisher_indexed`; Indexierte historische Yucatán-Liste, darunter 11. November. ([Beleg](https://www.lajornadamaya.mx/yucatan/6)).
- [section_page](https://www.lajornadamaya.mx/yucatan/politica/) – `publisher_indexed`; Politikressort mit datierten Einträgen ([Beleg](https://www.lajornadamaya.mx/yucatan/politica/)).
**Okt/Nov:** November als HTML, Oktober über Druckausgabenmetadaten. Oktober-HTML-Archivgröße offen.
**Nächster Qualifikationsschritt:** Vor Probe Gruppen-/Hold-Scope schriftlich klären. Spanische Artikel, Übersetzungen und Artikel auf Maya korrekt unterscheiden.
**Grenzen:** Druckausgabenbelege bestätigen Veröffentlichung, technische PDF-Aufnahme ist nicht Gegenstand dieses Plans.
**Weitere Quellen:** [Der indexierte Ausgabenkatalog listet den 6. Oktober](https://www.lajornadamaya.mx/impreso-yucatan) · [Spanischer Regionalartikel vom 10.11.](https://www.lajornadamaya.mx/yucatan/270616/expo-graffiti-break-dara-una-nueva-cara-a-la-barda-del-aeropuerto-de-merida) · [Eigenbeschreibung der Mutterbeziehung und Redaktion](https://pdf.lajornadamaya.mx/LJM-QRoo-07072025.pdf#page=6)

#### P1 · Ríodoce (MX-R07)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionale Digitalredaktion in Sinaloa mit breitem regionalem Ressort und signierten Hintergrundbeiträgen
**Zusätzliche Scope-Prüfung:** regional focus; verify independent contribution relative to Noroeste.
**Befund/Begründung:** Zusätzlicher Sinaloa-Winkel und erkennbare Originaltexte. Regionale Verdichtung nach Prüfung von Noroeste.
**Eigentum/Unabhängigkeit:** Eigentümerstruktur in den geprüften Treffern offen.
**Zugang:** Ressorts/Beiträge indexiert. Standardrss, Zugang und Volltextquote offen.
**Konkret recherchierte Adressen:**
- [section_page](https://riodoce.mx/category/estatal/) – `publisher_indexed`; Regionales Nachrichtenressort mit eigenen Berichten. ([Beleg](https://riodoce.mx/category/estatal/)).
- [section_page](https://riodoce.mx/category/noticias/) – `publisher_indexed`; Nachrichtenliste mit mehreren Kategorien. ([Beleg](https://riodoce.mx/category/noticias/)).
**Okt/Nov:** November verifiziert. Oktober und historische Paginierung hier nicht belegt.
**Nächster Qualifikationsschritt:** Einmaliger Abgleich mit Noroeste-Originalberichten, Gruppenverhältnissen und regionalen Ressorts. Kleine Probe wenn zusätzlicher Beitrag realistisch.
**Grenzen:** Thematische Konzentration auf Politik und Sicherheit in den Suchtreffern, Verteilung im tatsächlichen Bestand offen.
**Weitere Quellen:** [Datierter Sinaloa-Beitrag vom 12.11.](https://riodoce.mx/2026/11/12/de-la-crisis-a-la-rutina-la-alerta-permanente-en-sinaloa/) · [Verlagsübersicht mit regionalem Themenmix](https://riodoce.mx/inicio-2/)

#### P1 · ZonaDocs (MX-R06)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Dokumentar- und Investigativjournalismus aus Guadalajara, Jalisco
**Zusätzliche Scope-Prüfung:** specialized investigative/documentary coverage; supplementary genre.
**Befund/Begründung:** Starker geografischer Zusatz für Jalisco. Eigenständiges redaktionelles Themenprofil mit häufig langen Texten.
**Eigentum/Unabhängigkeit:** Eigenständiges Projekt laut Selbstdarstellung, gegründet von Héctor Guerrero und Darwin Franco.
**Zugang:** Artikel und Liste indexiert. Rechte, robots und Ausbeute offen.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://www.zonadocs.mx/category/medio-ambiente/page/2/) – `publisher_indexed`; Umwelt-Ressort mit paginierten, datierten Beiträgen. ([Beleg](https://www.zonadocs.mx/category/medio-ambiente/page/2/)).
**Okt/Nov:** Beide Monate durch Artikel belegt. Ressortliste zeigt November.
**Nächster Qualifikationsschritt:** Autorisierten Pilot im Jalisco-Stratum mit Nachrichten, Reportagen, redaktionellen und Gastbeiträgen getrennt bewerten.
**Grenzen:** Spezialisiertes Profil auf Dokumentation und Menschenrechte. Für den allgemeinen Nachrichtenanteil ergänzend.
**Weitere Quellen:** [Profil, Gründer und regionaler Fokus](https://www.zonadocs.mx/quienes-somos/) · [Artikel 12.10.](https://www.zonadocs.mx/mega-marcha-por-el-agua-en-jalisco-de-la-protesta-a-la-represion/) · [Artikel 11.11.](https://www.zonadocs.mx/2026/11/11/jalisco-crisis-de-agua-y-derechos-humanos-una-decada-de-omisiones-detras-del-colapso-del-abasto/)

#### P1 · Animal Político (MX-R08)

**Bestandsbezug:** `mx_animal_politico` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Mexikanische digitale Nachrichten- und Investigativredaktion
**Befund/Begründung:** Kanalfehler in Oktober-Readiness. Indexierter News-Bereich auf GrupoAnimal als Identitäts- und Migrationshinweis.
**Eigentum/Unabhängigkeit:** Zugehörigkeit zu GrupoAnimal im Auftritt erkennbar. Bindung der älteren Domain und Archiv-Canonicals im Review verifizieren.
**Zugang:** Registrierter HTTP-Feed hatte CHANNEL_HTTP_ERROR. Gruppen-Domain erst bei bestätigter Identität und eigener Zulässigkeit in Probe aufnehmen.
**Konkret recherchierte Adressen:**
- [section_page](https://grupoanimal.mx/noticias) – `publisher_indexed`; Indexierte Nachrichtenübersicht mit Animal-Político-Titel auf Gruppen-Domain. ([Beleg](https://grupoanimal.mx/noticias)).
**Okt/Nov:** Die geprüften Treffer belegen keine Artikel aus Oktober/November 2026 in dieser Route. Datumsanzeige eines alten Projekts wurde ausgeschlossen.
**Nächster Qualifikationsschritt:** Registrierte Domain, Gruppendomain und Canonicals aus einem autorisierten kleinen Probeprofil vergleichen, keine doppelten Marken anlegen.
**Grenzen:** Ein indexierter Seitentitel belegt weder Übernahme der Archivartikel noch ein arbeitendes Feed-Format.
**Weitere Quellen:** [Historische echte Artikelroute der bisherigen Domain](https://animalpolitico.com/2021/11/nicaraguenses-huyen-mexico-crisis-politica-refugio) · [Indexiertes redaktionelles Angebot auf Gruppen-Domain](https://grupoanimal.mx/noticias)

#### P1 · El Sol de México (MX-R03)

**Bestandsbezug:** `mx_el_sol_de_mexico` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Spanischsprachige allgemeine Zeitung und Redaktion auf der OEM-Plattform
**Befund/Begründung:** Bislang keine belegte Route. Datierte redaktionelle HTML-Listen und Seiten der OEM-Taxonomie sind belegt.
**Eigentum/Unabhängigkeit:** Organización Editorial Mexicana. Andere OEM-Ausgaben als Gruppenbeziehungen prüfen, syndizierte Texte deduplizieren.
**Zugang:** HTML-Listen waren indexiert. Zulässiger Umfang und tatsächlicher Artikelzugang offen.
**Konkret recherchierte Adressen:**
- [tag_listing](https://oem.com.mx/elsoldemexico/tags/editoras/cdmx) – `publisher_indexed`; Datierte OEM-Liste für CDMX mit Beispiel 27. November. ([Beleg](https://oem.com.mx/elsoldemexico/tags/editoras/cdmx)).
- [tag_listing](https://oem.com.mx/elsoldemexico/tags/temas/zona-metropolitana) – `publisher_indexed`; Themenliste mit Oktober-Beispiel. ([Beleg](https://oem.com.mx/elsoldemexico/tags/temas/zona-metropolitana)).
**Okt/Nov:** Okt.- und Nov.-Datum auf zwei indexierten HTML-Listen. Zeitkontinuität ungeklärt.
**Nächster Qualifikationsschritt:** Dedizierte Freigabe für diese Listen, redaktionellen Titelpfad, Tags, Weiterleitungen und Originalbylines prüfen.
**Grenzen:** OEM ist eine Mehrmarkenplattform. Aus der Kennung app.json wurde hier kein Standardfeed abgeleitet.
**Weitere Quellen:** [OEM-Netz und redaktionelle Selbstdarstellung](https://oem.com.mx/elsoldemexico/info/quienes-somos/) · [Aktueller Markenauftritt und Themenbreite](https://oem.com.mx/elsoldemexico/)

### Puerto Rico (PR) – B

580.407 BODY-Wörter und 1.222 Dokumente (29,0 %). El Nuevo Día und Metro Puerto Rico liefern zusammen 92,9 %. Oktober 8,8 %, November 31,9 %, Dezember 59,3 %. NotiCel hat 59 2xx-Seiten und 0 als neu/datiert klassifizierte Wellenkandidaten bei 71 Quartalsdokumenten.

**Strategie:** Bestehende Metro-Paginierung hat belegte Oktober/November-Links. Für mehr eigenständige Redaktion Es Noticia PR (Süden) und Claridad prüfen. NotiCel-Publikationsdaten getrennt nach Liste und Artikel untersuchen. Primera Hora als eigene Marke in derselben GFR-Gruppe. El Vocero bis zum zulässigen Zugangsreview zurückstellen.

#### P0 · Claridad (PR-R03)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Puerto-ricanische Wochenzeitung mit offen unabhängigkeitsorientiertem Profil und eigenem Nachrichtenressort
**Zusätzliche Scope-Prüfung:** weekly; supplementary press type.
**Befund/Begründung:** Nachrichtenlisten aus Oktober und eigene datierte November-Beiträge. Ergänzt tägliche Marktführer mit eigenem publizistischen Profil.
**Eigentum/Unabhängigkeit:** Laut Selbstbeschreibung seit 1996 von einem Vorstand aus Strömungen der Unabhängigkeitsbewegung geführt. Als eigenes unterscheidbares Redaktionsprofil führen.
**Zugang:** Artikel und Ressortlisten indexiert. Rechte, robots und Volltextquote offen.
**Konkret recherchierte Adressen:**
- [section_page](https://claridadpuertorico.com/category/nacion/noticias/) – `publisher_indexed`; Kategorie Nachrichten mit indexiertem Beitrag vom 7. Oktober. ([Beleg](https://claridadpuertorico.com/category/nacion/noticias/)).
- [section_page](https://claridadpuertorico.com/category/nacion/ultimasnoticas/) – `publisher_indexed`; Zweite Nachrichtenliste, mit der ersten deduplizieren. ([Beleg](https://claridadpuertorico.com/category/nacion/ultimasnoticas/)).
**Okt/Nov:** Oktober in Ressortliste, November als datierter Bericht belegt.
**Nächster Qualifikationsschritt:** Nachrichten-Kategorien und Originalbylines qualifizieren. Meinung sowie Kulturbeilage getrennt erfassen.
**Grenzen:** Stil- und Themenprofil des Wochenblatts als eigenes Stratum ausweisen.
**Weitere Quellen:** [Geschichte, redaktionelle Orientierung und Governance](https://claridadpuertorico.com/quienes-somos/) · [Nachrichtenbeitrag vom 12.11.](https://claridadpuertorico.com/miles-marchan-por-una-mejor-educacion/)

#### P0 · Es Noticia PR (PR-R04)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionalzeitung mit Redaktion in Ponce und Print-Verbreitung in 14 Gemeinden im Süden Puerto Ricos
**Befund/Begründung:** Konkrete regionalsprachliche Ergänzung außerhalb des Großraums San Juan. Artikel, regionale Tags und Paginierung belegt.
**Eigentum/Unabhängigkeit:** Redaktionssitz Ponce laut Kontakt. Eigentümer/Gruppe offen.
**Zugang:** Artikel und Archive indexiert. Rechte, robots und Volltextquote offen.
**Konkret recherchierte Adressen:**
- [tag_listing](https://esnoticiapr.com/tag/ponce/) – `publisher_indexed`; Ponce-Tag, im Suchindex mit einem datierten Eintrag vom 29. Oktober. ([Beleg](https://esnoticiapr.com/tag/ponce/)).
- [paginated_listing](https://esnoticiapr.com/blog/page/172/) – `publisher_indexed`; Tiefere allgemeine Liste mit datierten regionalen Meldungen; Snapshot Juli. ([Beleg](https://esnoticiapr.com/blog/page/172/)).
- [section_page](https://esnoticiapr.com/category/blog/) – `publisher_indexed`; HTML-Liste, im Index mit 9. Oktober. ([Beleg](https://esnoticiapr.com/category/blog/)).
**Okt/Nov:** Oktober-Tag und Novemberartikel belegt. Listen-Pagination als Mechanismus, zeitliche Vollständigkeit offen.
**Nächster Qualifikationsschritt:** Ponce-Tag und regionalen Abschnitt in begrenztem Stichprobenlauf vergleichen. Originalbeiträge, Polizei-/Behördenmeldungen und Wiederholungen trennen.
**Grenzen:** Blog-Listen mischen Ressorts und globale Teaser. Tiefenlistennummern sind Momentaufnahmen.
**Weitere Quellen:** [Redaktionsanschrift in Ponce](https://esnoticiapr.com/contactenos/) · [Verlagsangabe zur regionalen Print-Verbreitung](https://esnoticiapr.com/blog/page/172/) · [Datierter eigener Ponce-Beitrag vom 20.11.](https://esnoticiapr.com/fbi-asumira-jurisdiccion-sobre-caso-de-septuagenarias-asaltadas-a-mano-armada-en-ponce/)

#### P0 · Metro Puerto Rico (PR-R01)

**Bestandsbezug:** `pr_metro_puerto_rico` – 249.392 BODY; 586 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Allgemeines Nachrichtenportal mit eigenem Ressort Locales, internationaler und Agenturberichterstattung
**Befund/Begründung:** 249.392 BODY-Wörter und 630 Quartalsdokumente. Paginierte HTML-Ressorts sind eine belegte Ergänzung zur registrierten Feed-/Sitemap-Abdeckung.
**Eigentum/Unabhängigkeit:** Metro-Marke, lokale Redaktion. Gruppenstruktur gemäß Projektdatensatz zu prüfen. Agenturbylines sind in Listen sichtbar.
**Zugang:** Bestehende Quelle. Ältere paginierte Listen waren im Suchindex sichtbar.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://www.metro.pr/noticias?page=34) – `publisher_indexed`; Indexierte Liste mit lokalem und internationalem Mix vom 26. Oktober, mit Agentur- und Redaktionsbylines. ([Beleg](https://www.metro.pr/noticias?page=34)).
- [paginated_listing](https://www.metro.pr/noticias/locales?page=15) – `publisher_indexed`; Lokalressort mit Meldungen vom 11.–12. November. ([Beleg](https://www.metro.pr/noticias/locales?page=15)).
**Okt/Nov:** Oktober und November unmittelbar auf indizierten paginierten Listen belegt.
**Nächster Qualifikationsschritt:** Lokalressort priorisieren, Paginierung begrenzt prüfen, jeweilige Links auf Publication-Date, Bylines, Agenturen, Canonicals und Dedupe gegen Arc-Bestand testen.
**Grenzen:** Monatsbezug hängt am Datum der indizierten Momentaufnahme. Query-Seiten verschieben sich mit Neuzugängen.
**Weitere Quellen:** [Verlagsauflistung von Nachrichten mit Ressort- und Autorenangaben](https://www.metro.pr/noticias/)

#### P0 · NotiCel (PR-R02)

**Bestandsbezug:** `pr_noticel` – 40.937 BODY; 59 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Digitales allgemeines Nachrichtenmedium Puerto Ricos
**Befund/Begründung:** 59 2xx-Seiten in der Welle mit 12 als neu/undatiert, keine als neu/datiert, zugleich 71 Quartalsdokumente. Indexierter Beispielartikel trägt explizite Datumsangabe und datierten Pfad.
**Eigentum/Unabhängigkeit:** Lokale digitale Marke. Rechtsträger/Verlagsgruppe in bisheriger Evidenz offen.
**Zugang:** Bestehende Quelle. HTML-Listen und Artikel im Suchindex.
**Konkret recherchierte Adressen:**
- [section_page](https://noticel.com/noticias/) – `publisher_indexed`; Redaktionelle Nachrichtenübersicht, mit Überschneidungen zur vorhandenen Rubrik Última Hora. ([Beleg](https://noticel.com/noticias/)).
- [section_page](https://noticel.com/category/noticias/) – `publisher_indexed`; Kategorie-Liste als zweiter möglicher Index, Dedupe gegen /noticias/ erforderlich. ([Beleg](https://noticel.com/category/noticias/)).
**Okt/Nov:** Die Suchergebnisse belegen keine belastbare historische Abfolge bis Oktober/November. Quartalsvolumen enthält historisch datierte Texte, genaue Monatswerte je Quelle fehlen hier.
**Nächster Qualifikationsschritt:** Offline-Replay mit Wellenmaterial zuerst. Unterschied zwischen undatiertem Discovery-Kandidaten und späteren Artikeldaten prüfen. Danach nur zusätzliche kanonische Artikel aus neuer Liste messen.
**Grenzen:** Paginierung und Monatstiefe offen. Indexbeleg aus Dezember validiert allein kein Muster für andere Pfade.
**Weitere Quellen:** [Registrierte Listenroute](https://noticel.com/category/ultima-hora/) · [Kanonischer Beispieltyp mit sichtbarem Datum 15.12.2026 und Datum im Pfad](https://noticel.com/ultima-hora/20261215/la-camara-federal-aprueba-extender-por-tres-meses-los-fondos-de-medicaid-para-puerto-rico/)

#### P1 · Centro de Periodismo Investigativo (CPI) (PR-R06)

**Bestandsbezug:** `pr_centro_de_periodismo_investigativo_cpi` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Gemeinnützige Investigativredaktion in Puerto Rico mit Primärrecherchen und gelegentlich mehrsprachigen Ausgaben
**Zusätzliche Scope-Prüfung:** investigative organization; language, genre, scope.
**Befund/Begründung:** NO_EVIDENCED_CHANNEL in früherem Inventar. Indexierte spanische Hauptseite und paginierte Listen geben konkrete Ansatzpunkte.
**Eigentum/Unabhängigkeit:** Gemeinnützige Redaktion laut Selbstdarstellung, gegründet von Omaya Sosa Pascual und Oscar J. Serrano.
**Zugang:** Artikel und Listen indexiert. Spezifische Nachnutzungsregeln offen.
**Konkret recherchierte Adressen:**
- [homepage_listing](https://periodismoinvestigativo.com/) – `publisher_indexed`; Verlagsübersicht mit datierten Reportagen und gesonderten Meldungen über CPI. ([Beleg](https://periodismoinvestigativo.com/)).
- [paginated_listing](https://periodismoinvestigativo.com/page/8/) – `publisher_indexed`; Paginierte Übersichtsseite mit Oktober-Inhalt, inklusive wiederkehrenden Widgets. ([Beleg](https://periodismoinvestigativo.com/page/8/)).
**Okt/Nov:** November-Reportage auf der Hauptseite datiert. Oktober-Datum auf paginierter Seite steht bei einer eigenen CPI-Institutionsmeldung, kein Nachweis tiefer Artikelpaginierung für Nachrichten.
**Nächster Qualifikationsschritt:** Kleiner qualifizierter Test auf spanische Originalreportagen, zulässige Wege und Byline. Partnerveröffentlichungen länderübergreifend auf Duplikate prüfen.
**Grenzen:** Zusatzquelle für Investigativtexte, kein Ersatz für ein breit aufgestelltes Tagesblatt. Zeitstempel im wiederholten Widget können irreführend sein.
**Weitere Quellen:** [Gemeinnützigkeit, investigativer Auftrag und Gründer](https://periodismoinvestigativo.com/centro/)

#### P1 · Primera Hora (PR-R05)

**Bestandsbezug:** `pr_primera_hora` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Puerto-ricanische allgemeine Nachrichten, stark auf lokale Gemeinschaften und Gemeinden ausgerichtet
**Befund/Begründung:** IDENTITY_OPEN mit El-Nuevo-Día-URLs im Registry-Eintrag. Separater Verlagsauftritt, eigenständige Rubrik und datierte Beiträge sichtbar.
**Eigentum/Unabhängigkeit:** Gemeinsame Eigentümergruppe GFR Media mit El Nuevo Día laut Selbstauskunft. Marken und Beiträge separat, Gruppenvielfalt gemeinsam zählen.
**Zugang:** HTML-Listen und Artikel indexiert. Eigene projektspezifische Zugangskontrolle für Primera Hora erst prüfen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.primerahora.com/noticias/puerto-rico/) – `publisher_indexed`; Primera-Hora-eigenes Inland-Nachrichtenressort. ([Beleg](https://www.primerahora.com/noticias/puerto-rico/)).
- [section_page](https://www.primerahora.com/noticias/) – `publisher_indexed`; Primera-Hora-Nachrichtenübersicht. ([Beleg](https://www.primerahora.com/noticias/)).
**Okt/Nov:** November belegt, Oktober und Tagesarchivtiefe offen.
**Nächster Qualifikationsschritt:** Identitätsklärung zu GFR-Marken abschließen, eigene Origin und Routen nach zulässiger Prüfung erfassen. Öffentliche Artikel und Wiederverwendung zwischen Marken messen.
**Grenzen:** El-Nuevo-Día-Sitemaps im vorgeschlagenen Primera-Hora-Eintrag geben keine Kanalevidenz für Primera Hora.
**Weitere Quellen:** [Selbstdarstellung und GFR-Media-Zugehörigkeit](https://www.primerahora.com/quienes-somos/) · [Eigenbericht 12.11. zur digitalen Umstellung beider Marken](https://www.primerahora.com/noticias/puerto-rico/notas/primera-hora-y-el-nuevo-dia-consolidan-su-liderato-tras-evolucion-a-100-digital/) · [Datierter Artikel mit lokaler Autorenzeile vom 20.11.](https://www.primerahora.com/noticias/el-tiempo/notas/se-acerca-vaguada-a-puerto-rico-y-aumentaria-el-potencial-de-lluvias/)

#### P1 · El Nuevo Día (PR-R08)

**Bestandsbezug:** `pr_el_nuevo_dia` – 290.078 BODY; 689 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Puerto-ricanisches allgemeines Nachrichtenmedium von GFR Media
**Befund/Begründung:** 290.078 Wörter und 521 Quartalsdokumente. Digitalumstellung Ende September 2026 begründet Prüfung des historischen Zugangs.
**Eigentum/Unabhängigkeit:** Gemeinsamer Verlag GFR Media mit Primera Hora. Medienwert und Gruppenanteil separat ausweisen.
**Zugang:** Bestehende Quelle. Thema- und News-Listen indexiert. Zugriff auf einzelne Inhalte ist je Artikel zu prüfen.
**Konkret recherchierte Adressen:**
- [section_page](https://www.elnuevodia.com/noticias/) – `publisher_indexed`; Eigene Nachrichtenliste mit Byline-/Ressorthinweisen. ([Beleg](https://www.elnuevodia.com/noticias/)).
- [tag_listing](https://www.elnuevodia.com/topicos/puerto-rico/) – `publisher_indexed`; Themenliste Puerto Rico, potenziell ergänzende Ressortverteilung. ([Beleg](https://www.elnuevodia.com/topicos/puerto-rico/)).
**Okt/Nov:** Nachweis der Digitalumstellung unmittelbar vor Q4. Kein produzierbares Okt./Nov.-HTML-Archiv aus dieser Recherche belegt.
**Nächster Qualifikationsschritt:** Bestehende Arc-Indexrouten und monatliche Abdeckung mit Liste und Dedupe matchen. Zusätzliche Route erst nach belegtem Ertrag einplanen.
**Grenzen:** Themenliste liefert aktuellen Linkbestand, kein nachgewiesenes historisches Archiv.
**Weitere Quellen:** [Verlagsmeldung zur Umstellung zum 28. September](https://www.elnuevodia.com/negocios/empresas-comercios/notas/el-nuevo-dia-y-primera-hora-seran-100-digitales/) · [Historie und Übergang Print/Digital](https://www.elnuevodia.com/noticias/locales/notas/20411-mananas-el-nuevo-dia-concluye-su-era-impresa-tras-56-anos-de-historias/)

#### P2 · El Vocero (PR-R07)

**Bestandsbezug:** `pr_el_vocero` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Puerto-ricanische Tageszeitung mit öffentlich belegten Ausgaben
**Befund/Begründung:** Relevante Gerüstquelle, im Suchwerkzeug Zugriff auf Verlagsdomain durch robots gesperrt.
**Eigentum/Unabhängigkeit:** Gruppenzuordnung in dieser Recherche offen.
**Zugang:** Suchwerkzeug meldet robots-Sperre für elvocero.com. Dritter Ausgabenhost wird nur als Existenzbeleg geführt.
**Konkret recherchierte Adressen:** kein hinreichend belegter Discovery-Kanal; kein Probe-Auftrag.
**Okt/Nov:** November-Ausgabe beim Drittanbieter belegt. Kein technischer Artikelkanal.
**Nächster Qualifikationsschritt:** Bei Bedarf dokumentiertes Zugangsreview in zuständiger Session. Solange keine zulässige Route belegt bleibt, Kandidat zurückstellen.
**Grenzen:** robots-Status des Suchdienstes und Projekt-Crawler-Policy sind zwei getrennte Zustände. Keine Versuche an Ausgaben-Dritthosts zur Ersatzbeschaffung.
**Weitere Quellen:** [Drittanbieter zeigt Ausgabe vom 28. November.](https://embed-rech-01.dialog.cm/vocero.com/docs/el_vocero_edici_n_sabado_28_de_noviembre_de_202) · [Öffentliche Verlagsseite beim Dritthost mit Dezember-Ausgaben.](https://embed-rech-01.dialog.cm/vocero.com)

### Peru (PE) – C

710.429 BODY-Wörter bei 35,5 % der Zielmarke. Diario Correo liefert rund 52,5 % des Bestands. El Comercio blieb außerhalb des Plans (LISTING_NEEDS_RULE). La República war mit einem Wirtschaftsfeed vertreten (45 Anfragen). Expreso und Perú21 hatten historische Zugriffshalte.

**Strategie:** El Comercio für Okt./Nov. prüfen und bei La República den Ressortmix verbreitern. RPP als zusätzliche Textredaktion mit separater Rundfunkkennzeichnung prüfen. Historische Holds bei Expreso und Perú21 vor jeder Folgeentscheidung aus aktuellen Betriebsbelegen klären.

#### P1 · El Comercio (Peru) (PE-R01)

**Bestandsbezug:** `pe_el_comercio` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Peruanische Tageszeitung mit nationalen Nachrichten und breitem Ressortmix.
**Befund/Begründung:** Taggenaue Archive ergänzen den registrierten Archiv-Einstieg. Historische Meldungen lassen sich anhand bekannter Tage gezielt auswählen.
**Eigentum/Unabhängigkeit:** Verlagsgruppe und Überschneidungen mit anderen Titeln im Panel vor Gewichtung verifizieren.
**Zugang:** Archivindex öffentlich indexiert. Einzelartikel auf Paywall- und Volltextstatus prüfen.
**Konkret recherchierte Adressen:**
- [daily_archive](https://elcomercio.pe/archivo/todas/2026-10-29/) – `publisher_indexed`; Publisher-Tagesarchiv für 29.10.2026. ([Beleg](https://elcomercio.pe/archivo/todas/2026-10-29/)).
- [daily_archive](https://elcomercio.pe/archivo/todas/2026-11-15/) – `publisher_indexed`; Publisher-Tagesarchiv für 15.11.2026. ([Beleg](https://elcomercio.pe/archivo/todas/2026-11-15/)).
- [sitemap](https://elcomercio.pe/sitemap/?outputType=xml) – `registry_only`; Vorhandener Registerkanal mit LISTING_NEEDS_RULE am Outlet in der Oktoberaufnahme. ([Beleg](https://elcomercio.pe/sitemap/?outputType=xml)). Bereits im Register.
**Okt/Nov:** Indexierte Tagesarchive belegen beide Monate. Ob die eingebundenen Meldungen jeweils am Archivdatum erstpubliziert wurden, prüft die Stichprobe.
**Nächster Qualifikationsschritt:** Beide Tagesseiten im begrenzten Test zuerst auf datierte kanonische Artikel prüfen. Danach Mix aus Standardartikel, Spezialform und Teiltext erfassen.
**Grenzen:** Historische Archivdaten und Feedbreite getrennt ermitteln.

#### P1 · La República (PE-R02)

**Bestandsbezug:** `pe_la_republica` – 31.165 BODY; 45 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Peruanische Tageszeitung und Nachrichtenportal mit Politik, Wirtschaft, Gesellschaft und weiteren Ressorts.
**Befund/Begründung:** IN5 nutzte allein einen Wirtschaftsfeed. Ein allgemeiner Feed könnte die vorhandene Quelle mit geringer Konfigurationsänderung besser abdecken.
**Eigentum/Unabhängigkeit:** Die unterschiedlichen Feeds und Ressorts zählen zum selben Titel.
**Zugang:** Feed-Drittbeleg plausibel. Produktive Nutzbarkeit und artikelbezogener Zugang erst im autorisierten Test.
**Konkret recherchierte Adressen:**
- [rss](https://larepublica.pe/rss/home.xml) – `third_party_evidenced`; Feeder nennt die exakte URL und listet aktuelle Beiträge. ([Beleg](https://feeder.co/discover/9f8d995a70/larepublica-pe)).
- [section_listing](https://larepublica.pe/tag/sociedad) – `publisher_indexed`; Indexierte Themenliste enthielt Novembermeldungen. ([Beleg](https://larepublica.pe/tag/sociedad)).
**Okt/Nov:** November belegt, ein belastbarer Oktober-Archivzugang blieb offen.
**Nächster Qualifikationsschritt:** home.xml gegen den bestehenden Wirtschaftsfeed vergleichen. Standardmeldungen, Liveblogs und Spiegeltexte getrennt zählen.
**Grenzen:** Ein kopfseitiger Kurznachrichtenfeed allein liefert keine rückwirkende Monatsabdeckung.
**Weitere Quellen:** [Zweiter Drittbeleg für home.xml.](https://checkrss.com/la-republica-rss-feed/) · [Veröffentlichungsbeleg am 10.11.2026 als Liveformat.](https://larepublica.pe/sociedad/2026/11/10/papa-leon-xiv-en-peru-en-vivo-sigue-minuto-a-minuto-su-llegada-sus-primeras-actividades-el-mensaje-a-los-fieles-y-las-ultimas-noticias-de-su-visita-993410)

#### P2 · RPP Noticias (PE-R03)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Textredaktion eines peruanischen Rundfunksenders mit nationalem und regionalem Ressort.
**Zusätzliche Scope-Prüfung:** broadcaster text newsroom; separate outlet-type decision, not an ordinary newspaper.
**Befund/Begründung:** Zusätzliche redaktionelle Perspektive, sofern originäre redaktionelle Fließtexte aus dem Senderangebot getrennt aufgenommen werden können.
**Eigentum/Unabhängigkeit:** Sender und Portal als eine Einheit werten.
**Zugang:** Indexierte redaktionelle Listen. In den indexierten Ergebnissen erscheinen alte XML-Adressen unter HTML-Titeln.
**Konkret recherchierte Adressen:**
- [section_listing](https://rpp.pe/ultimas-noticias) – `publisher_indexed`; Offizielles laufendes Nachrichtenlisting. ([Beleg](https://rpp.pe/ultimas-noticias)).
- [section_listing](https://rpp.pe/peru) – `publisher_indexed`; Offizielle Peru-Ressortseite. ([Beleg](https://rpp.pe/peru)).
**Okt/Nov:** Stabiler Monatszugang für Okt./Nov. im passiven Recherchefenster offen.
**Nächster Qualifikationsschritt:** Text, Hörbeitrag, Video und Agenturmaterial im Test trennen. RSS mit MIME- und Formatprüfung untersuchen, wenn geeignete Verlagsdokumentation vorliegt.
**Grenzen:** Eignung als Vergleichsquelle hängt vom Einschluss von Textredaktionen aus dem Rundfunk ab.
**Weitere Quellen:** [Ältere RSS-Anleitung dient als Hinweis für eine spätere Feedprüfung.](https://rpp.pe/peru/actualidad/sigue-las-ultimas-noticias-en-nuestros-rss-noticia-237722)

### Chile (CL) – C

726.058 BODY-Wörter bei 36,3 % der Zielmarke. La Tercera stellt rund 87,3 % der Wörter. BioBioChile und The Clinic waren außerhalb des Plans. Emol/El Mercurio hat eine offene Identitätszuordnung.

**Strategie:** Bei bekannten Titeln mit brauchbarer Oktober-Evidenz ansetzen. El Mostrador als zusätzlichen digitalen Titel prüfen. Der Emol-Kanal bleibt bis zur Identitätsentscheidung gesondert.

#### P1 · El Mostrador (CL-R03)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Digitales chilenisches Medium mit Ressort País, Politik und weiteren Nachrichten.
**Befund/Begründung:** Eigene politische und nationale Berichterstattung kann die starke Dominanz eines einzelnen Titels im aktuellen Bestand reduzieren.
**Eigentum/Unabhängigkeit:** Verlags- und Eigentümerzuordnung vor Aufnahme dokumentieren.
**Zugang:** Öffentlich indexierte Verlagsrubriken. Feedformat und Artikelauszug im Probeverfahren prüfen.
**Konkret recherchierte Adressen:**
- [section_listing](https://www.elmostrador.cl/noticias/pais/) – `publisher_indexed`; Verlagsrubrik País. ([Beleg](https://www.elmostrador.cl/noticias/pais/)).
- [paginated_listing](https://www.elmostrador.cl/claves/chile/page/1/) – `publisher_indexed`; Indexierter Themeneinstieg mit Paginierung. ([Beleg](https://www.elmostrador.cl/claves/chile/page/1/)).
- [paginated_listing](https://www.elmostrador.cl/categoria/tendencias/page/1/) – `publisher_indexed`; Indexierte Rubrik mit datierten Meldungen im Zeitraum. ([Beleg](https://www.elmostrador.cl/categoria/tendencias/page/1/)).
**Okt/Nov:** Rubrikindex zeigte Einträge Ende Oktober und Anfang November. Das nationale Korpuspotenzial ist separat nach Datum und Textsorte zu prüfen.
**Nächster Qualifikationsschritt:** País als Hauptstrecke testen. News-Dialogstrecken, Kolumnen und Videoseiten getrennt ausweisen.
**Grenzen:** Startseiten und Tags können dieselben Artikel mehrfach verlinken.
**Weitere Quellen:** [Verlagsübersicht für Nachrichten.](https://www.elmostrador.cl/noticias/)

#### P1 · BioBioChile (CL-R01)

**Bestandsbezug:** `cl_biobiochile` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Text-Nachrichtenredaktion eines chilenischen Rundfunkmediums mit regionaler und nationaler Berichterstattung.
**Zusätzliche Scope-Prüfung:** broadcaster text newsroom; separate outlet-type decision, not an ordinary newspaper.
**Befund/Begründung:** Die Oktoberaufnahme zählte am News-Sitemap 296 Einträge und 200 Kandidaten. IN5 umfasste den Titel nicht.
**Eigentum/Unabhängigkeit:** Redaktionelles Portal und Radio Bío Bío im Medienprofil verknüpfen.
**Zugang:** Der FeedBurner-Kanal wurde in der Oktoberaufnahme wegen Robots-Parsefehler abgelehnt. Auswahl beschränkt sich auf zulässige, registrierte Kanäle.
**Konkret recherchierte Adressen:**
- [news_sitemap](https://www.biobiochile.cl/news-sitemap.xml) – `registry_only`; Registrierter und im Oktober getesteter Kanal. Eignet sich zur Prüfung aktueller Meldungen. ([Beleg](https://www.biobiochile.cl/news-sitemap.xml)). Bereits im Register.
- [sitemap_index](https://www.biobiochile.cl/static/sitemap.xml) – `registry_only`; Registrierter Kanal. Historische Tiefenabdeckung offen. ([Beleg](https://www.biobiochile.cl/static/sitemap.xml)). Bereits im Register.
**Okt/Nov:** Artikel für November belegt. Ein News-Sitemap kann auf aktuelle Inhalte begrenzt sein. Oktober-Reichweite des Index prüfen.
**Nächster Qualifikationsschritt:** Planabwesenheit aufklären, dann kleine Kanalprüfung mit getrenntem Sampling der regionalen und nationalen Textartikel.
**Grenzen:** Audio, Video und Doppelzählung mit Rundfunkarchiv ausschließen.
**Weitere Quellen:** [Verlagsseite zur Nachrichtenredaktion.](https://www.biobiochile.cl/quienes-somos/biobiochile/) · [Datiertes Beispiel nationaler Textberichterstattung.](https://www.biobiochile.cl/noticias/nacional/chile/2026/11/19/ciencia-sin-quimica-los-correos-las-tensiones-con-lincolao-y-una-intervencion-fallida-de-la-moneda.shtml)

#### P1 · The Clinic (CL-R02)

**Bestandsbezug:** `cl_the_clinic` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Chilenisches Nachrichten- und Reportageportal mit Politik, Stadt und Kultur.
**Befund/Begründung:** Das registrierte, im Oktober geprüfte RSS hatte nur zehn Einträge. Indexierte Paginierung bietet einen separaten Weg in ältere Meldungen.
**Eigentum/Unabhängigkeit:** Verlagsgruppe und Originalanteil im Stichprobentest dokumentieren.
**Zugang:** Öffentlich indexierte Beispiele. Zugangs- und Rechteprüfung im lokalen Verfahren.
**Konkret recherchierte Adressen:**
- [rss](https://www.theclinic.cl/feed/) – `registry_only`; Registrierter Oktoberkanal, zehn Einträge und zehn Kandidaten. ([Beleg](https://www.theclinic.cl/feed/)). Bereits im Register.
- [paginated_listing](https://www.theclinic.cl/lo-ultimo/page/2) – `publisher_indexed`; Indexierte zweite Seite der Neuigkeitenliste. ([Beleg](https://www.theclinic.cl/lo-ultimo/page/2)).
- [paginated_listing](https://www.theclinic.cl/lo-ultimo/page/86) – `publisher_indexed`; Indexbeleg deutlich tieferer Paginierung. Die Seitennummer zeigt eine bewegliche Position. ([Beleg](https://www.theclinic.cl/lo-ultimo/page/86)).
**Okt/Nov:** Tiefe Paginierung belegt. Stabile Q4-Datumsgrenzen blieben offen.
**Nächster Qualifikationsschritt:** Vor Erstaufnahme HTML-Artikel von Podcast, Newsletter und Umfrage-PDF trennen. Datum aus der Artikelseite bestimmen.
**Grenzen:** Bewegliche Seitennummern eignen sich erst nach datumsbasierter Begrenzung für reproduzierbare Backfill-Stichproben.
**Weitere Quellen:** [Redaktioneller Rubrikbeleg.](https://www.theclinic.cl/noticias/actualidad/)

### Panama (PA) – C

803.989 BODY-Wörter bei 40,2 % der Zielmarke. Die Oktoberabdeckung liegt bei 8,8 %. Panamá América war im Plan und lieferte null Artikel über seinen RSS-Kanal. La Estrella de Panamá war trotz zweier Oktoberkanäle außerhalb des Plans.

**Strategie:** Datierte Okt.-Stichprobe über Tageszeitungsarchive und registrierte Sitemap-Indizes. Neue Textredaktion nur bei zusätzlichem Ertrag und nach Genrebereinigung. Bereits erfasste Gruppenpublikationen gemeinsam gewichten.

#### P1 · La Estrella de Panamá (PA-R02)

**Bestandsbezug:** `pa_laestrelladepanama` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Panamaische Tageszeitung mit Landesressort und Druckausgabe.
**Befund/Begründung:** Zwei dokumentierte Oktoberkanäle existieren. Der Titel fehlte in IN5, obwohl der Länderbestand im Oktober dünn ist.
**Eigentum/Unabhängigkeit:** Verlagszuordnung und Titelüberschneidungen verifizieren.
**Zugang:** Verlagsangebot umfasst kostenpflichtiges Online-Abo. Frei zugängliche Texte und Abobereiche separat beurteilen.
**Konkret recherchierte Adressen:**
- [sitemap_index](https://www.laestrella.com.pa/megasitemap.xml) – `registry_only`; Register und Oktoberaufnahme: 2.416 Einträge und 200 Kandidaten. ([Beleg](https://www.laestrella.com.pa/megasitemap.xml)). Bereits im Register.
- [sitemap](https://www.laestrella.com.pa/sitemap.xml) – `registry_only`; Register und Oktoberaufnahme: 82 Einträge und Kandidaten. ([Beleg](https://www.laestrella.com.pa/sitemap.xml)). Bereits im Register.
- [section_listing](https://www.laestrella.com.pa/panama) – `publisher_indexed`; Indexiertes Landesressort mit Verlagsnavigation. ([Beleg](https://www.laestrella.com.pa/panama)).
**Okt/Nov:** Verlagseditionen belegt. Die Nachprüfung muss für Oktober und November webbasierte Artikel-Volltexte zeigen.
**Nächster Qualifikationsschritt:** Indexierte Kandidaten nach Monaten gliedern und freie Standardartikel mit datumstreuen Metadaten verifizieren.
**Grenzen:** PDF-Titelseiten bleiben reiner Editionsbeleg.
**Weitere Quellen:** [Digitale Titelseite am Übergang Oktober/November. Editionsbeleg.](https://www.laestrella.com.pa/binrepository/general-1-portada-pagina-1-57_181-14893816_20261031161824.pdf#page=1) · [November-Titelseite. Editionsbeleg.](https://www.laestrella.com.pa/binrepository/general-1-portada-pagina-1-2026-11-05t1_181-14935238_20261105162608.pdf#page=1) · [Monatliches Online-Abonnement.](https://store.laestrella.com.pa/index.php?controller=product&id_product=20&rewrite=la-estrella-online-mensual-)

#### P1 · Panamá América (PA-R01)

**Bestandsbezug:** `pa_panama_america` – kein Bestandsdatensatz BODY; 0 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Panamaische Tageszeitung mit Nación-Ressort.
**Befund/Begründung:** Der RSS-Kanal lieferte in IN5 keine Artikel. Der indexierte Nación-Bereich enthält redaktionelle Texte mit Datum.
**Eigentum/Unabhängigkeit:** Historische Verlagsdokumentation ordnet den Titel Grupo EPASA zu. Abgleich mit Crítica und Día a Día erforderlich.
**Zugang:** Indexierte Listungs- und Artikelseiten. Zugriff und Veröffentlichungszeit gesondert prüfen.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://www.panamaamerica.com.pa/nacion?page=1) – `publisher_indexed`; Indexierte Nación-Paginierung als Alternative zum ertragslosen RSS. ([Beleg](https://www.panamaamerica.com.pa/nacion?page=1)).
**Okt/Nov:** Redaktioneller Nación-Volltext für November indexiert. Oktobernachweise aus El Pulso gehören zum Meinungsformat.
**Nächster Qualifikationsschritt:** Grund für Nullabrufe im bestehenden Kanal aus Betriebsnachweis bestimmen. Probe auf datierte Artikel der Nación-Liste und Gruppenüberschneidungen begrenzen.
**Grenzen:** Die datierten El-Pulso-Einträge zeigen Aktivität, bilden aber kein allgemeines Nachrichtenarchiv.
**Weitere Quellen:** [Nación-Artikel vom 17.11.2026.](https://www.panamaamerica.com.pa/nacion/gobierno-inicia-conversaciones-para-una-reapertura-controlada-y-segura-de-la-mina-cobre-panama-1282189) · [Verlagsartikel über das Gruppenportfolio.](https://www.panamaamerica.com.pa/nacion/preventa-2014-de-grupo-epasa-905103) · [Lesebeleg mehrerer Tage im Oktober und November aus einem Meinungsformat.](https://www.panamaamerica.com.pa/el-pulso)

#### P2 · TVN Noticias (PA-R03)

**Bestandsbezug:** `pa_tvn_noticias` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Panamaischer Fernsehsender mit eigener Online-Textredaktion im Landesressort.
**Zusätzliche Scope-Prüfung:** broadcaster text newsroom; separate outlet-type decision, not an ordinary newspaper.
**Befund/Begründung:** Im älteren Bestand als Hypothese ohne belegten Kanal geführt. Indexierte Landeslisten einschließlich Unterseite erlauben eine gezielte Prüfung.
**Eigentum/Unabhängigkeit:** Online-News und Fernsehsender als dieselbe Redaktionsmarke kennzeichnen.
**Zugang:** Teilbereiche enthalten Bewegtbild. Allgemeiner Zugang und Volltextanteil offen.
**Konkret recherchierte Adressen:**
- [section_listing](https://www.tvn-2.com/nacionales/) – `publisher_indexed`; Indexierte Landesnachrichten. ([Beleg](https://www.tvn-2.com/nacionales/)).
- [paginated_listing](https://www.tvn-2.com/nacionales/panama/1/) – `publisher_indexed`; Indexierte Unterseite des Länderschlagworts Panamá. ([Beleg](https://www.tvn-2.com/nacionales/panama/1/)).
**Okt/Nov:** Q4-Kandidaten sichtbar. Eine konsistente Okt.- und Nov.-Navigation ist offen.
**Nächster Qualifikationsschritt:** Ressortseiten auf kanonische, datierte Textartikel mit ausreichender Länge prüfen. Videoreine Treffer entfernen.
**Grenzen:** Kurznachrichten mit Bewegtbild und Meldungsdublettenkontrolle sind entscheidend.
**Weitere Quellen:** [Textliches Nachrichtenbeispiel im Landesressort.](https://www.tvn-2.com/nacionales/martin-torrijos-condena-atentado-periodista-pide-cambiar-forma-de-gobernar_1_2271181.html)

### Kolumbien (CO) – C

833.050 BODY-Wörter bei 41,7 % der Zielmarke. Okt.-Anteil 11,0 %. Für El Nuevo Siglo endeten 292 Wellenzeilen im wissenschaftlichen Hold. El Colombiano blieb bei LISTING_NEEDS_RULE außerhalb des Plans. El Tiempo ist LEGAL_HOLD.

**Strategie:** El Colombiano für Antioquia und El Heraldo für die Karibikregion prüfen. El Nuevo Siglo über Session E behandeln. El Tiempo bleibt bis zur separaten Betreiberentscheidung außerhalb des Scopes.

#### P1 · El Heraldo (Barranquilla) (CO-R02)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Kolumbianische Regionalzeitung mit Sitz in Barranquilla, Berichterstattung aus Atlántico, Karibik und Kolumbien.
**Befund/Begründung:** Regionale Breite und datierte Artikel aus beiden Zielmonaten passen zu den Lücken im Bestand.
**Eigentum/Unabhängigkeit:** Die Druck-, Regional- und Online-Ressorts als Haupttitel zusammenführen.
**Zugang:** Der Verlag bietet ein digitales Abonnement an. Freie redaktionelle HTML-Texte gesondert beobachten.
**Konkret recherchierte Adressen:**
- [section_listing](https://www.elheraldo.co/barranquilla/) – `publisher_indexed`; Verlagsliste für Barranquilla. ([Beleg](https://www.elheraldo.co/barranquilla/)).
- [paginated_listing](https://www.elheraldo.co/edicion-impresa/?page=5) – `publisher_indexed`; Indexierte Seite des Print-Ressorts des Verlags. ([Beleg](https://www.elheraldo.co/edicion-impresa/?page=5)).
**Okt/Nov:** In beiden Monaten datierte HTML-Artikel belegt. Datiertes Artikelrouting ersetzt keine belegte Vollständigkeitsnavigation.
**Nächster Qualifikationsschritt:** Kanonische Beiträge aus Barranquilla und Colombia prüfen. Abonnenteninhalte, Print-Edición, Agenturmaterial und HTML-Artikel getrennt ausweisen.
**Grenzen:** Agentur- und Syndikationsquote in der Stichprobe bestimmen.
**Weitere Quellen:** [Nachrichtenartikel vom 10.10.2026.](https://www.elheraldo.co/colombia/2026/10/10/tres-sismos-se-registraron-en-colombia-durante-la-madrugada-de-este-sabado-estas-fueron-las-zonas/) · [Nachrichtenartikel vom 03.11.2026.](https://www.elheraldo.co/colombia/2026/11/03/sismo-de-magnitud-56-sacudio-a-colombia-durante-la-madrugada-de-este-martes-3-de-noviembre/) · [Digitalabonnement.](https://www.elheraldo.co/suscripcion-digital/)

#### P1 · El Colombiano (CO-R01)

**Bestandsbezug:** `co_elcolombiano` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Tageszeitung mit Schwerpunkt Medellín und Antioquia sowie eigener Landesredaktion.
**Befund/Begründung:** Registriert und mit konkreten Discovery-Adressen versehen. Die regionale Ergänzung wäre für das Panel sinnvoll, wenn eine belastbare Listenregel funktioniert.
**Eigentum/Unabhängigkeit:** Identität und redaktionelle Eigenständigkeit des Haupttitels gegenüber Nebenangeboten im Probeverfahren klären.
**Zugang:** Nur die registrierte Hauptdomain prüfen. Suchindizierte Spiegel auf Subdomains sind kein Zugangsvorschlag.
**Konkret recherchierte Adressen:**
- [sitemap](https://www.elcolombiano.com/sitemapforgoogle.xml) – `registry_only`; Registrierter Kanal, dessen aktuelle Eignung offen ist. ([Beleg](https://www.elcolombiano.com/sitemapforgoogle.xml)). Bereits im Register.
- [section_listing](https://www.elcolombiano.com/colombia) – `publisher_indexed`; Indexiertes Landesressort mit redaktioneller Berichterstattung. ([Beleg](https://www.elcolombiano.com/colombia)).
- [section_listing](https://www.elcolombiano.com/medellin) – `registry_only`; Registrierter Einstieg ins Regionalressort. Oktoberstatus LISTING_NEEDS_RULE. ([Beleg](https://www.elcolombiano.com/medellin)). Bereits im Register.
**Okt/Nov:** Ein stabiler, mit Hauptdomain und sauberem Datum belegter Okt./Nov.-Pfad blieb offen.
**Nächster Qualifikationsschritt:** Registrierte Hosts sowie Artikel- und Listenmerkmale vor kleiner datierter Probe und Freigabe prüfen.
**Grenzen:** Subdomain-Dubletten und Veranstaltungs-/Spezialseiten könnten den Ertrag verzerren.

#### P2 · Vanguardia (Santander) (CO-R03)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Kolumbianische Regionalzeitung mit eigener Lokalredaktion in Bucaramanga und Santander.
**Befund/Begründung:** Ergänzt das Regionalprofil. Eine publizierte Website-Umgestaltung im Dezember macht technische Prüfung des Zugangs besonders wichtig.
**Eigentum/Unabhängigkeit:** Verlag und lokale redaktionelle Zuschreibung vor Aufnahme prüfen.
**Zugang:** Verlagsangebot unterscheidet Inhaltsbereiche für registrierte Benutzer. Nur zulässige öffentliche Artikel in die Probe einbeziehen.
**Konkret recherchierte Adressen:**
- [section_listing](https://www.vanguardia.com/area-metropolitana/) – `publisher_indexed`; Indexierte Lokalredaktion Area Metropolitana. ([Beleg](https://www.vanguardia.com/area-metropolitana/)).
- [author_listing](https://www.vanguardia.com/autor/redaccion-area-metropolitana/) – `publisher_indexed`; Indexiertes Verlagsprofil der Lokalredaktion mit verlinkten Artikeln. ([Beleg](https://www.vanguardia.com/autor/redaccion-area-metropolitana/)).
**Okt/Nov:** Datiertes Novemberbeispiel sichtbar. Offene, geeignete Artikel für beide Monate sind gesondert zu prüfen.
**Nächster Qualifikationsschritt:** Probe erst nach Validierung der neuen kanonischen URL-Struktur und eines öffentlichen Textsamples priorisieren.
**Grenzen:** Zusätzlicher Regionalwert ist plausibel. Zugang und Monatsausbeute bleiben offen.
**Weitere Quellen:** [Bericht zur Website-Umstellung im Dezember.](https://www.vanguardia.com/area-metropolitana/bucaramanga/2026/12/06/vanguardia-se-transforma-asi-sera-la-nueva-manera-de-informarse-en-santander/) · [Datiertes Novemberbeispiel aus dem registrierungspflichtig gekennzeichneten Pfad.](https://www.vanguardia.com/contenido-registrados/2026/11/12/que-hacer-en-bucaramanga-y-su-area-metropolitana-durante-el-puente-festivo-agenda-cultural-del-13-al-16-de-noviembre/)

### Ecuador (EC) – C

907.791 BODY-Wörter bei 45,4 % der Zielmarke. Primicias und El Universo stellen zusammen rund 92,1 % der Wörter. El Comercio war in IN5 ohne Artikelabruf, Expreso stand außerhalb des Plans.

**Strategie:** Monats- bzw. Tagesarchive von El Comercio als vorrangigen Q4-Piloten nutzen. Expreso nach Digitalisierung und La Hora für zusätzliche regionale Breite prüfen.

#### P1 · La Hora (EC-R03)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Ecuadorianische Zeitung mit Landes- und Provinzausgaben. Zusätzliche regionale Reichweite gegenüber dem bestehenden Panel.
**Befund/Begründung:** Verlagsnavigation und zwei datierte HTML-Belege für Okt. und Nov. liefern eine überprüfbare Ausgangslage.
**Eigentum/Unabhängigkeit:** Regionale Editionen als verwandte Redaktionseinheiten dokumentieren. Gemeinsame Artikel anhand kanonischer URLs und Inhalt deduplizieren.
**Zugang:** Indexierte Artikel und Verlagslisten. Rechte und Mehrregionen-Dubletten im autorisierten Pilot prüfen.
**Konkret recherchierte Adressen:**
- [topic_listing](https://www.lahora.com.ec/tema/edicion-nacional-t49417) – `publisher_indexed`; Indexierte Verlagsseite für Edición Nacional. ([Beleg](https://www.lahora.com.ec/tema/edicion-nacional-t49417)).
- [topic_listing](https://www.lahora.com.ec/tema/guayaquil-t49641) – `publisher_indexed`; Indexierte regionale Verlagsseite. ([Beleg](https://www.lahora.com.ec/tema/guayaquil-t49641)).
**Okt/Nov:** Datierte Artikel in beiden Monaten. Abrufbare historische Listungsreichweite offen.
**Nächster Qualifikationsschritt:** Probe mit landesweiter und regionaler Liste sowie Messung tatsächlicher originärer, datierter Texte und Wiederveröffentlichungen.
**Grenzen:** Rubriken und Tags sind inhaltlich selektiv.
**Weitere Quellen:** [Verlagsprofil.](https://www.lahora.com.ec/pages/sobre-nosotros.html) · [Artikelbeleg 16.10.2026.](https://www.lahora.com.ec/seguridad/daniel-noboa-oficializo-el-toque-de-queda-en-ecuador-en-que-provincias-estara-vigente-20261016-0013.html) · [Artikelbeleg 22.11.2026.](https://www.lahora.com.ec/politica/fenomeno-de-el-nino-que-efectos-hay-hasta-este-22-de-noviembre-en-ecuador-20261122-0018.html)

#### P1 · Expreso (EC-R02)

**Bestandsbezug:** `ec_expreso` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Ecuadorianische Nachrichtenredaktion aus Guayaquil mit überregionalen Ressorts. Der Verlag meldete den Wechsel von Print zu Digital.
**Befund/Begründung:** 79 Einträge im bei der Oktoberaufnahme erfassten RSS. Redaktioneller Fokus auf Guayaquil ergänzt das aktuelle Panel.
**Eigentum/Unabhängigkeit:** Eigentumsverhältnisse und gemeinsame Redaktion mit etwaigen Gruppentiteln verifizieren.
**Zugang:** Der Print-Digital-Wechsel kann Routen und Zugang verändert haben. Öffentlich indexierte Beiträge sind Einzelfälle.
**Konkret recherchierte Adressen:**
- [rss](https://www.expreso.ec/rss/home.xml) – `registry_only`; Registrierter und im Oktober getesteter Kanal mit 79 Kandidaten. ([Beleg](https://www.expreso.ec/rss/home.xml)). Bereits im Register.
- [section_listing](https://www.expreso.ec/ultimas-noticias-expreso/) – `publisher_indexed`; Indexiertes Últimas-noticias-Angebot. ([Beleg](https://www.expreso.ec/ultimas-noticias-expreso/)).
**Okt/Nov:** Novemberartikel indexiert. Ein stabiler Okt.-Navigationsweg blieb offen.
**Nächster Qualifikationsschritt:** Frische des registrierten Feeds und frei zugängliche BODY-Texte nach dem Digitalwechsel prüfen.
**Grenzen:** Ein aktueller RSS-Feed liefert allein keinen Nachweis rückwärtiger Monatsabdeckung.
**Weitere Quellen:** [Verlagseditorial zum Digitalwechsel.](https://www.expreso.ec/opinion/editoriales/diario-expreso-inicia-nueva-etapa-papel-edicion-digital-298689.html) · [Indexierter relevanter Artikel aus dem Novemberkontext.](https://www.expreso.ec/ecuador/nuevo-toque-queda-ecuador-regira-medida-noviembre-2026-299294.html)

#### P1 · El Comercio (Ecuador) (EC-R01)

**Bestandsbezug:** `ec_el_comercio` – kein Bestandsdatensatz BODY; 0 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Ecuadorianische Zeitung mit nationaler und regionaler Berichterstattung.
**Befund/Begründung:** Null IN5-Artikelabrufe trotz vorgesehener RSS- und News-Sitemap-Kanäle. Die auf Monate und Tage datierten Listen bieten ein konkretes historisches Arbeitsfenster.
**Eigentum/Unabhängigkeit:** Ecuadorianischer Titel ist separat von der gleichnamigen peruanischen Zeitung zu führen.
**Zugang:** Öffentlich indexierte Archivseiten. Crawl-Erlaubnis und Volltextstatus der verlinkten Artikel offen.
**Konkret recherchierte Adressen:**
- [daily_archive](https://www.elcomercio.com/2026/10/01/) – `publisher_indexed`; Verlagsarchiv zum 01.10.2026. ([Beleg](https://www.elcomercio.com/2026/10/01/)).
- [daily_archive](https://www.elcomercio.com/2026/10/27/) – `publisher_indexed`; Verlagsarchiv zum 27.10.2026. ([Beleg](https://www.elcomercio.com/2026/10/27/)).
- [monthly_archive](https://www.elcomercio.com/2026/11/) – `publisher_indexed`; Verlagsarchiv November mit indexierten paginierten Folgeseiten. ([Beleg](https://www.elcomercio.com/2026/11/)).
- [paginated_monthly_archive](https://www.elcomercio.com/2026/11/page/20/) – `publisher_indexed`; Konkreter Seitenbeleg in Monatsarchiv. ([Beleg](https://www.elcomercio.com/2026/11/page/20/)).
**Okt/Nov:** Beide Monate belegt. Das Novemberarchiv enthält in der Suche mehrere Dutzend Seiten, mit schwankenden Seitenzählungen zwischen Snippets.
**Nächster Qualifikationsschritt:** Ursache der bisherigen Nullabrufe prüfen. Dann publizierte Datumsangaben, kanonische URLs und BODY je aus zwei Okt.-Tagen und zwei Nov.-Seiten zählen.
**Grenzen:** Indexgröße bleibt ein Explorationssignal. Dubletten, dynamische Pagination und spätere Änderungen können Archiveinträge verschieben.
**Weitere Quellen:** [Offizielles Jahresarchiv.](https://www.elcomercio.com/2026/)

### Venezuela (VE) – C

915.341 BODY-Wörter bei 45,8 % der Zielmarke. El Nacional stellt rund 69,4 % der Wörter. Efecto Cocuyo, Analítica und El Universal waren trotz früherer Kanalbelege außerhalb des Plans. El Impulso hat historischen Zugriffshold.

**Strategie:** Efecto Cocuyo auf autorisierte, getrennt dokumentierte Routen begrenzen. Neue digitale Redaktionen mit Nachrichten- und Regionaltexten ergänzen. El Impulso bleibt im Hold-Verfahren.

#### P1 · El Pitazo (VE-R02)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Venezolanische digitale Nachrichtenredaktion mit Politik, regionalen Meldungen, Reportagen und Erklärstücken.
**Befund/Begründung:** Regionale Ergänzung und datierte redaktionelle Nachrichten. Datiert indexierte Verlagslistung ist eine belastbare Discovery-Hypothese.
**Eigentum/Unabhängigkeit:** Selbstdarstellung des Verlags dokumentiert das journalistische Projekt.
**Zugang:** Öffentliche Webindizierung erlaubt keine Rückschlüsse auf lokale Zugriffskontrollen. Die Fachsessions berücksichtigen aktuelle Richtlinien.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://elpitazo.net/category/politica/page/17/) – `publisher_indexed`; Indexergebnis einer konkreten Seite der Politikliste. ([Beleg](https://elpitazo.net/category/politica/page/17/)).
- [section_listing](https://elpitazo.net/category/reportajes/) – `publisher_indexed`; Indexierte Reportagenrubrik. ([Beleg](https://elpitazo.net/category/reportajes/)).
- [dated_listing_snapshot](https://elpitazo.net/category/zzdestacado_3/) – `publisher_indexed`; Indexierte redaktionelle Auswahl mit mehreren datierten Novembertexten. Systematische Tiefe offen. ([Beleg](https://elpitazo.net/category/zzdestacado_3/)).
**Okt/Nov:** Datiertes Novembermaterial belegt. Beleg einer stabilen Oktoberliste fehlt.
**Nächster Qualifikationsschritt:** Kleine Probe für Politik und Regionen, mit Inhaltsprüfung gegen Agenturübernahmen und reine Ankündigungen. Datum aus Artikelseiten beziehen.
**Grenzen:** Paginierte Seitenpositionen können sich durch neue Inhalte verschieben.
**Weitere Quellen:** [Verlagsprofil.](https://elpitazo.net/quienes-somos/) · [Redaktioneller Artikel vom 13.11.2026.](https://elpitazo.net/politica/instalan-cuarta-ronda-de-la-mesa-de-dialogo-no-habra-declaracion-oficial-este-13-de-noviembre/)

#### P1 · Efecto Cocuyo (VE-R01)

**Bestandsbezug:** `ve_efecto_cocuyo` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Venezolanische Digitalredaktion mit Landespolitik und Gesellschaft.
**Befund/Begründung:** Der Oktoberkanal /rss hatte zehn Kandidaten. Indexierte Verlagsrubriken und eine datierte Autorenpaginationsseite stützen eine gezielte Archivprobe.
**Eigentum/Unabhängigkeit:** Verlagsprofil belegt redaktionelle Identität. Gruppenzuordnung vor Aufnahme ergänzen.
**Zugang:** Die Oktoberaufnahme verweigerte den konkreten Sitemap-Index /sitemap.xml wegen Zugriffskontrolle. Für jede alternative Route aktuellen Hold-Scope vor Probe prüfen.
**Konkret recherchierte Adressen:**
- [rss](https://efectococuyo.com/rss) – `registry_only`; Registrierter Kanal mit zehn Oktoberkandidaten. ([Beleg](https://efectococuyo.com/rss)). Bereits im Register.
- [section_listing](https://efectococuyo.com/la-humanidad/) – `publisher_indexed`; Indexierte Gesellschaftsrubrik. ([Beleg](https://efectococuyo.com/la-humanidad/)).
- [section_listing](https://efectococuyo.com/politica/) – `publisher_indexed`; Indexierte Politikrubrik. ([Beleg](https://efectococuyo.com/politica/)).
- [paginated_author_listing](https://efectococuyo.com/author/efecto-cocuyo-efectococuyo/page/9/) – `publisher_indexed`; Indexierte Autorenseite mit publizierten Meldungen Ende Oktober. ([Beleg](https://efectococuyo.com/author/efecto-cocuyo-efectococuyo/page/9/)).
**Okt/Nov:** Ende Oktober über indexierte Autorenliste. Novemberbeleg in Internaciones zeigt Periodenaktivität. Umfang venezolanischer Nachrichten pro Monat offen.
**Nächster Qualifikationsschritt:** Hold-Scope klären und in erlaubten Kanälen Textformate und Monatsgrenzen testen. Ausgeschlossenen Sitemap-Index unberührt lassen.
**Grenzen:** Autorenseite bildet nur einen Ausschnitt der Redaktionsbeiträge ab.
**Weitere Quellen:** [Redaktionelles Selbstporträt.](https://efectococuyo.com/sobre-nosotras/quienes-somos/) · [Zeitweilig indexierte publizierte Beiträge im November.](https://efectococuyo.com/internacionales/)

#### P2 · TalCual (VE-R03)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Venezolanische Redaktion mit Landespolitik, Gesellschaft und Meinungsbeiträgen.
**Befund/Begründung:** Eine konkret dokumentierte RSS-Adresse mit Drittbeobachtung im Zielzeitraum ergänzt die Kandidatenliste.
**Eigentum/Unabhängigkeit:** Titel und Verlag vor Aufnahme erfassen. Eventuelle gemeinsame Artikel mit anderen digitalen Redaktionen zählen getrennt von redaktioneller Eigenproduktion.
**Zugang:** Drittanbieter nennt einen erfolgreichen November-Check. Aktuelle Zugangs- und Robots-Entscheidung vor der Probe.
**Konkret recherchierte Adressen:**
- [rss](https://talcualdigital.com/feed/) – `third_party_evidenced`; Drittanbieter dokumentiert 20 RSS-Einträge am 18.11.2026 einschließlich Nachrichten und Meinungsstücken. ([Beleg](https://checkrss.com/talcual-rss-feed/)).
**Okt/Nov:** Feed-Drittbeleg für November. Zurückreichendes Oktoberarchiv offen.
**Nächster Qualifikationsschritt:** Feedprobe mit Standardnachrichten getrennt von Kolumnen. Vor Q4-Einsatz datierten Archivweg und zugängliche Standardartikel nachweisen.
**Grenzen:** Der dokumentierte Feed mischt Meinungsartikel und Nachrichten.
**Weitere Quellen:** [Eigenes Redaktionshandbuch.](https://talcualdigital.com/wp-content/uploads/2023/04/Manual-de-Estilo-TalCual-2023.pdf#page=3) · [Externe Zweitnennung der Feed-Adresse.](https://www.arcadiagames.net/es/discover/13fdd2a91f/talcualdigital-com)

#### P2 · El Universal (Venezuela) (VE-R04)

**Bestandsbezug:** `ve_eluniversal` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Venezolanische Nachrichtenmarke mit nationalen Ressorts.
**Befund/Begründung:** Ein registrierter Oktoberkanal hatte 18 Kandidaten, fehlte aber in IN5. Geeignet als nachgelagerte Prüfung der tatsächlichen Angebotsbreite.
**Eigentum/Unabhängigkeit:** Separater Titel gegenüber El Universal in anderen Ländern. Verlags- und Eigentümerdaten abgleichen.
**Zugang:** Technischer Beleg aus der Oktoberaufnahme. Aktuelle Zugangs- und Datumsqualität sind offen.
**Konkret recherchierte Adressen:**
- [sitemap](https://www.eluniversal.com/sitemap.xml) – `registry_only`; Registrierter Oktoberkanal mit 18 Einträgen und Kandidaten. ([Beleg](https://www.eluniversal.com/sitemap.xml)). Bereits im Register.
**Okt/Nov:** Ausreichend verlässliche Monatsnavigation im Suchindex blieb offen.
**Nächster Qualifikationsschritt:** Zuerst Ursache der Planabwesenheit feststellen. Folgeschritt auf registrierte URL und datierte kanonische HTML-Stichprobe begrenzen.
**Grenzen:** Kleine bekannte Kanalmenge spricht für nachrangige Behandlung gegenüber den besser belegten Alternativen.

### Honduras (HN) – C

990.089 BODY-Wörter, 49,5 % des Ziels. 63,4 % stammen von Hondudiario. Oktober und November sind mit 38,3 % und 37,5 % vertreten. Criterio war in der Welle gesperrt. La Prensa war trotz einer bisherigen Tier-A-Route nicht eingeplant.

**Strategie:** Zusätzliche redaktionelle Perspektiven und Regionalberichterstattung priorisieren. Die beiden OPSA-Titel nur als einen Verlagsverbund zählen.

#### P1 · Criterio.hn (HN-R02)

**Bestandsbezug:** `hn_criterio` – 7.358 BODY; 0 2xx
**Disposition:** `hold_review` · `HOLD_REVIEW_ONLY_NO_PROBES`
**Profil:** Digitales honduranisches Medium, bezeichnet sich als unabhängig.
**Befund/Begründung:** Redaktionell relevante Ergänzung. 7.358 BODY-Wörter im Bestand, null Item-Requests in der Welle bei Origin-Hold.
**Eigentum/Unabhängigkeit:** Redaktion laut Selbstdarstellung unabhängig. Rechtliche Eigentümerschaft offen.
**Zugang:** Aktuellen Hold beibehalten.
**Konkret recherchierte Adressen:**
- [section_page](https://criterio.hn/category/actualidad/) – `publisher_indexed`; Bereits registrierte und in der Welle geplante Ressortseite. Indizierte datierte Meldungen beider Monate. ([Beleg](https://criterio.hn/category/actualidad/)). Bereits im Register.
**Okt/Nov:** Beide Monate im Ressortindex belegt.
**Nächster Qualifikationsschritt:** Hold-Grund anhand der vorhandenen Evidenz prüfen. Neue Live-Qualifikation erst nach regulärer Aufhebung des Holds.
**Grenzen:** Indexer-Sichtbarkeit ändert den Hold nicht.
**Weitere Quellen:** [Redaktionelles Profil.](https://criterio.hn/) · [14.10. und 06.11.2026 in indexierter Actualidad-Liste.](https://criterio.hn/category/actualidad/)

#### P1 · La Prensa (HN-R01)

**Bestandsbezug:** `hn_la_prensa` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Publikumszeitung mit honduranischer Landes- und Lokalberichterstattung.
**Befund/Begründung:** Registriert und 2026-10 mit nutzbarem Sitemap-Kanal, bei der 72-Stunden-Welle nicht eingeplant.
**Eigentum/Unabhängigkeit:** La Prensa und El Heraldo gehören laut Verlags-FAQ zu Grupo OPSA.
**Zugang:** Der Verlag beschreibt Registrierung für unbeschränkten Zugang. Bereits sichtbare Indexseiten belegen keinen zulässigen oder vollständigen BODY-Abruf.
**Konkret recherchierte Adressen:**
- [paginated_section](https://www.laprensa.hn/honduras/?page=1) – `publisher_indexed`; Indizierte Ressortseite mit Seitenparameter. ([Beleg](https://www.laprensa.hn/honduras/?page=1)).
- [sitemap](https://www.laprensa.hn/sitemap.xml) – `registry_only`; Kanal hatte in der Oktober-Readiness 200 Kandidaten. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json)). Bereits im Register.
**Okt/Nov:** Der Index der Druckausgaben nennt 30.10. und 04.11.2026. HTML-Artikelabdeckung für diese Tage bleibt offen.
**Nächster Qualifikationsschritt:** Ursache der fehlenden Einplanung und Zugangsregeln klären. Nur bei Freigabe den registrierten Sitemap-Kanal und relevante zugängliche HTML-Texte mit El Heraldo vergleichen.
**Grenzen:** Abhängige Quellen. Print-PDFs und HTML-Daten getrennt halten.
**Weitere Quellen:** [Verlagsverbund und Registrierungsmodell.](https://www.laprensa.hn/institucionales/preguntas-frecuentes) · [Indizierter Überblick über Druckausgaben mit Q4-Daten, nur Editionsbeleg.](https://ediciones.laprensa.hn/ediciones.php/viewer.php?fname=Li4vbWVkaWEvcGRmcy9MUDIwMjUtMDgtMjEtQlppdnJSNHEzamZpLnBkZg%3D%3D)

#### P2 · El Heraldo (HN-R03)

**Bestandsbezug:** `hn_el_heraldo` – 260.795 BODY; 1.001 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Honduranische allgemeine Tagespresse.
**Befund/Begründung:** 1.001 2xx-Seiten, 818 nach experimentellem Extraktor nutzbar, 404 ohne Flag. Ressortliste als Vergleich für sauberere Kandidatenselektion.
**Eigentum/Unabhängigkeit:** Grupo OPSA, gemeinsamer Verbund mit La Prensa.
**Zugang:** Registrierungsmodell und Verlagsregeln prüfen. Bereits gesicherte Seiten sind die erste Prüfbasis.
**Konkret recherchierte Adressen:**
- [section_page](https://www.elheraldo.hn/honduras/) – `publisher_indexed`; Indizierte Landesnachrichtenliste. ([Beleg](https://www.elheraldo.hn/honduras/)).
**Okt/Nov:** Druckausgaben 30.10. und 06.11. indexiert. Der Ressortlistenbefund betrifft aktuelle Artikel.
**Nächster Qualifikationsschritt:** Bewahrte URL-Klassen aus der Welle auswerten. Nur bei hinreichendem Zusatznutzen den Ressortweg qualifizieren.
**Grenzen:** Die Zählung ohne Flag ist eine technische und keine wissenschaftliche Qualitätskennzahl.
**Weitere Quellen:** [Verlagsverbund und Nutzungsbedingungen.](https://www.elheraldo.hn/institucionales/condiciones-de-uso-servicio) · [Ausgabenindex mit Oktober- und Novemberdaten.](https://www.elheraldo.hn/edicionimpresa/?c=US&page=2)

### Spanien (ES) – C

995.576 BODY-Wörter, 49,8 % des Ziels. La Vanguardia und elDiario.es liefern zusammen 93,0 %. Dezember umfasst 50,4 %. Bei El Mundo stehen 297 HTTP-2xx-Seiten 441 BODY-Wörtern gegenüber.

**Strategie:** Regionale Breite und unabhängige Redaktionsstile ergänzen. El Mundo wissenschaftlich prüfen, bevor mehr Abrufe eingeplant werden.

#### P1 · La Voz de Galicia (ES-R01)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionale allgemeine Tageszeitung mit galicischen Lokalausgaben und spanischsprachigen Artikeln.
**Zusätzliche Scope-Prüfung:** regional bilingual media environment; Spanish texts only.
**Befund/Begründung:** Ergänzt Galicien und mindert die Dominanz der bisherigen zwei großen Quellen.
**Eigentum/Unabhängigkeit:** La Voz de Galicia S.A. und Corporación Voz de Galicia auf Verlagsseite genannt.
**Zugang:** Der Verlag weist Abonnements und eine gesonderte galicische Sprachversion aus. Zugänglichkeit, Artikelsprachen und rechtliche Erfassung für die vorgesehenen URLs prüfen.
**Konkret recherchierte Adressen:**
- [rss](https://www.lavozdegalicia.es/index.xml) – `third_party_evidenced`; Öffentlicher Feed laut Drittquelle. ([Beleg](https://radardeprensa.es/medios/lavozdegalicia)).
- [rss](https://www.lavozdegalicia.es/galicia/index.xml) – `third_party_evidenced`; Galicia-Feed laut Feedverzeichnis. ([Beleg](https://feeder.co/es/discover/7d73c1a899/lavozdegalicia-es-galicia-index-htm)).
- [section_page](https://www.lavozdegalicia.es/galicia/) – `publisher_indexed`; Indiziertes Landesressort. Der Verlag führt einen RSS-Index. ([Beleg](https://www.lavozdegalicia.es/rss/)).
**Okt/Nov:** Artikelstichproben in beiden Monaten. Archivtiefe der Feeds offen.
**Nächster Qualifikationsschritt:** Vor Aufnahme Origin, Feed-Format, datierte originäre Artikel und Zugriff im autorisierten Test bestätigen. Sprachversionen und Ressortdubletten deduplizieren.
**Grenzen:** Der RSS-Index belegt die offiziellen Rubriken. Die exakten XML-Adressen stammen aus zwei Drittquellen.
**Weitere Quellen:** [Verlag, RSS-Verzeichnis, Lokalausgaben, Sprachwechsel und Abonnement.](https://www.lavozdegalicia.es/rss/) · [Datierter spanischer HTML-Artikel am 26.10.2026.](https://www.lavozdegalicia.es/noticia/galicia/2026/10/26/galicia-logra-segunda-ampliacion-autogobierno-ano-2008/00031793040415195277172.htm) · [Datierter spanischer HTML-Artikel am 02.11.2026.](https://www.lavozdegalicia.es/noticia/galicia/2026/11/02/460-profesionales-101-maquinas-quitanieves-forman-dispositivo-invierno-carreteras-estatales-gallegas/00031793627994631572477.htm)

#### P1 · El Mundo (ES-R02)

**Bestandsbezug:** `es_el_mundo` – 441 BODY; 297 2xx
**Disposition:** `scientific_review` · `SCIENTIFIC_REVIEW_EXISTING_BYTES_FIRST`
**Profil:** Überregionale spanische Tageszeitung. Bereits registriert.
**Befund/Begründung:** 297 HTTP-2xx-Aufnahmen in der Welle, 441 BODY-Wörter. 285 Nennungen access_unclear im Endbestandsbericht.
**Eigentum/Unabhängigkeit:** Verlagsgruppe für diese Prüfung nicht neu verifiziert.
**Zugang:** Access-unclear- und Paid-teaser-Fälle an gesicherten Stichproben bewerten.
**Konkret recherchierte Adressen:**
- [rss](https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml) – `registry_only`; Bereits in Readiness und Wellenplan. Mehr Discovery hat wissenschaftlich geringe Priorität. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json)). Bereits im Register.
**Okt/Nov:** Kein qualifizierter historischer Kanal in dieser Recherche.
**Nächster Qualifikationsschritt:** E soll URL-Typ, gelieferte Textoberfläche und CORE-Ablehnungsgründe aus vorhandenen Abrufen vergleichen.
**Grenzen:** Befund bezieht sich auf die dokumentierten Stichproben und die vorhandene Projektbewertung.
**Weitere Quellen:** [Technische Wellenbilanz.](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md)

#### P2 · 20minutos (ES-R03)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `defer` · `DEFER_NO_ACQUISITION`
**Profil:** Spanische allgemeine Tageszeitung mit mehreren regionalen Druckausgaben.
**Befund/Begründung:** Potenzielle redaktionelle Ergänzung. Zuerst Rechte- und Scopeentscheidung.
**Eigentum/Unabhängigkeit:** 20 Minutos Editora, S.L. im Impressum der Ausgabenübersicht.
**Zugang:** Die Verlagsseite weist einen ausdrücklichen Rechtevorbehalt aus. Aufnahme erst nach Prüfung im etablierten Verfahren.
**Konkret recherchierte Adressen:**
- [print_archive_reference](https://www.20minutos.es/edicion_impresa/) – `publisher_indexed`; Verlag belegt tagesbezogenes Druckarchiv und regionale Editionen. Referenz für Coverage, kein BODY-Kanal. ([Beleg](https://www.20minutos.es/noticia/5678041/0/consulta-nuestra-hemeroteca-digital-que-historias-te-hemos-contado-cada-dia-largo-estos-25-anos/)).
**Okt/Nov:** Oktober-HTML belegt. Druckarchiv ist kein Nachweis für Monatstiefe bei Webartikeln.
**Nächster Qualifikationsschritt:** Vorgemerkt für Rechteprüfung und gegebenenfalls Discovery eines aktuellen HTML-Artikelkanals.
**Grenzen:** Historische Verlagsmeldung zu RSS reicht nicht als heutiger technischer Beleg.
**Weitere Quellen:** [Druckausgaben, Verlag und Rechtevorbehalt.](https://www.20minutos.es/edicion_impresa/) · [Datierter HTML-Artikel aus 27.10.2026.](https://www.20minutos.es/nacional/octubre-terminara-con-estabilidad-para-dar-paso-un-bloqueo-que-podria-traer-lluvias-en-noviembre-se-va-dar-un-vuelco-europa_7053439_0.html)

### Guatemala (GT) – C

1.103.097 BODY-Wörter, 55,2 % des Ziels. Prensa Libre liefert 53,3 %. Oktober 24,2 %, November 30,4 %, Dezember 45,4 %.

**Strategie:** Bereits bekannte investigative und regionale Quellen ergänzen, klar nach Ressort und Textsorte erfassen.

#### P1 · Plaza Pública (GT-R01)

**Bestandsbezug:** `gt_plaza_publica` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Guatemaltekisches digitales Investigativ- und Reportagemedium.
**Zusätzliche Scope-Prüfung:** investigative reportage; supplementary press stratum.
**Befund/Begründung:** Bisher NO_EVIDENCED_CHANNEL. Öffentlich indizierte, datierbare Reportagensammlung mit Datumseingaben und Pagination.
**Eigentum/Unabhängigkeit:** Der Verlag nennt Rückhalt der Provincia de Centroamérica und Adresse an der Universidad Rafael Landívar. Die genaue Eigentümerstruktur offen lassen.
**Zugang:** Keine technische oder rechtliche Zugangsprüfung durchgeführt.
**Konkret recherchierte Adressen:**
- [date_filter_archive](https://plazapublica.com.gt/reportaje/) – `publisher_indexed`; Datumsfilter, datierte Reportagen, Pagination und Verlinkung zu Artikelzielen im Index. ([Beleg](https://plazapublica.com.gt/reportaje/)).
- [section_archive](https://plazapublica.com.gt/articulo/) – `publisher_indexed`; Datierter Artikelbereich, eigene Textsorte. ([Beleg](https://plazapublica.com.gt/articulo/)).
**Okt/Nov:** Datumstreffer und direkte Artikelverlinkung für Oktober und November in derselben Sammlung.
**Nächster Qualifikationsschritt:** Herkunft ohne www mit registrierter Hypothese abgleichen. Datumssuche und Pagination an sicheren Testseiten qualifizieren. Reportage und Fremdübernahme gesondert markieren.
**Grenzen:** Bei Ausgewogenheit von Genres und Frequenz als Ergänzung zur Tagespresse betrachten.
**Weitere Quellen:** [Selbstbeschreibung des journalistischen Profils.](https://plazapublica.com.gt/) · [Indizierte Reportagen am 08. und 27.10. sowie 02., 11. und 13.11.2026. Datumsauswahl und Seitennavigation.](https://plazapublica.com.gt/reportaje/)

#### P1 · Prensa Comunitaria (GT-R02)

**Bestandsbezug:** `gt_prensa_comunitaria` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Guatemaltekisches Gemeinschaftsmedium mit regionaler Berichterstattung und Team vor Ort.
**Zusätzliche Scope-Prüfung:** community/indigenous regional reporting; original Spanish prose and publisher scope.
**Befund/Begründung:** Bisher NO_EVIDENCED_CHANNEL. Ressort Norte bietet zusätzliche lokale Perspektiven.
**Eigentum/Unabhängigkeit:** Selbstdarstellung als Prensa Comunitaria / Kilómetro 169.
**Zugang:** Öffentliche Indexansicht. Die Zugangsbedingungen und Sprachverteilung bleiben zu prüfen.
**Konkret recherchierte Adressen:**
- [section_archive](https://prensacomunitaria.org/category/norte/) – `publisher_indexed`; Indiziertes Regionalressort mit datierten Beiträgen. ([Beleg](https://prensacomunitaria.org/category/norte/)).
**Okt/Nov:** Norte listet 15.10.2026. Weitere Belege in beiden Monaten im Spezialdossier.
**Nächster Qualifikationsschritt:** Kanonische Ressortseiten und Herkunft der Artikel qualifizieren. Parameter aus zufälligen Suchindex-URLs ignorieren. Regionale Auswahl und Spanischprüfung aufnehmen.
**Grenzen:** Community- und Spezialberichterstattung bewusst als solche kennzeichnen.
**Weitere Quellen:** [Redaktionelle und gemeinschaftliche Ausrichtung.](https://prensacomunitaria.org/quienes-somos/) · [Indexbeleg eines Sammelthemas mit Beiträgen von 28.10. und 09.11.2026. Ansicht mit Spezialparametern nur als Evidenz.](https://prensacomunitaria.org/especial/la-movilizacion/?e-page-0709e99=3&e-page-3954a8a=2&e-page-43875c8=3&e-page-86a01e2=2)

#### P2 · La Hora (GT-R03)

**Bestandsbezug:** `gt_lahora` – 109.429 BODY; 163 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Allgemeine guatemaltekische Tagespresse mit nationalen Rubriken.
**Befund/Begründung:** Bestehende Quelle mit 109.429 BODY-Wörtern. Die Welle nutzte nur den RSS-Kanal. Der historische Nachschub könnte vom bestehenden Sitemap-Index profitieren.
**Eigentum/Unabhängigkeit:** Verlagsgruppe noch nicht gesondert geprüft.
**Zugang:** Verifizierten Zugriff auf die geplanten Artikelstichproben nach geltendem Verfahren prüfen.
**Konkret recherchierte Adressen:**
- [sitemap_index](https://lahora.gt/sitemap_index.xml) – `registry_only`; In Oktober-Readiness geführt, aber nicht in der 72-Stunden-Welle eingeplant. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json)). Bereits im Register.
- [paginated_listing](https://lahora.gt/page/889/) – `publisher_indexed`; Indizierte paginierte Portada-Ansicht mit 14.10.-Beleg. Seitennummer verschiebt sich. ([Beleg](https://lahora.gt/page/889/)).
**Okt/Nov:** 14.10. in archivierter Listenansicht, 10.11. am Artikel.
**Nächster Qualifikationsschritt:** Registrierten Sitemap-Index zuerst qualitativ prüfen. Monatstiefe belegen. Deduplizierung mit bestehendem RSS.
**Grenzen:** Die paginierte Beispieladresse ist keine stabile Datumsauswahl.
**Weitere Quellen:** [Datierter November-HTML-Artikel.](https://lahora.gt/lh-economia/esmith/2026/11/10/el-tiempo-avanza-y-cacif-pide-cumplir-compromisos-del-acuerdo-comercial-con-ee-uu-now/)

### Paraguay (PY) – C

1.333.449 BODY-Wörter, 66,7 % des Ziels. Drei größere Titel leisten praktisch den gesamten Bestand. Dezember 73,9 %, Oktober 7,9 % und November 18,1 %. Noticias CDE lieferte fünf Item-Seiten vor einem Hold.

**Strategie:** Historische Tiefe und neue redaktionelle Herkunft priorisieren. Gleiches Verlagshaus hat bei der Diversität weniger Zusatznutzen.

#### P1 · El Nacional (PY-R01)

**Bestandsbezug:** neue Hypothese (kein geltender Outlet-ID).
**Disposition:** `new_outlet` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Digitales paraguayisches Nachrichtenmedium für nationale Aktualität und Politik, seit 2020 laut Selbstauskunft.
**Befund/Begründung:** Neue Quellenhypothese mit Artikeln aus beiden gesuchten Monaten. Kann gegenüber den bisherigen drei großen Titeln die Auswahl erweitern.
**Eigentum/Unabhängigkeit:** Wirtschaftlich unabhängige Eigentümerschaft noch nicht belegt.
**Zugang:** Nur indexierte Artikelseiten ausgewertet. Zugriffs- und Publisherregeln offen.
**Konkret recherchierte Adressen:**
- [homepage_listing](https://elnacional.com.py/) – `publisher_indexed`; Verlagsstartseite mit verlinkten Ressorts und aktuellen Meldungen. Formale Archivroute noch nicht gesichert. ([Beleg](https://elnacional.com.py/)).
**Okt/Nov:** Datumssichere Artikelstichproben in beiden Monaten. Ein durchsuchbarer Tiefenkanal ist offen.
**Nächster Qualifikationsschritt:** Eigentümer und Umfang eigener Berichterstattung klären. Autorisiert dauerhafte listenbasierte Route und zwei datierte BODY-Stichproben prüfen.
**Grenzen:** Die Startseite ist ein Discovery-Ansatz, ohne bestätigte Pagination.
**Weitere Quellen:** [Verlagsselbstbeschreibung und Gründungsjahr.](https://elnacional.com.py/politica/seis-anos-haciendo-periodismo-nacional-entra-nueva-era-n110957/amp) · [HTML-Beleg 15.10.2026.](https://elnacional.com.py/politica/alianza-impensada-n113616) · [HTML-Beleg 18.11.2026.](https://elnacional.com.py/politica/congreso-acorrala-fuerza-otra-caida-n115420)

#### P1 · ABC Color (PY-R03)

**Bestandsbezug:** `py_abc_color` – 575.845 BODY; 1.341 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Paraguayische nationale Tageszeitung.
**Befund/Begründung:** Wichtigster bisheriger Lieferant. Kandidat für eine rückwärts gerichtete Stichprobe über vorhandene breitere nationale Kanäle.
**Eigentum/Unabhängigkeit:** Verlagsstruktur hier nicht neu verifiziert.
**Zugang:** Den Artikelzugang auf unveränderten Originalrouten prüfen.
**Konkret recherchierte Adressen:**
- [sitemap](https://api.diarioabc.com.py/storage/sitemaps/nacionales-sitemap.xml) – `registry_only`; Nationaler Sitemap-Kanal im Register, nicht in der Welle eingeplant. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
- [sitemap_index](https://www.abc.com.py/arc/outboundfeeds/sitemap-index?outputType=xml) – `registry_only`; Allgemeiner registrierter Sitemap-Index, nicht im Wellenplan. ([Beleg](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)). Bereits im Register.
**Okt/Nov:** November-Artikel in Nacionales bestätigt. Archivtiefe der beiden Kanäle offen.
**Nächster Qualifikationsschritt:** Vorhandene Sitemap-Historie und kontrolliert explorierte Unterindizes auf Datumstiefe, General-News-Anteil und Duplikate prüfen.
**Grenzen:** Sitemap-Index und Ressortkanal sind bekannte Möglichkeiten, keine neuentdeckte Quelle.
**Weitere Quellen:** [Datierter November-HTML-Beleg in Nacionales.](https://www.abc.com.py/nacionales/2026/11/20/el-nino-desplazados-por-el-rio-parana-vuelven-a-sus-casas-mientras-el-chaco-sigue-afectado/)

#### P2 · Diario HOY (PY-R02)

**Bestandsbezug:** `py_diario_hoy` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Paraguayisches digitales Nachrichtenangebot mit Politik und Landesberichterstattung.
**Befund/Begründung:** Bisher NO_EVIDENCED_CHANNEL. Ressortliste und datierte Artikel sind belegt. Kein zusätzlicher unabhängiger Verlagsverbund gegenüber La Nación.
**Eigentum/Unabhängigkeit:** La Nación dokumentiert 2015 den Erwerb von Diario HOY durch Grupo Nación. Gegenwärtige Zuordnung vor Aufnahme erneut bestätigen.
**Zugang:** Abruf- und Wiederverwendungsregeln vor Test klären.
**Konkret recherchierte Adressen:**
- [section_page](https://www.hoy.com.py/politica) – `publisher_indexed`; Indiziertes Politikressort mit Artikelverlinkung. ([Beleg](https://www.hoy.com.py/politica)).
**Okt/Nov:** November-HTML belegt. Indexierter Fotoblog aus Oktober ist kein geeigneter BODY-Nachweis.
**Nächster Qualifikationsschritt:** Vor Ausbau prüfen, welche eigenständigen Texte gegenüber La Nación hinzukommen. Nur qualifizierte Ressorts und Artikeltypen aufnehmen.
**Grenzen:** Priorität niedrig angesichts der bekannten Gruppenverwandtschaft.
**Weitere Quellen:** [Publizierter Erwerb durch Grupo Nación.](https://www.lanacion.com.py/2015/08/18/grupo-nacion-compra-los-diarios-hoy-y-popular-y-radio-laser/) · [Datierter HTML-Artikel am 05.11.2026.](https://www.hoy.com.py/nacionales/2026/11/05/riera-sale-del-ministerio-del-interior-en-plena-crisis-politica)

### Dominikanische Republik (DO) – C

1.430.576 BODY-Wörter, 71,5 % des Ziels. Vier produktive Titel. Dezember 51,6 %, Oktober und November haben je rund ein Viertel.

**Strategie:** Erst historische Unterdeckung der gut belegten Titel reduzieren. Unabhängige Zusatztitel nur bei echter redaktioneller Abdeckung ergänzen.

#### P1 · Diario Libre (DO-R01)

**Bestandsbezug:** `do_diario_libre` – 503.058 BODY; 841 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Dominikanische allgemeine Tageszeitung mit eigener Online-Redaktion.
**Befund/Begründung:** 503.058 BODY-Wörter im Bestand. Tageslisten erlauben eine kalendarisch gezielte Historienprobe.
**Eigentum/Unabhängigkeit:** Verlagsgruppe nicht gesondert geprüft.
**Zugang:** Datumslisten sind öffentlich indexiert. Artikel- und Nutzungsqualifikation steht separat aus.
**Konkret recherchierte Adressen:**
- [dated_daily_listing](https://www.diariolibre.com/listado/2026-10-14) – `publisher_indexed`; Indexierter HTML-Tagesartikelindex am 14.10.2026. ([Beleg](https://www.diariolibre.com/listado/2026-10-14)).
- [dated_daily_listing](https://www.diariolibre.com/listado/2026-11-26) – `publisher_indexed`; Indexierter HTML-Tagesartikelindex am 26.11.2026. ([Beleg](https://www.diariolibre.com/listado/2026-11-26)).
- [archive_index](https://www.diariolibre.com/archivo-historico/2026) – `publisher_indexed`; Suchindex nennt Monatsübersicht. Eine zweite Darstellung lieferte nur Archivgerüst. Tageslisten sind deshalb stärker belegt. ([Beleg](https://www.diariolibre.com/archivo-historico/2026)).
**Okt/Nov:** HTML-Tageslisten für beide Monate belegt.
**Nächster Qualifikationsschritt:** Kleine Tagesstichprobe aus Oktober und November, tatsächliche coverage und Dubletten gegen Bestand messen. Kalenderlinks verwenden, Pagination/Datumsparameter erst anhand zugelassener Evidenz ableiten.
**Grenzen:** Zwei bestätigte HTML-Tage sind kein Vollständigkeitsnachweis für das Quartal.
**Weitere Quellen:** [Zweite Tagesliste im Oktober.](https://www.diariolibre.com/listado/2026-10-16) · [Datierte Artikeloberfläche im November.](https://www.diariolibre.com/actualidad/nacional/2026/11/23/feminicidios-en-republica-dominicana-cifras-alarmantes/3728424)

#### P2 · Acento (DO-R02)

**Bestandsbezug:** `do_acento` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Digitales dominikanisches Nachrichtenmedium mit nationalen Rubriken, Eigenbeiträgen und externem Material.
**Befund/Begründung:** Bisher NO_EVIDENCED_CHANNEL. Indexierte Politikliste mit regulären Artikelzielen.
**Eigentum/Unabhängigkeit:** Eigentümerstruktur offen.
**Zugang:** Öffentliche Sichtbarkeit der Rubrik bestätigt. Abruf-, Rechte- und BODY-Prüfung ausstehend.
**Konkret recherchierte Adressen:**
- [section_page](https://acento.com.do/seccion/politica.html) – `publisher_indexed`; Verlinkte Politik-Rubrik mit Autorennamen und Artikelzielen. ([Beleg](https://acento.com.do/seccion/politica.html)).
**Okt/Nov:** November-Belege vorhanden. Monatstiefe und Oktober-Coverage der Ressortlisten offen.
**Nächster Qualifikationsschritt:** Eigene Regierungs-, Politik- und Landesberichterstattung gegenüber BBC, France24 und anderen Partnern abgrenzen. Erst geeignete Teilpopulation und verlässlichen Discovery-Kanal qualifizieren.
**Grenzen:** Die Homepage als Ganzes enthält Fremdmaterial und Videos.
**Weitere Quellen:** [Startseite mit Ressorts und ausdrücklich ausgewiesenen Partnerinhalten.](https://acento.com.do/) · [Indexierter November-Beleg aus Politik.](https://acento.com.do/politica/asi-se-movio-la-politica-dominicana-este-fin-de-semana-juramentaciones-recorridos-y-encuentros-9790680.html)

### Argentinien (AR) – C

1.941.292 BODY-Wörter, 97,1 % des Ziels. Dezember 80,3 %, Oktober 9,4 %, November 10,3 %.

**Strategie:** Keine allgemeine Mengenausweitung. Vor allem gezielte Oktober-/November-Reparatur mit regionaler Streuung.

#### P1 · Página/12 (AR-R01)

**Bestandsbezug:** `ar_pagina12` – kein Bestandsdatensatz BODY; nicht in der Welle
**Disposition:** `rediscovery` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Allgemeine argentinische Tageszeitung mit Politik-, Wirtschafts- und Regionalressorts.
**Befund/Begründung:** Registriert, in der Welle nicht eingeplant, alter Portada-RSS im Oktober HTTP 404. Verlag publiziert andere standardisierte Feedpfade und eine tiefe Politikliste.
**Eigentum/Unabhängigkeit:** Im Verlagsfooter Grupo Octubre und im Kontakt Editorial La Página S.A. genannt.
**Zugang:** Mitgliedschaft und öffentliche Teile unterscheiden. Feed-Dokumentation und indexierte Artikel belegen keine Freigabe für Volltexte.
**Konkret recherchierte Adressen:**
- [rss](https://www.pagina12.com.ar/arc/outboundfeeds/rss/portada) – `publisher_indexed`; Verlag verlinkt diesen Arc-Portada-Feed ausdrücklich. ([Beleg](https://www.pagina12.com.ar/rss/)).
- [rss](https://www.pagina12.com.ar/arc/outboundfeeds/rss/secciones/el-pais/notas) – `publisher_indexed`; Vom Verlag verlinkter Politik-Feed. ([Beleg](https://www.pagina12.com.ar/rss/)).
- [paginated_section](https://www.pagina12.com.ar/el-pais/46/) – `publisher_indexed`; Indizierte spanische Politikliste mit datierten Stücken vom 13.10.2026. Tiefe verschiebt sich bei Neupublikationen. ([Beleg](https://www.pagina12.com.ar/el-pais/46/)).
**Okt/Nov:** Politikliste enthält Oktober-Artikel. Einzel-HTML auch im November. Der verlinkte alte Archivbereich ist kein Q4-2026-Beleg.
**Nächster Qualifikationsschritt:** Feeddifferenz als Registeranpassung vorbereiten. Autorisiert neue Feedadresse und historische Ressortlisten getrennt prüfen.
**Grenzen:** Für Argentina nur zeitbezogenes Zusatzziel, kein breitflächiger Frischabruf.
**Weitere Quellen:** [Offizielle RSS-Dokumentation und Verlagszuordnung.](https://www.pagina12.com.ar/rss/) · [Spanischer politischer HTML-Artikel aus Oktober.](https://www.pagina12.com.ar/2026/10/01/la-contraofensiva-del-gobierno-para-bloquear-el-avance-de-la-oposicion-en-el-congreso/) · [Datierte November-HTML-Oberfläche.](https://www.pagina12.com.ar/2026/11/22/las-voces-del-socavon-de-avelino-bazan/)

#### P1 · Diario Río Negro (AR-R02)

**Bestandsbezug:** `ar_rio_negro` – 317.691 BODY; 487 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionalzeitung für Río Negro, Neuquén und Patagonien mit allgemeiner Berichterstattung.
**Befund/Begründung:** 317.691 BODY-Wörter im Gesamtbestand. Pagination ermöglicht potenziell gezielte regionale Oktober-/November-Ergänzung.
**Eigentum/Unabhängigkeit:** Verlagsgruppe hier nicht neu verifiziert.
**Zugang:** Verlag bietet Abonnement. Einzelne öffentlich indizierte Artikel genügen nicht zur Einstufung aller URLs.
**Konkret recherchierte Adressen:**
- [paginated_listing](https://www.rionegro.com.ar/ultimas-noticias/?pag=1) – `publisher_indexed`; Indizierte Nachrichtenliste mit Seitenparameter. ([Beleg](https://www.rionegro.com.ar/ultimas-noticias/?pag=1)).
- [section_page](https://www.rionegro.com.ar/politica/) – `publisher_indexed`; Politikressort mit nationalen und regionalen Artikeln. ([Beleg](https://www.rionegro.com.ar/politica/)).
**Okt/Nov:** Artikel am 30.10. und 25.11.2026. Archivtiefe der Pagination offen.
**Nächster Qualifikationsschritt:** Zuerst kleine regionale Stichprobe im historischen Zeitraum qualifizieren und mit Bestandsduplikaten abgleichen.
**Grenzen:** Verlags-PDF-Archiv nicht als Quelle für HTML-BODY eingeplant.
**Weitere Quellen:** [Datierter Oktober-HTML-Beleg.](https://www.rionegro.com.ar/politica/la-reforma-electoral-enfrenta-dudas-y-el-gobierno-presiona-a-sus-aliados-para-eliminar-las-paso-4778387/) · [Datierter November-HTML-Beleg.](https://www.rionegro.com.ar/politica/juicio-politico-al-stj-de-rio-negro-la-oposicion-no-ratifico-la-denuncia-y-el-tramite-se-archivo-4812402/)

#### P2 · El Tribuno (Salta) (AR-R03)

**Bestandsbezug:** `ar_el_tribuno` – 222.626 BODY; 348 2xx
**Disposition:** `route_expansion` · `CHANNEL_CANDIDATE_PRECHECK_AND_SEPARATE_AUTHORIZATION`
**Profil:** Regionale allgemeine Tagespresse aus Salta.
**Befund/Begründung:** 222.626 BODY-Wörter. Ergänzt Patagonien um den Nordwesten. In der Welle nur RSS, zusätzlich indizierte Ressortpagination vorhanden.
**Eigentum/Unabhängigkeit:** Verlagsgruppe hier nicht neu verifiziert.
**Zugang:** Zugangsregeln und Anteil verfügbarer vollständiger Artikel im geplanten Zeitraum offen.
**Konkret recherchierte Adressen:**
- [paginated_section](https://www.eltribuno.com/seccion/salta/2) – `publisher_indexed`; Indexierte zweite Seite der Salta-Rubrik. ([Beleg](https://www.eltribuno.com/seccion/salta/2)).
- [section_page](https://www.eltribuno.com/salta/) – `publisher_indexed`; Regionale Salta-Liste. ([Beleg](https://www.eltribuno.com/salta/)).
**Okt/Nov:** Oktober-HTML bestätigt, historische Listentiefe und November offen.
**Nächster Qualifikationsschritt:** Nur bei bestätigter historischer Tiefe und regionalem Zusatzgewinn in die Anschlussqualifikation aufnehmen.
**Grenzen:** Die Beispielseite belegt Pagination, keinen festen historischen Zeitraum.
**Weitere Quellen:** [Datierte Publikation vom 30.10.2026.](https://www.eltribuno.com/salta/2026-10-30-21-4-0-halloween-en-salta-una-familia-del-barrio-el-tribuno-transformo-su-casa-en-una-aterradora-esquina-del-terror)

## 5. Empfohlener Übergabeprozess an Sessions D und E

### 5.1 Reihenfolge

1. **Preflight nach Clean Baseline:** aktuellen Register-/Run-/Hold-Stand, Austauschvertrag, CSD-Working-State und Storage-/Task-Status prüfen; keine veralteten Dateien überschreiben. Diese Recherche stellt keine Registrierung oder Autorisierung dar. Die zwölf Einträge in D1 sind ein empfohlenes erstes Review-Panel; in D2/D3 werden weitere Breite und Archivpotenzial parallel bewertet.
2. **P0-Shortlist statt Vollscan:** zunächst wenige eigenständige Quellen pro defizitärem Land: geeignete, bereits registrierte Zeitungen ohne Ertrag, gefolgt von neuen, klar passenden Redaktionen mit belegtem Discovery-Weg; unabhängige Titel und alte Monate bevorzugen. Quellen mit Hold sind nicht Teil einer Abrufliste.
3. **Anhand vorhandener Bytes:** Session E repariert/requalifiziert La Nación CR und El Nuevo Siglo; Content-Quality/6 mit getrenntem zulässigem Qualifikationsdesign; bereits gesicherte Seiten sind die erste Grundlage. El Observador UY/La diaria sowie weitere schlechte CORE-Quellen auf legitime Volltextausbeute prüfen – keine Paywall-Umgehung.
4. **Technische Vorprüfung durch D:** aktueller Opt-out-/Legal-/Access-Hold-Status, Identität/Origin/Verlagsgruppe und Policy; nur eigens freigegebene, kleine Kanal- und Dokumentstichproben gemäß bestehenden Gates. Angebots- und Datumsregeln anhand gesicherter Originalbytes prüfen; bekannte URL-Klassen Hub/Service/Video ausschließen. Kein neuer `REGISTER`, `ACQUISITION_VERIFIED` oder `OPERATIONALLY_STABLE` aus Suchindizevidenz.
5. **Nachweis der Ausbeute:** pro Quelle und Kanal: eindeutige Itemkandidaten, Datumsscope (Okt/Nov/Dez), technisch zulässige Antworten, wissenschaftlich zugelassene BODY-Dokumente und Wörter, Reuse/Syndikation, Fehler- und Hold-Gründe; Kosten pro brauchbarem BODY-Dokument. Erst dann Entscheidung über Registrierung/Freischaltung. Nicht auf 2xx oder bloße Kandidatenanzahl optimieren.
6. **Bedarfsgesteuerte Welle:** erst nach Behebung der operativen Blocker (asynchrone Preservation, body-less Pack-Finalisierung, Hold-Rückkopplung, URL-Klassenfilter, Datum/Telemetry). 20.000 Requests/24 h bleiben bisherige Sicherheitsobergrenze; eigene Autorisierung für die nächste Erhebung und insbesondere Backfill. Keine automatische Aufhebung der Schutzgrenzen oder Erwerbung aufgrund dieses Berichts.

### 5.2 Monats- und Länderbalance

- Steuerungsziel 2 Mio. qualifizierte BODY-Wörter pro Länderzelle und Quartal bleibt. Nicht allein nach Roh-URLs, sondern nach tatsächlichem wissenschaftlichem Bestand und erwarteter qualifizierter Nettoausbeute priorisieren.
- Neben Länderdefizit die Unterdeckung der Monate und unabhängigen Publikationen ausweisen. Oktober/November bewusst mit Archiv-/Listing-Pfaden adressieren und Dezember-Neuerscheinungen weiter schützen. Monatsschwerpunkte als vorläufige Priorisierung; keine neue starre Monatsquote ohne wissenschaftliche Entscheidung.
- Vor Freigabe prüfen, ob eine Quelle mindestens einen zusätzlichen redaktionellen Beitrag leistet und die Daten keine überwiegende Syndikation sind. Bereits erworbenes Material erhalten; Balance ist vor allem Auswahl- und Release-Frage.
- Q4 nähert sich dem Quartalswechsel: ausdrücklich gültigen Scope für Q4-Erwerbung vor Wechsel prüfen. Nach Quartalswechsel greifen die geltenden Datums-/Intakeregeln; ein späterer gezielter Q4-Backfill braucht passende Autorisierung, nicht stillschweigende Sonderbehandlung.

## 6. Reproduzierbarkeit und offene Punkte

- JSON enthält alle 145 Bestandshypothesen und die 102 Rechercheeinträge mit Baseline-Referenzen, Herkunft, Evidenz, Route, Priorität und Ausführungsgate. Format ist bewusst ein separates Rechercheformat. Kein Repo-Import und keine Schemaänderung.
- Archivseiten können ältere datierte Inhalte ausweisen, ohne dass der gesamte historische Bestand wirklich abrufbar oder sprachwissenschaftlich zulässig ist. Anfragen, frei zugängliche Volltexte, technische Channel-Qualifikation, Herausgeberidentität und publizistische Unabhängigkeit müssen vor Registrierung verifiziert werden.
- Die bisherigen konservativen Hold- und Schutzregeln bleiben unverändert. Oktober-Holds sind historische Belege, keine aktuelle Laufzeitprüfung; ein beobachteter Wave-Hold ist ebenfalls kein Beleg seiner heutigen Aufhebung.
- Die Ausbeutebasis ist der veröffentlichte Stock vom 14.12.; heutige lokale CSD-Integration und die Zukunft neuer Aufnahme-/Bestandsrechte wurden nicht direkt geprüft. Der 72-Stunden-Finalreport blieb formal PARTIAL/FAIL; Nachprüfung/Drain dokumentiert, Originalbeleg nicht überschrieben.
- Keine systematische Live-Volumenmessung oder Vollinventur des Medienmarktes, keine juristische Beurteilung, kein statistischer Repräsentativitätsanspruch. Einige Kandidaten sind deshalb Rückstellungs- oder Sonderprofilentscheidungen.

### Git-Quellen (eingefrorener Stand)

- [config/outlet_registry.json](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/outlet_registry.json)
- [config/source_discovery/qualification_dispositions_2026-10-09.json](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/source_discovery/qualification_dispositions_2026-10-09.json)
- [config/intake/intake_readiness_2026-10-10.1.json](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/intake_readiness_2026-10-10.1.json)
- [config/intake/plans/in5-20261214-72h.json](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/intake/plans/in5-20261214-72h.json)
- [docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md)
- [docs/intake/validation/WAVE_IN5_SCIENTIFIC_RESULT_2026-12-14.json](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/intake/validation/WAVE_IN5_SCIENTIFIC_RESULT_2026-12-14.json)
- [docs/agent-runs/2026-12-10_coprepan-adaptive-intake-and-72h-wave.md](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/agent-runs/2026-12-10_coprepan-adaptive-intake-and-72h-wave.md)
- [docs/agent-runs/2026-12-10_coprepan-continuous-processing-stock-and-qualification.md](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/agent-runs/2026-12-10_coprepan-continuous-processing-stock-and-qualification.md)
- [docs/corpus_supply/INDEX.md](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/corpus_supply/INDEX.md)
- [config/monitoring/source_holds.json](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/monitoring/source_holds.json)
- [config/acquisition_policy.json](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/config/acquisition_policy.json)
- [docs/STATUS.md](https://github.com/FTacke/coprepan/blob/d10d0cd3b3d782380edafd7f6ef315cf3b06c831/docs/STATUS.md)

Externe Recherchebelege sind pro Kandidat verlinkt; alle URLs wurden als Hinweise gesammelt, nicht als aktive Acquisition-Routen freigegeben.

