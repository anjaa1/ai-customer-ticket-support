"""KOPIE (Rolle A, Schritt 3) aus origin/vertiefung/prioritaet 97fbcc6; einzige Änderung: Ausgabe über signale.speichern nach praesentation/nachrechnung/."""
"""03 Welche Signale tragen? Ablation nach 48 h: Text + je ein Signal allein, und Text + alle Signale ohne je eines."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signale import speichern, NAMES, Signale, bewerte_modell  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import basis  # noqa: E402,F401

H = 48
GRUPPEN = {"support_refs": [0], "uis": [1], "severity": [2], "aktivitaet": [3, 4, 5, 6]}  # Aktivität: Links, Anhänge, Kommentare

s = Signale()
sp, y = s.d["split"].to_numpy(), s.d["y"].to_numpy()
tr, ca, te = sp == "train", sp == "cal", sp == "test"
Z, F = s.text(), np.log1p(s.merkmale(H))
alle = bewerte_modell(np.hstack([Z, F]), y, tr, ca, te)[0]
out = {"hinweis": f"Zeitpunkt Eingang + {H} h, ganzer Test-Split 2021; Gruppe „aktivitaet“ = {[NAMES[i] for i in GRUPPEN['aktivitaet']]}",
       "text_und_alle": alle, "nur_text": bewerte_modell(Z, y, tr, ca, te)[0], "text_plus": {}, "alle_ohne": {}}
print("alle", alle, "| nur Text", out["nur_text"], flush=True)
for g, cols in GRUPPEN.items():
    out["text_plus"][g] = bewerte_modell(np.hstack([Z, F[:, cols]]), y, tr, ca, te)[0]
    rest = [i for i in range(F.shape[1]) if i not in cols]
    out["alle_ohne"][g] = bewerte_modell(np.hstack([Z, F[:, rest]]), y, tr, ca, te)[0]
    print(g, "| nur Text +", out["text_plus"][g], "| alle ohne", out["alle_ohne"][g], flush=True)
print("gespeichert:", speichern(__file__, out))
