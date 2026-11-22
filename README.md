# Ticket-Triage mit KI

KI-Consulting-Projekt im Team. Wir untersuchen, welche Schritte der Ticket-Triage KI übernehmen kann und was sich wirtschaftlich lohnt. Datengrundlage ist der öffentliche Bug-Tracker von Atlassian (Public Jira Dataset, Instanz Jira, 274.535 Tickets; der Rohexport hat 274.545, davon sind 10 doppelt).

**Ergebnis bisher:** Aus dem Ticket-Text allein tragen drei Aufgaben: Schwere eines Fehlers (Severity, D2), grobe Produktzuordnung (R1) und die Suche nach ähnlichen Tickets (E3). Priorität (D1) und Zuordnung zur Komponente (R2) werden erst mit Kontext aus anderen Systemen gut. Ticket-Typ (E1), Rückfrage-Bedarf (E2), Bearbeiter (R3) und Relevanz von Wünschen (D3) tragen nicht. Beim Ticket-Typ liegt das nicht an der Genauigkeit (Macro-F1 0,95): Der Support legt den Typ schon vor dem Ticket fest, die KI hat dort nichts zu entscheiden (Folgeversuch V15). Details: [spike/README.md](spike/README.md).

## Projektfrage

Die Fragen stammen aus dem Research Canvas des Teams. Die EDA hat sie in sieben Problemklassen P1–P7 übersetzt ([analysis/EDA_Plan.md](analysis/EDA_Plan.md), Abschnitt 2):

| ID | Problemklasse | Frage | Wo beantwortet |
|---|---|---|---|
| P1 | Klassifikation | Wie genau können Tickets automatisch eingeordnet werden? | Spike: E1, E1b, E2, E3 |
| P2 | Priorisierung | Lässt sich die Dringlichkeit automatisch bestimmen? | Spike: D1, D2, D3; V14, V17 |
| P3 | Routing | Lässt sich das Ticket automatisch zuordnen? | Spike: R1, R2, R3; V11, V16 |
| P4 | Manueller Aufwand | Wie stark sinkt der manuelle Aufwand? | EDA Notebook 06, Fehlerkosten im Spike |
| P5 | Merkmale (Hypothese H2) | Welche Datenmerkmale verbessern die Vorhersage? | Spike: V10 |
| P6 | Wirtschaftlichkeit | Ab welchem Volumen lohnt sich KI? | EDA Notebook 12 |
| P7 | Limitationen, Transfer | Wo liegen die Grenzen? Gilt das Ergebnis auch für Customer Support? | EDA Notebook 10, Spike: V12 |

## Ordner

| Ordner | Inhalt | Stand |
|---|---|---|
| [analysis/](analysis/) | Datenzugang und explorative Datenanalyse (EDA), Notebooks 00–12 | abgeschlossen |
| [spike/](spike/) | Methodenvergleich: alle Verfahren einmal auf allen Aufgaben, Folgeversuche V1–V17 | abgeschlossen |
| [vertiefung/](vertiefung/) | Vertiefung einzelner Aufgaben, ein Ordner je Thema | in Arbeit |

„Spike“ ist ein Begriff aus der agilen Entwicklung: ein zeitlich begrenzter Versuch, um schnell zu sehen, was technisch geht. Hier heißt das: jedes Verfahren einmal grob auf jeder Aufgabe, ohne Feinabstimmung.

Die Reihenfolge entspricht dem Projektverlauf. Die EDA hat geprüft, ob der Datensatz die Fragen beantworten kann. Die Entscheidungsvorlage unter `analysis/entscheidungsvorlage/` hat den Stand vor dem Spike. Der Spike hat ihre Empfehlung in Teilen geändert; maßgeblich ist [spike/README.md](spike/README.md).

## Einstieg

**Nur lesen** (ohne Daten):

1. Dieses README, besonders die Kürzel unten.
2. [spike/README.md](spike/README.md): Ergebnis je Aufgabe, Bewertung und Verfahren.
3. [spike/BEFUNDE.md](spike/BEFUNDE.md): Kernerkenntnisse am Anfang, danach jeder Folgeversuch mit Begründung.
4. Bei Fragen zu den Daten: [spike/DATEN.md](spike/DATEN.md) und [analysis/docs/datenkatalog.md](analysis/docs/datenkatalog.md).

**Selbst rechnen:**

1. Daten besorgen: [analysis/README.md](analysis/README.md), Abschnitt „Daten“. Danach Notebook 06 ausführen, weil der Spike die Datei `issues_initial_state.parquet` braucht.
2. Datenaufbereitung verstehen: [spike/DATEN.md](spike/DATEN.md).
3. Einen Lauf nachrechnen: [spike/README.md](spike/README.md), Abschnitt „Ausführen“.
4. Eigene Vertiefung anlegen: [vertiefung/README.md](vertiefung/README.md).

## Umgebung

Jeder Ordner hat seine eigene Python-Umgebung, weil EDA und Spike unterschiedliche Pakete brauchen.

| Ordner | Umgebung | Einrichten | Ausführen |
|---|---|---|---|
| `analysis/` | uv-Projekt (`pyproject.toml`) | `cd analysis && uv sync` | `uv run jupyter lab` |
| `spike/` ohne Grafikkarte | `requirements.txt` | `cd spike && uv venv && uv pip install -r requirements.txt` | `uv run python -m triage.s03_laeufe …` (Variablen siehe [spike/README.md](spike/README.md)) |
| `spike/` mit Grafikkarte | Docker (`Dockerfile`, `docker-compose.yml`) | `docker compose build worker` | `docker compose run --rm --no-deps worker triage.s03_laeufe …` |
| `vertiefung/` | dieselbe wie `spike/` | wie `spike/` ohne Grafikkarte | Umgebung aktivieren (`spike/.venv/Scripts/activate` unter Windows, sonst `spike/.venv/bin/activate`), dann im Hauptordner `python vertiefung/severity/01_baseline_spike.py` |

Die Daten (`analysis/data/`) braucht jede der drei Umgebungen.

## Kürzel

**Aufgaben** (Schritte der Triage):

| Kürzel | Schritt | Frage |
|---|---|---|
| E1 | Eingangsprüfung | Bug oder Wunsch (Suggestion)? |
| E1b | Eingangsprüfung | Ist der gemeldete Bug ein echter Produktfehler? |
| E2 | Eingangsprüfung | Braucht das Ticket eine Rückfrage? |
| E3 | Eingangsprüfung | Gibt es das Ticket schon (Duplikat)? |
| R1 | Routing | Welches Produkt? |
| R2 | Routing | Welche Komponente? |
| R3 | Routing | Welche Person bearbeitet? |
| D1 | Dringlichkeit | Welche Priorität? (nur Bugs) |
| D2 | Dringlichkeit | Wie schwer ist der Fehler (Severity)? (nur Bugs) |
| D3 | Dringlichkeit | Gehört der Wunsch zu den 10 % mit den meisten Votes? |

**Verfahren** (je eine Datei unter `spike/src/triage/methods/`):

| Kürzel | Verfahren |
|---|---|
| R | Regel oder Mehrheitsklasse, die Untergrenze |
| K1, K2, K3, K4 | klassisches Machine Learning: TF-IDF + logistische Regression (K1), TF-IDF + lineare SVM (K2), LightGBM (K3), ordinales Modell (K4) |
| G | Zählregression, nur D3 |
| E1, E2 | Satz-Embeddings + logistische Regression (E1), ModernBERT fine-getunt (E2) |
| kNN | die 25 ähnlichsten Trainings-Tickets stimmen ab, nur R3 |
| S1b, S1 | Laya ohne Fine-Tuning (S1b) und mit Fine-Tuning (S1) |
| L1, L2, L3, L4 | lokales LLM (Qwen3 8B oder 14B) mit verschiedenen Prompts, z. B. `L2@qwen3-14b` |

**Achtung:** Die Verfahren E1 und E2 tragen dieselben Kürzel wie die Aufgaben E1 und E2. Im Code bleiben die Kürzel, weil Ergebnisdateien und Vertiefungen darauf aufbauen. In den Dokumenten steht deshalb der Name vor dem Kürzel, z. B. „ModernBERT (E2)“. Quellenangaben haben das Format `Aufgabe/Verfahren`: `R1/E2` heißt Aufgabe R1, Verfahren ModernBERT.

**Befunde und Folgeversuche:** B1–B12 sind Befunde aus dem Spike, V1–V17 die Folgeversuche dazu. Beide stehen in [spike/BEFUNDE.md](spike/BEFUNDE.md).

**Arbeitspakete AP1–AP4:** Planung aus der Zeit vor dem Spike (Entscheidungsvorlage und Business Case in `analysis/`): AP1 Datenaufbereitung, AP2 Routing, AP3 Eingangsprüfung, AP4 Business Case. Sie sind durch Spike und Vertiefungen abgelöst.

## Begriffe

| Begriff | Bedeutung |
|---|---|
| Fehlerkosten je 100 Tickets | Hauptmaß im Spike. Jede Fehlerart hat ein eigenes Gewicht; die Gewichte sind Annahmen (`spike/src/triage/tasks.py`). Kleiner ist besser. |
| Macro-F1 | Trefferquote, bei der jede Klasse gleich zählt, auch seltene. 1 ist perfekt. |
| Top-3 | Anteil der Tickets, bei denen die richtige Antwort unter den drei besten Vorschlägen ist. |
| AUROC | Maß, wie gut ein Score positive von negativen Fällen trennt. 0,5 ist Zufall, 1 ist perfekt. |
| Kalibrierung, ECE | Stimmt die Sicherheitsangabe eines Modells mit seiner Trefferquote überein? ECE 0 ist perfekt. Nur kalibrierte Modelle eignen sich, um unsichere Fälle an Menschen zu geben. |
| Recall@k | Duplikate: Anteil der Abfragen, bei denen das Original unter den ersten k Treffern ist. |
| Laya | Entscheidungsmodell, das zu Text und Frage eine Wahrscheinlichkeit je Antwortoption liefert. Im Spike optional. |
| UIS | Impact-Score von Atlassian (Feld `customfield_17230`). Wie Atlassian ihn berechnet, ist nicht dokumentiert. |
| Zwillinge | Dasselbe Ticket in Jira Server und Jira Cloud, z. B. JRASERVER-123 und JRACLOUD-123. Zwillinge liegen immer im selben Split. |

## Zusammenarbeit

- Jede Vertiefung hat einen eigenen Branch `vertiefung/<thema>` und einen eigenen Ordner. Wir ändern nur Dateien im eigenen Ordner. Damit vermeiden wir Merge-Konflikte.
- Den Spike-Code unter `spike/src/triage/` importieren wir, statt ihn zu kopieren. So nutzen alle denselben Split, dieselbe Kostenmatrix und dieselben Metriken.
- Änderungen an `spike/src/triage/` stimmen wir vorher im Team ab, weil alle Vertiefungen davon abhängen.
- Daten (`analysis/data/`), Datensätze, Embeddings und Modelle (`spike/work/` außer `results/`) liegen nicht im Repository.
