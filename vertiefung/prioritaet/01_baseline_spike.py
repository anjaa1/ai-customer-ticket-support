"""01 Baseline: Priorität (D1) nur aus dem Text nachrechnen und die Kontext-Ergebnisse des Spikes (V14, V17) einlesen."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from basis import bewerte, kurz, laden, speichern  # noqa: E402
from triage import config as C  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.methods.k4_ordinal import Ordinal  # noqa: E402
from triage.methods.r_regel import Rule  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

train, cal, test = laden("D1")
out = {}
for name, cls in [("R (immer Low)", Rule), ("K1", TfidfLR), ("K4", Ordinal)]:
    m = cls(TASKS["D1"])
    m.fit(train, cal)
    out[name] = kurz(bewerte("D1", m, cal, test))
    print(name, out[name])

# Kontext-Versuche aus dem Spike (ganzer Test-Split, LightGBM): V14 Endstand, V17 Frühsignale
f = C.RESULTS / "folgeversuche_2.json"
if f.exists():
    v = json.loads(f.read_text(encoding="utf-8"))
    out["V14 (Spike)"] = v.get("V14_kontext_prioritaet")
    out["V17 (Spike)"] = {k: x for k, x in v.get("V17_fruehsignale_prioritaet", {}).items() if k.startswith(("kontext", "text"))}
print("gespeichert:", speichern(__file__, out))
