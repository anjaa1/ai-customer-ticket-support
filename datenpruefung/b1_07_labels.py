"""B1-07: Näherungs-Labels prüfen.
E2 „Rückfrage“: Heuristik = Kommentar einer anderen Person als des Melders, mit Frage, in den ersten 14 Tagen.
   Stichprobe von 40 positiven Test-Tickets (Seed 7): auslösender Kommentar zum Lesen (Handbewertung der Präzision).
E1b „echter Bug“: Verteilung der Lösungen je Split (Label-Drift) und Anteil „Won't Fix“ unter „echter Bug“."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import json
import os
from pathlib import Path

import pandas as pd

from triage import s01_daten as S

OUT = Path(__file__).resolve().parent / "ergebnisse"
T = Path(os.environ["SPIKE_WORK"]) / "tasks"
D = Path(os.environ["SPIKE_DATA"]) / "parquet"

e2 = pd.read_parquet(T / "E2.parquet", columns=["key", "split", "created", "title", "y"])
core = pd.read_parquet(D / "issues_core.parquet", columns=["key", "reporter", "resolution"]).drop_duplicates("key").set_index("key")
pos = e2[(e2.split == "test") & (e2.y == "Rückfrage")].sample(40, random_state=7)
cm = pd.read_parquet(D / "comments.parquet", columns=["issue_key", "author", "created", "body"])
cm = cm[cm["issue_key"].isin(set(pos["key"]))].copy()
cm["created"] = S.ts(cm["created"])
cm = cm.join(core["reporter"], on="issue_key").merge(pos[["key", "created"]].rename(columns={"key": "issue_key", "created": "c0"}), on="issue_key")
q = (cm["author"] != cm["reporter"]) & cm["body"].fillna("").str.contains(S.QUESTION) & ((cm["created"] - cm["c0"]) <= pd.Timedelta(days=14))
first = cm[q].sort_values("created").groupby("issue_key").first()
look = pos.set_index("key")[["title"]].join(first[["body"]])
look["body"] = look["body"].fillna("").str.replace(r"\s+", " ", regex=True).str.slice(0, 400)
look.to_csv(OUT / "b1_07_e2_stichprobe_40.csv", encoding="utf-8-sig")
for k, r in look.iterrows():
    print(f"## {k} | {r['title'][:90]}\n   {r['body']}\n")

e1b = pd.read_parquet(T / "E1b.parquet", columns=["key", "split", "y"]).join(core["resolution"], on="key")
tab = pd.crosstab(e1b["resolution"], e1b["split"], normalize="columns").mul(100).round(1)
print("E1b Lösungen je Split (%):\n", tab.to_string())
res = {"e1b_loesungen_je_split_%": tab.to_dict(), "e1b_kein_bug_%": e1b.groupby("split")["y"].apply(lambda s: round((s == "kein Bug").mean() * 100, 1)).to_dict()}
(OUT / "b1_07_ergebnis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
