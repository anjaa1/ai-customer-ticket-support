"""Verbindet diesen Ordner mit einer lokalen Kopie des Spike-Repositorys (nur lesend: Code und Daten).

Alle Skripte importieren zuerst dieses Modul. Es
  - findet das Spike-Repository: Umgebungsvariable SPIKE_REPO, sonst der Nachbarordner
    ../ai-customer-ticket-support-spike-methodenvergleich,
  - macht dessen Code importierbar (spike/src → `triage`, vertiefung → `basis`),
  - setzt SPIKE_DATA (analysis/data) und SPIKE_WORK (spike/work), falls nicht schon gesetzt.
Ergebnisse schreiben die Skripte immer in den eigenen Ordner `ergebnisse/`, nie in das Repository.
Ausnahme: `datenpruefung/stichprobe_teilen.py apply` ersetzt bewusst die Spalte `sample` in spike/work/tasks."""
from __future__ import annotations

import os
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
REPO = Path(os.environ.get("SPIKE_REPO", HIER.parent / "ai-customer-ticket-support-spike-methodenvergleich")).resolve()

for p in (REPO / "spike" / "src", REPO / "vertiefung"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
os.environ.setdefault("SPIKE_DATA", str(REPO / "analysis" / "data"))
os.environ.setdefault("SPIKE_WORK", str(REPO / "spike" / "work"))
os.environ.setdefault("PYTHONIOENCODING", "utf-8")

if not (REPO / "spike" / "src" / "triage").exists() and "triage" not in sys.modules:
    try:
        import triage  # noqa: F401  (z. B. im Docker-Worker über PYTHONPATH=/app/src)
    except ImportError:
        raise SystemExit(f"Spike-Code nicht gefunden unter {REPO}. SPIKE_REPO auf den Ordner des Spike-Repositorys setzen.")
