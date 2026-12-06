"""03 Vorlage maskiert: Wie viel von E1 ist nur Wiedererkennen der Vorlage?
K1 auf Originaltext gegen K1 auf Text ohne Vorlagen-Überschriften (Training und Test maskiert), dazu die Regel R.
Auswertung auf voller Testmenge, Stichprobe und Gruppen (Vorlage ja/nein, Kunde/Bearbeiter beim Anlegen)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import laden, speichern  # noqa: E402
from hilfen import DATEN, auswerten, bearbeiter_flags, maskieren  # noqa: E402
from triage.methods.k1_tfidf_lr import TfidfLR  # noqa: E402
from triage.methods.r_regel import Rule  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

TASK = "E1"
tr, ca, te = laden(TASK)
fl = bearbeiter_flags(te[["key", "created"]])
kunde = ~te["key"].map(fl["bearbeiter_beim_anlegen"]).to_numpy(dtype=bool)
vorl = (te["f_template"] == 1).to_numpy()
gruppen = {"mit Vorlage": vorl, "ohne Vorlage": ~vorl, "Kunde": kunde, "Bearbeiter": ~kunde,
           "Kunde ohne Vorlage": kunde & ~vorl}


def maskiert(d):
    d = d.copy()
    d["desc"] = maskieren(d["desc"])
    d["title"] = maskieren(d["title"])
    return d


out = {"daten": DATEN, "hinweis": "Gruppen auf voller Testmenge; ModernBERT nicht gerechnet (keine GPU-Umgebung)"}
for name, cls, f in [("R Regel", Rule, None), ("K1 Original", TfidfLR, None), ("K1 maskiert", TfidfLR, maskiert)]:
    a, b, c = (tr, ca, te) if f is None else (f(tr), f(ca), f(te))
    m = cls(TASKS[TASK]); m.fit(a, b)
    out[name] = auswerten(TASK, m, b, c, gruppen)
    print(name, out[name], flush=True)
# Wirkt die Maske? Anteil Test-Tickets, in denen nach Maskierung noch ein Marker steht
from hilfen import MASK  # noqa: E402
rest = maskiert(te)
out["marker_nach_maske_%"] = round(float((rest["title"] + " " + rest["desc"]).str.contains(MASK).mean() * 100), 2)
print("gespeichert:", speichern(__file__, out))
