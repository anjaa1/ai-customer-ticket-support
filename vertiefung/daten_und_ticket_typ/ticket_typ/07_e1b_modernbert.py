"""07 E1b „echter Fehler?“ mit ModernBERT (E2 aus dem Spike) auf der vollen Testmenge, Basis und jüngeres Training.
Schließt die Lücke aus 04/05 (dort nur K1). Braucht eine Grafikkarte; Aufruf im Docker-Worker, siehe README.

Varianten: E2 Basis (Training 2015–2019, wie im Spike auf 20.000 Tickets begrenzt) und E2 jung (2018–2019),
je mit 3 Startwerten (Fine-Tuning streut). Dazu K1 Basis/jung als gepaarte Referenz.
Bewertung wie 04 (volle Testmenge, Kunden-/Bearbeiter-Gruppen) und gepaarter Bootstrap wie 05
auf dem Mittel der 3 Startwerte."""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import C, laden, speichern  # noqa: E402
from hilfen import DATEN, auswerten, bearbeiter_flags  # noqa: E402
from triage.methods.e2_modernbert import DEVICE, EncoderFT  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

assert DEVICE == "cuda", "Keine Grafikkarte gefunden – im Docker-Worker mit GPU starten"
TASK, POS, SEEDS = "E1b", "kein Bug", (42, 1, 2)
tr, ca, te = laden(TASK)
jung = tr[tr["created"] >= pd.Timestamp("2018-01-01", tz="UTC")]
fl = bearbeiter_flags(pd.concat([tr, ca, te])[["key", "created"]])
kunde = ~te["key"].map(fl["bearbeiter_beim_anlegen"]).to_numpy(dtype=bool)
gruppen = {"Kunde": kunde, "Bearbeiter": ~kunde}
y = (te["y"] == POS).to_numpy()


class Gemerkt:
    """Merkt sich Vorhersagen je Datensatz, damit die Bewertung das Modell nicht mehrfach rechnen lässt."""
    def __init__(self, m):
        self.m, self.classes_, self._c = m, m.classes_, {}

    def predict_proba(self, df):
        k = (len(df), df["key"].iloc[0] if len(df) else "", df["key"].iloc[-1] if len(df) else "")
        if k not in self._c:
            self._c[k] = self.m.predict_proba(df)
        return self._c[k]


class Mittel:
    """Mittel der Wahrscheinlichkeiten mehrerer Läufe (gleiche Klassenreihenfolge)."""
    def __init__(self, ms):
        self.ms, self.classes_ = ms, ms[0].classes_

    def predict_proba(self, df):
        return np.mean([m.predict_proba(df) for m in self.ms], axis=0)


def begrenzen(d, seed):
    return d.sample(EncoderFT.max_train, random_state=seed) if len(d) > EncoderFT.max_train else d


out = {"daten": DATEN, "gpu": torch.cuda.get_device_name(0), "modell": C.ENCODER_MODEL, "startwerte": list(SEEDS),
       "train_n": {"2015-2019": len(tr), "2015-2019 begrenzt": min(len(tr), EncoderFT.max_train), "2018-2019": len(jung)},
       "laufzeit_s": {}}
P, modelle = {}, {}
for name, a in [("K1 Basis", tr), ("K1 jung", jung)]:
    m = TfidfLR(TASKS[TASK]); m.fit(a, ca)
    out[name] = auswerten(TASK, m, ca, te, gruppen)
    P[name] = m.predict_proba(te)[:, list(m.classes_).index(POS)]

for name, a in [("E2 Basis", tr), ("E2 jung", jung)]:
    modelle[name] = []
    for s in SEEDS:
        C.SEED = s
        torch.manual_seed(s)
        t0 = time.time()
        m = EncoderFT(TASKS[TASK]); m.fit(begrenzen(a, 42), ca)
        out["laufzeit_s"][f"{name} / {s}"] = round(time.time() - t0, 1)
        g = Gemerkt(m)
        out[f"{name} / Startwert {s}"] = auswerten(TASK, g, ca, te, gruppen)
        modelle[name].append(g)
        t = out[f"{name} / Startwert {s}"]["test"]
        print(f"{name} / {s}: Kosten {t['fehlerkosten_je_100']} AUROC {t.get('auroc')} "
              f"({out['laufzeit_s'][f'{name} / {s}']} s)", flush=True)
    mm = Mittel(modelle[name])
    out[f"{name} / Mittel"] = auswerten(TASK, mm, ca, te, gruppen)
    P[name] = mm.predict_proba(te)[:, list(mm.classes_).index(POS)]
    aucs = [out[f"{name} / Startwert {s}"]["test"]["auroc"] for s in SEEDS]
    out[f"{name} / Streuung AUROC"] = {"min": min(aucs), "max": max(aucs)}
C.SEED = 42

# Gepaarter Bootstrap wie 05
rng = np.random.default_rng(42)
paare = [("E2 jung", "E2 Basis"), ("E2 Basis", "K1 Basis"), ("E2 jung", "K1 jung")]
auc = {k: [] for k in P}
diff = {f"{a} − {b}": [] for a, b in paare}
for _ in range(2000):
    i = rng.integers(0, len(y), len(y))
    if y[i].all() or not y[i].any():
        continue
    a = {k: roc_auc_score(y[i], v[i]) for k, v in P.items()}
    for k in a:
        auc[k].append(a[k])
    for p, q in paare:
        diff[f"{p} − {q}"].append(a[p] - a[q])


def ci(x):
    return [round(float(np.percentile(x, 2.5)), 3), round(float(np.percentile(x, 97.5)), 3)]


out["bootstrap"] = {"ziehungen": len(auc["K1 Basis"]),
                    "auroc": {k: {"punkt": round(float(roc_auc_score(y, v)), 3), "ci95": ci(auc[k])} for k, v in P.items()},
                    "differenzen": {k: {"punkt": round(float(np.mean(v)), 3), "ci95": ci(v),
                                        "anteil_ziehungen_mit_gewinn_%": round(float((np.array(v) > 0).mean() * 100), 1)}
                                    for k, v in diff.items()}}
for k in ("K1 Basis", "K1 jung", "E2 Basis / Mittel", "E2 jung / Mittel"):
    t = out[k]["test"]
    print(f"{k:18} Kosten {t['fehlerkosten_je_100']:5} AUROC {t.get('auroc')} 10%: {t.get('top10_praezision_%')}/{t.get('top10_recall_%')}")
print(out["bootstrap"]["differenzen"])
print("gespeichert:", speichern(__file__, out))
