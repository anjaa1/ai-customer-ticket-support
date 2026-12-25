"""Schritt 1: baut je Aufgabe einen Datensatz mit festem Split (Regeln: spike/DATEN.md).

Aufruf:   python -m triage.s01_daten [--task R1]
Ergebnis: work/tasks/<Aufgabe>.parquet, work/tasks/datenblatt.json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from . import config as C

FAMILY = {
    "JRASERVER": "Jira", "JRACLOUD": "Jira", "CONFSERVER": "Confluence", "CONFCLOUD": "Confluence",
    "BCLOUD": "Bitbucket", "BSERV": "Bitbucket", "JSWSERVER": "Jira Software", "JSWCLOUD": "Jira Software",
    "JSDSERVER": "Jira Service Management", "JSDCLOUD": "Jira Service Management",
    "SRCTREEWIN": "Sourcetree", "SRCTREE": "Sourcetree", "BAM": "Bamboo", "CRUC": "Crucible", "FE": "FishEye",
    "CWD": "Crowd", "CLOUD": "Atlassian Cloud", "JPOSERVER": "Advanced Roadmaps", "CLOV": "Clover",
    "JWMCLOUD": "Jira Work Management", "JIRAAUTOSERVER": "Automation for Jira",
    "JRA": "Jira", "JRADEV": "Jira", "CONF": "Confluence", "CONFDEV": "Confluence", "CONFSRVDEV": "Confluence",
    "GHS": "Jira Software", "JSW": "Jira Software", "JSD": "Jira Service Management", "BSERVDEV": "Bitbucket",
    "JPOCLOUD": "Advanced Roadmaps", "JPO": "Advanced Roadmaps",
}
TYPEMAP = {"Bug": "Bug", "Suggestion": "Suggestion", "Improvement": "Suggestion", "New Feature": "Suggestion", "Story": "Suggestion"}
PRIO = ["Highest", "High", "Medium", "Low"]
# Stichprobe des Spikes je Aufgabe (Keys für cal und test), damit Ergebnisse nach einem Neuaufbau vergleichbar bleiben
PINNED = json.loads((Path(__file__).with_name("stichprobe.json")).read_text(encoding="utf-8"))
SEV = ["Severity 1 - Critical", "Severity 2 - Major", "Severity 3 - Minor"]
TEMPLATE = re.compile(r"steps to reproduce|expected result|actual result", re.I)
QUESTION = re.compile(r"\?\s*$|\?\s*\n|could you|can you|please (?:provide|attach|share)", re.I)
TASKS = ["E1", "E1b", "E2", "E3", "R1", "R2", "R3", "D1", "D2", "D3"]
# E1b (Folgeversuch V15): Ist ein als Bug gemeldetes Ticket wirklich ein Produktfehler? Label aus der Lösung.
BUG_JA = {"Fixed", "Won't Fix"}
BUG_NEIN = {"Not a bug", "Invalid", "Support Request", "Answered", "Handled by Support"}


def log(*a):
    print("[data]", *a, flush=True)


def ts(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, utc=True, errors="coerce", format="ISO8601")


def py_str(s: pd.Series) -> pd.Series:
    """Text als Python-Strings (object), damit Regex mit Pythons re läuft wie im Spike.

    Ab pandas 3 sind Texte pyarrow-Strings; deren Regex-Engine (RE2) behandelt z. B. `\\s*$` anders
    (E2: 2.377 Kommentare weniger als Frage erkannt) und verschiebt Labels und Merkmale.
    """
    return s.fillna("").astype(str).astype(object)


def clean(s: pd.Series, n: int) -> pd.Series:
    s = py_str(s)
    s = s.str.replace(r"\{(code|noformat)[^}]*\}.*?\{\1\}", " [code] ", regex=True, flags=re.S)
    s = s.str.replace(r"\{panel[^}]*\}|\{panel\}", " ", regex=True)
    s = s.str.replace(r"https?://\S+", " [url] ", regex=True)
    s = s.str.replace(r"[ \t]+", " ", regex=True).str.strip()
    return s.str.slice(0, n)


def first_value(field: str) -> pd.Series:
    q = f"""select issue_key, arg_min(from_string, created) v from '{(C.PARQUET / 'changelog_items.parquet').as_posix()}'
            where field = '{field}' group by 1"""
    return duckdb.sql(q).df().set_index("issue_key")["v"]


def field_id(name: str) -> str:
    info = json.loads((C.METADATA / "jira_field_information.json").read_text(encoding="utf-8")).get("Jira", [])
    info = list(info.values()) if isinstance(info, dict) else info
    return next(f["id"] for f in info if isinstance(f, dict) and f.get("name") == name)


def base() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Alle Issues (für Duplikat-Kandidaten) und Issues ab 2015 im Anfangszustand."""
    cols = ["key", "project", "issuetype", "priority", "resolution", "created", "resolutiondate", "components",
            "reporter", "assignee", "summary", "description", "environment", "votes", "watches", "n_attachments"]
    allx = pd.read_parquet(C.PARQUET / "issues_core.parquet", columns=cols).drop_duplicates("key").reset_index(drop=True)
    allx["created"] = ts(allx["created"])
    allx["gid"] = (allx["project"].str.replace(r"^(JRA|CONF|JSW|JSD)(SERVER|CLOUD)$", r"\1", regex=True)
                   + "-" + allx["key"].str.extract(r"-(\d+)$")[0])
    df = allx[allx["created"] >= pd.Timestamp("2015-01-01", tz="UTC")].copy()
    init = pd.read_parquet(C.PARQUET / "issues_initial_state.parquet")
    init = init[~init.index.duplicated()]
    df = df.join(init, on="key")
    for f in ["summary", "description", "environment"]:
        fv = first_value(f)
        m = df["key"].isin(fv.index)
        df.loc[m, f] = df.loc[m, "key"].map(fv)
    df["family"] = df["project"].map(FAMILY).fillna(df["project"])
    sev_id = field_id("Symptom Severity")
    sev = pd.read_parquet(C.PARQUET / "issues_fields.parquet", columns=["key", sev_id]).drop_duplicates("key").set_index("key")[sev_id]
    df["severity"] = df["key"].map(sev.map(lambda v: v.get("value") if isinstance(v, dict) else v))
    df["title"] = clean(df["summary"], 300)
    df["desc"] = clean(df["description"], 2000)
    df["env"] = clean(df["environment"], 300)
    df["text"] = df["title"] + "\n\n" + df["desc"]
    raw = py_str(df["description"])
    df["f_desc_len"] = raw.str.len()
    df["f_title_len"] = py_str(df["summary"]).str.len()
    df["f_template"] = raw.str.contains(TEMPLATE).astype(int)
    df["f_code"] = raw.str.contains(r"\{code|\{noformat").astype(int)
    df["f_url"] = raw.str.contains(r"https?://").astype(int)
    df["f_stack"] = raw.str.contains(r"Exception|\tat [a-z]+\.|Traceback").astype(int)
    df["f_env"] = df["environment"].fillna("").str.len().gt(0).astype(int)
    df["f_lines"] = raw.str.count("\n")
    return allx, df


def assign_split(created: pd.Series, splits: dict) -> pd.Series:
    s = pd.Series(None, index=created.index, dtype=object)
    for name, (a, b) in splits.items():
        s[(created >= pd.Timestamp(a, tz="UTC")) & (created < pd.Timestamp(b, tz="UTC"))] = name
    return s


def twin_safe(d: pd.DataFrame) -> pd.DataFrame:
    order = {"train": 0, "cal": 1, "test": 2}
    d = d.dropna(subset=["split"])
    first = d.assign(o=d["split"].map(order)).groupby("gid")["o"].transform("min")
    d = d[d["split"].map(order) == first]
    return pd.concat([d[d.split == "train"], d[d.split != "train"].drop_duplicates("gid")]).reset_index(drop=True)


def finish(d: pd.DataFrame, y: str, splits=C.SPLITS, late=False) -> pd.DataFrame:
    d = d.assign(split=assign_split(d["created"], splits))
    if late:
        d = d[d["created"] < pd.Timestamp(C.LATE_END, tz="UTC")]
    d = twin_safe(d)
    d = d.rename(columns={y: "y"}) if y != "y" else d
    # Nach Key sortiert ziehen, damit die Stichprobe nicht von der Zeilenfolge des Exports abhängt
    rng = np.random.default_rng(C.SEED)
    d["sample"] = False
    for s in ["cal", "test"]:
        keys = np.sort(d.loc[d.split == s, "key"].to_numpy())
        d.loc[d["key"].isin(rng.choice(keys, min(C.SAMPLE_N, len(keys)), replace=False)), "sample"] = True
    keep = ["key", "gid", "created", "split", "sample", "project", "family", "title", "desc", "env", "text", "y"]
    keep += [c for c in d.columns if c.startswith("f_") or c in ("votes", "watches", "age_days")]
    return d[keep]


def build(task: str, allx: pd.DataFrame, df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    info: dict = {}
    if task == "E1":
        d = finish(df.assign(y=df["issuetype_initial"].map(TYPEMAP)).dropna(subset=["y"]), "y")
        info = {"frage": "Bug oder Suggestion?", "label": "Typ im Anfangszustand; Improvement/New Feature/Story → Suggestion"}
    elif task == "E1b":
        sub = df[(df["issuetype_initial"] == "Bug") & df["resolution"].isin(BUG_JA | BUG_NEIN)]
        sub = sub.assign(y=np.where(sub["resolution"].isin(BUG_JA), "echter Bug", "kein Bug"))
        d = finish(sub, "y", late=True)
        info = {"frage": "Ist das gemeldete Ticket wirklich ein Produktfehler oder eine Support-Anfrage / Fehlbedienung?",
                "label": "Lösung: Fixed, Won't Fix = echter Bug; Not a bug, Invalid, Support Request, Answered, Handled by Support = kein Bug. Ohne Duplicate, Timed out, Obsolete, Cannot Reproduce, offene.",
                "hinweis": "nur gelöste Tickets; Test bis 30.09.2021"}
    elif task == "E2":
        cm = pd.read_parquet(C.PARQUET / "comments.parquet", columns=["issue_key", "author", "created", "body"])
        cm = cm.merge(df[["key", "reporter", "created"]].rename(columns={"created": "c0"}), left_on="issue_key", right_on="key")
        cm["created"] = ts(cm["created"])
        q = (cm["author"] != cm["reporter"]) & py_str(cm["body"]).str.contains(QUESTION) & ((cm["created"] - cm["c0"]) <= pd.Timedelta(days=14))
        sub = df[df["issuetype_initial"].isin(["Bug", "Suggestion"])]
        d = finish(sub.assign(y=sub["key"].isin(set(cm.loc[q, "issue_key"])).map({True: "Rückfrage", False: "keine"})), "y", late=True)
        info = {"frage": "Braucht das Ticket eine Rückfrage, weil Angaben fehlen?",
                "label": "Heuristik: Kommentar eines anderen als des Reporters mit Frage in den ersten 14 Tagen (ungeprüft)"}
    elif task == "R1":
        keep = df[(df["created"] < pd.Timestamp(C.SPLITS["train"][1], tz="UTC"))]["family"].value_counts()
        keep = set(keep[keep >= 500].index)
        d = finish(df.assign(y=df["family"].where(df["family"].isin(keep), "Sonstige")), "y")
        info = {"frage": "Welche Produktfamilie?", "label": "Projekt im Endzustand, zu Produktfamilien zusammengefasst"}
    elif task == "R2":
        sub = df[df["project"].isin(["JRASERVER", "JRACLOUD"]) & df["components"].map(lambda a: a is not None and len(a) > 0)]
        sub = sub.assign(y=sub["components"].map(lambda a: a[0]))
        tr = sub[sub["created"] < pd.Timestamp(C.SPLITS["train"][1], tz="UTC")]["y"].value_counts()
        d = finish(sub[sub["y"].isin(tr[tr >= 150].index)], "y")
        info = {"frage": "Welche Komponente (Jira Server/Cloud)?", "label": "Erste Komponente im Endzustand; Klassen mit ≥ 150 Trainingstickets"}
    elif task == "R3":
        sub = df[df["assignee"].notna()]
        tr = sub[sub["created"] < pd.Timestamp(C.SPLITS["train"][1], tz="UTC")]["assignee"].value_counts()
        top = tr[tr >= 40].index
        info = {"frage": "Welche Person übernimmt?", "label": "Assignee im Endzustand (anonymisiert); Personen mit ≥ 40 Trainingstickets",
                "abdeckung_test_%": round(float(sub[sub["created"] >= pd.Timestamp(C.SPLITS["test"][0], tz="UTC")]["assignee"].isin(top).mean() * 100), 1)}
        d = finish(sub[sub["assignee"].isin(top)].rename(columns={"assignee": "y"}), "y")
        d["y"] = d["y"].map({a: f"P{i:03d}" for i, a in enumerate(sorted(top))})
    elif task == "D1":
        sub = df[(df["issuetype_initial"] == "Bug") & df["priority"].isin(PRIO)]
        d = finish(sub.rename(columns={"priority": "y"}), "y")
        info = {"frage": "Welche Priorität (nur Bugs)?", "label": "Priorität im Endzustand", "ordnung": PRIO}
    elif task == "D2":
        sub = df[(df["issuetype_initial"] == "Bug") & df["severity"].isin(SEV)]
        d = finish(sub.rename(columns={"severity": "y"}), "y")
        info = {"frage": "Wie schwer ist der Fehler (nur Bugs)?", "label": "Symptom Severity im Endzustand (neues Schema)", "ordnung": SEV}
    elif task == "D3":
        sub = df[df["issuetype_initial"] == "Suggestion"].copy()
        sub["age_days"] = (pd.Timestamp("2022-01-05", tz="UTC") - sub["created"]).dt.days
        sub["year"] = sub["created"].dt.year
        thr = sub.groupby("year")["votes"].transform(lambda v: v.quantile(0.9))
        sub["y"] = np.where(sub["votes"] >= thr, "relevant", "normal")
        d = finish(sub, "y", splits=C.SPLITS_D3)
        info = {"frage": "Gehört der Wunsch zu den 10 % mit den meisten Votes seines Erstellungsjahres?",
                "label": "Votes im Endstand (01/2022), Schwelle = 90. Perzentil je Erstellungsjahr (gleicht das Alter aus)",
                "aufteilung": C.SPLITS_D3}
    elif task == "E3":
        return build_e3(allx, df)
    else:
        raise ValueError(task)
    return d, info


def pin_sample(task: str, d: pd.DataFrame) -> pd.DataFrame:
    """Setzt die Stichprobe auf die Keys aus dem Spike (stichprobe.json), falls für die Aufgabe hinterlegt.

    Die ursprüngliche Ziehung hing von der Zeilenfolge des Exports ab; die ist nach jedem Neuaufbau
    der MongoDB anders. Ohne Eintrag (R3, D3) gilt die nach Key sortierte Ziehung aus finish().
    """
    p = PINNED.get(task)
    if p is not None:
        d["sample"] = d["split"].isin(["cal", "test"]) & d["key"].isin(set(p["cal"]) | set(p["test"]))
    return d


def build_e3(allx: pd.DataFrame, df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Duplikate: Abfragen (2020 – 09/2021) und Kandidatenkorpus (alle älteren Tickets)."""
    links = pd.read_parquet(C.PARQUET / "issuelinks.parquet", columns=["issue_key", "type_name", "linked_key"])
    links = links[links["type_name"] == "Duplicate"]
    cre = allx.set_index("key")["created"]
    gid = allx.set_index("key")["gid"]
    qset = df[(df["resolution"] == "Duplicate") & (df["created"] >= pd.Timestamp(C.SPLITS["cal"][0], tz="UTC"))
              & (df["created"] < pd.Timestamp(C.LATE_END, tz="UTC"))].drop_duplicates("gid")
    p = links[links["issue_key"].isin(qset["key"]) & links["linked_key"].isin(cre.index)].copy()
    p = p[cre[p["linked_key"]].to_numpy() < cre[p["issue_key"]].to_numpy()]
    targets = p.groupby("issue_key")["linked_key"].apply(lambda s: sorted({gid[k] for k in s}))
    q = qset[qset["key"].isin(targets.index)].copy()
    q["targets"] = q["key"].map(targets)
    q["split"] = assign_split(q["created"], C.SPLITS)
    corpus = allx[["key", "gid", "created", "project", "summary", "description"]].copy()
    corpus["family"] = corpus["project"].map(FAMILY).fillna(corpus["project"])
    corpus["title"] = clean(corpus["summary"], 300)
    corpus["desc"] = clean(corpus["description"], 1000)
    corpus = corpus.drop(columns=["summary", "description"])
    C.TASKS_DIR.mkdir(parents=True, exist_ok=True)
    corpus.to_parquet(C.TASKS_DIR / "E3_corpus.parquet")
    d = q[["key", "gid", "created", "split", "family", "title", "desc", "text", "targets"]].reset_index(drop=True)
    d["sample"] = True
    return d, {"frage": "Steht das Original unter den ähnlichsten älteren Tickets?",
               "label": "Lösung Duplicate + Link auf ein älteres Ticket; Original oder dessen Zwilling zählt",
               "korpus": len(corpus)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", choices=TASKS)
    args = ap.parse_args()
    C.TASKS_DIR.mkdir(parents=True, exist_ok=True)
    log("lade Issues …")
    allx, df = base()
    sheet_path = C.TASKS_DIR / "datenblatt.json"
    sheet = json.loads(sheet_path.read_text(encoding="utf-8")) if sheet_path.exists() else {}
    for t in [args.task] if args.task else TASKS:
        d, info = build(t, allx, df)
        d = pin_sample(t, d)
        d.to_parquet(C.TASKS_DIR / f"{t}.parquet")
        counts = d.groupby("split").size().to_dict()
        classes = d.loc[d.split == "train", "y"].value_counts() if "y" in d else pd.Series(dtype=int)
        sheet[t] = {**info, "n": counts, "klassen": int(len(classes)), "stichprobe": int(d["sample"].sum()),
                    "verteilung_train_top10": {k: int(v) for k, v in classes.head(10).items()}}
        log(t, counts, f"{len(classes)} Klassen")
    sheet_path.write_text(json.dumps(sheet, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    log("fertig →", C.TASKS_DIR)


if __name__ == "__main__":
    main()
