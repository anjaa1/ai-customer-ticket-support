"""Notebook 09 – Zusammenhänge zwischen Merkmalen und Kandidaten für Zielvariablen (CRISP-DM: Explore Data)."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal
from sklearn.metrics import mutual_info_score

from .config import PARQUET
from .loaders import MAIN_TYPES, field_names, issues, path
from .results import Result

NO_DEV = ["Duplicate", "Won't Fix", "Won't Do", "Timed out", "Answered", "Handled by Support", "Cannot Reproduce",
          "Not a bug", "Obsolete", "Incomplete", "Tracked Elsewhere", "Low Engagement"]


def cramers_v(x: pd.Series, y: pd.Series) -> float:
    """Bias-korrigiertes Cramér's V (Bergsma 2013)."""
    ct = pd.crosstab(x, y)
    if ct.shape[0] < 2 or ct.shape[1] < 2:
        return np.nan
    chi2 = chi2_contingency(ct, correction=False)[0]
    n = ct.values.sum()
    phi2 = chi2 / n
    r, k = ct.shape
    phi2c = max(0, phi2 - (k - 1) * (r - 1) / (n - 1))
    rc, kc = r - (r - 1) ** 2 / (n - 1), k - (k - 1) ** 2 / (n - 1)
    return float(np.sqrt(phi2c / max(1e-12, min(kc - 1, rc - 1))))


def nmi(x: pd.Series, y: pd.Series) -> float:
    """Mutual Information relativ zur Entropie der Zielvariable (Anteil erklärter Unsicherheit)."""
    p = y.value_counts(normalize=True)
    h = float(-(p * np.log(p)).sum())
    return mutual_info_score(y, x) / h if h > 0 else np.nan


def bin_q(s: pd.Series, labels) -> pd.Series:
    return pd.qcut(s.rank(method="first"), len(labels), labels=labels).astype(str)


def custom_col(name: str) -> str | None:
    for k, v in field_names().items():
        if v == name:
            return k
    return None


def run() -> Result:
    r = Result("09_associations", "Zusammenhänge Merkmale ↔ Zielvariablen", "Explore Data", ["P1", "P2", "P3", "P5"],
               "Welche Merkmale hängen mit welcher Zielvariable zusammen, und welche Merkmale sind Leakage?")
    df = issues().copy()
    init = pd.read_parquet(PARQUET / "issues_initial_state.parquet")
    df = df.join(init, on="key")

    # Zusätzliche Customfields: Symptom Severity, UIS
    extra = {}
    for nm in ["Symptom Severity", "UIS", "Support reference count", "User Impact Score"]:
        cid = custom_col(nm)
        if cid:
            extra[nm] = cid
    if extra:
        cf = pd.read_parquet(path("issues_fields"), columns=["key"] + list(extra.values())).set_index("key")
        cf.columns = list(extra.keys())
        cf = cf[~cf.index.duplicated()]
        df = df.join(cf, on="key")

    desc = df["description"].fillna("")
    F = pd.DataFrame(index=df.index)
    # Merkmale zum Erstellungszeitpunkt
    F["Produktfamilie"] = df["family"]
    F["Issue-Typ (Anfang)"] = df["issuetype_initial"].fillna("∅")
    F["Länge Titel (Quintil)"] = bin_q(df["summary"].fillna("").str.len(), list("12345"))
    F["Länge Beschreibung (Quintil)"] = bin_q(desc.str.len(), list("12345"))
    F["Code-Block"] = desc.str.contains(r"\{code|\{noformat")
    F["Stacktrace/Exception"] = desc.str.contains(r"Exception|Traceback|\bat [a-z]+\.[\w.$]+\(")
    F["environment gefüllt"] = df["environment"].notna()
    F["Version angegeben"] = df["versions"].map(len) > 0
    F["Erstelljahr"] = df["created"].dt.year.astype(str)
    F["Wochentag"] = df["created"].dt.dayofweek.astype(str)
    rep_n = df.groupby("reporter")["key"].transform("size")
    F["Reporter-Aktivität"] = pd.cut(rep_n.fillna(1), [0, 1, 5, 50, 1e9], labels=["1", "2–5", "6–50", "> 50"]).astype(str)
    # Merkmale, die erst später entstehen (Leakage für Vorhersage beim Eingang)
    L = pd.DataFrame(index=df.index)
    L["Lösung"] = df["resolution"].fillna("offen")
    L["Statuskategorie"] = df["status_category"].fillna("∅")
    L["Kommentare (Klasse)"] = pd.cut(df["n_comments"].fillna(0), [-1, 0, 2, 10, 1e9], labels=["0", "1–2", "3–10", "> 10"]).astype(str)
    L["Votes (Klasse)"] = pd.cut(df["votes"].fillna(0), [-1, 0, 5, 50, 1e9], labels=["0", "1–5", "6–50", "> 50"]).astype(str)
    L["Assignee gesetzt"] = df["assignee"].notna()
    L["Fix-Version gesetzt"] = df["fix_versions"].map(len) > 0
    L["Anhänge"] = df["n_attachments"].fillna(0) > 0

    # Zielvariablen (jeweils mit eigener Grundgesamtheit)
    types3 = list(MAIN_TYPES)
    fam_top = df["family"].value_counts().index[:10]
    top_fam = df["family"].value_counts().index[0]
    comp1 = df[(df["family"] == top_fam) & (df["components"].map(len) == 1)]
    comp_top = comp1["components"].str[0].value_counts().index[:20]
    T = {
        "Issue-Typ": (df["issuetype"].isin(types3), df["issuetype"]),
        "Bug-Priorität": ((df["issuetype"] == "Bug") & df["priority"].notna(), df["priority"]),
        "Produktfamilie (Top 10)": (df["family"].isin(fam_top), df["family"]),
        f"Komponente {top_fam} (Top 20)": (df.index.isin(comp1.index) & df["components"].str[0].isin(comp_top), df["components"].str[0]),
        "Ohne Entwicklungsarbeit gelöst": (df["resolution"].notna(), df["resolution"].isin(NO_DEV)),
    }
    if "Symptom Severity" in df:
        T["Bug: Symptom Severity"] = ((df["issuetype"] == "Bug") & df["Symptom Severity"].notna(), df["Symptom Severity"])

    rng = np.random.RandomState(0)
    rows = []
    for tname, (mask, y) in T.items():
        idx = df.index[mask]
        if len(idx) > 60_000:
            idx = rng.choice(idx, 60_000, replace=False)
        yy = y.loc[idx].astype(str)
        for kind, FF in [("Erstellung", F), ("nachträglich (Leakage)", L)]:
            for c in FF:
                if c == "Produktfamilie" and tname.startswith(("Produktfamilie", "Komponente")):
                    continue
                if c == "Issue-Typ (Anfang)" and tname == "Issue-Typ":
                    continue
                x = FF.loc[idx, c].astype(str)
                rows.append({"ziel": tname, "merkmal": c, "zeitpunkt": kind, "n": len(idx),
                             "cramers_v": cramers_v(x, yy), "nmi": nmi(x, yy)})
    A = pd.DataFrame(rows)
    A.to_csv(PARQUET.parent / "associations.csv", index=False)

    piv = A.pivot_table(index="merkmal", columns="ziel", values="cramers_v")
    order = list(F.columns) + list(L.columns)
    piv = piv.reindex([o for o in order if o in piv.index])
    r.chart("heat", "Cramér's V: Merkmal × Zielvariable", "heatmap", piv.columns.tolist(),
            [{"name": "Cramér's V", "y": piv.index.tolist(), "z": piv.round(3).where(piv.notna(), None).values.tolist()}],
            caption="0 = kein Zusammenhang, 1 = vollständig. Untere sieben Zeilen entstehen erst nach dem Eingang (Leakage).",
            height=620)
    best = A[A["zeitpunkt"] == "Erstellung"].sort_values("cramers_v", ascending=False).groupby("ziel").head(3)
    r.table("best", "Stärkste Merkmale zum Erstellungszeitpunkt je Zielvariable", best[["ziel", "merkmal", "cramers_v", "nmi", "n"]].round(3))
    leak = A[A["zeitpunkt"] != "Erstellung"].sort_values("cramers_v", ascending=False).head(10)
    r.table("leak", "Stärkste Leakage-Merkmale", leak[["ziel", "merkmal", "cramers_v", "nmi"]].round(3),
            caption="Diese Merkmale dürfen in einem Modell für den Ticketeingang nicht verwendet werden.")
    for t in T:
        v = A[(A["ziel"] == t) & (A["zeitpunkt"] == "Erstellung")]["cramers_v"].max()
        r.metric(f"maxv_{t}", f"Max. Cramér's V eines Strukturmerkmals: {t}", round(v, 3), "", "Schwellwert geeignet: ≥ 0,1")

    # Beschreibungslänge vs. Bug-Priorität
    b = df[(df["issuetype"] == "Bug") & df["priority"].notna()]
    groups = [b.loc[b["priority"] == p, "description"].fillna("").str.len().values
              for p in b["priority"].value_counts().index]
    H, p = kruskal(*groups)
    med = b.assign(l=b["description"].fillna("").str.len()).groupby("priority")["l"].median()
    r.metric("kw_H", "Kruskal-Wallis: Beschreibungslänge × Bug-Priorität (H)", round(H, 1), "", f"p = {p:.1e}")
    r.chart("len_prio", "Median Länge der Beschreibung je Bug-Priorität", "bar", med.index.tolist(),
            [{"name": "Median Zeichen", "y": med.round(0).tolist()}], ylabel="Zeichen")

    # Zusammenhang der Zielvariablen untereinander
    if "Symptom Severity" in df:
        bs = df[(df["issuetype"] == "Bug") & df["priority"].notna() & df["Symptom Severity"].notna()]
        ct = pd.crosstab(bs["Symptom Severity"], bs["priority"])
        r.chart("sev_prio", "Symptom Severity × Priorität (Bugs)", "heatmap", ct.columns.tolist(),
                [{"name": "Issues", "y": ct.index.tolist(), "z": ct.values.tolist()}], xlabel="Priorität", ylabel="Symptom Severity")
        r.metric("sev_fill", "Bugs mit Symptom Severity", round(df.loc[df["issuetype"] == "Bug", "Symptom Severity"].notna().mean() * 100, 1), "%")
        r.metric("sev_prio_v", "Cramér's V Symptom Severity × Priorität", round(cramers_v(bs["Symptom Severity"], bs["priority"]), 3))

    def top(t):
        s = best[best["ziel"] == t]
        return ", ".join(f"{a} (V = {b:.2f})" for a, b in zip(s["merkmal"], s["cramers_v"]))
    r.befund("Stärkste Strukturmerkmale zum Erstellungszeitpunkt: " + "; ".join(f"{t}: {top(t)}" for t in T) + ".", ["P5", "P1", "P2", "P3"])
    r.befund(f"Leakage-Merkmale wie {leak.iloc[0]['merkmal']} hängen stark mit der Zielvariable zusammen (V = {leak.iloc[0]['cramers_v']:.2f} "
             f"für {leak.iloc[0]['ziel']}). Sie sind für die Aufwands- und Prozessanalyse nutzbar, nicht als Modelleingabe.", ["P5", "P1"])
    r.befund("„Version angegeben“ (affected version) ist ein starkes Merkmal, wird aber bei rund 11 % der Issues erst nachträglich gesetzt "
             "(Notebook 06). Für Modelle muss der Wert zum Erstellungszeitpunkt aus der Historie rekonstruiert werden. Das Erstelljahr "
             "als stärkstes Merkmal der Bug-Priorität zeigt Drift im Prioritätsschema, kein inhaltliches Signal.", ["P5", "P2"], "Bewertung")
    r.befund("Strukturmerkmale allein erklären die Zielvariablen nur teilweise. Der Ticket-Text ist die Haupt-Informationsquelle "
             "(siehe Notebook 04, Textsignal).", ["P5"], "Bewertung")
    return r.save()
