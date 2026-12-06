"""01 Baseline: Ticket-Typ (E1) und „echter Fehler?“ (E1b) nachrechnen. Vergleichswert für alle weiteren Methoden."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from basis import bewerte, kurz, laden, speichern, spike_ergebnis  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.methods.r_regel import Rule  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

out = {}
for task in ["E1", "E1b"]:
    train, cal, test = laden(task)
    for name, cls in [("R", Rule), ("K1", TfidfLR)]:
        m = cls(TASKS[task])
        m.fit(train, cal)
        out[f"{task} {name}"] = kurz(bewerte(task, m, cal, test))
        print(task, name, out[f"{task} {name}"])
    out[f"{task} E2 (Spike)"] = spike_ergebnis(task, "E2")
print("gespeichert:", speichern(__file__, out))
