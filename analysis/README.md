# Analyse: AI-Powered Customer Ticket Support

**Potenziale und Grenzen KI-basierter Ticketoptimierung** · KI-Consulting-Projekt im Team

Dieser Ordner enthält die Datenanalyse. Wir prüfen, ob KI Support-Tickets automatisch einordnen kann (Typ, Priorität, zuständiges Team) und ab welchem Volumen sich das lohnt. Datengrundlage ist die Instanz **Jira** (jira.atlassian.com) aus dem Public Jira Dataset: 274.535 Tickets von 2002 bis Januar 2022 (im Rohexport 274.545; 10 davon sind doppelt).

## Inhalt

| Pfad | Inhalt |
|---|---|
| [entscheidungsvorlage/](entscheidungsvorlage/) | Entscheidungsvorlage zum Projektfokus (HTML, Empfehlungen vorausgewählt). Stand vor dem Spike, in Teilen überholt; maßgeblich ist [spike/README.md](../spike/README.md) |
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

### Daten

Die Daten liegen nicht im Repository (Größe, Lizenz CC BY 4.0). Es gibt zwei Wege:

1. **Fertige Parquet-Dateien** aus dem gemeinsamen Datenordner des Teams nach `analysis/data/parquet/` und `analysis/data/metadata/` kopieren. Kein Docker nötig. Nur für das Team; wer keinen Zugang hat, nutzt Weg 2.
2. **Selbst erzeugen.** Dafür braucht man Docker Desktop und die Zip `2025-06-23 ThePublicJiraDataset.zip` von [Zenodo 15719919](https://zenodo.org/records/15719919) (5,8 GB):

   ```bash
   uv run python -m jira_eda.setup_data --zip "<Pfad zur Zip>"
   ```

   Das Skript entpackt das MongoDB-Archiv nach `data/dump/` und die Metadaten nach `data/metadata/`. Danach startet es MongoDB über [docker-compose.yml](docker-compose.yml) und stellt nur die Collection `Jira` wieder her (274.545 Dokumente, geprüft). Zum Schluss exportiert es nach `data/parquet/`. Das dauert insgesamt etwa 15–20 Minuten und braucht rund 15 GB freien Speicher. Ein erneuter Aufruf überspringt erledigte Schritte.

   | Option | Wirkung |
   |---|---|
   | `--stop` | Container am Ende stoppen |
   | `--skip-export` | nur bis zur MongoDB, kein Parquet-Export |
   | `--force-export` | Parquet-Dateien neu erzeugen |

   Läuft schon etwas auf Port 27017, setzt man vorher `JIRA_MONGO_PORT` (z. B. `27018`). Den Containernamen ändert `JIRA_MONGO_CONTAINER`.

Den Container danach stoppen oder samt Datenbank entfernen:

```bash
docker compose stop
```

```bash
docker compose down -v
```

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
