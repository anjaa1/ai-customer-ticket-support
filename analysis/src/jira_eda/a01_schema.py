"""Notebook 01 – Schema und Feldabdeckung (CRISP-DM: Describe Data)."""
from __future__ import annotations

import json

import pandas as pd

from .config import RESULTS, ROOT
from .loaders import field_names
from .results import Result

# Merkmalsgruppe und Problemklassen für die Systemfelder
SYSTEM_FIELDS = {
    "summary": ("Text", "P1 P2 P3 P5 P7"), "description": ("Text", "P1 P2 P3 P5 P7"),
    "environment": ("Text", "P1 P2 P5"), "comments": ("Text/Verlauf", "P4 P5 P6"),
    "issuetype": ("Kategorie", "P1"), "priority": ("Kategorie", "P2"), "components": ("Kategorie", "P3"),
    "project": ("Kategorie", "P3"), "labels": ("Kategorie", "P1 P5"), "versions": ("Kategorie", "P5"),
    "fixVersions": ("Kategorie (nachträglich)", "P4"), "resolution": ("Kategorie (nachträglich)", "P1 P4"),
    "status": ("Kategorie (nachträglich)", "P4"),
    "created": ("Zeit", "P5 P6"), "updated": ("Zeit (nachträglich)", "P4 P6"),
    "resolutiondate": ("Zeit (nachträglich)", "P4 P6"), "duedate": ("Zeit", "P4"),
    "lastViewed": ("Zeit (Download)", "-"),
    "votes": ("Zahl (nachträglich)", "P2"), "watches": ("Zahl (nachträglich)", "P2"),
    "timespent": ("Zahl (Aufwand)", "P4 P6"), "timeestimate": ("Zahl (Aufwand)", "P4 P6"),
    "timeoriginalestimate": ("Zahl (Aufwand)", "P4 P6"), "aggregatetimespent": ("Zahl (Aufwand)", "P4 P6"),
    "aggregatetimeestimate": ("Zahl (Aufwand)", "P4 P6"), "aggregatetimeoriginalestimate": ("Zahl (Aufwand)", "P4 P6"),
    "workratio": ("Zahl (Aufwand)", "P4"), "progress": ("Zahl (Aufwand)", "P4"), "aggregateprogress": ("Zahl (Aufwand)", "P4"),
    "reporter": ("Person", "P3 P5 P7"), "creator": ("Person", "P5 P7"), "assignee": ("Person (nachträglich)", "P3 P4"),
    "issuelinks": ("Link", "P1 P4"), "subtasks": ("Link", "P4"), "parent": ("Link", "P4"),
    "attachment": ("Anhang", "P5"),
}


def run() -> Result:
    r = Result("01_schema", "Schema und Feldabdeckung", "Describe Data", ["P1", "P2", "P3", "P4", "P5", "P6", "P7"],
               "Welche Felder gibt es, wie gut sind sie gefüllt und wofür taugen sie?")
    s = json.loads((RESULTS / "schema_paths.json").read_text(encoding="utf-8"))
    stats = json.loads((RESULTS / "export_stats.json").read_text(encoding="utf-8"))
    n = s["n_docs"]
    names = field_names()
    df = pd.DataFrame(s["paths"])
    df["present_pct"] = df["present"] / n * 100
    df["nonempty_pct"] = df["nonempty"] / n * 100

    top = df[df["path"].str.match(r"^fields\.[^.\[]+$")].copy()
    top["feld"] = top["path"].str.removeprefix("fields.")
    top["name"] = top["feld"].map(lambda f: names.get(f, f))
    top["custom"] = top["feld"].str.startswith("customfield_")
    top["gruppe"] = top["feld"].map(lambda f: SYSTEM_FIELDS.get(f, ("Customfield" if f.startswith("customfield_") else "Sonstiges", ""))[0])
    top["klassen"] = top["feld"].map(lambda f: SYSTEM_FIELDS.get(f, ("", "offen"))[1])
    top["typen"] = top["types"].map(lambda t: ", ".join(f"{k} {v / n:.0%}" for k, v in sorted(t.items(), key=lambda kv: -kv[1])[:3]))
    top = top.sort_values("nonempty_pct", ascending=False)

    r.metric("n_issues", "Issues (Dokumente)", n, "", "Collection JiraReposAnon.Jira")
    r.metric("n_fields", "Felder unter `fields`", len(top))
    r.metric("n_custom", "davon Customfields", int(top["custom"].sum()))
    r.metric("n_fields_70", "Felder mit Füllgrad ≥ 70 %", int((top["nonempty_pct"] >= 70).sum()))
    r.metric("n_fields_1", "Felder mit Füllgrad < 1 %", int((top["nonempty_pct"] < 1).sum()), "", "praktisch leer")
    r.metric("n_custom_10", "Customfields mit Füllgrad ≥ 10 %", int((top["custom"] & (top["nonempty_pct"] >= 10)).sum()))
    for k, v in stats["rows"].items():
        r.metric(f"rows_{k}", f"Zeilen Tabelle {k}", v)
    r.metric("export_s", "Laufzeit Export", round(stats["seconds"] / 60, 1), "min")
    r.metric("parquet_mb", "Größe Parquet gesamt", round(sum(stats["files_mb"].values())), "MB")

    shown = top[top["nonempty_pct"] >= 1].head(45)
    r.chart("fill", "Füllgrad der Felder (≥ 1 % gefüllt)", "barh",
            [f"{a} ({b})" if a != b else a for a, b in zip(shown["name"], shown["feld"])],
            [{"name": "gefüllt (%)", "y": shown["nonempty_pct"].round(1).tolist()}],
            caption="Anteil Issues mit nicht leerem Wert. Leere Listen und leere Texte zählen als leer.",
            xlabel="Anteil Issues in %", height=900)

    grp = top.groupby("gruppe").agg(felder=("feld", "size"), median_fuellgrad=("nonempty_pct", "median")).round(1)
    r.table("groups", "Merkmalsgruppen", grp.sort_values("felder", ascending=False))
    r.table("catalog", "Datenkatalog (Auszug, nach Füllgrad)",
            top[["feld", "name", "gruppe", "nonempty_pct", "typen", "klassen"]].round(1).rename(
                columns={"nonempty_pct": "gefüllt_%", "klassen": "Problemklassen"}), max_rows=60)

    nested = df[df["path"].str.startswith(("changelog", "fields.comments[]", "fields.issuelinks[]"))]
    r.table("nested", "Eingebettete Strukturen (Änderungshistorie, Kommentare, Links)",
            nested[["path", "present_pct", "nonempty_pct"]].round(1).head(40))

    # Datenkatalog als Markdown
    lines = ["# Datenkatalog – Instanz Jira (Atlassian)", "",
             f"Quelle: `reports/results/schema_paths.json`, {n:,} Issues. Füllgrad = Anteil Issues mit nicht leerem Wert.", "",
             "| Feld | Name | Gruppe | Füllgrad % | Typen | Problemklassen |", "|---|---|---|---|---|---|"]
    for _, x in top.iterrows():
        lines.append(f"| `{x.feld}` | {x['name']} | {x.gruppe} | {x.nonempty_pct:.1f} | {x.typen} | {x.klassen} |")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "datenkatalog.md").write_text("\n".join(lines), encoding="utf-8")

    core = top[~top["custom"]].set_index("feld")["nonempty_pct"]
    useful_cf = top[top["custom"] & (top["nonempty_pct"] >= 10)]
    r.befund(f"Die Collection enthält {n:,} Issues mit {len(top)} Feldern; {int(top['custom'].sum())} davon sind Customfields. "
             f"Nur {len(useful_cf)} Customfields sind bei mindestens 10 % der Issues gefüllt: "
             + ", ".join(f"{a} ({b:.0f} %)" for a, b in zip(useful_cf['name'], useful_cf['nonempty_pct'])) + ".",
             ["P5"])
    r.befund(f"Kernfelder für die Zielvariablen: issuetype {core.get('issuetype', 0):.0f} %, priority {core.get('priority', 0):.0f} %, "
             f"components {core.get('components', 0):.0f} %, labels {core.get('labels', 0):.0f} %, resolution {core.get('resolution', 0):.0f} %.",
             ["P1", "P2", "P3"])
    r.befund(f"Aufwandsfelder: timespent {core.get('timespent', 0):.1f} %, timeoriginalestimate {core.get('timeoriginalestimate', 0):.1f} %. "
             "Echte Arbeitszeiten fehlen damit fast vollständig.", ["P4", "P6"])
    r.befund(f"Personenfelder: reporter {core.get('reporter', 0):.0f} %, assignee {core.get('assignee', 0):.0f} %. "
             "Alle Personen sind UUIDs; Rollen und Teams sind nicht erkennbar.", ["P3", "P7"])
    return r.save()
