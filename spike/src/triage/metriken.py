"""Gemeinsame Auswertung für alle Verfahren (Regel, klassisches ML, Encoder, LLM).

Jedes Verfahren liefert für die Testtickets eine Wahrscheinlichkeitsmatrix P (Zeilen = Tickets, Spalten = Klassen).
Daraus berechnet `bewerten` dieselben Kennzahlen für alle:

1. Güte: Accuracy, Macro-F1, Precision und Recall je Klasse, Top-3.
2. Kalibrierung: ECE (15 Bereiche), Brier-Score, Zuverlässigkeitstabelle, AUROC der Konfidenz (trennt sie richtige
   von falschen Antworten?), optional nach Temperature Scaling auf einem eigenen Kalibrierungssplit.
3. Übergabe an den Menschen (Eskalation) je Schwelle: Anteil automatisch, Trefferquote der automatischen Fälle,
   berechtigte und unnötige Eskalationen, verpasste Fehler je 100 Tickets.
4. Kosten: Fehler sind unterschiedlich teuer (Kostenmatrix). Vergleich „wahrscheinlichste Klasse“ gegen
   „kostengünstigste Entscheidung“ (Bayes-Entscheidung über die Wahrscheinlichkeiten).
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.metrics import f1_score, precision_recall_fscore_support, roc_auc_score

SCHWELLEN = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95)


def ece(conf: np.ndarray, korrekt: np.ndarray, bins: int = 15) -> tuple[float, list]:
    kanten = np.linspace(0, 1, bins + 1)
    wert, tabelle = 0.0, []
    for lo, hi in zip(kanten[:-1], kanten[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            wert += m.mean() * abs(conf[m].mean() - korrekt[m].mean())
            tabelle.append({"bereich": f"{lo:.2f}–{hi:.2f}", "n": int(m.sum()),
                            "konfidenz": round(float(conf[m].mean()), 3), "trefferquote": round(float(korrekt[m].mean()), 3)})
    return round(float(wert), 4), tabelle


def temperatur(P_cal: np.ndarray, y_cal_idx: np.ndarray) -> float:
    """Temperature Scaling: eine Temperatur T, die die Log-Likelihood auf dem Kalibrierungssplit maximiert."""
    L = np.log(np.clip(P_cal, 1e-12, 1))

    def nll(T):
        Z = L / T
        Z -= Z.max(1, keepdims=True)
        lp = Z - np.log(np.exp(Z).sum(1, keepdims=True))
        return -lp[np.arange(len(y_cal_idx)), y_cal_idx].mean()

    return float(minimize_scalar(nll, bounds=(0.05, 20), method="bounded").x)


def skaliere(P: np.ndarray, T: float) -> np.ndarray:
    Z = np.log(np.clip(P, 1e-12, 1)) / T
    Z -= Z.max(1, keepdims=True)
    E = np.exp(Z)
    return E / E.sum(1, keepdims=True)


def eskalation(y_idx: np.ndarray, P: np.ndarray, schwellen=SCHWELLEN) -> list[dict]:
    """Tickets mit Konfidenz < Schwelle gehen an einen Menschen.
    berechtigt = eskaliertes Ticket wäre falsch gewesen; unnötig = Modell hätte richtig gelegen;
    verpasst = automatisch und falsch (der teure Fall, weil niemand mehr hinsieht)."""
    conf, pred = P.max(1), P.argmax(1)
    ok = pred == y_idx
    out = []
    for s in schwellen:
        auto = conf >= s
        esk = ~auto
        out.append({
            "schwelle": s,
            "automatisch_%": round(auto.mean() * 100, 1),
            "trefferquote_automatisch_%": round(ok[auto].mean() * 100, 1) if auto.any() else None,
            "eskaliert_je_100": round(esk.mean() * 100, 1),
            "davon_berechtigt_%": round((~ok[esk]).mean() * 100, 1) if esk.any() else None,
            "davon_unnoetig_%": round(ok[esk].mean() * 100, 1) if esk.any() else None,
            "verpasste_fehler_je_100": round((auto & ~ok).mean() * 100, 2),
            "anteil_aller_fehler_abgefangen_%": round((esk & ~ok).sum() / max((~ok).sum(), 1) * 100, 1),
        })
    return out


def kosten(y_idx: np.ndarray, P: np.ndarray, C: np.ndarray, mensch: float | None = None) -> dict:
    """C[wahr, vorhergesagt] = Kosten eines Fehlers. mensch = Kosten, wenn ein Mensch übernimmt (Eskalation)."""
    arg = P.argmax(1)
    erwartet = P @ C  # erwartete Kosten je möglicher Entscheidung
    bayes = erwartet.argmin(1)
    res = {"kosten_je_100_wahrscheinlichste_klasse": round(C[y_idx, arg].mean() * 100, 1),
           "kosten_je_100_kostenoptimal": round(C[y_idx, bayes].mean() * 100, 1)}
    if mensch is not None:
        min_exp = erwartet.min(1)
        abgabe = min_exp > mensch
        k = np.where(abgabe, mensch, C[y_idx, bayes])
        res.update({"kosten_je_100_mit_mensch": round(k.mean() * 100, 1),
                    "an_mensch_%": round(abgabe.mean() * 100, 1)})
    return res, bayes


def bewerten(y: np.ndarray, P: np.ndarray, klassen: np.ndarray, P_cal=None, y_cal=None,
             C: np.ndarray | None = None, mensch: float | None = None) -> dict:
    klassen = list(klassen)
    pos = {k: i for i, k in enumerate(klassen)}
    y_idx = np.array([pos.get(v, -1) for v in y])
    pred = P.argmax(1)
    ok = pred == y_idx
    pr, rc, f1, n = precision_recall_fscore_support(y_idx, pred, labels=range(len(klassen)), zero_division=0)
    Y = np.zeros_like(P)
    Y[np.arange(len(y_idx)), np.clip(y_idx, 0, None)] = 1
    conf = P.max(1)
    e, rel = ece(conf, ok)
    res = {
        "n_test": int(len(y)), "klassen": len(klassen),
        "accuracy": round(ok.mean(), 3),
        "macro_f1": round(f1_score(y_idx, pred, average="macro", labels=range(len(klassen)), zero_division=0), 3),
        "top3": round(float(np.mean([yi in np.argsort(-p)[:3] for yi, p in zip(y_idx, P)])), 3) if len(klassen) > 3 else None,
        "je_klasse": {k: {"precision": round(float(pr[i]), 3), "recall": round(float(rc[i]), 3), "n": int(n[i])}
                      for i, k in enumerate(klassen)},
        "kalibrierung": {"ece": e, "brier": round(float(((P - Y) ** 2).sum(1).mean()), 4),
                         "auroc_konfidenz": round(roc_auc_score(ok, conf), 3) if 0 < ok.mean() < 1 else None,
                         "zuverlaessigkeit": rel},
        "eskalation": eskalation(y_idx, P),
    }
    if P_cal is not None:
        yc = np.array([pos.get(v, -1) for v in y_cal])
        T = temperatur(P_cal[yc >= 0], yc[yc >= 0])
        Ps = skaliere(P, T)
        res["kalibrierung"]["temperatur"] = round(T, 3)
        res["kalibrierung"]["ece_nach_scaling"] = ece(Ps.max(1), Ps.argmax(1) == y_idx)[0]
        res["eskalation_nach_scaling"] = eskalation(y_idx, Ps)
        P = Ps
    if C is not None:
        res["kosten"], _ = kosten(y_idx, P, C, mensch)
    return res
