"""B1-03: Prüft in allen Aufgabendatensätzen (spike/work/tasks) die Regeln aus DATEN.md:
- Zeitlicher Split: jedes Ticket liegt im Zeitraum seines Splits (D3 eigener Split)
- Späte Labels (E1b, E2, E3): nichts ab 2021-10-01
- Zwillinge: jede Gruppe (gid) in genau einem Split; in Kalibrierung/Test höchstens ein Ticket je Gruppe
- Keine doppelten Keys; Stichprobe genau 1.000 (bzw. alle) je Kalibrierung/Test, nie im Training
- Zwillings-Leck über Aufgaben hinweg: Hat ein Test-Ticket einen Zwilling, der im Training derselben Aufgabe liegt?
- E3: Liegt der eigene Zwilling einer Duplikat-Anfrage im Suchkorpus (älter, aber kein Ziel)?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import json
import os
from pathlib import Path

import pandas as pd

from triage import config as C

OUT = Path(__file__).resolve().parent / "ergebnisse"
OUT.mkdir(exist_ok=True)
T = Path(os.environ["SPIKE_WORK"]) / "tasks"
LATE = {"E1b", "E2", "E3"}
res = {}

for p in sorted(T.glob("*.parquet")):
    task = p.stem
    if task == "E3_corpus":
        continue
    d = pd.read_parquet(p)
    splits = C.SPLITS_D3 if task == "D3" else C.SPLITS
    r = {"n": {k: int(v) for k, v in d["split"].value_counts().items()}}
    viol = 0
    for s, (a, b) in splits.items():
        x = d[d.split == s]["created"]
        if len(x):
            viol += int(((x < pd.Timestamp(a, tz="UTC")) | (x >= pd.Timestamp(b, tz="UTC"))).sum())
            r[f"zeitraum_{s}"] = [str(x.min())[:10], str(x.max())[:10]]
    r["ausserhalb_split_zeitraum"] = viol
    if task in LATE:
        r["ab_2021-10-01"] = int((d["created"] >= pd.Timestamp(C.LATE_END, tz="UTC")).sum())
    g = d.groupby("gid")["split"].nunique()
    r["gid_in_mehreren_splits"] = int((g > 1).sum())
    ct = d[d.split.isin(["cal", "test"])]
    r["gid_mehrfach_in_cal_test"] = int(ct["gid"].duplicated().sum())
    r["doppelte_keys"] = int(d["key"].duplicated().sum())
    r["stichprobe"] = {k: int(v) for k, v in d[d["sample"]]["split"].value_counts().items()}
    r["stichprobe_im_training"] = int((d["sample"] & (d.split == "train")).sum())
    if "y" in d:
        tr = d[d.split == "train"]
        te = d[d.split == "test"]
        r["test_klassen_ohne_training"] = sorted(set(te["y"].astype(str)) - set(tr["y"].astype(str)))
    res[task] = r
    print(task, json.dumps(r, ensure_ascii=False), flush=True)

# E3: eigener Zwilling der Anfrage im Korpus?
e3 = pd.read_parquet(T / "E3.parquet")
corp = pd.read_parquet(T / "E3_corpus.parquet", columns=["key", "gid", "created"])
m = e3[["key", "gid", "created", "targets"]].merge(corp.rename(columns={"key": "ckey", "created": "ccreated"}), on="gid")
own = m[(m["ckey"] != m["key"]) & (m["ccreated"] < m["created"])]
own = own[[g not in set(t) for g, t in zip(own["gid"], own["targets"])]]
res["E3_eigener_zwilling_aelter_im_korpus"] = {"anfragen": int(own["key"].nunique()), "von": len(e3)}
print("E3 eigener Zwilling älter im Korpus (kein Ziel):", res["E3_eigener_zwilling_aelter_im_korpus"])
(OUT / "b1_03_ergebnis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
