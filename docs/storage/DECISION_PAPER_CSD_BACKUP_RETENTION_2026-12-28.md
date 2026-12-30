# Entscheidungsvorlage: abgestufte Aufbewahrung der datierten CSD-Sicherungen (CO.PRE.PAN)

Stand 28.12.2026. Entwurf, nichts wurde geändert oder gelöscht. Seit heute ist die Rotation ausgesetzt (CPD-0083, `--keep 100000`). GB = 10⁹ Byte. Zahlen aus einem lesenden Durchgang eines Subagenten von Session D; nicht unabhängig nachgemessen. Keine Entscheidung: entschieden ist bisher nur die Aussetzung ([CPD-0083](../decisions/CPD-0083_csd-backup-rotation-suspended.md)).

*Nachtrag 30.12.2026: Der Betreiber hat 14 tägliche und 8 wöchentliche Stände bestätigt
([CPD-0087](../decisions/CPD-0087_csd-backup-retention-daily-and-weekly.md)); die Vorlage bleibt unverändert als Stand vom 28.12.
Dieselbe Regel wurde am 30.12. ausgesetzt und durch [CPD-0089](../decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md) ersetzt.*

## 1. Empfehlung

**S2 „gestuft“** (D:: 14 tägliche, 4 wöchentliche, 3 monatliche Kopien, dazu Quartalsstände und je Release eine Kopie), auf der Freigabe deutlich weniger. S2 ist eine **Zwischenlösung**: Jede Kopie ist eine Vollkopie, D: reicht damit rechnerisch nur bis November 2028 (schwaches Wachstum) bzw. September 2027 (starkes Wachstum). Deshalb mit Prüfpunkt (Vorschlag: eine Kopie > 15 GB **oder** CSD-Kopien auf D: > 750 GB). Bis die Staffel gebaut ist, bleibt die Aussetzung; sie trägt höchstens bis April bis Juli 2027.

## 2. Ist-Zustand

**Gemessen (D:, Protokolle und Dateigrößen vom 28.12.)**

| Kopie | Dateien | Nutzdaten | mit eigenen Prüfbelegen |
|---|---|---|---|
| 17.12. | 112 | 0,53 GB | 1,01 GB |
| 22.12. | 9.889 | 2,62 GB | 3,00 GB |
| 23.12. / 24.12. | 9.896 / 9.909 | 2,63 / 2,64 GB | 3,00 / 3,01 GB |
| 25.12. / 26.12. | 9.971 / 10.010 | 2,71 / 2,79 GB | 3,09 / 3,17 GB |
| 27.12. | 10.534 | 3,01 GB | 3,40 GB |

- Zusammen rund 19,7 GB. Alle sieben Kopien sind vollständig verifiziert und tragen den Halte-Vermerk `KEEP_BY_ORDER_2026-12-27.txt`.
- Laufzeit Sicherung (6 Läufe, 22.–27.12.): 68–83 min, davon Kopieren 49–120 s, Verifikation 4.000–4.900 s. Aufgabengrenze 170 min.
- Wachstum der Nutzdaten: +6,5 / +6,7 / +74 / +76 / +221 MB je Tag (23.–27.12.). Die Arbeitsstände (`releases/`) machen 1,30 GB (43 %) aus; ein neuer Stand ist derzeit 19,7 MB groß (am 23.12.: 6,5 MB).
- Freigabe: Kopien 17.12. (rund 0,7 GB) und 23.12. (rund 2,9 GB); am 28.12. lief die Übertragung des 27.12. Erste vollständige 2,6-GB-Kopie: zwei Läufe (23./24.12.), der zweite bis zum Nachweis 28 min.
- Frei: D: 1.953 GB von 4.097 GB (D: trägt auch andere Sicherungen); Freigabe 1.742 von 3.000 GB laut Volume.
- **Unbekannt:** Kontingent auf der Freigabe, künftige Erhebungstage, Arbeitsstände und Releases je Quartal, Speicherbedarf anderer Nutzer von D:.

## 3. Was eine ältere Kopie schützt, was die neueren nicht schützen

**Der Speicher ist im Normalbetrieb nur anwachsend** (Code `store.py`, `copying.py`): Objekte sind nach ihrem Hash benannt und schreibgeschützt; Zurückziehen und Widerruf verschieben nach `retired/` bzw. `quarantine/` innerhalb des Speichers, und `copy_store` kopiert beides mit.
**Gemessen:** Jede Nutzdatei der sechs älteren Kopien existiert in der Kopie vom 27.12. mit gleicher Größe; nur `REGISTRY.jsonl` und `INTAKES.jsonl` sind dort länger (alter Inhalt ist exakter Anfang). Verglichen wurden Namen und Größen, nicht alle Bytes.

Eigenständig an einer älteren Kopie bleibt:

1. **Ihr Prüfnachweis.** `EVIDENCE.jsonl` und `seals/` entstehen je Kopie und wandern nicht weiter. Beim Entfernen schreibt `prune` den Prüfdatensatz (`BACKUP_VERIFIED.json`) ins Protokoll; Belege und Siegel gehen verloren. „Übernommene“ (carried) Nachweise stehen auch in den neueren Datensätzen weiter, verweisen dann aber auf eine entfernte Kopie (CPD-0079).
2. **Unabhängige Bytes** gegen Schaden an einer neueren Kopie (alle auf derselben Platte D:). Ältere Kopien werden **nie erneut gelesen**; die Fixity-Rotation liest nur die neueste.
3. **Schutz gegen unbemerkte Lücken im Quellspeicher.** Ein beschädigtes, noch referenziertes Objekt lässt die Verifikation scheitern. Ein **komplett fehlendes Arbeitsstands-Verzeichnis** fällt dagegen nach Codelektüre nicht auf: Die Sicherung zählt die vorhandenen Verzeichnisse und gleicht sie nicht mit dem Register ab (nicht erprobt).
4. **Bewusst Entferntes.** Die Bestandsbereinigung (`retention.py`) kann Arbeitsstände aus dem Speicher nehmen (bisher nie ausgeführt); nach einem Widerruf behielte eine ältere Kopie den Inhalt noch unter `objects/`.

**Folgerung:** Ausdünnen riskiert kaum Inhalt. Es verkürzt das Zeitfenster, in dem ein spät entdeckter Fehler behebbar ist, und entfernt datierte Prüfbelege.

## 4. Varianten

Allen gemeinsam (Schutzregeln): nie die neueste vollständig verifizierte Kopie; nie die BACKUP-Kopie, die die Freigabe hält, oder eine laufende Übertragung; nie Unverifiziertes, Fremdes oder Markiertes; **kein Löschen, solange eine Prüfung FAIL meldet**; unvollständige Kopien vertreten keine Stufe.

| Variante | täglich | wöchentl. | monatl. | dauerhaft |
|---|---|---|---|---|
| S1 schlank | 7 | 4 | – | je Release |
| **S2 gestuft** | 14 | 4 | 3 | je Release, je Quartal |
| S3 vorsichtig | 30 (= Frist für carried) | 8 | 12 | je Release, je Quartal |

**Geschätzter Platz auf D: (behaltene Kopien)**

| | A: 6 Mon. | A: 24 Mon. | B: 6 Mon. | B: 24 Mon. |
|---|---|---|---|---|
| eine Kopie | 17 GB | 59 GB | 59 GB | 227 GB |
| alles behalten (Ist) | 1,9 TB | 23 TB | 5,7 TB | 84 TB |
| bisher `--keep 7` | 0,12 TB | 0,41 TB | 0,41 TB | 1,6 TB |
| S1 | 0,24 TB | 1,4 TB | 0,79 TB | 5,1 TB |
| **S2** | 0,40 TB | 2,1 TB | 1,3 TB | 8,0 TB |
| S3 | 0,67 TB | 3,4 TB | 2,2 TB | 12,8 TB |
| D: voll: alles behalten | Juli 2027 | | April 2027 | |
| D: voll: S1 / S2 / S3 | Mitte 2029 / Nov. 2028 / April 2028 | | Dez. / Sept. / Juni 2027 | |

Annahmen: eine Kopie je Tag; Start 3,4 GB; lineares Wachstum je Kopie **A** = +7 GB/Quartal (Fortschreibung der fünf gemessenen Tage, schwache Grundlage), **B** = +28 GB/Quartal (Szenarioannahme, vierfach); ein Release je Monat; „D: voll“ unterstellt, dass alle heute freien 1,95 TB den CSD-Kopien gehören (optimistisch). Die sieben markierten Kopien (+19,7 GB) kommen hinzu.

**Freigabe.** Vorschlag: die 2 neuesten, je Release, je Monat, je Quartal (geschätzt A: 0,12 / 1,1 TB, B: 0,37 / 4,1 TB nach 6 / 24 Monaten; alles behalten bei angenommenen 10 Kopien je Monat: A 0,6 / 7,6 TB, B 1,9 / 28 TB). Unabhängig von der Aufbewahrung: Bei 2 MiB/s und 90 min je Lauf schafft ein Lauf rund 11 GB; in Szenario A braucht eine Kopie nach 6 Monaten etwa 2,3 h, nach 24 Monaten etwa 8 h Übertragung, also mehrere Werktage.

**Langfristig nötig (eigene Vorlage, ungeprüft):** Kopien, die unveränderliche Dateien nur einmal speichern (Zuwachs statt Vollkopie; spart am meisten, ein Bitfehler träfe dann alle Stände), und/oder die Bereinigung alter Arbeitsstände (verkleinert jede künftige Kopie).

## 5. Was zu bauen wäre

Der Code kennt nur „die neuesten N“ (`backup.prune`, `preserve.prune`).

1. Auswahlfunktion nach Stufen mit den Schutzregeln, Begründung je Kopie, Richtlinie in `config`; für D: und Freigabe.
2. Trockenlauf: was bliebe, was ginge, wie viel Platz. Erste echte Löschung erst nach Ihrer Sicht darauf.
3. Release-Anker erkennen (erste Kopie, deren Datensatz das Release führt) und die dauerhaften Kopien in die Fixity-Rotation nehmen.
4. Aufgaben und `scripts/install_csd_tasks.ps1` umstellen. **Achtung:** Das Skript auf `main` setzt noch `--keep 7`; eine Neuinstallation von dort schaltet die Rotation wieder ein.
5. Tests und ein CPD-Eintrag.
6. Unabhängig davon empfohlen: Abgleich Register ↔ Arbeitsstände in der Sicherungsprüfung (Lücke aus 3.3).

## 6. Nur von Ihnen zu entscheiden

1. Darf überhaupt wieder automatisch gelöscht werden, und nach S1, S2 oder S3?
2. Wird die Anordnung vom 27.12. für die sieben markierten Kopien aufgehoben, und wann? Solange der Vermerk liegt, bleiben sie.
3. Welche Stände müssen dauerhaft bleiben (Releases, Quartale, in Studien oder Berichten zitierte)?
4. Müssen Widerrufe oder Löschpflichten auch die Sicherungen erreichen? Das ginge jeder Aufbewahrung vor.
5. Wie viel von D: und von der FB10-Freigabe dürfen die CSD-Kopien belegen?
6. Genügt der Prüfdatensatz im Protokoll als Nachweis einer entfernten Kopie, oder sollen Belege und Siegel archiviert werden (rund 0,39 GB je Kopie, wachsend)?
7. Darf an Tagen ohne neuen Inhalt die Sicherung entfallen?
