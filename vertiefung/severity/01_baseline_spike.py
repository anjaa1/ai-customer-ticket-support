"""01 Baseline: Spike-Ergebnis für Severity (D2) nachrechnen. Vergleichswert für alle weiteren Methoden."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from basis import bewerte, kurz, laden, speichern, spike_ergebnis  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.methods.k4_ordinal import Ordinal  # noqa: E402
from triage.methods.r_regel import Rule  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

train, cal, test = laden("D2")
out = {}
for name, cls in [("R", Rule), ("K1", TfidfLR), ("K4", Ordinal)]:
    m = cls(TASKS["D2"])
    m.fit(train, cal)
    out[name] = kurz(bewerte("D2", m, cal, test))
    print(name, out[name])
for name in ["E2", "S1"]:  # brauchen eine Grafikkarte; Werte aus dem Spike
    out[name + " (Spike)"] = spike_ergebnis("D2", name)
print("gespeichert:", speichern(__file__, out))
