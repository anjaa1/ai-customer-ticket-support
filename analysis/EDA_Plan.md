# EDA-Plan: Eignungsprüfung des Public Jira Dataset (Instanz „Jira")

Projekt: Support Ticket Optimierung · Team: Sarah, Anja, Marc, Oliver · Stand: 2026-10-18

## Kernaussage

Wir prüfen mit einer vollständigen explorativen Datenanalyse (EDA), ob die Instanz „Jira" (jira.atlassian.com, etwa 275.000 Issues) die Forschungsfragen aus dem Canvas beantworten kann.
Ergebnis der EDA ist eine **Eignungsmatrix**: Für jede Problemklasse bewerten wir mit Kennzahlen, ob die Daten geeignet, bedingt geeignet oder ungeeignet sind.
Die EDA schließt keine Datenteile aus. Sie untersucht Issues, Änderungshistorie, Kommentare und Issue-Links.
Modellentwicklung ist nicht Teil dieses Plans.

**Erwartete Reaktion:** Das Team prüft den Plan, legt die Schwellwerte in Abschnitt 7 fest und verteilt die Notebooks.

---

## 1. Einordnung in CRISP-DM

| Phase | Inhalt in diesem Projekt | Status in diesem Plan |
|---|---|---|
| 1 Business Understanding | Canvas: Forschungsproblem, Ziele, Hypothesen, Forschungsfragen | Vorhanden, Abschnitt 2 übersetzt es in Problemklassen |
| **2 Data Understanding** | **Datenzugang, Beschreibung, Exploration, Datenqualität** | **Kern dieses Plans (Abschnitte 3–6)** |
| 3 Data Preparation | Bereinigung, Feature-Bildung, Zielvariablen je Aufgabe | Nur vorbereitet: Die EDA liefert Befunde und Empfehlungen (Abschnitt 8) |
| 4 Modeling | Klassifikations- und Priorisierungsmodelle | Nicht Teil dieses Plans |
| 5 Evaluation | Bewertung gegen Hypothesen H1–H3 | Nicht Teil dieses Plans |
| 6 Deployment | Wirtschaftlichkeit, Empfehlung für Unternehmen | Nicht Teil dieses Plans |

Die vier CRISP-DM-Aufgaben der Phase 2 bilden die Gliederung der Arbeit:

1. *Collect Initial Data* → Abschnitt 4 (Datenzugang)
2. *Describe Data* → Notebooks 01 und 03
3. *Explore Data* → Notebooks 04–10
4. *Verify Data Quality* → Notebook 02 und Qualitätsprüfungen in jedem Notebook

---

## 2. Von den Forschungsfragen zu Problemklassen

Wir legen keine einzelne Zielvariable fest. Jede Problemklasse hat eigene Kandidaten für Zielvariablen. Die EDA prüft diese Kandidaten.

| ID | Problemklasse | Forschungsfrage (Canvas) | Kandidaten für Zielvariablen | Wichtige Datenteile |
|---|---|---|---|---|
| P1 | Klassifikation | Wie genau können Tickets automatisch klassifiziert werden? | `issuetype`, `components`, `labels`, `resolution` | Issues (Text, Metadaten), Änderungshistorie |
| P2 | Priorisierung | Automatische Priorisierung (abhängig vom Datensatz) | `priority`, Votes, Watches | Issues, Änderungshistorie |
| P3 | Routing | Automatisches Routing (abhängig vom Datensatz) | `project`, `components`, `assignee` (anonymisiert) | Issues, Änderungshistorie |
| P4 | Manueller Aufwand | Wie stark kann manueller Aufwand reduziert werden? | Anzahl Umklassifizierungen, Neuzuweisungen, Bearbeitungszeit | Änderungshistorie, Kommentare |
| P5 | Merkmale | Welche Datenmerkmale verbessern die Vorhersage? (H2) | – (Merkmalsgruppen statt Zielvariable) | alle |
| P6 | Wirtschaftlichkeit, Volumen | Ab welchem Volumen lohnt sich KI? | Ticketvolumen pro Zeit, Bearbeitungszeiten | Issues, Änderungshistorie |
| P7 | Limitationen, Domänentransfer | Welche Limitationen gibt es? | – | alle, Metadaten |

---

## 3. Ausgangslage Datensatz

Fakten aus der Dokumentation des Datensatzes (Montgomery, Lüders, Maalej, MSR 2022) und aus `2. OverviewAnalysis/OverviewAnalysis.ipynb`:

- Der MongoDB-Dump `3. DataDump/mongodump-JiraReposAnon.archive` ist 5,5 GB groß (gzip). Die Datenbank `JiraReposAnon` braucht entpackt etwa 60 GB.
- Die Datenbank enthält **eine Collection pro Jira-Instanz**. Wir verwenden nur die Collection `Jira`.
- Ein Dokument ist ein Issue. Kommentare (`fields.comments`), Änderungshistorie (`changelog.histories[].items[]`) und Issue-Links (`fields.issuelinks`) sind in das Issue-Dokument eingebettet.
- Die Felder unter `fields` zeigen den **Endzustand** des Issues zum Zeitpunkt des Downloads (Januar 2022).
- Personenbezogene Daten (Assignee, Creator, Reporter, Autoren) sind durch UUID4-Werte ersetzt. Die Werte bleiben eindeutig.
- Lizenz der Daten: CC BY 4.0.

Metadaten im Ordner `0. DataDefinition/`, die wir zusätzlich auswerten:

| Datei | Nutzen für die EDA |
|---|---|
| `jira_field_information.json` | Namen der Customfields (z. B. `customfield_12931` = Epic Link) |
| `jira_issuetype_information.json` | Dokumentierte Issue-Typen der Instanz „Jira" |
| `jira_issuetype_thematic_analysis.json` | Thematische Gruppierung der Issue-Typen durch die Autoren |
| `jira_issuelinktype_information.json`, `jira_issue_linktype_mapping.json` | Bedeutung der Link-Typen (z. B. Duplicate) |

---

## 4. Datenzugang (Notebook 00)

**Entscheidung:** Eine Person stellt nur die Collection `Jira` in MongoDB per Docker wieder her. Diese Person exportiert die Daten ohne Feldverlust nach Parquet. Das Team arbeitet danach nur mit den Parquet-Dateien.

**Begründung:** Die vollständige Wiederherstellung braucht etwa 60 GB, wir brauchen nur eine von 16 Collections. Parquet-Dateien lassen sich verteilen und ohne Datenbankserver mit pandas, polars oder DuckDB lesen.

### 4.1 Schritte

**Umsetzung:** Die Schritte 1–7 erledigt `uv run python -m jira_eda.setup_data --zip "<Pfad zur Zip>"` mit [docker-compose.yml](docker-compose.yml) (siehe README). Die Befehle unten zeigen, was das Skript im Kern tut.

1. Archivdatei aus der Zip in einen eigenen Ordner außerhalb des Repositorys entpacken, z. B. `C:\jira-dump\` (5,5 GB).
2. MongoDB-Container starten. Das offizielle Image `mongo` enthält `mongorestore`.
   ```bash
   docker run -d --name jira-mongo -p 27017:27017 -v C:/jira-dump:/dump -v jira-mongo-data:/data/db mongo:7.0
   ```
3. Nur die Collection `Jira` wiederherstellen. `mongorestore` liest das ganze Archiv, schreibt aber nur `JiraReposAnon.Jira`.
   ```bash
   docker exec jira-mongo mongorestore --gzip --archive=/dump/mongodump-JiraReposAnon.archive --nsInclude "JiraReposAnon.Jira"
   ```
4. Import prüfen: Anzahl Dokumente (Erwartung laut `jira_data_sources.json`: etwa 275.000), Speicherbedarf der Collection (`db.Jira.stats()`), Laufzeit notieren.
5. Schema-Analyse auf den Rohdaten (siehe Notebook 01). Die Schema-Analyse legt fest, wie wir die Felder in Tabellen zerlegen.
6. Export in Batches nach Parquet (Python: `pymongo`, `pyarrow`).
7. Prüfsummen: Anzahl Issues, Änderungen, Kommentare und Links in MongoDB und in Parquet vergleichen.
8. Parquet-Dateien und eine Datei `datenstand.md` (Datum, Anzahlen, Laufzeiten) im Team verteilen. Den Container danach optional löschen.

### 4.2 Zieltabellen (Parquet)

| Tabelle | Granularität | Wichtige Spalten |
|---|---|---|
| `issues` | 1 Zeile pro Issue | `key`, `id`, alle `fields.*` flach (Objekte als `name`/`id`, Listen als Liste), alle Customfields |
| `changelog_items` | 1 Zeile pro geändertem Feld | `issue_key`, `history_id`, `created`, `author`, `field`, `fieldtype`, `from`, `fromString`, `to`, `toString` |
| `comments` | 1 Zeile pro Kommentar | `issue_key`, `comment_id`, `author`, `created`, `updated`, `body` |
| `issuelinks` | 1 Zeile pro Link und Richtung | `issue_key`, `link_id`, `type_name`, `direction`, `linked_key` |
| `issues_raw` | 1 Zeile pro Issue | `key`, vollständiges Original-JSON als Text |

`issues_raw` stellt sicher, dass kein Feld verloren geht. Wenn die EDA ein Feld als wichtig erkennt, kann das Team es aus `issues_raw` nachträglich extrahieren.

### 4.3 Umgebung

- Wir verwalten die Python-Umgebung mit `uv`. Die Abhängigkeiten stehen in `pyproject.toml`, die genauen Versionen in `uv.lock`. Beide Dateien liegen im Git-Repository.
- Python 3.12, Pakete: `pandas`, `pyarrow`, `duckdb`, `pymongo`, `matplotlib`, `plotly`, `jupyterlab`, `langdetect`, `scipy`, `scikit-learn` (nur für Kennzahlen wie Mutual Information).
- Einrichtung für jedes Teammitglied:
  ```bash
  uv sync
  ```
- Notebooks starten:
  ```bash
  uv run jupyter lab
  ```

---

## 5. Notebooks und Analysen

Jedes Notebook endet mit einem Abschnitt **„Befunde"**. Dieser Abschnitt nennt Kennzahlen und die Konsequenz für die Problemklassen P1–P7. Die Befunde fließen in Notebook 11.

### 01 – Schema und Feldabdeckung (Describe Data)

- Alle Feldpfade in den Rohdokumenten auflisten, mit Datentyp und Füllgrad in % pro Feld.
- Customfields über `jira_field_information.json` benennen.
- Felder nach Merkmalsgruppen einordnen: Text, Kategorie, Zeit, Zahl, Person, Verlauf, Link.
- Ergebnis: **Datenkatalog** (Tabelle Feld → Bedeutung → Füllgrad → Problemklasse).
- Bezug: P1–P7, Grundlage für den Parquet-Export.

### 02 – Datenqualität (Verify Data Quality)

- Fehlende Werte pro Feld, auch versteckte Leerwerte („", „N/A", „-").
- Doppelte Issues (gleicher `key` oder gleiche `id`).
- Zeitstempel: Format, Zeitzone, Plausibilität (`resolutiondate` vor `created`, Zukunftsdaten).
- Test- und Spam-Issues (die Autoren entfernen beim „Born"-Jahr ein Test-Issue der Instanz „Jira").
- Konsistenz: `status` = erledigt, aber `resolution` leer, und umgekehrt.
- Zeichenkodierung und Markup in Textfeldern.
- Auswirkung der Anonymisierung: Welche Analysen sind trotz UUIDs möglich?
- Bezug: alle; Annahme aus dem Canvas „Datenqualität für Klassifizierung ausreichend".

### 03 – Kategoriale Felder, univariat (Describe Data)

Für `issuetype`, `priority`, `status`, `resolution`, `project`, `components`, `labels`, `versions`, `fixVersions`, `environment`:

- Anzahl Ausprägungen, Häufigkeitsverteilung, Long Tail.
- Klassenungleichgewicht (Anteil größte zu kleinste Klasse, Gini-Koeffizient oder Entropie).
- Ausprägungen mit sehr wenigen Issues (< Schwellwert aus Abschnitt 7).
- Mehrfachwerte: Anteil Issues mit mehreren `components` oder `labels` (Hinweis auf Multi-Label-Aufgabe).
- Bezug: P1, P2, P3.

### 04 – Textfelder (Explore Data)

Für `summary`, `description` und Kommentartexte:

- Längenverteilung in Zeichen und Wörtern, Anteil leerer Texte.
- Sprache (`langdetect`): Anteil nicht englischer Texte.
- Anteil von Jira-Markup, Code-Blöcken, Stacktraces, Logs, URLs.
- Vokabular: häufigste Begriffe pro Klasse von `issuetype` und `priority` (z. B. TF-IDF-Top-Begriffe).
- Textvorlagen: Anteil Issues mit identischen Abschnitten (z. B. „Steps to reproduce").
- Bezug: P1, P2, P5 (Textmerkmale), P7 (Unterschied zu Kundensprache im Support).

### 05 – Zeit und Volumen (Explore Data)

- Ticketvolumen pro Monat und Jahr, gesamt und pro `project` und `issuetype`.
- Bearbeitungszeit: `resolutiondate` − `created`, Verteilung pro Klasse, Anteil offener Issues.
- Zeit bis zur ersten Reaktion (erster Kommentar oder erste Änderung durch eine andere Person als den Reporter).
- Drift: Ändern sich die Verteilungen von `issuetype`, `priority` und `components` über die Jahre?
- Wochentag- und Tageszeitmuster.
- Bezug: P4, P6; Drift zusätzlich P1–P3 (Aufteilung in Trainings- und Testdaten nach Zeit).

### 06 – Änderungshistorie (Explore Data)

Dieses Notebook ist zentral, weil die Felder unter `fields` nur den Endzustand zeigen.

- Welche Felder ändern sich wie oft? (`field` in `changelog_items`)
- **Umklassifizierungsrate:** Anteil Issues, deren `issuetype`, `priority`, `components` oder `project` nach der Erstellung geändert wurde. Zeitpunkt der Änderung relativ zu `created`.
- Übergangsmatrizen: von welcher Klasse zu welcher Klasse (z. B. Bug → Suggestion).
- **Neuzuweisungen:** Anzahl `assignee`-Wechsel pro Issue.
- Statusflüsse: häufigste Abfolgen von `status`, Anzahl Schleifen (Reopen).
- **Rekonstruktion des Anfangszustands:** Werte von `issuetype`, `priority`, `components` zum Zeitpunkt `created`. Vergleich Anfangszustand und Endzustand.
- Bezug:
  - P1–P3: Label-Qualität (häufige Umklassifizierung = unsichere Labels) und Data Leakage (ein Modell darf nur Informationen zum Erstellungszeitpunkt nutzen).
  - P4: Umklassifizierungen und Neuzuweisungen sind die messbare Näherung für manuellen Aufwand.

### 07 – Kommentare und Interaktion (Explore Data)

- Anzahl Kommentare pro Issue, Verteilung pro Klasse.
- Anzahl beteiligter Personen pro Issue (anonymisierte UUIDs).
- Abstand zwischen Kommentaren.
- Anteil Kommentare mit Rückfragen an den Reporter (Hinweis auf unvollständige Tickets).
- Bezug: P4, P6, P5 (Kommentare als Merkmal, Leakage-Risiko beachten).

### 08 – Issue-Links und Duplikate (Explore Data)

- Verteilung der Link-Typen, Bedeutung über `jira_issue_linktype_mapping.json`.
- Anteil Issues, die als Duplikat geschlossen wurden (`resolution` = Duplicate und Link-Typ Duplicate).
- Netzwerkkennzahlen: Grad pro Issue, Größe verbundener Komponenten.
- Bezug: P1 (Duplikaterkennung als weitere Aufgabe), P4 (Aufwand durch Duplikate), Datenqualität (Duplikate im Trainingsdatensatz).

### 09 – Zusammenhänge zwischen Merkmalen und Kandidaten für Zielvariablen (Explore Data)

- Kategorial gegen kategorial: Kreuztabellen, Cramér's V (z. B. `project` gegen `issuetype`).
- Numerisch gegen kategorial: Verteilungen und Kruskal-Wallis-Test (z. B. Textlänge gegen `priority`).
- Mutual Information zwischen Merkmalsgruppen und jeder Zielvariable aus Abschnitt 2.
- Redundanz zwischen Zielvariablen (z. B. `priority` gegen Votes).
- Leakage-Prüfung: Merkmale, die erst nach der Erstellung entstehen (`resolution`, Kommentare, `fixVersions`), getrennt kennzeichnen.
- Bezug: P5 (H2: „Datenmerkmal X verbessert die Vorhersage gegenüber Y"), P1–P3.

### 10 – Domänentransfer (Explore Data)

Die Instanz „Jira" ist ein öffentlicher Tracker für Fehler und Funktionswünsche von Atlassian-Produkten. Ein klassisches Customer-Support-System hat andere Ticketarten. Dieses Notebook prüft den Abstand.

- Zuordnung der Issue-Typen und Ressourcen zu typischen Support-Kategorien (z. B. Störung, Anfrage, Funktionswunsch, Beschwerde). Grundlage: `jira_issuetype_thematic_analysis.json`.
- Anteil Tickets von externen Reportern gegenüber internen Bearbeitern. Die Prüfung erfolgt nur, wenn die Anonymisierung eine Näherung erlaubt (z. B. Reporter erstellt viele Issues und bearbeitet sie selbst).
- Textstil: technische Tiefe (Stacktraces, Versionsnummern) im Vergleich zu Kundenanfragen.
- Felder, die in Support-Systemen üblich sind, im Datensatz aber fehlen (z. B. Kanal, SLA, Kundensegment, Kosten).
- Ergebnis: Liste der übertragbaren und nicht übertragbaren Aussagen.
- Bezug: P7.

### 11 – Eignungsbewertung (Ergebnis)

- Befunde aus 01–10 zusammenführen.
- Eignungsmatrix nach Abschnitt 7 ausfüllen.
- Empfehlung für Data Preparation (Abschnitt 8).
- Interaktiven Ergebnisbericht `reports/eda_bericht.html` erzeugen: Übersicht mit Eignungsmatrix und Kennzahlen, danach ein Abschnitt pro Notebook mit Diagrammen und Befunden. Jedes Notebook speichert seine Kennzahlen dafür in `reports/results/`.

---

## 6. Zuordnung Analysen zu Problemklassen

| Notebook | P1 Klassif. | P2 Prio. | P3 Routing | P4 Aufwand | P5 Merkmale | P6 Volumen | P7 Limit. |
|---|---|---|---|---|---|---|---|
| 01 Schema | x | x | x | x | x | x | x |
| 02 Qualität | x | x | x | x | x | x | x |
| 03 Kategorial | x | x | x | | x | | |
| 04 Text | x | x | x | | x | | x |
| 05 Zeit, Volumen | (x) | (x) | (x) | x | | x | |
| 06 Änderungshistorie | x | x | x | x | x | | x |
| 07 Kommentare | | | | x | x | x | |
| 08 Links | x | | | x | | | |
| 09 Zusammenhänge | x | x | x | | x | | |
| 10 Domänentransfer | | | | | | | x |

(x) = Drift-Analyse für die Aufteilung in Trainings- und Testdaten.

---

## 7. Eignungskriterien

Die Eignungsmatrix bewertet jede Problemklasse mit **geeignet**, **bedingt geeignet** oder **ungeeignet**. Jede Bewertung nennt die Kennzahlen, auf denen sie beruht.

**Annahme:** Die folgenden Schwellwerte sind ein Vorschlag. Das Team legt die Schwellwerte vor dem Start von Notebook 03 fest, damit die Bewertung nicht nachträglich an die Ergebnisse angepasst wird.

| Kriterium | Kennzahl | Vorschlag „geeignet" | Gilt für |
|---|---|---|---|
| Volumen | Anzahl Issues mit gültiger Zielvariable | ≥ 10.000 | P1–P3 |
| Klassengröße | Issues pro Klasse nach Zusammenfassung seltener Klassen | ≥ 500 pro Klasse | P1–P3 |
| Füllgrad | Anteil Issues mit Wert in der Zielvariable | ≥ 70 % | P1–P3 |
| Label-Stabilität | Anteil Issues ohne Umklassifizierung der Zielvariable | ≥ 80 % | P1–P3 |
| Signal | Mutual Information oder Cramér's V eines Merkmals mit der Zielvariable | Cramér's V ≥ 0,1 für mindestens eine Merkmalsgruppe | P1–P3, P5 |
| Anfangszustand | Anfangszustand aus der Änderungshistorie rekonstruierbar | ≥ 95 % der Issues | P1–P3 |
| Aufwandsmessung | Änderungshistorie enthält Zeitstempel und Feldänderungen | ≥ 90 % der Issues mit Historie | P4 |
| Zeitabdeckung | Zusammenhängende Monate mit Ticketvolumen | ≥ 36 Monate | P6 |
| Übertragbarkeit | Anteil Issue-Typen mit Entsprechung im Customer Support | qualitativ begründet | P7 |

Aufbau der Eignungsmatrix in Notebook 11:

| Problemklasse | Zielvariable | Kennzahlen | Bewertung | Begründung | Konsequenz für Data Preparation |
|---|---|---|---|---|---|
| P1 | `issuetype` | … | … | … | … |

---

## 8. Übergabe an Data Preparation

Notebook 11 nennt für jede geeignete oder bedingt geeignete Problemklasse:

- Zielvariable und Zusammenfassung seltener Klassen.
- Zulässige Merkmale zum Erstellungszeitpunkt (ohne Leakage).
- Filter: Zeitraum, Projekte, Test-Issues, Duplikate, offene Issues.
- Aufteilung in Trainings- und Testdaten (zeitbasiert, wenn Notebook 05 Drift zeigt).
- Textbereinigung: Markup, Code, Stacktraces.

---

## 9. Ergebnisse der EDA

| Ergebnis | Format | Ort |
|---|---|---|
| Parquet-Tabellen und `datenstand.md` | Parquet, Markdown | gemeinsamer Datenordner (nicht im Git-Repository) |
| Datenkatalog | Markdown oder CSV | `docs/datenkatalog.md` |
| Notebooks 00–11 mit Abschnitt „Befunde" | Jupyter | `notebooks/` |
| Abbildungen für die Prüfungsleistung | PNG, SVG | `reports/figures/` |
| Eignungsmatrix und Empfehlung | Markdown | `docs/eignungsbewertung.md` |
| **Interaktiver Ergebnisbericht** | HTML (Übersicht und ein Abschnitt pro Notebook, interaktive Plotly-Diagramme) | `reports/eda_bericht.html` |

Vorgeschlagene Ordnerstruktur:

```
KI_Consulting_Projekt/
├── EDA_Plan.md
├── pyproject.toml   # uv-Projekt
├── uv.lock
├── .gitignore       # data/, .venv/, Dump-Dateien
├── data/            # lokal, nicht im Git: parquet/, metadata/ (DataDefinition-JSONs)
├── notebooks/       # 00_datenzugang.ipynb … 11_eignungsbewertung.ipynb
├── src/jira_eda/    # gemeinsame Funktionen: Laden, Flatten, Plots, Bericht
├── reports/         # eda_bericht.html, figures/, results/ (Kennzahlen als JSON)
└── docs/            # datenkatalog.md, eignungsbewertung.md
```

---

## 10. Risiken

| Risiko | Auslöser | Folge | Gegenmaßnahme |
|---|---|---|---|
| Data Leakage | Felder unter `fields` zeigen den Endzustand | Zu optimistische Ergebnisse in späteren Modellen | Anfangszustand in Notebook 06 rekonstruieren; Merkmale nach Zeitpunkt kennzeichnen |
| Domänenabstand | Bug- und Feature-Tracker statt Customer Support | Ergebnisse nur begrenzt auf Customer Support übertragbar | Notebook 10; Aussagen in der Prüfungsleistung entsprechend einschränken |
| Veralteter Datenstand | Download im Januar 2022 | Ticketverhalten nach 2022 nicht abgebildet | Als Limitation dokumentieren |
| Anonymisierung | UUIDs statt Personen | Routing an Personen nur als Muster, nicht als Rolle oder Team auswertbar | Routing über `components` und `project` bevorzugen |
| Speicherbedarf | Restore liest 5,5 GB, Collection-Größe unbekannt | Restore schlägt fehl oder dauert lange | Freien Speicher vorher prüfen (≥ 20 GB; geprüft am 2026-10-18: 1.425 GB frei auf C:); Größe in `datenstand.md` festhalten |
| Fehlende Kostendaten | Datensatz enthält keine Kosten oder Arbeitszeiten | Forschungsfrage zum Investitionsvolumen nur mit externen Annahmen beantwortbar | Externe Kostenannahmen (z. B. Bearbeitungsminuten pro Ticket) aus Literatur in Phase 6 ergänzen |

---

## 11. Offene Punkte

- Schwellwerte in Abschnitt 7: Das Team legt die Werte vor Notebook 03 fest.
- Person für Notebook 00 (Restore und Export) und Verteilung der Notebooks 01–11: Das Team legt die Zuständigkeiten fest.
- Speicherort der Parquet-Dateien für das Team (z. B. Cloud-Ordner): Das Team legt den Ort fest.
- Abgabetermin der Prüfungsleistung: Das Team ergänzt einen Zeitplan, wenn der Termin feststeht.
- Abgrenzung: Ein einfaches Vergleichsmodell (z. B. TF-IDF mit logistischer Regression) kann das Signal in den Daten zusätzlich prüfen. Das Team entscheidet, ob dieser Test zur EDA gehört oder in Phase 4 fällt.
