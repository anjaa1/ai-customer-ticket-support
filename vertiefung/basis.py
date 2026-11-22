"""Gemeinsame Hilfen für alle Vertiefungen: Spike-Code einbinden, Datensatz laden, wie im Spike bewerten."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "spike" / "src"))
os.environ.setdefault("SPIKE_WORK", str(REPO / "spike" / "work"))
os.environ.setdefault("SPIKE_DATA", str(REPO / "analysis" / "data"))

import pandas as pd  # noqa: E402

from triage import config as C  # noqa: E402
from triage.metriken import bewerten  # noqa: E402
from triage.tasks import TASKS  # noqa: E402


def laden(task_id: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Training, Kalibrierung, Test aus spike/work/tasks/<Aufgabe>.parquet (erzeugt von s01_daten)."""
    d = pd.read_parquet(C.TASKS_DIR / f"{task_id}.parquet")
    return d[d.split == "train"], d[d.split == "cal"], d[d.split == "test"]


def bewerte(task_id: str, modell, cal: pd.DataFrame, test: pd.DataFrame, stichprobe: bool = True) -> dict:
    """Bewertet ein trainiertes Verfahren wie im Spike: Stichprobe, Kostenmatrix, Kalibrierung."""
    t = TASKS[task_id]
    if stichprobe:
        cal, test = cal[cal["sample"]], test[test["sample"]]
    test = test[test["y"].isin(modell.classes_)]
    return bewerten(test["y"].to_numpy(), modell.predict_proba(test), modell.classes_,
                    modell.predict_proba(cal), cal["y"].to_numpy(), C=t.kosten(modell.classes_), mensch=t.mensch)


def kurz(r: dict) -> dict:
    """Die vier Kennzahlen, die wir in den README-Tabellen nennen."""
    return {"macro_f1": float(r["macro_f1"]), "accuracy": float(r["accuracy"]),
            "fehlerkosten_je_100": float(r["kosten"]["kosten_je_100_kostenoptimal"]), "ece": r["kalibrierung"]["ece"]}


def spike_ergebnis(task_id: str, verfahren: str) -> dict | None:
    """Ergebnis eines Spike-Laufs aus spike/work/results, falls vorhanden."""
    p = C.RESULTS / task_id / f"{verfahren}.json"
    return kurz(json.loads(p.read_text(encoding="utf-8"))["stichprobe"]) if p.exists() else None


def speichern(skript: str, daten: dict) -> Path:
    """Schreibt ergebnisse/<Skriptname>.json in den Ordner der Vertiefung."""
    p = Path(skript).resolve()
    out = p.parent / "ergebnisse" / f"{p.stem}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(daten, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    return out
