# Ticket-Triage mit KI

KI-Consulting-Projekt, Team Sarah, Anja, Marc, Oliver. Wir untersuchen, welche Schritte der Ticket-Triage KI übernehmen kann und was sich wirtschaftlich lohnt. Datengrundlage ist der öffentliche Bug-Tracker von Atlassian (Public Jira Dataset, Instanz Jira, 274.535 Tickets).

**Ergebnis bisher:** Aus dem Ticket-Text allein tragen drei Aufgaben: Schwere eines Fehlers (Severity), grobe Produktzuordnung und die Suche nach ähnlichen Tickets. Priorität und Zuordnung zur Komponente werden erst mit Kontext aus anderen Systemen gut. Ticket-Typ, Rückfrage-Bedarf, Bearbeiter und Relevanz von Wünschen tragen nicht. Details: [spike/README.md](spike/README.md).

## Ordner

| Ordner | Inhalt | Stand |
|---|---|---|
| [analysis/](analysis/) | Datenzugang und explorative Datenanalyse (EDA), Notebooks 00–12 | abgeschlossen |
| [spike/](spike/) | Methodenvergleich: alle Verfahren einmal auf allen Aufgaben, Folgeversuche V1–V17 | abgeschlossen |
| [vertiefung/](vertiefung/) | Vertiefung einzelner Aufgaben, ein Ordner je Thema | in Arbeit |

## Einstieg

1. Daten besorgen: [analysis/README.md](analysis/README.md), Abschnitt „Daten“. Danach Notebook 06 ausführen, weil der Spike die Datei `issues_initial_state.parquet` braucht.
2. Datenaufbereitung verstehen: [spike/DATEN.md](spike/DATEN.md).
3. Spike verstehen und einen Lauf nachrechnen: [spike/README.md](spike/README.md), Abschnitt „Ausführen“.
4. Eigene Vertiefung anlegen: [vertiefung/README.md](vertiefung/README.md).

## Zusammenarbeit

- Jede Vertiefung hat einen eigenen Branch `vertiefung/<thema>` und einen eigenen Ordner. Wir ändern nur Dateien im eigenen Ordner. Damit vermeiden wir Merge-Konflikte.
- Den Spike-Code unter `spike/src/triage/` importieren wir, statt ihn zu kopieren. So nutzen alle denselben Split, dieselbe Kostenmatrix und dieselben Metriken.
- Änderungen an `spike/src/triage/` stimmen wir vorher im Team ab, weil alle Vertiefungen davon abhängen.
- Daten (`analysis/data/`), Datensätze, Embeddings und Modelle (`spike/work/` außer `results/`) liegen nicht im Repository.
