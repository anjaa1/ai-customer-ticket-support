# Analyse: AI-Powered Customer Ticket Support

**Potenziale und Grenzen KI-basierter Ticketoptimierung** · KI-Consulting-Projekt, Team Sarah, Anja, Marc, Oliver

Dieser Ordner enthält die Datenanalyse. Wir prüfen, ob KI Support-Tickets automatisch einordnen kann (Typ, Priorität, zuständiges Team) und ab welchem Volumen sich das lohnt. Datengrundlage ist die Instanz **Jira** (jira.atlassian.com) aus dem Public Jira Dataset: 274.535 Tickets von 2002 bis Januar 2022.

## Inhalt

| Pfad | Inhalt |
|---|---|
| [entscheidungsvorlage/](entscheidungsvorlage/) | Entscheidungsvorlage zum Projektfokus (HTML, Empfehlungen vorausgewählt) |
| [EDA_Plan.md](EDA_Plan.md) | Plan der explorativen Datenanalyse (CRISP-DM: Data Understanding) |
| [notebooks/](notebooks/) | Notebooks 00–12 mit Ausgaben |
| [reports/eda_bericht.html](reports/eda_bericht.html) | Interaktiver EDA-Bericht |
| [docs/eignungsbewertung.md](docs/eignungsbewertung.md) | Eignungsmatrix je Problemklasse |
| [docs/datenkatalog.md](docs/datenkatalog.md) | Alle Felder mit Füllgrad und Bedeutung |
| `src/jira_eda/` | Analyselogik; die Notebooks rufen diese Module auf |
| `reports/results/` | Kennzahlen je Notebook (JSON), Grundlage für Bericht und Entscheidungsvorlage |

## Einrichtung

Alle Befehle laufen im Ordner `analysis/`. Voraussetzung: [uv](https://docs.astral.sh/uv/).

```bash
cd analysis
uv sync
```

Die Daten liegen nicht im Repository (Größe, Lizenz CC BY 4.0). Die Parquet-Dateien gehören nach `analysis/data/parquet/` und kommen aus dem gemeinsamen Datenordner des Teams. Wer sie neu erzeugen will, braucht Docker und den Dump von [Zenodo 15719919](https://zenodo.org/records/15719919) (siehe Notebook 00):

```bash
docker run -d --name jira-mongo -p 27017:27017 -v C:/jira-dump:/dump -v jira-mongo-data:/data/db mongo:7.0
docker exec jira-mongo mongorestore --gzip --archive=/dump/mongodump-JiraReposAnon.archive --nsInclude "JiraReposAnon.Jira"
uv run python -m jira_eda.export
```

Die Metadaten unter `data/metadata/` stammen aus dem Ordner `0. DataDefinition` derselben Zip-Datei.

## Notebooks ausführen

```bash
uv run jupyter lab
```

Alle Notebooks neu erzeugen und ausführen (etwa 5 Minuten, braucht die Daten unter `data/`):

```bash
uv run python -m jira_eda.notebooks --run
```

| Notebook | Inhalt |
|---|---|
| 00 | Datenzugang, Prüfsummen MongoDB ↔ Parquet |
| 01 | Schema und Feldabdeckung |
| 02 | Datenqualität (Dubletten, Zwillinge, Konsistenz) |
| 03 | Kategoriale Felder (Kandidaten für Zielvariablen) |
| 04 | Textfelder |
| 05 | Zeit und Volumen |
| 06 | Änderungshistorie, Anfangszustand, manuelle Nacharbeit |
| 07 | Kommentare und Interaktion |
| 08 | Issue-Links und Duplikate |
| 09 | Zusammenhänge Merkmale ↔ Zielvariablen, Leakage |
| 10 | Domänentransfer zu Customer Support |
| 11 | Eignungsbewertung und HTML-Bericht |
| 12 | Business Case: Raten je 100 Tickets, 7-Tage-Test, Sensitivität, Break-even, wer Labels vergibt |

Die Entscheidungsvorlage entsteht aus `reports/results/` neu (ohne Daten möglich):

```bash
uv run python -c "from jira_eda import story_page; story_page.build(preselect=True, out_file='entscheidungsvorlage/entscheidung_projektfokus.html')"
```

## Quelle

Montgomery L., Lüders C., Maalej W. (2022): An Alternative Issue Tracking Dataset of Public Jira Repositories. MSR 2022, S. 73–77. Daten CC BY 4.0, Code MIT.
