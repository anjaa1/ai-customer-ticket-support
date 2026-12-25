"""W17: Grobes Routing (V11, Stufe 1) mit Schwelle aus der Kalibrierung 2020 statt aus dem Test.

Nachbau von spike/src/triage/s07_folgeversuche_2.py::v11, nur Stufe 1 („Jira-Familie oder anderes Produkt“).
Änderung: Die Schwelle wird auf der Kalibrierung gewählt (Stichprobe und ganze Kalibrierung) und dann auf
dem Test gemessen (S1000 und voll). Zum Abgleich wird die Spike-Variante (Schwelle auf dem Test) mitgerechnet.
Kosten wie im Spike: Fehler 1, Mensch 0,3.

Start vom Repo-Ordner:  spike/.venv/Scripts/python.exe praesentation/nachrechnung/routing_w17.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "spike" / "src"))
os.environ.setdefault("SPIKE_WORK", str(REPO / "spike" / "work"))
os.environ.setdefault("SPIKE_DATA", str(REPO / "analysis" / "data"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from triage import config as C  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.tasks import Task  # noqa: E402

OUT = Path(__file__).resolve().parent / "routing_w17.json"
JIRA = {"Jira", "Jira Software", "Jira Service Management", "Advanced Roadmaps"}
H = 0.3
SCHWELLEN = np.linspace(0, 1, 41)


def grp(s: pd.Series) -> np.ndarray:
    return s.where(~s.isin(JIRA), "Jira-Familie").to_numpy()


def kosten(ok: np.ndarray, conf: np.ndarray, thr: float) -> dict:
    auto = conf >= thr
    k = np.where(auto, (~ok).astype(float), H).mean() * 100
    return {"kosten_je_100": round(float(k), 1), "automatisch_%": round(float(auto.mean() * 100), 1),
            "richtig_unter_automatischen_%": round(float(ok[auto].mean() * 100), 1) if auto.any() else None,
            "schwelle": round(float(thr), 3), "n": int(len(ok))}


def beste(ok: np.ndarray, conf: np.ndarray) -> float:
    ks = [np.where(conf >= t, (~ok).astype(float), H).mean() for t in SCHWELLEN]
    return float(SCHWELLEN[int(np.argmin(ks))])


d = pd.read_parquet(C.TASKS_DIR / "R1.parquet")
tr = d[d.split == "train"]
mengen = {"kal_stichprobe": d[(d.split == "cal") & d["sample"]], "kal_voll": d[d.split == "cal"],
          "test_s1000": d[(d.split == "test") & d["sample"]], "test_voll": d[d.split == "test"]}
s1 = TfidfLR(Task("R1a", "")); s1.fit(tr.assign(y=grp(tr["y"])), None)
res = {}
for name, x in mengen.items():
    P = s1.predict_proba(x)
    pred = np.array(s1.classes_)[P.argmax(1)]
    res[name] = {"ok": pred == grp(x["y"]), "conf": P.max(1)}

out = {"hinweis": "V11 Stufe 1, K1 (TF-IDF + logistische Regression); Kosten Fehler 1, Mensch 0,3",
       "accuracy_%": {k: round(float(v["ok"].mean() * 100), 1) for k, v in res.items()}}
for quelle in ["kal_stichprobe", "kal_voll"]:
    thr = beste(res[quelle]["ok"], res[quelle]["conf"])
    out[f"schwelle_aus_{quelle}"] = {t: kosten(res[t]["ok"], res[t]["conf"], thr) for t in ["test_s1000", "test_voll"]}
for t in ["test_s1000", "test_voll"]:
    out.setdefault("spike_schwelle_auf_test", {})[t] = kosten(res[t]["ok"], res[t]["conf"], beste(res[t]["ok"], res[t]["conf"]))
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(out, indent=1, ensure_ascii=False))
