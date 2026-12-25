"""02 Herkunft: Wer legt die Tickets an, wie oft mit Vorlage, welche Textmuster? Beschreibt, warum E1 so leicht ist."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import laden, speichern  # noqa: E402
from hilfen import DATEN, MARKER, bearbeiter_flags  # noqa: E402

out = {"daten": DATEN}
for task in ["E1", "E1b"]:
    tr, ca, te = laden(task)
    d = pd.concat([tr, ca, te])
    d = d.join(bearbeiter_flags(d[["key", "created"]]), on="key")
    text = (d["title"] + " " + d["desc"]).str.lower()
    for k, p in MARKER.items():
        d[f"m_{k}"] = text.str.contains(p, regex=True)
    r = {}
    for s in ["train", "cal", "test"]:
        x = d[d.split == s]
        r[s] = {"n": len(x),
                "bearbeiter_beim_anlegen_%": round(x["bearbeiter_beim_anlegen"].mean() * 100, 1),
                "bearbeiter_irgendwann_%": round(x["bearbeiter_irgendwann"].mean() * 100, 1),
                "bug_vorlage_%": round(x["f_template"].mean() * 100, 1),
                "klassen_%": (x["y"].value_counts(normalize=True) * 100).round(1).to_dict()}
    te = d[d.split == "test"]
    # Kreuztabellen auf dem Test: Klasse × Herkunft × Vorlage
    r["test_klasse_nach_herkunft_%"] = (pd.crosstab(te["bearbeiter_beim_anlegen"].map({True: "Bearbeiter", False: "Kunde"}),
                                                    te["y"], normalize="index") * 100).round(1).to_dict()
    g = (te.groupby([te["bearbeiter_beim_anlegen"].map({True: "Bearbeiter", False: "Kunde"}), "y"])["f_template"].mean() * 100).round(1)
    r["test_vorlage_nach_herkunft_und_klasse_%"] = {f"{a} / {b}": float(v) for (a, b), v in g.items()}
    r["test_marker_je_klasse_%"] = {k: (te.groupby("y")[f"m_{k}"].mean() * 100).round(1).to_dict() for k in MARKER}
    r["test_marker_je_herkunft_%"] = {k: (te.groupby(te["bearbeiter_beim_anlegen"].map({True: "Bearbeiter", False: "Kunde"}))[f"m_{k}"].mean() * 100).round(1).to_dict() for k in MARKER}
    out[task] = r
    print(task, r, "\n", flush=True)
print("gespeichert:", speichern(__file__, out))
