"""B1-08: Wirkt sich der Beschreibungs-Befund (b1_02c) auf Ergebnisse aus?
Betroffen sind nur Trainingstickets. Variante „streng“: Beschreibung dieser Tickets = leer (echter Anfangszustand).
Vergleich mit der Pipeline-Variante auf voller Testmenge und Stichprobe, Verfahren wie in den Vertiefungen."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
from basis import bewerte, kurz, laden  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.methods.k4_ordinal import Ordinal  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

OUT = Path(__file__).resolve().parent / "ergebnisse"
betroffen = set(pd.read_csv(OUT / "b1_02c_beschreibung_betroffen.csv")["key"])
res = {}
for task, name, cls in [("E1", "K1", TfidfLR), ("D2", "K4", Ordinal), ("D1", "K1", TfidfLR)]:
    tr, ca, te = laden(task)
    m = tr["key"].isin(betroffen)
    tr2 = tr.copy()
    tr2.loc[m, "desc"] = ""
    tr2.loc[m, "text"] = tr2.loc[m, "title"] + "\n\n"
    out = {"train_betroffen": int(m.sum()), "train_n": len(tr)}
    for lab, t in [("pipeline", tr), ("streng", tr2)]:
        mod = cls(TASKS[task]); mod.fit(t, ca)
        out[lab] = {"test": kurz(bewerte(task, mod, ca, te, stichprobe=False)), "stichprobe": kurz(bewerte(task, mod, ca, te))}
    res[f"{task} {name}"] = out
    print(task, name, json.dumps(out, ensure_ascii=False), flush=True)
(OUT / "b1_08_ergebnis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
