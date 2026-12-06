"""Erzeugt die Notebooks 00–11 unter notebooks/.

Jedes Notebook ruft die Analysefunktion des passenden Moduls auf, zeigt Kennzahlen, Diagramme
und Tabellen und endet mit dem Abschnitt „Befunde“. Die Logik liegt in src/jira_eda/aNN_*.py,
damit Notebooks und HTML-Bericht dieselben Zahlen zeigen.

Aufruf:  uv run python -m jira_eda.notebooks          (erzeugt die Notebooks)
         uv run python -m jira_eda.notebooks --run    (erzeugt und führt sie aus)
"""
from __future__ import annotations

import sys

import nbformat as nbf

from .config import ROOT

NB = [
    ("00_datenzugang", "a00_access", "Datenzugang und Export", "Collect Initial Data",
     """Nur die Collection `Jira` wird aus dem MongoDB-Dump wiederhergestellt und ohne Feldverlust nach Parquet exportiert.

**Einmalig (eine Person im Team), im Ordner `analysis/`:**

```bash
uv run python -m jira_eda.setup_data --zip "<Pfad zu 2025-06-23 ThePublicJiraDataset.zip>"
```

Das Skript entpackt Archiv und Metadaten aus der Zip, startet MongoDB über `docker-compose.yml`, stellt nur `JiraReposAnon.Jira` wieder her (274.545 Dokumente) und exportiert nach `data/parquet/`.

Danach braucht niemand MongoDB. Dieses Notebook vergleicht die Anzahlen in MongoDB und Parquet."""),
    ("01_schema", "a01_schema", "Schema und Feldabdeckung", "Describe Data",
     "Alle Feldpfade der Rohdokumente mit Füllgrad und Datentyp. Ergebnis: `docs/datenkatalog.md`."),
    ("02_datenqualitaet", "a02_quality", "Datenqualität", "Verify Data Quality",
     "Fehlende und versteckt leere Werte, Zeitstempel, Konsistenz Status/Lösung, gekürzte Historien, Test-Issues, "
     "Server/Cloud-Zwillinge, Textduplikate, Auswirkung der Anonymisierung."),
    ("03_kategoriale_felder", "a03_categorical", "Kategoriale Felder", "Describe Data",
     "Verteilungen, Klassenungleichgewicht, Klassen mit genügend Beispielen und Mehrfachwerte für alle Kandidaten von Zielvariablen."),
    ("04_textfelder", "a04_text", "Textfelder", "Explore Data",
     "Längen, Sprache, Markup, Code und Stacktraces, Vorlagen, nachträgliche Textänderungen, typische Begriffe je Klasse (χ²)."),
    ("05_zeit_volumen", "a05_time", "Zeit und Volumen", "Explore Data",
     "Ticketvolumen, Bearbeitungszeiten, Zeit bis zur ersten Reaktion, Drift der Verteilungen."),
    ("06_aenderungshistorie", "a06_changelog", "Änderungshistorie", "Explore Data",
     "Umklassifizierungen, Neuzuweisungen, Projektwechsel, Statusflüsse und die Rekonstruktion des Anfangszustands "
     "(Grundlage gegen Data Leakage). Schreibt `data/parquet/issues_initial_state.parquet`."),
    ("07_kommentare", "a07_comments", "Kommentare und Interaktion", "Explore Data",
     "Kommentare je Issue, Beteiligte, Rückfragen an den Reporter, Zeitabstände."),
    ("08_links_duplikate", "a08_links", "Issue-Links und Duplikate", "Explore Data",
     "Link-Typen, Duplikate, Klone, Netzwerkstruktur."),
    ("09_zusammenhaenge", "a09_associations", "Zusammenhänge Merkmale ↔ Zielvariablen", "Explore Data",
     "Cramér's V und normierte Mutual Information zwischen Merkmalen und Zielvariablen; Merkmale getrennt nach "
     "Erstellungszeitpunkt und Leakage. Benötigt Notebook 06."),
    ("10_domaenentransfer", "a10_domain", "Domänentransfer zu Customer Support", "Explore Data",
     "Zuordnung zu Support-Kategorien (Annahme), interne vs. externe Reporter, fehlende Support-Felder. Benötigt Notebook 04 und 06."),
    ("12_business_case", "a12_business_case", "Business Case", "Business Understanding ↔ Data Understanding",
     "Raten je 100 neue Tickets aus den Daten (manuelle Triage, Rückfragen, Duplikate), 7-Tage-Test gegen umgekehrte Kausalität, "
     "Wirtschaftlichkeit mit offengelegten Annahmen, Sensitivität und Break-even. Benötigt Notebook 06."),
    ("11_eignungsbewertung", "a11_evaluation", "Eignungsbewertung", "Ergebnis",
     "Wendet die Schwellwerte aus `EDA_Plan.md`, Abschnitt 7 an und erzeugt `docs/eignungsbewertung.md` "
     "sowie den HTML-Bericht `reports/eda_bericht.html`. Benötigt alle vorherigen Notebooks."),
]


def build(run=False):
    out = ROOT / "notebooks"
    out.mkdir(exist_ok=True)
    for name, mod, title, phase, text in NB:
        nb = nbf.v4.new_notebook()
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        cells = [
            nbf.v4.new_markdown_cell(f"# {name[:2]} – {title}\n\n**CRISP-DM:** Data Understanding → {phase}\n\n{text}"),
            nbf.v4.new_code_cell(f"from jira_eda import {mod}\n\nr = {mod}.run()\nprint(r.frage)"),
            nbf.v4.new_markdown_cell("## Kennzahlen, Diagramme und Tabellen"),
            nbf.v4.new_code_cell("r.show()"),
            nbf.v4.new_markdown_cell("## Befunde\n\nDie Befunde stehen am Ende der Ausgabe oben und fließen in Notebook 11 "
                                     "und in den HTML-Bericht. Kennzeichnung: Fakt, Bewertung, Annahme, Offen."),
            nbf.v4.new_code_cell("for b in r.befunde:\n    print(f\"[{b['art']}; {', '.join(b['klassen'])}] {b['text']}\\n\")"),
        ]
        if name.startswith("11"):
            cells.append(nbf.v4.new_code_cell("from jira_eda import report\n\nreport.build()"))
        nb.cells = cells
        p = out / f"{name}.ipynb"
        nbf.write(nb, p)
        if run:
            from nbconvert.preprocessors import ExecutePreprocessor

            print(f"führe {p.name} aus …", flush=True)
            ExecutePreprocessor(timeout=3600, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(out)}})
            nbf.write(nb, p)


if __name__ == "__main__":
    build(run="--run" in sys.argv)
