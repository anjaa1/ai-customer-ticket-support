"""04 E1b „echter Fehler?“: Hilft die Herkunft (Bearbeiterkonto beim Anlegen) oder ein jüngeres Training gegen die Label-Drift?
Varianten (alle K1, Text wie im Spike):
  Basis            Training 2015–2019
  + Konto          Merkmal „Melder hatte beim Anlegen eine Bearbeiterrolle“ (zeitlich korrekt)
  + Konto (Leck)   dieselbe Information über die gesamte Historie (EDA-Definition, enthält Zukunftswissen)
  jung             Training nur 2018–2019 (näher an der Test-Verteilung)
  jung + Konto
Split, Stichprobe, Kostenmatrix unverändert. Merkmal als Token im Text, damit K1 unverändert bleibt."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import laden, speichern  # noqa: E402
from hilfen import DATEN, auswerten, bearbeiter_flags  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.methods.r_regel import Rule  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

TASK = "E1b"
tr, ca, te = laden(TASK)
fl = bearbeiter_flags(pd.concat([tr, ca, te])[["key", "created"]])


def mit_konto(d, spalte):
    d = d.copy()
    tok = d["key"].map(fl[spalte]).map({True: " zzkontobearbeiterzz", False: " zzkontokundezz"})
    d["desc"] = d["desc"] + tok
    return d


kunde = ~te["key"].map(fl["bearbeiter_beim_anlegen"]).to_numpy(dtype=bool)
gruppen = {"Kunde": kunde, "Bearbeiter": ~kunde}
jung = tr[tr["created"] >= pd.Timestamp("2018-01-01", tz="UTC")]
out = {"daten": DATEN, "train_n": {"2015-2019": len(tr), "2018-2019": len(jung)},
       "kein_bug_%": {"train 2015-2019": round((tr.y == "kein Bug").mean() * 100, 1),
                      "train 2018-2019": round((jung.y == "kein Bug").mean() * 100, 1),
                      "cal": round((ca.y == "kein Bug").mean() * 100, 1), "test": round((te.y == "kein Bug").mean() * 100, 1)},
       "kein_bug_%_test_nach_herkunft": {"Kunde": round(float((te.y[kunde] == "kein Bug").mean() * 100), 1),
                                          "Bearbeiter": round(float((te.y[~kunde] == "kein Bug").mean() * 100), 1)}}
varianten = [
    ("R immer echter Bug", Rule, tr, ca, te),
    ("K1 Basis", TfidfLR, tr, ca, te),
    ("K1 + Konto", TfidfLR, mit_konto(tr, "bearbeiter_beim_anlegen"), mit_konto(ca, "bearbeiter_beim_anlegen"), mit_konto(te, "bearbeiter_beim_anlegen")),
    ("K1 + Konto (Leck)", TfidfLR, mit_konto(tr, "bearbeiter_irgendwann"), mit_konto(ca, "bearbeiter_irgendwann"), mit_konto(te, "bearbeiter_irgendwann")),
    ("K1 jung", TfidfLR, jung, ca, te),
    ("K1 jung + Konto", TfidfLR, mit_konto(jung, "bearbeiter_beim_anlegen"), mit_konto(ca, "bearbeiter_beim_anlegen"), mit_konto(te, "bearbeiter_beim_anlegen")),
]
for name, cls, a, b, c in varianten:
    m = cls(TASKS[TASK]); m.fit(a, b)
    out[name] = auswerten(TASK, m, b, c, gruppen)
    t = out[name]["test"]
    print(f"{name:20} Kosten {t['fehlerkosten_je_100']:5} AUROC {t.get('auroc')}  10%: {t.get('top10_praezision_%')}/{t.get('top10_recall_%')}", flush=True)
print("gespeichert:", speichern(__file__, out))
