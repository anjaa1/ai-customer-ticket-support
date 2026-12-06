"""Notebook 07 – Kommentare und Interaktion (CRISP-DM: Explore Data)."""
from __future__ import annotations

import pandas as pd

from .loaders import MAIN_TYPES, comments, issues
from .results import Result


def run() -> Result:
    r = Result("07_comments", "Kommentare und Interaktion", "Explore Data", ["P4", "P5", "P6"],
               "Wie viel Interaktion braucht ein Ticket, und wie oft fehlen Informationen?")
    df = issues()
    n = len(df)
    cm = comments(with_body=True).merge(df[["key", "reporter", "assignee", "issuetype", "created"]].rename(
        columns={"key": "issue_key", "created": "issue_created"}), on="issue_key", how="left")
    per = cm.groupby("issue_key").size().reindex(df["key"]).fillna(0)
    r.metric("n_comments", "Kommentare gesamt", len(cm))
    r.metric("with_comment", "Issues mit mindestens einem Kommentar", round((per > 0).mean() * 100, 1), "%")
    r.metric("median_comments", "Median Kommentare je Issue (mit Kommentar)", float(per[per > 0].median()))
    r.metric("p90_comments", "90. Perzentil Kommentare je Issue", float(per.quantile(.9)))
    r.metric("export_vs_field", "Abweichung Kommentarzahl Tabelle vs. Feld n_comments",
             int((per.values != df["n_comments"].fillna(0).values).sum()), "Issues", "Prüfung des Exports")

    bins = [0, 1, 2, 3, 5, 10, 20, 50, 1e9]
    lab = ["0", "1", "2", "3–4", "5–9", "10–19", "20–49", "≥ 50"]
    types = list(MAIN_TYPES)
    cut = pd.cut(per.values, bins=bins, labels=lab, right=False)
    s = pd.Series(cut, index=df.index)
    r.chart("dist", "Kommentare je Issue nach Typ", "bar", lab,
            [{"name": t, "y": (s[df["issuetype"] == t].value_counts(normalize=True).reindex(lab).fillna(0) * 100).round(1).tolist()}
             for t in types], ylabel="Anteil Issues in %")

    # Beteiligte Personen
    part = cm.groupby("issue_key")["author"].nunique()
    r.metric("participants", "Median verschiedene Kommentierende je Issue (mit Kommentar)", float(part.median()))
    cm["by_reporter"] = cm["author"] == cm["reporter"]
    r.metric("share_reporter", "Kommentare vom Reporter selbst", round(cm["by_reporter"].mean() * 100, 1), "%")

    # Rückfragen: Kommentar einer anderen Person mit Fragezeichen, danach Antwort des Reporters
    cm = cm.sort_values(["issue_key", "created"])
    q = (~cm["by_reporter"]) & cm["body"].fillna("").str.contains(r"\?\s*$|\?\s*\n|could you|can you|please (?:provide|attach|share)", case=False, regex=True)
    cm["question"] = q
    first_q = cm[q].groupby("issue_key")["created"].min()
    rep_after = cm[cm["by_reporter"]].merge(first_q.rename("q_at"), left_on="issue_key", right_index=True)
    answered = rep_after[rep_after["created"] > rep_after["q_at"]]["issue_key"].unique()
    r.metric("questions", "Issues mit Rückfrage an den Reporter (Heuristik)", round(first_q.size / n * 100, 1), "%")
    r.metric("answered", "davon mit späterer Antwort des Reporters", round(len(answered) / max(1, first_q.size) * 100, 1), "%")
    qt = pd.Series(df["key"].isin(first_q.index).values, index=df.index)
    r.chart("questions_type", "Issues mit Rückfrage je Typ", "bar", list(types),
            [{"name": "Anteil (%)", "y": [round(qt[df["issuetype"] == t].mean() * 100, 1) for t in types]}],
            caption="Rückfrage = Kommentar einer anderen Person mit Frage oder Bitte um Informationen.", ylabel="Anteil in %")

    # Zeitabstände
    cm["gap_h"] = cm.groupby("issue_key")["created"].diff().dt.total_seconds() / 3600
    r.metric("gap_median", "Median Abstand zwischen Kommentaren", round(cm["gap_h"].median(), 1), "h")
    first = cm.groupby("issue_key").first()
    fh = (first["created"] - first["issue_created"]).dt.total_seconds() / 3600
    r.metric("first_comment", "Median Zeit bis zum ersten Kommentar", round(fh.median(), 1), "h")

    # Kommentare je Jahr (Aktivität)
    yr = cm["created"].dt.year.value_counts().sort_index()
    yr = yr[yr.index >= 2005]
    r.chart("year", "Kommentare je Jahr", "bar", yr.index.astype(str).tolist(), [{"name": "Kommentare", "y": yr.tolist()}],
            ylabel="Kommentare")

    # Kommentare und Lösung
    res = df.assign(c=per.values).groupby("resolution")["c"].agg(["size", "mean", "median"]).sort_values("size", ascending=False).head(10).round(1)
    r.table("by_res", "Kommentare je Lösung", res.rename(columns={"size": "issues", "mean": "mittel", "median": "median"}))

    r.befund(f"{(per > 0).mean():.0%} der Issues haben Kommentare (Median {per[per > 0].median():.0f}). "
             f"Bei {first_q.size / n:.1%} der Issues fragt jemand beim Reporter nach; "
             f"{len(answered) / max(1, first_q.size):.0%} davon beantwortet der Reporter. Unvollständige Tickets sind ein messbarer Aufwandstreiber.",
             ["P4"])
    r.befund("Kommentare entstehen nach der Erstellung. Als Eingabe für Klassifikation und Routing sind sie Leakage; "
             "als Messgröße für Aufwand und Interaktion sind sie nutzbar.", ["P4", "P5"], "Bewertung")
    r.befund(f"{cm['by_reporter'].mean():.0%} der Kommentare stammen vom Reporter. Viele Kommentare in Suggestions sind "
             "Kundenstimmen („+1“), keine Bearbeitung. Die Kommentaranzahl ist daher kein reines Aufwandsmaß.", ["P4", "P7"], "Bewertung")
    return r.save()
