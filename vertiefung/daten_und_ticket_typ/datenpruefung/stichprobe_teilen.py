"""Gemeinsame Stichprobe für das Team (Korrektur K2, ohne Änderung am Team-Code).

Problem: s01_daten.finish zieht die 1.000er-Stichproben (cal, test) mit rng.choice über Zeilenpositionen, und
twin_safe behält je Server/Cloud-Paar den Zwilling, der zuerst in der Tabelle steht. Beides hängt an der
Zeilenreihenfolge des Parquet-Exports. Jede Person, die selbst aus MongoDB exportiert, bekommt eine andere
Stichprobe; Werte auf der Stichprobe sind dann zwischen Personen nicht vergleichbar.

Lösung: Eine Person exportiert die Stichprobe als Liste (Zwillingsgruppe gid + key), alle anderen übernehmen sie.
Abgeglichen wird über gid, damit es auch klappt, wenn jemand den anderen Zwilling behalten hat.

  python stichprobe_teilen.py export  [csv]   # nach s01_daten: Liste schreiben
  python stichprobe_teilen.py apply   [csv]   # nach s01_daten: sample-Spalte in spike/work/tasks/*.parquet ersetzen
  python stichprobe_teilen.py check   [csv]   # nur vergleichen, nichts schreiben

Pfade zum Spike-Repository über umgebung.py (SPIKE_REPO, siehe README). apply ändert die Datensätze in spike/work/tasks.
apply muss nach jedem neuen s01_daten-Lauf wiederholt werden (s01 überschreibt die Datensätze)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import json
import sys
from pathlib import Path

import pandas as pd

from triage import config as C

TASKS = ["E1", "E1b", "E2", "R1", "R2", "R3", "D1", "D2", "D3"]  # E3: alle Anfragen sind Stichprobe, nichts zu teilen
STANDARD = Path(__file__).resolve().parent / "ergebnisse" / "stichprobe_schluessel.csv"


def export(pfad: Path):
    rows = []
    for t in TASKS:
        d = pd.read_parquet(C.TASKS_DIR / f"{t}.parquet", columns=["key", "gid", "split", "sample"])
        s = d[d["sample"]]
        rows.append(pd.DataFrame({"task": t, "split": s["split"].astype(str), "gid": s["gid"].astype(str), "key": s["key"].astype(str)}))
    out = pd.concat(rows).sort_values(["task", "split", "key"])
    pfad.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(pfad, index=False, encoding="utf-8")
    print(f"{len(out)} Zeilen → {pfad}")
    print(out.groupby(["task", "split"]).size().unstack().to_string())


def vergleich(pfad: Path, schreiben: bool):
    ref = pd.read_csv(pfad, dtype=str)
    bericht = {}
    for t in TASKS:
        f = C.TASKS_DIR / f"{t}.parquet"
        d = pd.read_parquet(f)
        r = ref[ref["task"] == t]
        gids = set(r["gid"])
        neu = d["gid"].astype(str).isin(gids) & d["split"].isin(["cal", "test"])
        alt = d["sample"].to_numpy()
        gleicher_key = d.loc[neu, "key"].astype(str).isin(set(r["key"])).sum()
        bericht[t] = {"liste": len(r), "gefunden": int(neu.sum()), "davon_gleicher_zwilling": int(gleicher_key),
                      "bisher_gleich_%": round(float((alt & neu.to_numpy()).sum() / max(len(r), 1) * 100), 1)}
        if schreiben:
            if int(neu.sum()) != len(r):
                raise SystemExit(f"{t}: {len(r) - int(neu.sum())} Gruppen der Liste fehlen in den eigenen Daten – nichts geschrieben.")
            d["sample"] = neu.to_numpy()
            d.to_parquet(f)
    print(json.dumps(bericht, indent=1, ensure_ascii=False))
    print("übernommen" if schreiben else "nur geprüft, nichts geschrieben")


if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "check"
    pfad = Path(sys.argv[2]) if len(sys.argv) > 2 else STANDARD
    {"export": lambda: export(pfad), "apply": lambda: vergleich(pfad, True), "check": lambda: vergleich(pfad, False)}[modus]()
