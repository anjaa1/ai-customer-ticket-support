# Präsentation · Rolle A · Überblick

Stand 2026-12-17 · Branch `praesentation/rolle_a` (lokal, nicht gepusht, ohne Upstream). Inhalt: geprüfter Rohinhalt für die Folien von Rolle A mit Zahlen-IDs und Quellen, keine fertigen Folien. Die Folienvorlage (Artifact 97jqbJ2DnXNpFWzdp4h3RA) ist unverändert.

## Ergebnis

- Die Priorität erreicht ihr Go-Kriterium mit korrigierten Daten nach 48 h (−14,1 Fehlerkosten), beim Eingang nicht (−5,1).
- Der Severity-Vorteil hält in allen sechs C1-Szenarien (kleinste Ersparnis 9,7 je 100 Bugs).
- Die Quick Wins tragen sich ab 1.416 Tickets pro Monat; das Volumen liegt bei 1.106. Mit dem Komponenten-Pilot sinkt der Break-even auf 527.
- Empfehlung zu W30 (von Anja angenommen, 2026-12-17): Einführung auf 30 PT begrenzen (Break-even 986), im Schattenbetrieb die Minuten je Eingriff messen (Go ab 5,4 min), Wert über die Piloten mit Kontext.
- Olis Routing-Werte sind anders gemessen, nicht falsch; der Unterschied kommt vor allem vom Testzeitraum.

## Dateien

| Datei | Zweck | Schritt | Status |
|---|---|---|---|
| `zahlen.md` | einzige Quelle für Zahlen auf den Folien (133 IDs) | 1, laufend | erledigt |
| `widersprueche.md` | Befunde W1–W33, Fragen ans Team | 2, laufend | erledigt |
| `quellen.md` | Arbeitsliste Q1–Q20 mit Prüfstatus | 0, 7 | erledigt (Q16: DOI-Form offen) |
| `nachrechnung/` | Nachrechnung Priorität (Fix K1), C1-Szenarien, Routing, Business Case; eigenes `README.md` | 3, 4, 5 | erledigt |
| `../vertiefung/prioritaet_fix/` | Kopien von Marcs Skripten mit Schalter `K1_FIX` | 3 | erledigt |
| `business_case_rechnung.md` | Rechenweg Business Case | 5 | erledigt, `vorläufig` |
| `teil5_business_case.md` | Folien `businesscase`, `b_businesscase` (neu) | 5 | erledigt, `vorläufig` |
| `folien/` | Foliensatz (Artefakt T8K5SxPxYXN1wus59sSXuX): `project/` mit deck.json, deck.css, slides; `erzeuge_folien.py` erzeugt die Folien | nach 8 | Entwurf |
| `story.md` | ganze Präsentation als durchgehender Text, mit Blockern für den roten Faden | nach 8 | Entwurf |
| `pruefseite/erzeuge.py` | erzeugt die Prüfseite (Artefakt) aus diesen Dateien | nach 8 | erledigt |
| `teil0_rahmen.md` | Folien `cover`, `landkarte`, `idee` | 6 | erledigt |
| `teil3_screening.md` | Folien `teilaufgaben`, `screening` | 6 | erledigt |
| `teil5_empfehlung.md` | Folien `empfehlung`, `roadmap` mit Go/No-Go nach VL1 | 6 | erledigt, `vorläufig` |
| `teil6_ruecksprung.md` | Folie `ruecksprung`, Canvas-Fragen, H1–H3, Label-Annahme | 6 | erledigt |
| `teil7_backup.md` | Folien `backup`, `b_routing`, `b_aehnlich`, `b_komponente`, `b_rueckfrage`, `b_bearbeiter`, `b_relevanz` | 6 | erledigt |
| `storyline.md` | Kernsätze, Zuordnung aller Folien, Zeitplan, Aufgabenverteilung, Lücken | 6 | erledigt |
| `backup_quellen.md` | neue Folie `quellen` (APA 7) | 7 | erledigt |

## Stand je Schritt

| Schritt | Status | Commit |
|---|---|---|
| 0 Einrichten | erledigt | 61f55b4 |
| 1 Zahlentabelle | erledigt | a33fc31 |
| 2 Widerspruchsprüfung | erledigt | 8d258e0 |
| 3 Nachrechnung | erledigt | 17392cc |
| 4 Routing-Abgleich | erledigt | d1f4bba |
| 5 Business Case | erledigt, Werte `vorläufig` bis W30 entschieden ist | 0106255 |
| 6 Folieninhalte | erledigt | 6a822d1 |
| 7 Quellen | erledigt | 1ba496b |
| 8 Abschluss | erledigt | dieser Commit |

## Abweichungen von den Schreibregeln

- `screening` und `roadmap` enthalten Tabellen mit mehr als 6 Zeilen. Grund: Die Vorlage sieht die Tabellen vor (9 Teilaufgaben, Go/No-Go mit 5 Kriterien nach VL1).
- `idee` enthält drei Fragen. Grund: Es sind die Inhaltsfragen der Canvas-Ziele, keine rhetorischen Fragen.

## Offen

- **Entscheidungen beim Team** (Story): Zustimmung zur Empfehlung zu W30; W25 Routing nur im Kundenkanal; W26 Severity gegen „immer Minor“ statt gegen heute; W21 und W27 Aussagen zur Priorität; W2 Kernzahl Severity.
- **Lücken anderer Rollen:** C2 `v_severity`, C3 `demo`, Z1 `lessons`.
- **Annahmen ohne Messung:** Minuten je Eingriff, Wartung, Einführung; Abnahmeschwellen der Quick Wins.
- Fragen an Marc, Oli, Sarah und alle: `widersprueche.md`, Abschnitt „Fragen ans Team“.

## Selbstprüfung (2026-12-17)

- Jede Zahlen-ID in den Folien-Dateien existiert in `zahlen.md`; jede Zahl in den Folientexten findet sich dort oder im Rechenweg.
- „Trichter“ und die Wörter der Verbotsliste kommen in den Folien-Dateien nicht vor.
- Kernsätze ≤ 12 Wörter, Sprechernotizen ≤ 5 Sätze (maschinell geprüft).
- Jede zitierte Quelle steht in `quellen.md` und `backup_quellen.md`.
