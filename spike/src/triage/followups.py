"""Folgeversuche aus den Befunden des Spikes (siehe BEFUNDE.md). Reine Auswertung vorhandener Vorhersagen, keine GPU.

V2  E1: Wie gut sind die Verfahren auf Tickets OHNE Bug-Vorlage (dort liegt die eigentliche KI-Aufgabe)?
V3  R1: Wie viel Fehler entfällt auf Verwechslungen innerhalb der Jira-Familie? (zweistufiges Routing)
V8  Kaskade: Stufe 1 (billig) → Stufe 2 (stark) → Mensch, nach erwarteten Fehlerkosten.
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
    res = {"V2_E1_ohne_vorlage": v2(), "V3_R1_jira_familie": v3(), "V4_uebereinstimmung_k1_llm": v4(), "V8_kaskade": v8()}
    (C.RESULTS / "folgeversuche.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=1, ensure_ascii=False))



# ---------------------------------------------------------------- V8 Kaskade
def _scaled(task, method):
    """Wahrscheinlichkeiten auf der Test-Stichprobe nach Temperature Scaling (Temperatur aus der Kalibrierungs-Stichprobe)."""
    from .metriken import skaliere, temperatur
    z = np.load(C.RESULTS / task / f"{method}.npz", allow_pickle=True)
    d = pd.read_parquet(C.TASKS_DIR / f"{task}.parquet")
    cl = list(z["classes"])
    cal = pd.DataFrame({"key": z["keys_cal"], "i": range(len(z["keys_cal"]))}).merge(d[["key", "y", "sample"]], on="key")
    cal = cal[cal["sample"] & cal["y"].isin(cl)]
    T = temperatur(z["P_cal"][cal["i"].to_numpy()], np.array([cl.index(v) for v in cal["y"]]))
    return pd.DataFrame({"key": z["keys_test"], "P": list(skaliere(z["P_test"], T))}), cl, T


def v8(stufen_kandidaten=None):
    """Kaskade Stufe 1 → Stufe 2 → Mensch. Ein Ticket bleibt auf einer Stufe, wenn deren erwartete Fehlerkosten
    der gewählten Klasse höchstens so hoch sind wie die Schwelle; sonst geht es weiter. Verglichen wird mit
    „nur Stufe 2 + Mensch“ und „nur Stufe 1 + Mensch“ bei derselben Kostenregel. Rechenzeit je Ticket aus den Läufen."""
    from .tasks import TASKS
    kand = stufen_kandidaten or {"E1": [("K1", "E2"), ("K1", "S1"), ("K1", "L1@qwen3-14b")],
                                 "R1": [("K1", "E2"), ("K1", "S1"), ("K1", "L2@qwen3-14b")],
                                 "R2": [("K1", "S1"), ("K1", "L2@qwen3-14b")],
                                 "D2": [("K4", "S1"), ("K1", "S1"), ("K4", "L2@qwen3-14b")]}
    out = {}
    for task, pairs in kand.items():
        t = TASKS[task]
        d = pd.read_parquet(C.TASKS_DIR / f"{task}.parquet")
        te = d[(d.split == "test") & d["sample"]][["key", "y"]]
        for a, b in pairs:
            if not ((C.RESULTS / task / f"{a}.npz").exists() and (C.RESULTS / task / f"{b}.npz").exists()):
                continue
            pa, cla, _ = _scaled(task, a)
            pb, clb, _ = _scaled(task, b)
            if cla != clb:
                continue
            x = te.merge(pa, on="key").merge(pb, on="key", suffixes=("_a", "_b"))
            x = x[x["y"].isin(cla)]
            Cm = t.kosten(cla)
            yi = np.array([cla.index(v) for v in x["y"]])
            Pa, Pb = np.vstack(x["P_a"]), np.vstack(x["P_b"])
            Ea, Eb = Pa @ Cm, Pb @ Cm           # erwartete Kosten je möglicher Entscheidung
            da, db = Ea.argmin(1), Eb.argmin(1)
            ea, eb = Ea.min(1), Eb.min(1)
            ms = {m: json.loads((C.RESULTS / task / f"{m}.json").read_text(encoding="utf-8"))["laufzeit"]["ms_je_ticket"] for m in (a, b)}
            h = t.mensch
            best = None
            for s1 in np.linspace(0, h, 11):          # Schwelle Stufe 1
                stay1 = ea <= s1
                stay2 = ~stay1 & (eb <= h)
                human = ~stay1 & ~stay2
                kosten = np.where(stay1, Cm[yi, da], np.where(stay2, Cm[yi, db], h))
                r = {"schwelle_stufe1": round(float(s1), 3), "stufe1_%": round(stay1.mean() * 100, 1), "stufe2_%": round(stay2.mean() * 100, 1),
                     "mensch_%": round(human.mean() * 100, 1), "kosten_je_100": round(float(kosten.mean() * 100), 1),
                     "ms_je_ticket": round(ms[a] + (~stay1).mean() * ms[b], 1)}
                if best is None or r["kosten_je_100"] < best["kosten_je_100"] or (r["kosten_je_100"] == best["kosten_je_100"] and r["ms_je_ticket"] < best["ms_je_ticket"]):
                    best = r
            nur = lambda E, D: np.where(E.min(1) <= h, Cm[yi, D], h)
            out[f"{task}:{a}→{b}"] = {"n": len(x), "temperaturen": None, "beste_kaskade": best,
                                      f"nur_{a}+Mensch": {"kosten_je_100": round(float(nur(Ea, da).mean() * 100), 1), "mensch_%": round(float((ea > h).mean() * 100), 1), "ms_je_ticket": ms[a]},
                                      f"nur_{b}+Mensch": {"kosten_je_100": round(float(nur(Eb, db).mean() * 100), 1), "mensch_%": round(float((eb > h).mean() * 100), 1), "ms_je_ticket": ms[b]}}
    return out


if __name__ == "__main__":
    main()
