"""Notebook 05 – Zeit und Volumen (CRISP-DM: Explore Data)."""
from __future__ import annotations

import pandas as pd

from .config import SNAPSHOT
from .loaders import MAIN_TYPES, changes, comments, issues
from .results import Result


def first_response(df: pd.DataFrame) -> pd.Series:
    """Zeit (h) bis zur ersten Reaktion einer anderen Person als dem Reporter (Kommentar oder Feldänderung)."""
    cm = comments()[["issue_key", "author", "created"]]
    ch = changes()[["issue_key", "author", "created"]]
    ev = pd.concat([cm, ch]).merge(df[["key", "reporter", "created"]].rename(columns={"key": "issue_key", "created": "c0"}),
                                   on="issue_key")
    ev = ev[(ev["author"].notna()) & (ev["author"] != ev["reporter"]) & (ev["created"] >= ev["c0"])]
    first = ev.groupby("issue_key")["created"].min()
    c0 = df.set_index("key")["created"]
    return ((first - c0.reindex(first.index)).dt.total_seconds() / 3600).reindex(c0.index)


def run() -> Result:
    r = Result("05_time", "Zeit und Volumen", "Explore Data", ["P4", "P6", "P1", "P2", "P3"],
               "Wie viele Tickets kommen wann herein, wie lange dauert die Bearbeitung, und ändern sich die Verteilungen über die Zeit?")
    df = issues()
    snap = pd.Timestamp(SNAPSHOT, tz="UTC")
    types = list(MAIN_TYPES)

    # Volumen
    m = df.set_index("created").groupby([pd.Grouper(freq="MS"), "issuetype"]).size().unstack(fill_value=0)
    m.index = m.index.tz_localize(None)
    m = m[m.index < "2022-01-01"]
    r.chart("monthly", "Neue Issues pro Monat", "line", [d.strftime("%Y-%m") for d in m.index],
            [{"name": t, "y": m[t].tolist()} for t in types] + [{"name": "gesamt", "y": m.sum(1).tolist()}],
            caption="Spitzen können Migrationen oder Massen-Klone sein (z. B. Server/Cloud-Aufteilung).", ylabel="Issues pro Monat")
    recent = m.loc["2019-01-01":"2021-12-01"].sum(1)
    r.metric("vol_month_1921", "Ø neue Issues pro Monat 2019–2021", round(recent.mean()), "Issues")
    r.metric("vol_month_min", "Minimum pro Monat 2019–2021", int(recent.min()), "Issues")
    r.metric("vol_month_max", "Maximum pro Monat 2019–2021", int(recent.max()), "Issues")
    months = (m.sum(1) >= 100)
    r.metric("months_100", "Monate mit ≥ 100 neuen Issues", int(months.sum()), "Monate")
    # längste zusammenhängende Strecke
    run_len = best = 0
    for v in months:
        run_len = run_len + 1 if v else 0
        best = max(best, run_len)
    r.metric("months_contig", "Längste zusammenhängende Strecke mit ≥ 100 Issues/Monat", best, "Monate")

    # Bearbeitungszeit
    days = (df["resolutiondate"] - df["created"]).dt.total_seconds() / 86400
    ok = days.notna() & (days >= 0)
    r.metric("open_share", "Offene Issues (ohne resolutiondate)", round(df["resolutiondate"].isna().mean() * 100, 1), "%")
    rows = []
    for t in types:
        d = days[ok & (df["issuetype"] == t)]
        rows.append({"typ": t, "gelöst": len(d), "offen_%": round(df.loc[df["issuetype"] == t, "resolutiondate"].isna().mean() * 100, 1),
                     "median_tage": round(d.median(), 1), "p25_tage": round(d.quantile(.25), 1),
                     "p75_tage": round(d.quantile(.75), 1), "p90_tage": round(d.quantile(.9), 1)})
    r.table("ttr", "Bearbeitungszeit bis zur Lösung (Tage) je Typ", pd.DataFrame(rows),
            caption="Nur gelöste Issues. Offene Issues sind zensiert: Ihre Bearbeitungszeit ist unbekannt.")
    bins = [0, 1 / 24, 1, 7, 30, 90, 365, 3 * 365, 100 * 365]
    lab = ["< 1 h", "1 h–1 T", "1–7 T", "7–30 T", "1–3 M", "3–12 M", "1–3 J", "> 3 J"]
    cut = pd.cut(days[ok], bins=bins, labels=lab, right=False)
    r.chart("ttr_dist", "Verteilung der Bearbeitungszeit (gelöste Issues)", "bar", lab,
            [{"name": t, "y": (cut[df.loc[ok, "issuetype"] == t].value_counts(normalize=True).reindex(lab).fillna(0) * 100).round(1).tolist()}
             for t in types], ylabel="Anteil in %")
    # Nach Lösung
    rr = df[ok].assign(days=days[ok]).groupby("resolution")["days"].agg(["size", "median"]).sort_values("size", ascending=False).head(12).round(1)
    r.table("ttr_res", "Bearbeitungszeit (Median, Tage) je Lösung", rr.rename(columns={"size": "issues", "median": "median_tage"}))

    # Erste Reaktion
    fr = first_response(df)
    has = fr.notna()
    r.metric("first_resp_share", "Issues mit Reaktion einer anderen Person", round(has.mean() * 100, 1), "%")
    for t in types:
        v = fr[(df.set_index("key")["issuetype"] == t).reindex(fr.index).fillna(False)]
        r.metric(f"first_resp_{t}", f"Median Stunden bis zur ersten Reaktion ({t})", round(v.median(), 1), "h")

    # Drift
    y = df[df["created"] < snap].assign(year=df["created"].dt.year)
    y = y[y["year"] >= 2005]
    tshare = pd.crosstab(y["year"], y["issuetype"], normalize="index")[types] * 100
    r.chart("drift_type", "Anteil der Issue-Typen je Jahr", "stacked", tshare.index.astype(str).tolist(),
            [{"name": t, "y": tshare[t].round(1).tolist()} for t in types], ylabel="Anteil in %",
            caption="Verschiebt sich die Verteilung, muss die Aufteilung in Trainings- und Testdaten zeitbasiert sein.")
    bug = y[(y["issuetype"] == "Bug") & y["priority"].notna()]
    order = [p for p in ["Highest", "High", "Medium", "Low", "Lowest"] if p in bug["priority"].unique()]
    pshare = pd.crosstab(bug["year"], bug["priority"], normalize="index")[order] * 100
    r.chart("drift_prio", "Bug-Priorität je Jahr", "stacked", pshare.index.astype(str).tolist(),
            [{"name": p, "y": pshare[p].round(1).tolist()} for p in order], ylabel="Anteil in %",
            caption="Wechsel im Prioritätsschema erkennt man an Sprüngen zwischen Jahren.")
    fams = y["family"].value_counts().index[:7]
    fshare = pd.crosstab(y["year"], y["family"].where(y["family"].isin(fams), "Übrige"), normalize="index") * 100
    r.chart("drift_family", "Produktfamilien je Jahr", "stacked", fshare.index.astype(str).tolist(),
            [{"name": f, "y": fshare[f].round(1).tolist()} for f in list(fams) + ["Übrige"] if f in fshare], ylabel="Anteil in %")

    # Wochentag / Stunde (UTC)
    wd = df["created"].dt.dayofweek.value_counts(normalize=True).sort_index() * 100
    r.chart("weekday", "Neue Issues je Wochentag (UTC)", "bar", ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"],
            [{"name": "Anteil (%)", "y": wd.round(1).tolist()}], ylabel="Anteil in %")

    med = {row["typ"]: row["median_tage"] for row in rows}
    r.befund(f"Volumen 2019–2021: Ø {recent.mean():,.0f} neue Issues pro Monat (Min. {recent.min():,}, Max. {recent.max():,}). "
             f"{best} zusammenhängende Monate mit ≥ 100 Issues.", ["P6"])
    r.befund("Bearbeitungszeit (Median, gelöste Issues): " + ", ".join(f"{k} {v} Tage" for k, v in med.items())
             + f". {df['resolutiondate'].isna().mean():.0%} der Issues sind offen; ihre Dauer ist zensiert.", ["P4", "P6"])
    r.befund("Die Typ- und Prioritätsverteilungen verschieben sich über die Jahre (siehe Diagramme). "
             "Eine zeitbasierte Aufteilung in Trainings- und Testdaten ist erforderlich.", ["P1", "P2", "P3"], "Bewertung")
    r.befund("Bearbeitungszeiten in einem öffentlichen Bug-Tracker messen Produktentscheidungen (z. B. Suggestions über Jahre offen), "
             "nicht die Bearbeitungsdauer eines Support-Tickets. Für Wirtschaftlichkeitsrechnungen sind sie nur als Näherung brauchbar.",
             ["P6", "P7"], "Bewertung")
    return r.save()
