"""Notebook 02 – Datenqualität (CRISP-DM: Verify Data Quality)."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from .config import SNAPSHOT
from .loaders import issues, twin_prefix
from .results import Result

HIDDEN_EMPTY = {"", "n/a", "na", "-", "--", "none", "null", "tbd", "todo", ".", "?"}


def twin_groups(df: pd.DataFrame) -> pd.DataFrame:
    """Server/Cloud-Zwillinge: JRA/CONF/JSW/JSD-Projekte mit gleicher Ticketnummer (z. B. CONFSERVER-208 ↔ CONFCLOUD-208)."""
    num = df["key"].str.extract(r"-(\d+)$")[0]
    g = df.assign(num=num, group_id=twin_prefix(df["project"]) + "-" + num)
    size = g.groupby("group_id")["key"].transform("size")
    return g.assign(group_size=size)


def run() -> Result:
    r = Result("02_quality", "Datenqualität", "Verify Data Quality", ["P1", "P2", "P3", "P4", "P5", "P6", "P7"],
               "Sind die Daten vollständig, konsistent und plausibel? Was muss vor der Modellierung bereinigt werden?")
    df = issues(dedupe=False)
    n = len(df)
    snap = pd.Timestamp(SNAPSHOT, tz="UTC")

    r.metric("n", "Issues", n)
    dup = df["key"].duplicated()
    r.metric("dup_key", "Doppelte Schlüssel (key)", int(dup.sum()), "Issues", "identische Kopien; nur _id von MongoDB verschieden")
    r.metric("dup_id", "Doppelte IDs", int(df["id"].duplicated().sum()))

    # Fehlende Werte und versteckte Leerwerte
    rows = []
    for c in ["summary", "description", "environment", "issuetype", "priority", "status", "resolution", "reporter",
              "assignee", "created", "resolutiondate"]:
        s = df[c]
        miss = s.isna().mean()
        hidden = s.dropna().astype(str).str.strip().str.lower().isin(HIDDEN_EMPTY).mean() * s.notna().mean() if s.dtype == object else 0
        rows.append({"feld": c, "fehlend_%": miss * 100, "versteckt_leer_%": hidden * 100})
    for c in ["components", "labels", "versions", "fix_versions"]:
        rows.append({"feld": c, "fehlend_%": (df[c].map(len) == 0).mean() * 100, "versteckt_leer_%": 0.0})
    miss = pd.DataFrame(rows).round(2)
    r.table("missing", "Fehlende und versteckt leere Werte", miss,
            caption="„Versteckt leer“ = Werte wie „N/A“, „-“, „TBD“ oder nur Leerzeichen.")
    r.chart("missing", "Fehlende Werte je Feld", "stackedh", miss["feld"],
            [{"name": "fehlend (%)", "y": miss["fehlend_%"].tolist()},
             {"name": "versteckt leer (%)", "y": miss["versteckt_leer_%"].tolist()}],
            xlabel="Anteil Issues in %")

    # Zeitstempel
    bad_created = df["created"].isna().mean()
    res_before = (df["resolutiondate"] < df["created"]).sum()
    upd_before = (df["updated"] < df["created"]).sum()
    future = (df["created"] > snap + pd.Timedelta(days=60)).sum()
    r.metric("ts_unparsed", "Nicht lesbare Erstellzeitpunkte", round(bad_created * 100, 3), "%")
    r.metric("res_before_created", "resolutiondate vor created", int(res_before), "Issues")
    r.metric("upd_before_created", "updated vor created", int(upd_before), "Issues")
    r.metric("created_min", "Erstes Issue", df["created"].min().date().isoformat(), "", "CLOUD-777 von 1982 ist ein Scherz-Issue")
    early = int((df["created"] < pd.Timestamp("2002-01-01", tz="UTC")).sum())
    r.metric("created_before_2002", "Issues vor 2002 (vor Start des Trackers)", early)
    r.metric("created_max", "Letztes Issue", df["created"].max().date().isoformat())
    r.metric("created_after_snapshot", "Issues nach dem Download-Zeitraum (+60 Tage)", int(future))
    year = df["created"].dt.year.value_counts().sort_index()
    r.chart("years", "Issues je Erstelljahr", "bar", year.index.astype(str), [{"name": "Issues", "y": year.tolist()}],
            caption="Frühe Jahre mit sehr wenigen Issues deuten auf Test- oder migrierte Issues hin.", ylabel="Issues")

    # Konsistenz Status ↔ Lösung
    done = df["status_category"].eq("Done")
    has_res = df["resolution"].notna()
    r.metric("done_no_res", "Status „Done“, aber keine Lösung", round((done & ~has_res).mean() * 100, 2), "%")
    r.metric("res_not_done", "Lösung gesetzt, Status nicht „Done“", round((~done & has_res).mean() * 100, 2), "%")
    r.metric("res_no_date", "Lösung ohne resolutiondate", int((has_res & df["resolutiondate"].isna()).sum()))
    ct = pd.crosstab(df["status_category"].fillna("—"), has_res.map({True: "Lösung gesetzt", False: "keine Lösung"}))
    r.table("status_res", "Statuskategorie × Lösung", ct)

    # Änderungshistorie vollständig?
    trunc = (df["changelog_total"] > df["changelog_len"])
    r.metric("changelog_trunc", "Issues mit gekürzter Änderungshistorie (total > geliefert)", int(trunc.sum()), "Issues",
             f"{trunc.mean():.2%} der Issues")
    r.metric("changelog_trunc_lost", "Fehlende Historien-Einträge durch Kürzung",
             int((df["changelog_total"] - df["changelog_len"]).clip(lower=0).sum()))

    # Test-Issues (Heuristik)
    test = df["summary"].fillna("").str.strip().str.lower().str.fullmatch(r"(test|testing|test issue|ignore|asdf|dummy)\W*\d*")
    r.metric("test_issues", "Vermutliche Test-Issues (Titel nur „test“, „asdf“ …)", int(test.sum()))

    # Zwillinge (Server/Cloud)
    g = twin_groups(df)
    twins = g[g["group_size"] > 1]
    r.metric("twin_share", "Issues in Server/Cloud-Zwillingsgruppen", round(len(twins) / n * 100, 1), "%",
             "JRA/CONF/JSW/JSD: Server- und Cloud-Projekt mit gleicher Ticketnummer")
    r.metric("twin_groups", "Zwillingsgruppen", twins["group_id"].nunique())
    tw = twins.sort_values("created").groupby("group_id")
    same_summary = tw["summary"].nunique().eq(1).mean()
    def diverge(col):
        return tw[col].agg(lambda s: len({tuple(sorted(x)) if isinstance(x, (list, np.ndarray)) else x for x in s}) > 1).mean()
    r.metric("twin_same_summary", "Zwillingsgruppen mit identischem Titel", round(same_summary * 100, 1), "%")
    div = {c: diverge(c) * 100 for c in ["issuetype", "priority", "components", "resolution", "status"]}
    r.chart("twin_div", "Zwillinge: Anteil Gruppen mit abweichendem Label", "bar", list(div),
            [{"name": "abweichend (%)", "y": [round(v, 1) for v in div.values()]}],
            caption="Gleicher Text, anderes Label = gemessenes Label-Rauschen bzw. getrennte Weiterentwicklung.",
            ylabel="Anteil Zwillingsgruppen in %")
    panel = df["description"].fillna("").str.contains(r"This (?:suggestion|bug|issue) is for \*?(?:Confluence|Jira|Bitbucket|Bamboo|Crowd|Fisheye|Crucible|[A-Za-z ]+)? ?(?:Cloud|Server|Data Center)", regex=True)
    r.metric("panel_share", "Beschreibungen mit Cloud/Server-Hinweis-Panel", round(panel.mean() * 100, 1), "%",
             "nennt die Plattform wörtlich → Leakage für Routing")

    # Exakte Textduplikate außerhalb der Zwillinge
    h = (df["summary"].fillna("") + "\x00" + df["description"].fillna("")).map(lambda t: hashlib.md5(t.encode()).hexdigest())
    g = g.assign(h=h)
    dup_text = g[g.duplicated("h", keep=False)]
    non_twin = dup_text.groupby("h")["group_id"].nunique().gt(1)
    r.metric("dup_text_non_twin", "Issues mit identischem Text in verschiedenen Gruppen (keine Zwillinge)",
             int(dup_text[dup_text["h"].isin(non_twin[non_twin].index)].shape[0]))

    # Anonymisierung
    r.metric("reporters", "Verschiedene Reporter (UUID)", df["reporter"].nunique())
    r.metric("assignees", "Verschiedene Assignees (UUID)", df["assignee"].nunique())
    r.metric("reporter_missing", "Issues ohne Reporter", round(df["reporter"].isna().mean() * 100, 2), "%")
    rep = df["reporter"].value_counts()
    r.metric("reporter_top1pct", "Anteil Issues der aktivsten 1 % der Reporter",
             round(rep.head(max(1, len(rep) // 100)).sum() / rep.sum() * 100, 1), "%")

    r.befund(f"{int(dup.sum())} Issues liegen doppelt vor (identischer Inhalt, nur die MongoDB-_id unterscheidet sich). "
             "Sie müssen vor der Modellierung entfernt werden.", ["P1", "P2", "P3"])
    r.befund(f"Alle Zeitstempel sind lesbar; {res_before} Issues haben ein resolutiondate vor created, {early} Issue liegt vor 2002 "
             f"(Scherz-Issue). Der Datensatz reicht von 2002 bis {df['created'].max().date().isoformat()}.", ["P4", "P6"])
    r.befund(f"{len(twins) / n:.0%} der Issues gehören zu Server/Cloud-Zwillingsgruppen ({twins['group_id'].nunique():,} Gruppen); "
             f"{same_summary:.0%} davon haben denselben Titel. Die Komponente weicht in {div['components']:.0f} % der Gruppen ab, "
             f"die Priorität in {div['priority']:.0f} %. Zwillinge müssen im selben Split landen.", ["P1", "P2", "P3", "P7"])
    r.befund(f"{panel.mean():.0%} der Beschreibungen enthalten ein Hinweis-Panel, das Cloud oder Server wörtlich nennt. "
             "Das Panel muss vor einer Routing-Analyse entfernt werden.", ["P3", "P5"])
    r.befund(f"{trunc.mean():.2%} der Issues haben eine gekürzte Änderungshistorie (changelog.total > Anzahl gelieferter Einträge).",
             ["P1", "P2", "P3", "P4"], "Fakt")
    r.befund(f"Status und Lösung sind weitgehend konsistent: {(done & ~has_res).mean():.1%} „Done“ ohne Lösung, "
             f"{(~done & has_res).mean():.1%} Lösung ohne „Done“.", ["P1", "P4"])
    r.befund(f"Reporter sind konzentriert: Die aktivsten 1 % der Reporter erstellen {rep.head(max(1, len(rep) // 100)).sum() / rep.sum():.0%} der Issues.",
             ["P5", "P7"])
    return r.save()
