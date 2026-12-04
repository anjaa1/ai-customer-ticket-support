# Datenaufbereitung

Aus dem Rohdatensatz entsteht in drei Schritten je Aufgabe ein Datensatz mit festem Split. Die wichtigste Regel: Ein Modell sieht nur, was beim Anlegen des Tickets bekannt war, und lernt aus der korrigierten Antwort. Wer mit den Daten anfängt, findet hier jeden Schritt mit Begründung und am Ende die ungeprüften Stellen.

## Ablauf

| Schritt | Code | Ergebnis |
|---|---|---|
| 1. Rohdaten nach Parquet | `analysis/src/jira_eda/setup_data.py`, `export.py` | `analysis/data/parquet/`: Tickets, Felder, Änderungshistorie, Kommentare, Links |
| 2. Anfangszustand rekonstruieren | Notebook 06, `analysis/src/jira_eda/a06_changelog.py` | `issues_initial_state.parquet`: Typ, Priorität, Komponenten beim Anlegen |
| 3. Datensatz je Aufgabe | `spike/src/triage/s01_daten.py` | `spike/work/tasks/<Aufgabe>.parquet`, `datenblatt.json` |

**Schritt 1:** Der Datensatz kommt als MongoDB-Archiv (Zenodo 15719919). Wir stellen nur die Collection `Jira` wieder her und exportieren sie nach Parquet, weil sich Parquet ohne Datenbank schnell lesen lässt.

**Schritt 2:** Viele Felder ändern sich nach dem Anlegen. Den Wert beim Anlegen lesen wir aus der Änderungshistorie: Der alte Wert der ersten Änderung ist der Anfangswert; ohne Änderung gilt der Endwert. Alte Prioritäten rechnen wir in das heutige Schema um: Blocker → Highest, Critical → High, Major → Medium, Minor und Trivial → Low.

## Regeln in `s01_daten.py`

| Regel | Warum |
|---|---|
| Nur Tickets ab 2015 | Annahme: Ältere Tickets bilden den heutigen Prozess schlechter ab. Nicht gesondert geprüft. |
| Eingabe: Titel, Beschreibung und Umgebung im Anfangszustand | Bearbeiter ergänzen Texte später. Spätere Fassungen verraten sonst die Antwort. |
| Ziel: Wert im Endzustand | Der Endwert enthält die Korrekturen der Bearbeiter, also die richtige Antwort. |
| Ausnahme E1: Typ im Anfangszustand | E1 bildet die Einordnung beim Anlegen nach. |
| Zeitlicher Split: Training 2015–2019, Kalibrierung 2020, Test 2021 | Das Modell sagt künftige Tickets vorher. Ein zufälliger Split mischt Tickets derselben Zeit in Training und Test und überschätzt die Güte. Das Kalibrierungsjahr dient für Temperature Scaling und Schwellen. |
| Späte Labels nur bis 2021-09-30 (E1b, E2, E3) | Der Datenstand ist Januar 2022. Jüngere Tickets hatten zu wenig Zeit für Lösung, Rückfrage oder Duplikat-Link; ihr Label ist unvollständig. |
| Server/Cloud-Zwillinge als eine Gruppe | Viele Tickets gibt es doppelt, als JRASERVER-123 und JRACLOUD-123 mit fast gleichem Text. Eine Gruppe liegt ganz im frühesten Split; in Kalibrierung und Test zählt nur ein Ticket je Gruppe. Sonst kennt das Modell die Testantwort aus dem Training. |
| Doppelte Zeilen über `key` entfernen | Der Export enthält 10 doppelte Tickets. |
| Text bereinigen: Code-Blöcke → `[code]`, Links → `[url]`, Titel höchstens 300 und Beschreibung höchstens 2.000 Zeichen | Code und Links blähen den Text auf und tragen wenig zur Einordnung bei. |
| Strukturmerkmale `f_*`: Länge, Bug-Vorlage, Code, Link, Stacktrace, Umgebung, Zeilen | Für K3 und die Regeln; prüft, ob Merkmale außer dem Wortlaut helfen. |
| Seltene Klassen zusammenfassen oder weglassen: R1 Produkte unter 500 Trainingstickets → „Sonstige“; R2 Komponenten ab 150, R3 Personen ab 40 Trainingstickets | Mit weniger Beispielen kann kein Verfahren die Klasse lernen. |
| Stichprobe: je 1.000 Tickets aus Kalibrierung und Test, Seed 42 | LLM und Laya brauchen 0,2–1 s je Ticket. Alle Verfahren werden auf derselben Stichprobe verglichen. |
| Stichprobe fest über Keys (`src/triage/stichprobe.json`) | Die ursprüngliche Ziehung hing von der Zeilenfolge des Exports ab, und die ist nach jedem Neuaufbau der MongoDB anders. Die Keys stammen aus den Spike-Läufen (S1, L1, L2). Für D3 gibt es keine; dort wird nach Key sortiert gezogen, die Stichprobe weicht also vom Spike ab. R3 braucht keine (Kalibrierung und Test unter 1.000). |
| Regex auf Python-Strings (`py_str`) | Ab pandas 3 sind Texte pyarrow-Strings mit anderer Regex-Engine. Ohne Umwandlung erkennt E2 2.377 Kommentare weniger als Frage, und die Merkmale weichen ab. |
| D3 eigener Split: Training 2015–2017, Kalibrierung 2018, Test 2019 | Votes brauchen Zeit. Jedes Ticket ist beim Datenstand mindestens zwei Jahre alt. |

## Labels je Aufgabe

| Aufgabe | Tickets | Label |
|---|---|---|
| E1 | alle | Bug oder Suggestion (Improvement, New Feature, Story → Suggestion), Anfangszustand |
| E1b | gelöste Bugs | echter Bug: Lösung Fixed oder Won't Fix; kein Bug: Not a bug, Invalid, Support Request, Answered, Handled by Support |
| E2 | Bugs und Suggestions | Rückfrage: Kommentar einer anderen Person als der meldenden, mit Frage, in den ersten 14 Tagen. Heuristik, ungeprüft. |
| E3 | Duplikate 2020 bis 2021-09 | Original: verlinktes älteres Ticket oder dessen Zwilling; Suche über alle älteren Tickets |
| R1 | alle | Produktfamilie aus dem Projekt im Endzustand |
| R2 | Jira Server und Cloud mit Komponente | erste Komponente im Endzustand |
| R3 | mit Bearbeiter | Bearbeiter im Endzustand, anonymisiert |
| D1 | Bugs | Priorität im Endzustand |
| D2 | Bugs | Feld „Symptom Severity“ im Endzustand |
| D3 | Suggestions | relevant: Votes mindestens im 90. Perzentil des Erstellungsjahres |

## Ungeprüft

Diese Stellen haben wir nicht unabhängig gegen die Rohdaten geprüft. Wenn hier ein Fehler steckt, betrifft er mehrere Aufgaben.

- Anfangszustand aus der Änderungshistorie (Schritt 2) und die Anfangstexte in `s01_daten.py`.
- Frühsignale für die Priorität in V17 (`s07_folgeversuche_2.py`): rekonstruiert aus der Historie. Wie Atlassian den Impact-Score (UIS) berechnet, ist nicht dokumentiert.
- Die Labels von E1b und E2 sind Näherungen.
- Die Textbereinigung hängt von der Bibliotheksversion ab: In einer anderen Umgebung behandelte der Link-Filter geschützte Leerzeichen anders (355 von 38.553 Beschreibungen bei D2 betroffen).
