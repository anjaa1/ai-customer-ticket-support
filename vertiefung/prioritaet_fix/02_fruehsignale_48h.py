"""KOPIE (Rolle A, Schritt 3) aus origin/vertiefung/prioritaet 97fbcc6; einzige Änderung: Ausgabe über signale.speichern nach praesentation/nachrechnung/."""
"""02 Frühsignale nach 48 Stunden: V17 (0, 24, 168 h) nachrechnen und den Zeitpunkt 48 h ergänzen."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signale import speichern, NAMES, Signale, bewerte_modell  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import basis  # noqa: E402,F401
from triage import config as C  # noqa: E402

STUNDEN = [0, 24, 48, 168]

s = Signale()
sp, y = s.d["split"].to_numpy(), s.d["y"].to_numpy()
tr, ca, te = sp == "train", sp == "cal", sp == "test"
Z = s.text()
out = {"hinweis": "ganzer Test-Split 2021 (5.103 Bugs), LightGBM wie V17; Kontext rekonstruiert aus der Änderungshistorie",
       "nur_text": bewerte_modell(Z, y, tr, ca, te)[0], "anteil_mit_signal_test_%": {}}
print("nur_text", out["nur_text"], flush=True)
for h in STUNDEN:
    F = s.merkmale(h)
    out["anteil_mit_signal_test_%"][f"{h}h"] = {n: round(float((F[te][:, i] > 0).mean() * 100), 1) for i, n in enumerate(NAMES)}
    r, m = bewerte_modell(np.log1p(F), y, tr, ca, te)
    r["wichtigkeit"] = {n: int(v) for n, v in zip(NAMES, m.feature_importances_)}
    out[f"kontext_{h}h"] = r
    out[f"text_und_kontext_{h}h"] = bewerte_modell(np.hstack([Z, np.log1p(F)]), y, tr, ca, te)[0]
    print(h, "h:", {k: v for k, v in r.items() if k != "wichtigkeit"}, "| mit Text:", out[f"text_und_kontext_{h}h"], flush=True)

# Abgleich mit V17 aus dem Spike (gleiche Zeitpunkte in Tagen)
f = C.RESULTS / "folgeversuche_2.json"
if f.exists():
    v17 = json.loads(f.read_text(encoding="utf-8"))["V17_fruehsignale_prioritaet"]
    out["abgleich_v17"] = {f"{h}h": {"spike": v17[f"{a}_{h // 24}_tage"]["kosten_optimal"], "neu": out[f"{a}_{h}h"]["kosten_optimal"]}
                           for h in (0, 24, 168) for a in ("text_und_kontext",)}
    print("Abgleich V17:", out["abgleich_v17"])
print("gespeichert:", speichern(__file__, out))
