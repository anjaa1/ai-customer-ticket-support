"""KOPIE (Rolle A, Schritt 3) aus origin/vertiefung/prioritaet 97fbcc6; einzige Änderung: Ausgabe über signale.speichern nach praesentation/nachrechnung/."""
"""04 Robustheit: Bootstrap-Konfidenzintervalle (Test 2021), mehrere Seeds und ein zweiter Testzeitraum (2020)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signale import speichern, Signale, lgbm  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import basis  # noqa: E402,F401
from triage import config as C  # noqa: E402
from triage.metriken import skaliere, temperatur  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

T = TASKS["D1"]
B = 2000
rng = np.random.default_rng(C.SEED)


def kosten_je_ticket(X, y, tr, ca, te, seed=C.SEED):
    """Kostenoptimale Entscheidung nach Temperature Scaling, wie metriken.bewerten; liefert die Kosten je Test-Ticket."""
    m = lgbm(seed).fit(X[tr], y[tr])
    cl = list(m.classes_)
    Cm = T.kosten(m.classes_)
    yc = np.array([cl.index(v) for v in y[ca]])
    yt = np.array([cl.index(v) for v in y[te]])
    P = skaliere(m.predict_proba(X[te]), temperatur(m.predict_proba(X[ca]), yc))
    return Cm[yt, (P @ Cm).argmin(1)]


def immer_low(y, te):
    cl = sorted(set(y))
    return T.kosten(np.array(cl))[[cl.index(v) for v in y[te]], cl.index("Low")]


def ki(c):
    b = [c[rng.integers(0, len(c), len(c))].mean() * 100 for _ in range(B)]
    return {"kosten_je_100": round(float(c.mean() * 100), 1), "ki95": [round(float(np.percentile(b, 2.5)), 1), round(float(np.percentile(b, 97.5)), 1)]}


s = Signale()
sp, y = s.d["split"].to_numpy(), s.d["y"].to_numpy()
tr, ca, te = sp == "train", sp == "cal", sp == "test"
Z = s.text()
F = {h: np.log1p(s.merkmale(h)) for h in (0, 48, 168)}
X = {"nur_text": Z, "text_support_refs_48h": np.hstack([Z, F[48][:, [0]]]),
     "text_kontext_0h": np.hstack([Z, F[0]]), "text_kontext_48h": np.hstack([Z, F[48]]), "text_kontext_168h": np.hstack([Z, F[168]])}

# A) Bootstrap auf dem ganzen Test-Split 2021, gepaarte Differenzen
cost = {"immer_low": immer_low(y, te)} | {k: kosten_je_ticket(x, y, tr, ca, te) for k, x in X.items()}
out = {"hinweis": f"Kosten je 100 Bugs, kostenoptimal nach Temperature Scaling; KI95 aus {B} Bootstrap-Stichproben",
       "test_2021": {k: ki(c) for k, c in cost.items()}, "differenzen_2021": {}}
for a, b in [("text_kontext_48h", "nur_text"), ("text_kontext_48h", "immer_low"), ("text_kontext_48h", "text_kontext_0h"),
             ("text_support_refs_48h", "text_kontext_48h"), ("text_kontext_168h", "text_kontext_48h")]:
    out["differenzen_2021"][f"{a} minus {b}"] = ki(cost[a] - cost[b])
for k, v in out["test_2021"].items():
    print(k, v, flush=True)
for k, v in out["differenzen_2021"].items():
    print(k, v, flush=True)

# B) Streuung über LightGBM-Seeds
out["seeds"] = {}
for k in ("text_support_refs_48h", "text_kontext_48h"):
    w = [round(float(kosten_je_ticket(X[k], y, tr, ca, te, seed).mean() * 100), 1) for seed in range(5)]
    out["seeds"][k] = {"werte": w, "mittel": round(float(np.mean(w)), 1), "min": min(w), "max": max(w)}
    print("Seeds", k, out["seeds"][k], flush=True)

# C) Zweiter Testzeitraum: Training 2015–2018, Kalibrierung 2019, Test 2020 (Text neu gelernt)
jahr = s.d["created"].dt.year.to_numpy()
neu = pd.Series(np.select([jahr <= 2018, jahr == 2019, jahr == 2020], ["train", "cal", "test"], "aus"), index=s.d.index)
# 2019 war Training: dort können beide Zwillinge einer Gruppe liegen; in Kalibrierung nur einen behalten
dup = (neu == "cal") & s.d.duplicated("gid")
neu[dup] = "aus"
tr2, ca2, te2 = (neu == "train").to_numpy(), (neu == "cal").to_numpy(), (neu == "test").to_numpy()
s.d["split"] = neu.to_numpy()
Z2 = s.text(splits=("train", "cal", "test"))
cost2 = {"immer_low": immer_low(y, te2), "nur_text": kosten_je_ticket(Z2, y, tr2, ca2, te2),
         "text_support_refs_48h": kosten_je_ticket(np.hstack([Z2, F[48][:, [0]]]), y, tr2, ca2, te2),
         "text_kontext_48h": kosten_je_ticket(np.hstack([Z2, F[48]]), y, tr2, ca2, te2)}
out["test_2020"] = {"n": {"train": int(tr2.sum()), "cal": int(ca2.sum()), "test": int(te2.sum())}} | {k: ki(c) for k, c in cost2.items()}
out["test_2020"]["text_kontext_48h minus nur_text"] = ki(cost2["text_kontext_48h"] - cost2["nur_text"])
for k, v in out["test_2020"].items():
    print("2020", k, v, flush=True)

# Anteil Low je Jahr: das Ziel verschiebt sich
out["anteil_low_je_jahr_%"] = {int(j): round(float((y[jahr == j] == "Low").mean() * 100), 1) for j in sorted(set(jahr))}
print("Low je Jahr", out["anteil_low_je_jahr_%"])
print("gespeichert:", speichern(__file__, out))
