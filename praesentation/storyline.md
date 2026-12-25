# Storyline · Roter Faden der Präsentation

Stand 2026-12-17 · Rolle A. Ordnet alle Folien der Vorlage (Artifact 97jqbJ2DnXNpFWzdp4h3RA, `deck.json`) einem Entwurf zu. `muster` und `stilregeln` sind nur Vorlage und erscheinen nicht.

## Kernsätze hintereinander gelesen

| Teil | Kernsatz | Überleitung zum nächsten Teil |
|---|---|---|
| 1 · Ausgangslage | Die ursprüngliche Idee: KI übernimmt die Triage von Support-Tickets. | „Aus drei Zielen werden neun prüfbare Teilaufgaben; zuerst ein Blick auf die Daten.“ |
| 2 · Daten und Vorgehen | Der Datensatz zeigt jedes Ticket so, wie es beim Eingang aussah. | „Mit diesen Daten prüfen wir alle neun Ideen nach denselben drei Fragen.“ |
| 3 · Screening | Drei Prüffragen trennen: 3 Quick Wins, 2 Piloten, 4 verworfen. | „Je Ergebnis sehen wir uns eine Teilaufgabe genauer an.“ |
| 4 · Vertiefungen | Severity gelingt aus dem Text, Priorität erst mit Support-Fällen, Ticket-Typ lohnt nicht. | „Was ist das in Euro wert?“ |
| 5 · Bewertung und Empfehlung | Quick Wins tragen sich ab 1.416 Tickets, mit Kontext ab 527; daher schlank starten, messen, mit Kontext ausbauen. | „Was heißt das für den nächsten Durchlauf?“ |
| 6 · Rücksprung | Was KI kann, hängt am Kontext, den man ihr gibt. | – |

Der Kernsatz von Teil 2 ist ein Vorschlag von Rolle A; Rolle B legt ihn fest. Der Kernsatz von Teil 5 folgt der Empfehlung zu W30 (von Anja angenommen 2026-12-17, Team-Abstimmung offen).

## Zuordnung der Folien

| Nr. | Folie (ID) | Teil | Rolle | Entwurf (Datei · Abschnitt) | Zeit (Min.) Vorlage → Vorschlag | Stand |
|---|---|---|---|---|---|---|
| 1 | `cover` | 0 | A | `praesentation/teil0_rahmen.md` · `cover` | 0,5 → 0,5 | Entwurf |
| 2 | `landkarte` | 0 | A | `teil0_rahmen.md` · `landkarte` | 1,5 → 1 | Entwurf |
| 3 | `idee` | 1 | D | `teil0_rahmen.md` · `idee`; D `praesentation/teil1_einstieg.md` | 1,5 → 1,5 | Entwurf (A und D abgleichen) |
| 4 | `ist` | 1 | D | D `teil1_einstieg.md` | 1,5 → 1,5 | Entwurf D (W4: 60 % statt 69 %) |
| 5 | `teilaufgaben` | 1 | A | `teil3_screening.md` · `teilaufgaben` | 1 → 1 | Entwurf |
| 6 | `daten` | 2 | B | B `praesentation/teil2_daten_und_vorgehen.md` Folien 1–2 | 2,5 → 2,5 | Entwurf B |
| 7 | `aufbereitung` | 2 | B | B `teil2_daten_und_vorgehen.md` Folien 3–4 | 2,5 → 2,5 | Entwurf B (W19 Begriff) |
| 8 | `screening` | 3 | A | `teil3_screening.md` · `screening` | 4 → 4 | Entwurf |
| 9 | `v_severity` | 4 | C | **fehlt** (C2); Grundlage `vertiefung/C1_Bewertungsrahmen.md`, Werte `nachrechnung/c1_sensitivitaet_*.json` | 6 → 5 | Lücke C2 |
| 10 | `v_prioritaet` | 4 | D | D `praesentation/teil4_prioritaet.md` | 6 → 5 | Entwurf D, Werte korrigieren (W1, W21, W27) |
| 11 | `v_tickettyp` | 4 | B | B `praesentation/teil4_ticket_typ.md` | 6 → 5 | Entwurf B |
| 12 | `businesscase` | 5 | A | `teil5_business_case.md` · `businesscase` | 1,5 → 2 | Entwurf, `vorläufig` (W26) |
| 13 | `empfehlung` | 5 | A | `teil5_empfehlung.md` · `empfehlung` | 1 → 1 | Entwurf |
| 14 | `roadmap` | 5 | A | `teil5_empfehlung.md` · `roadmap`; D `teil5_pilot_design.md` | 1 → 1 | Entwurf |
| 15 | `demo` | 5 | C | **fehlt** (C3, Prototyp) | 1,5 → 1,5 | Lücke C3 |
| 16 | `ruecksprung` | 6 | A | `teil6_ruecksprung.md` | 1 → 1 | Entwurf |
| 17 | `lessons` | 6 | alle | **fehlt** (Z1, je Person ein Satz) | 2 → 2 | Lücke Z1 |
| 18 | `quellen` (neu) | 6 | A | `backup_quellen.md` | – → 0 (nur zeigen) | Entwurf |
| 19 | `backup` | Backup | A | `teil7_backup.md` · `backup` | – | Entwurf |
| 20 | `b_routing` | Backup | A | `teil7_backup.md` · `b_routing` | – | Entwurf |
| 21 | `b_aehnlich` | Backup | A | `teil7_backup.md` · `b_aehnlich` | – | Entwurf |
| 22 | `b_komponente` | Backup | A | `teil7_backup.md` · `b_komponente` | – | Entwurf |
| 23 | `b_rueckfrage` | Backup | A | `teil7_backup.md` · `b_rueckfrage` | – | Entwurf |
| 24 | `b_bearbeiter` | Backup | A | `teil7_backup.md` · `b_bearbeiter` | – | Entwurf |
| 25 | `b_relevanz` | Backup | A | `teil7_backup.md` · `b_relevanz` | – | Entwurf |
| – | `b_businesscase` (neu) | Backup | A | `teil5_business_case.md` · `b_businesscase` | – | Vorschlag |

Die Vorlage hat 24 Vortrags- und Backup-Folien (ohne `muster`, `stilregeln`). Neu vorgeschlagen sind `quellen` (nach `lessons`) und `b_businesscase` (nach `b_relevanz`).

## Zeitplan (40 Min.)

| Teil | Folien | Vorlage | Vorschlag |
|---|---|---|---|
| 0 · Rahmen | `cover`, `landkarte` | 2,0 | 1,5 |
| 1 · Ausgangslage | `idee`, `ist`, `teilaufgaben` | 4,0 | 4,0 |
| 2 · Daten | `daten`, `aufbereitung` | 5,0 | 5,0 |
| 3 · Screening | `screening` | 4,0 | 4,0 |
| 4 · Vertiefungen | `v_severity`, `v_prioritaet`, `v_tickettyp` | 18,0 | 15,0 |
| 5 · Bewertung | `businesscase`, `empfehlung`, `roadmap`, `demo` | 5,0 | 5,5 |
| 6 · Schluss | `ruecksprung`, `lessons`, `quellen` | 3,0 | 3,0 |
| **Summe** | | **41,0** | **38,0** |
| Puffer | | −1,0 | 2,0 |

Mit den Zeiten der Vorlage überzieht der Vortrag um 1 Min. Vorschlag: je Vertiefung 5 statt 6 Min., Business Case 2 statt 1,5 Min., `landkarte` 1 statt 1,5 Min. Damit bleiben 2 Min. Puffer. Die Zeiten der anderen Rollen ändert nur das Team.

## Aufgabenverteilung im Team

VL1 verlangt, die Aufgabenverteilung sichtbar zu machen (Waldhör, 2026, Q2, Folie 13). Vorschlag: Farbcode je Rolle auf `landkarte` und Namen in der Fußzeile jeder Folie.

| Rolle | Person | Pakete | Folien |
|---|---|---|---|
| A | Anja | A1 Screening, A2 Empfehlung und Roadmap, A3 Business Case, Storyline | `cover`, `landkarte`, `teilaufgaben`, `screening`, `businesscase`, `empfehlung`, `roadmap`, `ruecksprung`, Backup |
| B | Sarah | B1 Datenprüfung, B2 Daten und Vorgehen, B3 Ticket-Typ | `daten`, `aufbereitung`, `v_tickettyp` |
| C | Oliver | C1 Bewertungsrahmen, C2 Severity, C3 Prototyp | `v_severity`, `demo` |
| D | Marc | D1 Einstieg, D2 Priorität, D3 Pilot-Design | `idee`, `ist`, `v_prioritaet` |
| alle | | Z1 Lessons Learned | `lessons` |

## Lücken

| Lücke | Folie | Wer | Was fehlt |
|---|---|---|---|
| C2 | `v_severity` | Oliver | Folieninhalt Severity; Werte liegen vor (SEV-*, W2, W28) |
| C3 | `demo` | Oliver | Prototyp und Folie |
| Z1 | `lessons` | alle | je Person eine Erkenntnis in einem Satz |
| W30 | `businesscase`, `empfehlung` | alle | Zustimmung des Teams zur Empfehlung „schlank starten (30 PT), messen, mit Kontext ausbauen“ |
