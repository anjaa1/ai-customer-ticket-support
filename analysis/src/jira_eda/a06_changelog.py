"""Notebook 06 – Änderungshistorie (CRISP-DM: Explore Data).

Zentral, weil `fields` nur den Endzustand (Download Januar 2022) zeigt:
- Label-Stabilität und Data Leakage (Anfangszustand vs. Endzustand)
- Umklassifizierungen, Neuzuweisungen, Projektwechsel als Näherung für manuellen Aufwand
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import PARQUET
from .loaders import changes, issues, product_family
from .results import Result

# Atlassian hat das alte Prioritätsschema ohne Historieneintrag auf das neue umgestellt (siehe Notebook 06)
PRIO_MAP = {"Blocker": "Highest", "Critical": "High", "Major": "Medium", "Minor": "Low", "Trivial": "Low"}
BULK = 100  # Massenänderung: ≥ 100 Änderungen desselben Felds durch dasselbe Konto am selben Tag


def is_empty(s: pd.Series) -> pd.Series:
    return s.isna() | s.astype(str).str.strip().isin(["", "None", "null"])


def initial_scalar(ch: pd.DataFrame, df: pd.DataFrame, field: str, final_col: str) -> pd.DataFrame:
    """Anfangswert = from_string der ersten Änderung des Felds, sonst Endwert. Plus Konsistenzprüfung."""
    c = ch[ch["field"] == field].sort_values(["issue_key", "created", "item_no"])
    first = c.groupby("issue_key").first()
    last = c.groupby("issue_key").last()
    out = df[["key", final_col]].set_index("key").rename(columns={final_col: "final"})
    out["initial"] = out["final"]
    idx = first.index.intersection(out.index)
    out.loc[idx, "initial"] = first.loc[idx, "from_string"].where(~is_empty(first.loc[idx, "from_string"]), None)
    out["changed"] = out.index.isin(idx)
    out["consistent"] = True
    out.loc[idx, "consistent"] = (last.loc[idx, "to_string"].fillna("∅").astype(str).values ==
                                  out.loc[idx, "final"].fillna("∅").astype(str).values)
    return out


def initial_components(ch: pd.DataFrame, df: pd.DataFrame) -> pd.Series:
    """Rekonstruiert die Komponentenmenge bei Erstellung (rückwärts über die Historie)."""
    final = df.set_index("key")["components"].map(lambda x: set(x))
    c = ch[ch["field"] == "Component"].sort_values(["issue_key", "created", "item_no"], ascending=[True, False, False])
    init = final.copy()
    for key, g in c.groupby("issue_key", sort=False):
        s = set(init.get(key, set()))
        for _, it in g.iterrows():
            if pd.notna(it["to_string"]) and it["to_string"]:
                s.discard(it["to_string"])
            if pd.notna(it["from_string"]) and it["from_string"]:
                s.add(it["from_string"])
        init[key] = s
    return init


def run() -> Result:
    r = Result("06_changelog", "Änderungshistorie", "Explore Data", ["P1", "P2", "P3", "P4", "P5", "P7"],
               "Wie stabil sind die Labels, lässt sich der Anfangszustand rekonstruieren, und wie viel wird manuell umsortiert?")
    df = issues()
    n = len(df)
    ch = changes()
    c0 = df.set_index("key")["created"]
    ch = ch.merge(c0.rename("c0"), left_on="issue_key", right_index=True, how="left")
    ch["hours"] = (ch["created"] - ch["c0"]).dt.total_seconds() / 3600
    ch["day"] = ch["created"].dt.floor("D")
    ch["bulk"] = ch.groupby(["field", "author", "day"])["issue_key"].transform("size") >= BULK
    r.metric("bulk_share", f"Massenänderungen (≥ {BULK} je Feld, Konto und Tag)", round(ch["bulk"].mean() * 100, 1), "%",
             "Migrationen, Bots, Aufräumaktionen – kein manueller Triage-Aufwand")

    r.metric("n_items", "Änderungseinträge gesamt", len(ch))
    r.metric("issues_with_hist", "Issues mit mindestens einer Änderung", round(ch["issue_key"].nunique() / n * 100, 1), "%")

    # Welche Felder ändern sich, und wer ändert sie (Automatisierung?)
    f = ch.groupby("field").agg(einträge=("issue_key", "size"), issues=("issue_key", "nunique"),
                                autoren=("author", "nunique"),
                                top_autor_anteil=("author", lambda s: s.value_counts(normalize=True).iloc[0] if s.notna().any() else np.nan),
                                median_stunden_nach_erstellung=("hours", "median"),
                                anteil_massenänderung=("bulk", "mean"))
    f["issues_%"] = f["issues"] / n * 100
    f = f.sort_values("einträge", ascending=False)
    r.chart("fields", "Häufigste geänderte Felder", "barh", f.index[:25].tolist(),
            [{"name": "Einträge", "y": f["einträge"].head(25).tolist()}], xlabel="Änderungseinträge", logy=True,
            caption="Logarithmische Achse. „Workflow“ und „UIS“ sind überwiegend automatische Massenänderungen.")
    r.table("fields", "Geänderte Felder: Umfang, Autoren, Zeitpunkt",
            f.head(30).round(3).rename(columns={"top_autor_anteil": "anteil_häufigster_autor"}),
            caption="Ein hoher Anteil des häufigsten Autors deutet auf Automatisierung (Bot, Migration) statt Handarbeit.")

    # Umklassifizierung je Zielvariable: nachträglich gesetzt vs. geändert
    rows = []
    for fld in ["issuetype", "priority", "Component", "Symptom Severity", "project", "Key", "assignee", "resolution", "labels",
                "Fix Version", "Version"]:
        c = ch[ch["field"] == fld]
        if c.empty:
            continue
        from_empty = is_empty(c["from_string"])
        set_later = c.loc[from_empty, "issue_key"].unique()
        changed = c.loc[~from_empty, "issue_key"].unique()
        manual = c.loc[~from_empty & ~c["bulk"], "issue_key"].unique()
        manual_set = c.loc[from_empty & ~c["bulk"], "issue_key"].unique()
        rows.append({"feld": fld,
                     "issues_nachträglich_gesetzt_%": len(set_later) / n * 100,
                     "issues_wert_geändert_%": len(changed) / n * 100,
                     "manuell_gesetzt_%": len(manual_set) / n * 100,
                     "manuell_geändert_%": len(manual) / n * 100,
                     "issues_irgendeine_änderung_%": c["issue_key"].nunique() / n * 100,
                     "anteil_massenänderung_%": c["bulk"].mean() * 100,
                     "median_stunden_bis_änderung": c["hours"].median(),
                     "anteil_innerhalb_24h_%": (c["hours"] <= 24).mean() * 100})
    rc = pd.DataFrame(rows).set_index("feld").round(2)
    r.table("reclass", "Nachträgliche Labelarbeit je Feld", rc,
            caption="„gesetzt“ = vorher leer (Erst-Triage); „geändert“ = vorher anderer Wert (Korrektur); „manuell“ = ohne "
                    f"Massenänderungen (≥ {BULK} je Feld, Konto und Tag). Bezug: alle Issues.")
    r.chart("reclass", "Manuelle Labelarbeit nach Erstellung (ohne Massenänderungen)", "bar", rc.index.tolist(),
            [{"name": "manuell gesetzt (vorher leer)", "y": rc["manuell_gesetzt_%"].tolist()},
             {"name": "manuell geändert (Korrektur)", "y": rc["manuell_geändert_%"].tolist()}], ylabel="Anteil Issues in %",
            caption="Ein Issue kann in beiden Gruppen vorkommen. Massenänderungen (Schema-Migrationen, Bots) sind herausgerechnet.")

    # Anfangszustand rekonstruieren
    recon = {}
    for fld, col in [("issuetype", "issuetype"), ("priority", "priority"), ("resolution", "resolution"), ("status", "status")]:
        o = initial_scalar(ch, df, fld, col)
        recon[fld] = o
        r.metric(f"consistent_{fld}", f"{fld}: letzte Änderung = Endwert", round(o.loc[o["changed"], "consistent"].mean() * 100, 1), "%",
                 "Konsistenz der Historie")
    it = recon["issuetype"]
    r.metric("type_stable", "Issue-Typ: Anfangswert = Endwert", round((it["initial"] == it["final"]).mean() * 100, 1), "%")
    pr = recon["priority"]
    pr["initial"] = pr["initial"].replace(PRIO_MAP)
    pr["consistent_mapped"] = True
    lastp = ch[ch["field"] == "priority"].sort_values(["issue_key", "created", "item_no"]).groupby("issue_key")["to_string"].last().replace(PRIO_MAP)
    pr.loc[lastp.index, "consistent_mapped"] = lastp.fillna("∅").values == pr.loc[lastp.index, "final"].fillna("∅").values
    r.metric("consistent_priority_mapped", "priority: letzte Änderung = Endwert (altes Schema umgerechnet)",
             round(pr.loc[pr["changed"], "consistent_mapped"].mean() * 100, 1), "%",
             "Blocker→Highest, Critical→High, Major→Medium, Minor/Trivial→Low")
    manual_type = ch[(ch["field"] == "issuetype") & ~ch["bulk"]]["issue_key"].nunique()
    r.metric("type_manual", "Issue-Typ manuell umklassifiziert (ohne Massenänderungen)", round(manual_type / n * 100, 1), "%")
    bug = df.set_index("key")["issuetype"].eq("Bug")
    pb = pr[bug.reindex(pr.index).fillna(False)]
    r.metric("prio_stable_bug", "Bug-Priorität: Anfangswert = Endwert", round((pb["initial"].fillna("∅") == pb["final"].fillna("∅")).mean() * 100, 1), "%")
    r.metric("prio_initial_empty_bug", "Bugs ohne Priorität bei Erstellung", round(pb["initial"].isna().mean() * 100, 1), "%")
    ic = initial_components(ch, df)
    fc = df.set_index("key")["components"].map(set)
    r.metric("comp_initial_empty", "Issues ohne Komponente bei Erstellung", round((ic.map(len) == 0).mean() * 100, 1), "%")
    r.metric("comp_final_empty", "Issues ohne Komponente im Endzustand", round((fc.map(len) == 0).mean() * 100, 1), "%")
    r.metric("comp_stable", "Komponenten: Anfangsmenge = Endmenge", round((ic == fc.reindex(ic.index)).mean() * 100, 1), "%")
    initial = pd.DataFrame({"issuetype_initial": it["initial"], "priority_initial": pr["initial"],
                            "components_initial": ic.map(sorted)})
    initial.to_parquet(str(PARQUET / "issues_initial_state.parquet"))

    # Übergangsmatrizen
    for fld, top in [("issuetype", 6), ("priority", 6)]:
        c = ch[(ch["field"] == fld) & ~is_empty(ch["from_string"])]
        mt = pd.crosstab(c["from_string"], c["to_string"])
        keep = c["from_string"].value_counts().index[:top].union(c["to_string"].value_counts().index[:top])
        mt = mt.reindex(index=[k for k in keep if k in mt.index], columns=[k for k in keep if k in mt.columns]).fillna(0)
        r.chart(f"trans_{fld}", f"Übergänge {fld} (von → nach)", "heatmap", mt.columns.tolist(),
                [{"name": "Änderungen", "y": mt.index.tolist(), "z": mt.values.astype(int).tolist()}],
                xlabel="nach", ylabel="von", caption="Anzahl Änderungen von einem Wert zu einem anderen.")

    # Projektwechsel (Umleitung an anderes Produkt)
    k = ch[ch["field"] == "Key"]
    fam = lambda s: product_family(s.str.extract(r"^([A-Z0-9]+)-\d+$")[0])
    mv = pd.DataFrame({"issue_key": k["issue_key"].values, "bulk": k["bulk"].values,
                       "von": fam(k["from_string"].fillna("")).values, "nach": fam(k["to_string"].fillna("")).values})
    mv["familie_gewechselt"] = mv["von"] != mv["nach"]
    moved_fam_manual = mv.loc[mv["familie_gewechselt"] & ~mv["bulk"], "issue_key"].nunique()
    r.metric("moved", "Issues mit Projektwechsel (Key geändert)", round(k["issue_key"].nunique() / n * 100, 1), "%")
    r.metric("moved_family", "Issues mit Wechsel der Produktfamilie", round(mv.loc[mv["familie_gewechselt"], "issue_key"].nunique() / n * 100, 1), "%",
             "inkl. Massenumzügen (z. B. Plugin-Projekte in Confluence)")
    r.metric("moved_family_manual", "Issues mit manuellem Wechsel der Produktfamilie", round(moved_fam_manual / n * 100, 2), "%",
             "ohne Massenänderungen → Näherung für Fehl-Routing auf Produktebene")

    # Neuzuweisungen
    a = ch[ch["field"] == "assignee"].groupby("issue_key").size().reindex(df["key"]).fillna(0)
    days = ((df["resolutiondate"] - df["created"]).dt.total_seconds() / 86400).values
    t = pd.DataFrame({"wechsel": a.values, "tage": days, "typ": df["issuetype"].values})
    t = t[(t["tage"] >= 0) & t["typ"].isin(["Bug", "Support Request"])]
    t["klasse"] = pd.cut(t["wechsel"], [-1, 0, 1, 2, 4, 1e9], labels=["0", "1", "2", "3–4", "5+"])
    g = t.groupby("klasse", observed=True)["tage"].agg(["size", "median"]).round(1)
    r.chart("reassign", "Bearbeitungszeit nach Anzahl Assignee-Wechsel (Bugs + Support Requests)", "bar",
            g.index.astype(str).tolist(), [{"name": "Median Tage", "y": g["median"].tolist()}],
            caption="Der erste Wechsel ist oft die erstmalige Zuweisung. Korrelation, keine Kausalität.",
            xlabel="Assignee-Wechsel", ylabel="Median Tage bis zur Lösung")
    r.table("reassign", "Assignee-Wechsel und Bearbeitungszeit", g.rename(columns={"size": "issues", "median": "median_tage"}))

    # Komponentenwechsel vs. Bearbeitungszeit
    cc = ch[(ch["field"] == "Component") & ~is_empty(ch["from_string"])]["issue_key"].unique()
    t2 = pd.DataFrame({"key": df["key"], "tage": days, "typ": df["issuetype"]})
    t2 = t2[(t2["tage"] >= 0) & t2["typ"].isin(["Bug", "Support Request"])]
    t2["komponente_geändert"] = t2["key"].isin(cc)
    g2 = t2.groupby("komponente_geändert")["tage"].agg(["size", "median"]).round(1)
    r.table("comp_ttr", "Komponente geändert vs. Bearbeitungszeit (Bugs + Support Requests)", g2)

    # Statusflüsse
    st = ch[ch["field"] == "status"].sort_values(["issue_key", "created", "item_no"])
    paths = st.groupby("issue_key")["to_string"].agg(lambda s: " → ".join(s.tolist()[:6]))
    tp = paths.value_counts().head(12)
    r.table("paths", "Häufigste Statusabfolgen (erste 6 Wechsel)", tp.rename("issues").to_frame().rename_axis("abfolge"))
    reopen = ch[(ch["field"] == "resolution") & ~is_empty(ch["from_string"]) & is_empty(ch["to_string"])]["issue_key"].nunique()
    r.metric("reopened", "Wiedereröffnete Issues (Lösung entfernt)", round(reopen / n * 100, 1), "%")

    gi = lambda f, c: rc.loc[f, c] if f in rc.index else 0
    r.metric("type_stable_manual", "Issue-Typ ohne manuelle Umklassifizierung", round(100 - gi("issuetype", "manuell_geändert_%"), 1), "%",
             "Label-Stabilität; Schema-Migrationen zählen nicht als Instabilität")
    r.metric("comp_stable_manual", "Komponente ohne manuelle Änderung eines gesetzten Werts", round(100 - gi("Component", "manuell_geändert_%"), 1), "%")
    pman = ch[(ch["field"] == "priority") & ~ch["bulk"] & ~is_empty(ch["from_string"])]["issue_key"]
    bug_keys = set(df.loc[df["issuetype"] == "Bug", "key"])
    r.metric("prio_stable_manual_bug", "Bugs ohne manuelle Prioritätsänderung", round(100 - len(set(pman) & bug_keys) / len(bug_keys) * 100, 1), "%")
    r.befund(f"{ch['bulk'].mean():.0%} aller Änderungseinträge sind Massenänderungen (≥ {BULK} Änderungen desselben Felds durch ein Konto an einem Tag): "
             "Schema-Migrationen, Bots und Aufräumaktionen. Ohne diese Trennung würde der manuelle Aufwand stark überschätzt.", ["P4", "P7"])
    r.befund(f"Issue-Typ: {gi('issuetype', 'issues_wert_geändert_%'):.0f} % der Issues haben einen geänderten Typ, aber "
             f"{rc.loc['issuetype', 'anteil_massenänderung_%']:.0f} % dieser Änderungen sind Massenmigrationen "
             "(z. B. Improvement/New Feature/Story → Suggestion). Manuell umklassifiziert wurden "
             f"{gi('issuetype', 'manuell_geändert_%'):.1f} % der Issues. Für Modelle müssen alte Typen auf das heutige Schema abgebildet werden.", ["P1"])
    r.befund("Atlassian hat das Prioritätsschema ohne Historieneintrag umgestellt (Blocker→Highest, Critical→High, Major→Medium, Minor/Trivial→Low). "
             f"Mit dieser Umrechnung passt die letzte Änderung bei {pr.loc[pr['changed'], 'consistent_mapped'].mean():.0%} der Issues zum Endwert "
             f"(ohne Umrechnung {pr.loc[pr['changed'], 'consistent'].mean():.0%}). Bug-Priorität: Anfangswert = Endwert bei "
             f"{(pb['initial'].fillna('∅') == pb['final'].fillna('∅')).mean():.0%}.", ["P2"])
    r.befund(f"Komponenten: {(ic.map(len) == 0).mean():.0%} der Issues hatten bei Erstellung keine Komponente; bei {gi('Component', 'manuell_gesetzt_%'):.0f} % "
             f"wurde manuell eine Komponente hinzugefügt, bei {gi('Component', 'manuell_geändert_%'):.0f} % eine gesetzte Komponente manuell geändert. "
             f"Anfangsmenge = Endmenge bei {(ic == fc.reindex(ic.index)).mean():.0%}. Ein Routing-Modell muss mit Informationen zum "
             "Erstellungszeitpunkt arbeiten und gegen die korrigierte Endkomponente lernen.", ["P3", "P4"])
    r.befund(f"Messbare manuelle Triage-Arbeit (ohne Massenänderungen): Komponente hinzugefügt bei {gi('Component', 'manuell_gesetzt_%'):.0f} %, "
             f"Priorität geändert bei {gi('priority', 'manuell_geändert_%'):.1f} %, Wechsel der Produktfamilie bei {moved_fam_manual / n:.1%}, "
             f"Assignee gesetzt oder geändert bei {gi('assignee', 'issues_irgendeine_änderung_%'):.0f} % der Issues. Das ist die Näherung für "
             "vermeidbaren Triage-Aufwand; die Arbeitszeit je Änderung ist nicht enthalten.", ["P4"])
    r.befund(f"Die Änderungshistorie ist vollständig (keine gekürzten Historien) und für issuetype "
             f"({recon['issuetype'].loc[recon['issuetype']['changed'], 'consistent'].mean():.0%}), "
             f"resolution ({recon['resolution'].loc[recon['resolution']['changed'], 'consistent'].mean():.0%}) und status "
             f"({recon['status'].loc[recon['status']['changed'], 'consistent'].mean():.0%}) konsistent. Der Anfangszustand ist rekonstruierbar; "
             "Ergebnis: data/parquet/issues_initial_state.parquet.", ["P1", "P2", "P3"])
    r.befund("Assignee-Wechsel und Bearbeitungszeit hängen nicht monoton zusammen (siehe Diagramm). Der frühere Befund über alle 16 Instanzen "
             "(mehr Wechsel = längere Bearbeitung) bestätigt sich für die Instanz Jira nicht eindeutig; Assignees sind hier nur bei "
             f"{df['assignee'].notna().mean():.0%} der Issues gesetzt.", ["P4", "P6"], "Bewertung")
    return r.save()
