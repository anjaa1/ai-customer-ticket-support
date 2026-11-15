"""Folgeversuche aus den Befunden des Spikes (siehe BEFUNDE.md). Reine Auswertung vorhandener Vorhersagen, keine GPU.

V2  E1: Wie gut sind die Verfahren auf Tickets OHNE Bug-Vorlage (dort liegt die eigentliche KI-Aufgabe)?
V3  R1: Wie viel Fehler entfällt auf Verwechslungen innerhalb der Jira-Familie? (zweistufiges Routing)
V4  Übereinstimmung als Automatisierungsregel: Wenn K1 und LLM dasselbe sagen, automatisch; sonst Mensch.
    Wie viele Tickets laufen dann automatisch, mit welcher Trefferquote?

Aufruf:  python -m triage.followups      Ergebnis: /work/results/folgeversuche.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from . import config as C

JIRA_FAMILIE = {"Jira", "Jira Software", "Jira Service Management", "Advanced Roadmaps"}


def preds(task: str, method: str):
    p = C.RESULTS / task / f"{method}.npz"
    if not p.exists():
        return None
    z = np.load(p, allow_pickle=True)
    cl = list(z["classes"])
    return pd.DataFrame({"key": z["keys_test"], "pred": [cl[i] for i in z["P_test"].argmax(1)], "conf": z["P_test"].max(1)})


def methods(task: str):
    return sorted(Path(C.RESULTS / task).glob("*.npz")) if (C.RESULTS / task).exists() else []


def v2():
    d = pd.read_parquet(C.TASKS_DIR / "E1.parquet")
    te = d[(d.split == "test") & d["sample"]][["key", "y", "f_template"]]
    out = {}
    for p in methods("E1"):
        m = p.stem
        x = te.merge(preds("E1", m), on="key")
        ohne = x[x.f_template == 0]
        out[m] = {"n_ohne_vorlage": len(ohne), "macro_f1_ohne_vorlage": round(f1_score(ohne.y, ohne.pred, average="macro"), 3),
                  "macro_f1_mit_vorlage": round(f1_score(x[x.f_template == 1].y, x[x.f_template == 1].pred, average="macro"), 3)}
    return out


def v3():
    d = pd.read_parquet(C.TASKS_DIR / "R1.parquet")
    te = d[(d.split == "test") & d["sample"]][["key", "y"]]
    grp = lambda s: s.where(~s.isin(JIRA_FAMILIE), "Jira-Familie")
    out = {}
    for p in methods("R1"):
        x = te.merge(preds("R1", p.stem), on="key")
        wrong = x.y != x.pred
        within = wrong & x.y.isin(JIRA_FAMILIE) & x.pred.isin(JIRA_FAMILIE)
        out[p.stem] = {"accuracy": round(float((~wrong).mean()), 3),
                       "accuracy_stufe1_jira_familie_zusammen": round(float((grp(x.y) == grp(x.pred)).mean()), 3),
                       "anteil_fehler_innerhalb_jira_familie_%": round(float(within.sum() / max(wrong.sum(), 1) * 100), 1)}
    return out


def v4():
    out = {}
    for task in ["E1", "R1", "R2", "D2", "D1"]:
        d = pd.read_parquet(C.TASKS_DIR / f"{task}.parquet")
        te = d[(d.split == "test") & d["sample"]][["key", "y"]]
        base = preds(task, "K1")
        if base is None:
            continue
        for p in methods(task):
            if not p.stem.startswith("L"):
                continue
            x = te.merge(base, on="key").merge(preds(task, p.stem), on="key", suffixes=("_k1", "_llm"))
            agree = x.pred_k1 == x.pred_llm
            out[f"{task}:K1+{p.stem}"] = {
                "automatisch_%": round(float(agree.mean() * 100), 1),
                "trefferquote_automatisch_%": round(float((x.pred_k1[agree] == x.y[agree]).mean() * 100), 1) if agree.any() else None,
                "trefferquote_K1_allein_%": round(float((x.pred_k1 == x.y).mean() * 100), 1),
                "trefferquote_K1_bei_gleicher_abdeckung_%": _k1_same_coverage(x, agree.mean()),
            }
    return out


def _k1_same_coverage(x, share):
    """Vergleich: K1 automatisiert dieselbe Menge Tickets, gewählt nach eigener Konfidenz."""
    n = int(round(share * len(x)))
    if n == 0:
        return None
    top = x.sort_values("conf_k1", ascending=False).head(n)
    return round(float((top.pred_k1 == top.y).mean() * 100), 1)


def main():
    res = {"V2_E1_ohne_vorlage": v2(), "V3_R1_jira_familie": v3(), "V4_uebereinstimmung_k1_llm": v4()}
    (C.RESULTS / "folgeversuche.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
