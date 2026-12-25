"""05 Absicherung E1b: Ist der AUROC-Gewinn durch jüngeres Training (04) mehr als Zufall?
Gepaarter Bootstrap über die volle Testmenge (2.000 Ziehungen, Seed 42): 95-%-Intervalle für AUROC und Fehlerkosten
von „K1 Basis“ und „K1 jung“ sowie für die Differenz."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import laden, speichern  # noqa: E402
from hilfen import DATEN  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

TASK = "E1b"
tr, ca, te = laden(TASK)
jung = tr[tr["created"] >= pd.Timestamp("2018-01-01", tz="UTC")]
y = (te["y"] == "kein Bug").to_numpy()
P = {}
for name, a in [("K1 Basis", tr), ("K1 jung", jung)]:
    m = TfidfLR(TASKS[TASK]); m.fit(a, ca)
    P[name] = m.predict_proba(te)[:, list(m.classes_).index("kein Bug")]

rng = np.random.default_rng(42)
B = 2000
auc = {k: [] for k in P}
diff = []
for _ in range(B):
    i = rng.integers(0, len(y), len(y))
    if y[i].all() or not y[i].any():
        continue
    a = {k: roc_auc_score(y[i], v[i]) for k, v in P.items()}
    for k in a:
        auc[k].append(a[k])
    diff.append(a["K1 jung"] - a["K1 Basis"])


def ci(x):
    return [round(float(np.percentile(x, 2.5)), 3), round(float(np.percentile(x, 97.5)), 3)]


out = {"daten": DATEN, "n_test": int(len(y)), "kein_bug_im_test": int(y.sum()), "ziehungen": len(diff),
       "auroc": {k: {"punkt": round(float(roc_auc_score(y, v)), 3), "ci95": ci(auc[k])} for k, v in P.items()},
       "differenz_jung_minus_basis": {"punkt": round(float(np.mean(diff)), 3), "ci95": ci(diff),
                                      "anteil_ziehungen_mit_gewinn_%": round(float((np.array(diff) > 0).mean() * 100), 1)}}
print(out)
print("gespeichert:", speichern(__file__, out))
