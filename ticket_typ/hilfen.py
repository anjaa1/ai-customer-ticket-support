"""Hilfen für die Vertiefung Ticket-Typ: Bearbeiterkonto (zeitlich korrekt), Vorlagen-Marker, Auswertung je Gruppe."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from basis import C, bewerte, kurz  # noqa: E402

DATEN = "eigener Export 29.11.2026 (Standard-Import, Zeilenreihenfolge ≠ Original-Spike, Stichprobe daher anders als im Spike)"
STAFF_FIELDS = ("status", "resolution", "Component", "priority", "assignee", "issuetype")

# Strukturmarker typischer Vorlagen (Bug-Vorlage und Atlassians Suggestion-/Summary-Vorlage)
MARKER = {
    "steps_to_reproduce": r"steps to reproduce",
    "expected_result": r"expected (?:result|behaviou?r)",
    "actual_result": r"actual (?:result|behaviou?r)",
    "h3_summary": r"h[1-6]\.\s*(?:issue )?summary",
    "problem_definition": r"problem definition",
    "suggested_solution": r"suggested solution",
    "why_important": r"why this is important",
    "workaround": r"h[1-6]\.\s*workaround|\*workaround\*",
    "environment_heading": r"h[1-6]\.\s*environment",
    "notes_heading": r"h[1-6]\.\s*notes",
}
MASK = re.compile("|".join(f"(?:{p})" for p in MARKER.values()), re.I)
WIKI_HEAD = re.compile(r"\bh[1-6]\.\s*", re.I)


def maskieren(s: pd.Series) -> pd.Series:
    """Entfernt Vorlagen-Überschriften und Wiki-Überschriftsmarker; der freie Text bleibt."""
    s = s.fillna("").astype(object).map(lambda t: MASK.sub(" ", t))
    return s.map(lambda t: WIKI_HEAD.sub(" ", t))


def bearbeiter_flags(keys_created: pd.DataFrame) -> pd.DataFrame:
    """Je Ticket: Hatte der Melder BEIM ANLEGEN schon eine Bearbeiterrolle (zeitlich korrekt)?
    Bearbeiterrolle = hat vor diesem Zeitpunkt an einem fremden Ticket Status, Lösung, Komponente, Priorität,
    Bearbeiter oder Typ geändert. Zum Vergleich die EDA-Definition über die gesamte Historie (inkl. Zukunft).
    keys_created: Spalten key, created (tz-aware)."""
    P = C.PARQUET
    core = pd.read_parquet(P / "issues_core.parquet", columns=["key", "reporter", "assignee"]).drop_duplicates("key")
    con = duckdb.connect()
    con.register("core", core[["key", "reporter"]].astype(object))
    first = con.execute(f"""
        select c.author, min(c.created) t from '{(P / 'changelog_items.parquet').as_posix()}' c
        join core on c.issue_key = core.key
        where c.field in {STAFF_FIELDS} and c.author is not null and c.author <> coalesce(core.reporter, '')
        group by 1""").df()
    first["t"] = pd.to_datetime(first["t"], utc=True, format="ISO8601")
    t_staff = first.set_index("author")["t"]
    ever = set(first["author"]) | set(core["assignee"].dropna())
    d = keys_created.merge(core[["key", "reporter"]], on="key", how="left")
    ts = d["reporter"].map(t_staff)
    d["bearbeiter_beim_anlegen"] = (ts.notna() & (ts < d["created"])).to_numpy()
    d["bearbeiter_irgendwann"] = d["reporter"].isin(ever).to_numpy()
    return d.set_index("key")[["bearbeiter_beim_anlegen", "bearbeiter_irgendwann"]]


def rangmasse(task, modell, test) -> dict:
    """AUROC für die positive Klasse und „10 % markiert“: Anteil berechtigt (Präzision) / erkannt (Recall)."""
    from sklearn.metrics import roc_auc_score
    from triage.tasks import TASKS
    t = TASKS[task]
    pos = t.dringend[0] if t.dringend else sorted(modell.classes_)[-1]
    p = modell.predict_proba(test)[:, list(modell.classes_).index(pos)]
    y = (test["y"] == pos).to_numpy()
    if y.all() or not y.any():
        return {"positiv": pos}
    k = max(1, int(round(len(p) * 0.10)))
    top = np.argsort(-p, kind="stable")[:k]
    return {"positiv": pos, "auroc": round(float(roc_auc_score(y, p)), 3),
            "top10_praezision_%": round(float(y[top].mean() * 100), 1), "top10_recall_%": round(float(y[top].sum() / y.sum() * 100), 1),
            "basisrate_%": round(float(y.mean() * 100), 1)}


def auswerten(task, modell, cal, test, gruppen: dict[str, np.ndarray] | None = None) -> dict:
    """Volle Testmenge, Stichprobe und optional Teilgruppen der vollen Testmenge."""
    out = {"test": {**kurz(bewerte(task, modell, cal, test, stichprobe=False)), **rangmasse(task, modell, test)},
           "stichprobe": kurz(bewerte(task, modell, cal, test))}
    for name, m in (gruppen or {}).items():
        sub = test[m]
        out[f"gruppe {name}"] = {"n": int(len(sub)), **kurz(bewerte(task, modell, cal, sub, stichprobe=False)),
                                 **rangmasse(task, modell, sub)}
    return out
