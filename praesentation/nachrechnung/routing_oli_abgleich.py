"""Schritt 4: Olis Routing (svm_predictions.parquet aus origin/Olis-Branch) gegen Spike R1 auszählen.

Liest nur Dateien, rechnet kein Modell. Olis Datei ist ein Download und wird mit `python -I` gelesen:
  git show origin/Olis-Branch:svm_predictions.parquet > <leerer Ordner>/svm_predictions.parquet
  spike/.venv/Scripts/python.exe -I praesentation/nachrechnung/routing_oli_abgleich.py <parquet> analysis/data/parquet/issues_core.parquet spike/work/tasks/R1.parquet
Ausgabe: routing_oli_abgleich.json im Ordner dieses Skripts.
"""
import json, sys
from pathlib import Path
import pandas as pd

pred = pd.read_parquet(sys.argv[1]); core = pd.read_parquet(sys.argv[2], columns=["key", "project", "created"]).drop_duplicates("key")
r1 = pd.read_parquet(sys.argv[3])
TW = r"^(JRA|CONF|JSW|JSD)(SERVER|CLOUD)$"
gid = lambda d: d["project"].str.replace(TW, r"\1", regex=True) + "-" + d["key"].str.extract(r"-(\d+)$")[0]
core["gid"] = gid(core); core["created"] = pd.to_datetime(core["created"], utc=True)
pred["created"] = pd.to_datetime(pred["created"], utc=True); pred["jahr"] = pred["created"].dt.year
start = pred["created"].min()
p = pred.merge(core[["key", "project", "gid"]], left_on="ticket_key", right_on="key", how="left")
vor = core[(core["created"] < start) & core["project"].str.match(TW)]
p["zw"] = p["project"].str.match(TW, na=False) & p["gid"].isin(set(vor["gid"]))
G = {"Jira Software": "Jira", "Jira Service Management": "Jira"}
p["y_g"] = p.produktfamilie.replace(G); p["p_g"] = p.prediction.replace(G)
acc = lambda g, a, b: round(100 * (g[a] == g[b]).mean(), 1)
t = r1[r1.split == "test"]
out = {
 "oli_test": {"n": len(p), "beginn": str(start.date()), "ende": str(p["created"].max().date()), "jahre": p["jahr"].value_counts().sort_index().to_dict(),
              "training_bis": str(start.date()) + " (80/20 nach created, laut Notebook)", "klassen_im_test": sorted(p.produktfamilie.unique())},
 "zwillinge": {"testtickets_mit_zwilling_vor_testbeginn": int(p.zw.sum()), "anteil_%": round(100 * p.zw.mean(), 1),
               "fein_%_mit_zwilling": acc(p[p.zw], "prediction", "produktfamilie"), "fein_%_ohne_zwilling": acc(p[~p.zw], "prediction", "produktfamilie")},
 "oli_je_jahr": {int(j): {"n": len(g), "fein_%": acc(g, "prediction", "produktfamilie"), "grob_%": acc(g, "p_g", "y_g")} for j, g in p.groupby("jahr")},
 "oli_gesamt": {"fein_%": acc(p, "prediction", "produktfamilie"), "grob_%": acc(p, "p_g", "y_g")},
 "spike_r1_test": {"n": len(t), "zeitraum": "2021", "klassen": sorted(t["y"].unique())},
}
Path(__file__).with_name("routing_oli_abgleich.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(out, indent=1, ensure_ascii=False))
