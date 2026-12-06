"""Notebook 08 – Issue-Links und Duplikate (CRISP-DM: Explore Data)."""
from __future__ import annotations

import pandas as pd

from .loaders import MAIN_TYPES, issues, links, metadata
from .results import Result


def components_sizes(edges: pd.DataFrame) -> pd.Series:
    """Größen der verbundenen Komponenten (Union-Find)."""
    parent: dict = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in zip(edges["issue_key"], edges["linked_key"]):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    roots = pd.Series({k: find(k) for k in parent})
    return roots.value_counts()


def run() -> Result:
    r = Result("08_links", "Issue-Links und Duplikate", "Explore Data", ["P1", "P4", "P7"],
               "Wie sind Tickets verknüpft, und wie groß ist der Anteil an Duplikaten?")
    df = issues()
    n = len(df)
    ln = links()
    mapping = metadata("jira_issue_linktype_mapping").get("link types", {})
    ln["kategorie"] = ln["type_name"].map(lambda t: mapping.get(t, t))
    r.metric("n_links", "Link-Einträge (aus Sicht beider Issues)", len(ln))
    r.metric("with_link", "Issues mit mindestens einem Link", round(ln["issue_key"].nunique() / n * 100, 1), "%")
    r.metric("external", "Links auf Issues außerhalb der Collection",
             round((~ln["linked_key"].isin(df["key"])).mean() * 100, 1), "%")

    tc = ln.groupby("kategorie")["link_id"].nunique().sort_values(ascending=False)
    r.chart("types", "Link-Typen (eindeutige Links, Kategorie laut Datensatz-Mapping)", "barh", tc.index[:15].tolist(),
            [{"name": "Links", "y": tc.head(15).tolist()}], xlabel="Links")

    # Duplikate
    dup_res = df["resolution"].eq("Duplicate")
    dup_link = df["key"].isin(ln.loc[ln["kategorie"].eq("Duplicate"), "issue_key"])
    r.metric("dup_res", "Issues mit Lösung „Duplicate“", round(dup_res.mean() * 100, 1), "%")
    r.metric("dup_link", "Issues mit Duplikat-Link", round(dup_link.mean() * 100, 1), "%")
    r.metric("dup_res_with_link", "„Duplicate“-Lösungen mit Duplikat-Link", round((dup_res & dup_link).sum() / max(1, dup_res.sum()) * 100, 1), "%",
             "Anteil, bei dem das Original verlinkt ist")
    types = list(MAIN_TYPES)
    r.chart("dup_type", "Anteil „Duplicate“ je Typ", "bar", list(types),
            [{"name": "Lösung Duplicate (%)", "y": [round(dup_res[df["issuetype"] == t].mean() * 100, 1) for t in types]}],
            ylabel="Anteil in %")
    year = df["created"].dt.year
    dy = dup_res.groupby(year).mean() * 100
    dy = dy[dy.index >= 2005]
    r.chart("dup_year", "Anteil „Duplicate“ je Erstelljahr", "line", dy.index.astype(str).tolist(),
            [{"name": "Duplicate (%)", "y": dy.round(1).tolist()}], ylabel="Anteil in %")

    # Klone (Server/Cloud-Aufteilung)
    clone = ln["kategorie"].eq("Clone")
    r.metric("clone_issues", "Issues mit Klon-Link", round(ln.loc[clone, "issue_key"].nunique() / n * 100, 1), "%")

    # Netzwerk
    deg = ln.groupby("issue_key").size()
    r.metric("deg_median", "Median Links je verlinktem Issue", float(deg.median()))
    r.metric("deg_max", "Maximum Links eines Issues", int(deg.max()))
    sizes = components_sizes(ln[ln["linked_key"].notna()])
    bins = [2, 3, 5, 10, 50, 1e9]
    lab = ["2", "3–4", "5–9", "10–49", "≥ 50"]
    sc = pd.cut(sizes, bins=bins, labels=lab, right=False).value_counts().reindex(lab)
    r.chart("cc", "Größe verbundener Ticket-Gruppen", "bar", lab, [{"name": "Gruppen", "y": sc.tolist()}],
            xlabel="Issues pro Gruppe", ylabel="Gruppen")
    r.metric("cc_max", "Größte verbundene Gruppe", int(sizes.max()), "Issues")

    r.befund(f"{dup_res.mean():.1%} der Issues sind als „Duplicate“ geschlossen; bei {(dup_res & dup_link).sum() / max(1, dup_res.sum()):.0%} "
             "davon ist das Original verlinkt. Damit gibt es gelabelte Paare für eine Duplikaterkennung.", ["P1", "P4"])
    clone_share = ln.loc[clone, "issue_key"].nunique() / n
    r.befund(f"{ln['issue_key'].nunique() / n:.0%} der Issues sind verlinkt; die häufigste Kategorie ist „{tc.index[0]}“. "
             f"Nur {clone_share:.1%} der Issues haben einen Klon-Link. Die Server/Cloud-Zwillinge aus Notebook 02 sind also überwiegend "
             "nicht verlinkt und nur über die gemeinsame Ticketnummer erkennbar.", ["P7", "P1"])
    r.befund("Duplikate gehören vor einer Modellierung in denselben Split wie ihr Original, sonst lernt ein Modell Texte auswendig.",
             ["P1", "P3"], "Bewertung")
    return r.save()
