# Eignungsbewertung – Public Jira Dataset, Instanz Jira

Erzeugt von `notebooks/11_eignungsbewertung.ipynb`. Schwellwerte: `EDA_Plan.md`, Abschnitt 7.

| Problemklasse | Zielvariable | Bewertung | erfüllt | nicht erfüllt |
|---|---|---|---|---|
| P1 | Issue-Typ | **geeignet** | 6/6 | — |
| P2 | Bug-Priorität | **bedingt geeignet** | 5/6 | Anfangszustand |
| P2 | Bug: Symptom Severity | **bedingt geeignet** | 4/5 | Füllgrad |
| P3 | Produktfamilie | **geeignet** | 6/6 | — |
| P3 | Komponente Jira | **bedingt geeignet** | 5/6 | Füllgrad |
| P4 | Umklassifizierungen, Neuzuweisungen | **geeignet** | 2/2 | — |
| P6 | Ticketvolumen pro Monat | **geeignet** | 1/1 | — |
| P5 | Merkmale (H2) | **geeignet** | – | Text, Struktur- und Leakage-Merkmale sind getrennt messbar |
| P6 | Kosten / Wirtschaftlichkeit | **bedingt geeignet** | – | keine Kosten und Arbeitszeiten → externe Annahmen nötig |
| P7 | Übertragbarkeit auf Customer Support | **bedingt geeignet** | – | Domänenabstand (Bug-/Feature-Tracker), siehe Notebook 10 |

## Kriterien im Detail

| Problemklasse | Zielvariable | Kriterium | Schwellwert | Wert | erfüllt |
|---|---|---|---|---|---|
| P1 | Issue-Typ | Volumen | Issues mit gültiger Zielvariable ≥ 10.000 | 271.846 | ✓ |
| P1 | Issue-Typ | Klassengröße | ≥ 2 Klassen mit ≥ 500 Issues | 4 Klassen ≥ 500 | ✓ |
| P1 | Issue-Typ | Füllgrad | Anteil mit Wert ≥ 70 % | 100 % | ✓ |
| P1 | Issue-Typ | Label-Stabilität | Anteil ohne Umklassifizierung ≥ 80 % | 95,3 % ohne manuelle Umklassifizierung | ✓ |
| P1 | Issue-Typ | Signal | Cramér's V ≥ 0,1 für mind. eine Merkmalsgruppe (oder signifikante Textbegriffe) | V = 0,616; 1.950 Textbegriffe | ✓ |
| P1 | Issue-Typ | Anfangszustand | Anfangszustand rekonstruierbar ≥ 95 % | 100,0 % | ✓ |
| P2 | Bug-Priorität | Volumen | Issues mit gültiger Zielvariable ≥ 10.000 | 130.699 | ✓ |
| P2 | Bug-Priorität | Klassengröße | ≥ 2 Klassen mit ≥ 500 Issues | 4 Klassen ≥ 500 | ✓ |
| P2 | Bug-Priorität | Füllgrad | Anteil mit Wert ≥ 70 % | 99,7 % der Bugs | ✓ |
| P2 | Bug-Priorität | Label-Stabilität | Anteil ohne Umklassifizierung ≥ 80 % | 86,8 % ohne manuelle Änderung | ✓ |
| P2 | Bug-Priorität | Signal | Cramér's V ≥ 0,1 für mind. eine Merkmalsgruppe (oder signifikante Textbegriffe) | V = 0,198; 817 Textbegriffe | ✓ |
| P2 | Bug-Priorität | Anfangszustand | Anfangszustand rekonstruierbar ≥ 95 % | 93,0 % | ✗ |
| P2 | Bug: Symptom Severity | Volumen | Issues mit gültiger Zielvariable ≥ 10.000 | 55.165 | ✓ |
| P2 | Bug: Symptom Severity | Füllgrad | Anteil mit Wert ≥ 70 % | 42,1 % der Bugs | ✗ |
| P2 | Bug: Symptom Severity | Label-Stabilität | Anteil ohne Umklassifizierung ≥ 80 % | 96,8 % ohne manuelle Änderung | ✓ |
| P2 | Bug: Symptom Severity | Signal | Cramér's V ≥ 0,1 für mind. eine Merkmalsgruppe (oder signifikante Textbegriffe) | V = 0,206 | ✓ |
| P2 | Bug: Symptom Severity | Anfangszustand | Anfangszustand rekonstruierbar ≥ 95 % | 100,0 % (Historie vollständig; 91 % der Änderungen sind Massenänderungen) | ✓ |
| P3 | Produktfamilie | Volumen | Issues mit gültiger Zielvariable ≥ 10.000 | 261.831 | ✓ |
| P3 | Produktfamilie | Klassengröße | ≥ 2 Klassen mit ≥ 500 Issues | 17 Klassen ≥ 500 | ✓ |
| P3 | Produktfamilie | Füllgrad | Anteil mit Wert ≥ 70 % | 100 % | ✓ |
| P3 | Produktfamilie | Label-Stabilität | Anteil ohne Umklassifizierung ≥ 80 % | 97,1 % ohne manuellen Familienwechsel | ✓ |
| P3 | Produktfamilie | Signal | Cramér's V ≥ 0,1 für mind. eine Merkmalsgruppe (oder signifikante Textbegriffe) | 4.225 Textbegriffe | ✓ |
| P3 | Produktfamilie | Anfangszustand | Anfangszustand rekonstruierbar ≥ 95 % | 100,0 % (Key-Historie) | ✓ |
| P3 | Komponente Jira | Volumen | Issues mit gültiger Zielvariable ≥ 10.000 | 47.283 | ✓ |
| P3 | Komponente Jira | Klassengröße | ≥ 2 Klassen mit ≥ 500 Issues | 36 Klassen ≥ 500 | ✓ |
| P3 | Komponente Jira | Füllgrad | Anteil mit Wert ≥ 70 % | 62,9 % | ✗ |
| P3 | Komponente Jira | Label-Stabilität | Anteil ohne Umklassifizierung ≥ 80 % | 94,7 % ohne manuelle Korrektur (alle Issues) | ✓ |
| P3 | Komponente Jira | Signal | Cramér's V ≥ 0,1 für mind. eine Merkmalsgruppe (oder signifikante Textbegriffe) | V = 0,559 | ✓ |
| P3 | Komponente Jira | Anfangszustand | Anfangszustand rekonstruierbar ≥ 95 % | 100,0 % | ✓ |
| P4 | Umklassifizierungen, Neuzuweisungen | Aufwandsmessung | Historie mit Zeitstempel und Feldänderungen ≥ 90 % | 100,0 % vollständige Historie | ✓ |
| P4 | Umklassifizierungen, Neuzuweisungen | Volumen | Issues mit gültiger Zielvariable ≥ 10.000 | 5.692.834 Änderungen | ✓ |
| P6 | Ticketvolumen pro Monat | Zeitabdeckung | ≥ 36 zusammenhängende Monate | 228 Monate | ✓ |