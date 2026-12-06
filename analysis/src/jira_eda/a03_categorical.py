"""Notebook 03 – Kategoriale Felder, univariat (CRISP-DM: Describe Data)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .loaders import issues
from .results import Result

MIN_CLASS = 500  # Schwellwert Klassengröße (EDA_Plan.md, Abschnitt 7)


def profile(s: pd.Series, multi=False) -> dict:
    """Kennzahlen einer kategorialen Variable (bei Listen: explodiert)."""
    filled = s.map(len).gt(0) if multi else s.notna()
    v = s[filled].explode() if multi else s[filled]
    vc = v.value_counts()
    p = vc / vc.sum()
    ent = float(-(p * np.log2(p)).sum())
    return {
        "gefüllt_%": filled.mean() * 100,
        "klassen": len(vc),
        "größte_klasse": vc.index[0] if len(vc) else None,
        "anteil_größte_%": p.iloc[0] * 100 if len(vc) else None,
        "norm_entropie": ent / np.log2(len(vc)) if len(vc) > 1 else 0.0,
        f"klassen_≥{MIN_CLASS}": int((vc >= MIN_CLASS).sum()),
        f"abdeckung_klassen_≥{MIN_CLASS}_%": vc[vc >= MIN_CLASS].sum() / vc.sum() * 100 if len(vc) else 0,
        "mehrfachwerte_%": (s[filled].map(len) > 1).mean() * 100 if multi else 0.0,
    }


def top_chart(r, id, title, s, n=20, caption="", multi=False):
    v = (s[s.map(len) > 0].explode() if multi else s.dropna()).value_counts()
    head = v.head(n)
    rest = v.iloc[n:].sum()
    x = head.index.tolist() + ([f"Übrige ({len(v) - n})"] if rest else [])
    y = head.tolist() + ([int(rest)] if rest else [])
    r.chart(id, title, "barh", x, [{"name": "Issues", "y": y}], caption=caption, xlabel="Issues",
            height=max(320, 22 * len(x) + 80))
    return v


def run() -> Result:
    r = Result("03_categorical", "Kategoriale Felder", "Describe Data", ["P1", "P2", "P3"],
               "Wie sind die Kandidaten für Zielvariablen verteilt? Gibt es genug Beispiele pro Klasse?")
    df = issues()
    prof = {
        "issuetype": profile(df["issuetype"]), "priority": profile(df["priority"]),
        "status": profile(df["status"]), "resolution": profile(df["resolution"]),
        "project": profile(df["project"]), "family (Produktfamilie)": profile(df["family"]),
        "components": profile(df["components"], multi=True), "labels": profile(df["labels"], multi=True),
        "versions": profile(df["versions"], multi=True), "fix_versions": profile(df["fix_versions"], multi=True),
    }
    pt = pd.DataFrame(prof).T.rename_axis("feld")
    num = [c for c in pt.columns if c != "größte_klasse"]
    pt[num] = pt[num].astype(float).round(2)
    r.table("profile", "Profil der kategorialen Felder", pt,
            caption=f"Normierte Entropie: 0 = alles in einer Klasse, 1 = gleichverteilt. Schwellwert Klassengröße: {MIN_CLASS}.")
    for f, p in prof.items():
        r.metric(f"classes_{f.split()[0]}", f"{f}: Klassen gesamt / ≥ {MIN_CLASS}", f"{p['klassen']} / {p[f'klassen_≥{MIN_CLASS}']}")

    it = top_chart(r, "issuetype", "Issue-Typ", df["issuetype"], caption="Kandidat Zielvariable P1 (Klassifikation).")
    pr = pd.crosstab(df["issuetype"], df["priority"].fillna("(keine)"))
    pr = pr.loc[it.index[:6]]
    order = [c for c in ["Highest", "High", "Medium", "Low", "Lowest", "(keine)"] if c in pr.columns] + \
            [c for c in pr.columns if c not in ["Highest", "High", "Medium", "Low", "Lowest", "(keine)"]]
    r.chart("prio_by_type", "Priorität je Issue-Typ", "stackedh", pr.index.tolist(),
            [{"name": c, "y": pr[c].tolist()} for c in order],
            caption="Kandidat Zielvariable P2. Suggestions haben keine Priorität.", xlabel="Issues")
    bugs = df[df["issuetype"] == "Bug"]
    bp = profile(bugs["priority"])
    r.metric("bug_prio_filled", "Bugs mit Priorität", round(bp["gefüllt_%"], 1), "%")
    r.metric("bug_prio_top", f"Bugs: häufigste Priorität ({bp['größte_klasse']})", round(bp["anteil_größte_%"], 1), "%")

    top_chart(r, "family", "Produktfamilie (Server-, Cloud- und Plattformprojekte zusammengefasst)", df["family"], n=15,
              caption="Kandidat Zielvariable P3 (Grob-Routing).")
    top_chart(r, "project", "Projekt", df["project"], n=25, caption="Server- und Cloud-Projekte getrennt.")
    top_chart(r, "resolution", "Lösung (resolution)", df["resolution"], n=15,
              caption="Entsteht erst bei Abschluss → keine Eingabe, aber Hinweis auf Aufwand (Duplicate, Won't Fix …).")
    top_chart(r, "status", "Status", df["status"], n=15)
    comp = top_chart(r, "components", "Komponenten (alle Projekte, Top 30)", df["components"], n=30, multi=True,
                     caption="Kandidat Zielvariable P3 (Fein-Routing). Komponentennamen sind je Projekt verschieden.")
    top_chart(r, "labels", "Labels (Top 25)", df["labels"], n=25, multi=True)

    # Komponenten je Produktfamilie: Wie viele Klassen ≥ 500 hat jede Familie?
    ex = df[df["components"].map(len) > 0][["family", "components"]].explode("components")
    per = ex.groupby(["family", "components"]).size()
    fam = per.groupby(level=0).agg(komponenten="size", **{f"komponenten_≥{MIN_CLASS}": lambda s: (s >= MIN_CLASS).sum()})
    fam["issues_mit_komponente"] = df[df["components"].map(len) > 0].groupby("family").size().reindex(fam.index)
    fam["anteil_issues_mit_komponente_%"] = (fam["issues_mit_komponente"] / df.groupby("family").size().reindex(fam.index) * 100).round(1)
    fam = fam.sort_values("issues_mit_komponente", ascending=False)
    r.table("comp_family", "Komponenten je Produktfamilie", fam.head(20),
            caption=f"Fein-Routing ist pro Produktfamilie ein eigenes Problem. Spalte {MIN_CLASS}: Klassen mit genügend Beispielen.")

    p = prof
    r.befund(f"Issue-Typ: {p['issuetype']['klassen']} Klassen, aber nur {p['issuetype'][f'klassen_≥{MIN_CLASS}']} mit ≥ {MIN_CLASS} Issues; "
             f"die größte Klasse ({p['issuetype']['größte_klasse']}) hat {p['issuetype']['anteil_größte_%']:.0f} %.", ["P1"])
    r.befund(f"Priorität ist bei {p['priority']['gefüllt_%']:.0f} % der Issues gesetzt. Bei Bugs sind es {bp['gefüllt_%']:.0f} %, "
             f"davon {bp['anteil_größte_%']:.0f} % „{bp['größte_klasse']}“. Suggestions haben strukturell keine Priorität.", ["P2"])
    r.befund(f"Produktfamilie: {p['family (Produktfamilie)']['klassen']} Familien, {p['family (Produktfamilie)'][f'klassen_≥{MIN_CLASS}']} mit ≥ {MIN_CLASS} Issues "
             f"(decken {p['family (Produktfamilie)'][f'abdeckung_klassen_≥{MIN_CLASS}_%']:.1f} % ab).", ["P3"])
    r.befund(f"Komponenten sind bei {p['components']['gefüllt_%']:.0f} % der Issues gesetzt, {p['components']['mehrfachwerte_%']:.0f} % davon mit mehreren Komponenten "
             f"(Multi-Label). {p['components']['klassen']:,} verschiedene Komponenten, {p['components'][f'klassen_≥{MIN_CLASS}']} mit ≥ {MIN_CLASS} Issues.", ["P3"])
    lab = df["labels"].explode().value_counts()
    r.befund(f"Labels sind bei {p['labels']['gefüllt_%']:.0f} % der Issues gesetzt, aber sehr zersplittert ({p['labels']['klassen']:,} Werte). "
             "Die häufigsten Labels sind Prozess-Markierungen: " + ", ".join(f"{k} ({v:,})" for k, v in lab.head(5).items())
             + ". Sie entstehen nachträglich (Leakage) und taugen nicht als Zielvariable.", ["P1", "P5"], "Bewertung")
    return r.save()
