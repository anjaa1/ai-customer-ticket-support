"""KOPIE (Rolle A, Schritt 3) von vertiefung/C1_02_kostenmatrix_sensitivitaet.py (origin/spike/methodenvergleich c11ba86).
Aenderungen: (1) ROOT = Repo-Ordner, OUT = praesentation/nachrechnung/. (2) Option --voll: volle Testmenge
(4.020) und volle Kalibrierung (3.900) statt Stichprobe; die 1.000er-Pruefung entfaellt dann.
(3) Zusaetzlich gepaarter Bootstrap fuer Baseline minus K4 kostenoptimal (ohne Pruefoption).
Rechenlogik, Szenarien und Kostenmatrix unveraendert.

C1 Severity: vorab definierte Kosten-Sensitivitaet + gepaarter Bootstrap.

Benutzung: Dieses Skript in das Repository-Verzeichnis legen und dort ausfuehren:
    python C1_02_kostenmatrix_sensitivitaet.py

Voraussetzungen:
- spike/work/tasks/D2.parquet (nicht im ZIP enthalten; aus dem Spike rekonstruieren)
- spike/work/results/D2/K4.npz (im ZIP enthalten)
- Python-Bibliotheken numpy, pandas, scipy, pyarrow.

Verglichen wird auf *derselben* Stichprobe von 1.000 Bugs aus dem Testjahr 2021.
Temperaturkalibrierung verwendet nur den separaten Kalibrierungssplit (2020).
Die Bootstrap-Intervalle sind bedingt auf das bereits trainierte Modell und
beruecksichtigen keine Unsicherheit durch erneutes Modelltraining.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

ROOT = Path(__file__).resolve().parents[2]
VOLL = "--voll" in sys.argv
MENGE = "voll" if VOLL else "stichprobe"
PARQUET = ROOT / "spike/work/tasks/D2.parquet"
PRED = ROOT / "spike/work/results/D2/K4.npz"
OUT = ROOT / "praesentation/nachrechnung"
SEED = 42
B = 2000
ORDER = ["Severity 1 - Critical", "Severity 2 - Major", "Severity 3 - Minor"]

# Vorab definierte, nachvollziehbare Szenarien; alle Angaben in Kosteneinheiten.
SCENARIOS = [
    dict(name="S0_Original", critical_under=5.0, major_under=2.0, over=0.5, review=1.0),
    dict(name="S1_geringer_Schaden", critical_under=2.5, major_under=1.0, over=0.5, review=1.0),
    dict(name="S2_hoher_Schaden", critical_under=10.0, major_under=4.0, over=0.5, review=1.0),
    dict(name="S3_teure_Pruefung", critical_under=5.0, major_under=2.0, over=0.5, review=2.0),
    dict(name="S4_guenstige_Pruefung", critical_under=5.0, major_under=2.0, over=0.5, review=0.5),
    dict(name="S5_hohe_Uebertriagekosten", critical_under=5.0, major_under=2.0, over=1.0, review=1.0),
]


def align_predictions(keys, proba, selected, classes):
    """Ordnet P ueber Ticket-Keys zu, anstatt blind auf Zeilenpositionen zu vertrauen."""
    if len(set(map(str, keys))) != len(keys):
        raise ValueError("Nicht eindeutige Prognose-Keys")
    idx = {str(k): i for i, k in enumerate(keys)}
    names = selected["key"].astype(str).tolist()
    missing = [k for k in names if k not in idx]
    if missing:
        raise ValueError(f"{len(missing)} Tickets fehlen in Prognose-Datei (z. B. {missing[:2]})")
    if not set(selected["y"].astype(str)).issubset(set(classes)):
        raise ValueError("Unbekannte Severity-Klasse in den Labels")
    return proba[[idx[k] for k in names]]


def temperature(p_cal, yi_cal):
    """Originalem Spike entsprechend NLL-optimaler Temperature Scaling auf Cal-Split."""
    logp = np.log(np.clip(p_cal, 1e-12, 1))
    def nll(t):
        z = logp / t
        z -= z.max(axis=1, keepdims=True)
        z -= np.log(np.exp(z).sum(axis=1, keepdims=True))
        return -z[np.arange(len(yi_cal)), yi_cal].mean()
    return float(minimize_scalar(nll, bounds=(0.05, 20), method="bounded").x)


def scale(p, t):
    z = np.log(np.clip(p, 1e-12, 1)) / t
    z -= z.max(axis=1, keepdims=True)
    q = np.exp(z)
    return q / q.sum(axis=1, keepdims=True)


def cost_matrix(classes, critical_under, major_under, over):
    """C[wahr, Entscheidung], kompatibel mit tasks.py: pro Severity-Stufe."""
    # Hoehere Werte stehen fuer hoehere Severity.
    severity = {name: 2 - i for i, name in enumerate(ORDER)}
    down = {ORDER[0]: critical_under, ORDER[1]: major_under, ORDER[2]: 0.0}
    C = np.zeros((len(classes), len(classes)), float)
    for i, truth in enumerate(classes):
        for j, action in enumerate(classes):
            d = severity[truth] - severity[action]
            C[i, j] = d * down[truth] if d > 0 else (-d * over)
    return C


def wilson(success, total, z=1.959963984540054):
    if total == 0:
        return [None, None]
    p = success / total
    den = 1 + z*z/total
    cen = (p + z*z/(2*total))/den
    half = z*np.sqrt(p*(1-p)/total + z*z/(4*total*total))/den
    return [float(cen-half), float(cen+half)]


def bootstrap_delta(base_ticket, model_ticket, b=B, seed=SEED):
    """Gepaarter Ticket-Bootstrap der Einsparung in Kosteneinheiten pro 100 Tickets."""
    rng = np.random.default_rng(seed)
    diff = np.asarray(base_ticket) - np.asarray(model_ticket)
    n = len(diff)
    res = np.empty(b)
    for i in range(b):
        sampled = rng.integers(0, n, size=n)
        res[i] = diff[sampled].mean() * 100
    return [float(v) for v in np.quantile(res, [0.025, 0.975])]


def main():
    if not PARQUET.is_file():
        raise SystemExit(
            f"FEHLT: {PARQUET}\n"
            "Die ZIP enthaelt Prognosen und aggregierte Ergebnisse, aber NICHT die "
            "Ticket-Labels aus spike/work/tasks/D2.parquet. Bitte diese per "
            "s01_daten erzeugen bzw. vom Team einholen. Ohne Labels koennen "
            "Kosten-Szenarien nicht ehrlich nachgerechnet werden."
        )
    if not PRED.is_file():
        raise SystemExit(f"FEHLT: {PRED}")
    df = pd.read_parquet(PARQUET)
    for col in ["key", "y", "split", "sample"]:
        if col not in df:
            raise ValueError(f"Spalte fehlt: {col}")
    sel = (lambda m: m) if VOLL else (lambda m: m & df["sample"])
    cal = df[sel(df["split"] == "cal")].copy()
    test = df[sel(df["split"] == "test")].copy()
    if not VOLL and len(test) != 1000:
        raise ValueError(f"Erwartet: 1000 Stichproben-Tickets; erhalten: {len(test)}")

    z = np.load(PRED, allow_pickle=True)
    classes = [str(x) for x in z["classes"]]
    assert set(classes) == set(ORDER), classes
    pcal = align_predictions(z["keys_cal"], z["P_cal"], cal, classes)
    ptest = align_predictions(z["keys_test"], z["P_test"], test, classes)
    to_idx = {v: i for i, v in enumerate(classes)}
    ycal = np.array([to_idx[v] for v in cal["y"]], dtype=int)
    ytest = np.array([to_idx[v] for v in test["y"]], dtype=int)
    t = temperature(pcal, ycal)
    p = scale(ptest, t)
    minor = to_idx[ORDER[2]]
    critical = to_idx[ORDER[0]]

    rows = []
    for s in SCENARIOS:
        C = cost_matrix(classes, s["critical_under"], s["major_under"], s["over"])
        base = C[ytest, minor]
        argmax = C[ytest, p.argmax(axis=1)]
        expcost = p @ C
        bayes = expcost.argmin(axis=1)
        risk = expcost.min(axis=1)
        pure = C[ytest, bayes]
        # Die Annahme 'Pruefung korrigiert jeden Fehler' ist eine IDEALISIERTE Untergrenze.
        review = risk > s["review"]
        with_review = np.where(review, s["review"], pure)
        row = dict(
            name=s["name"],
            critical_under=s["critical_under"], major_under=s["major_under"],
            over=s["over"], review=s["review"],
            n_test=len(ytest), temperature=round(t, 4),
            baseline=round(100*base.mean(), 2),
            k4_argmax=round(100*argmax.mean(), 2),
            k4_kostenoptimal=round(100*pure.mean(), 2),
            k4_mit_pruefung=round(100*with_review.mean(), 2),
            pruefanteil_pct=round(100*review.mean(), 2),
            ersparnis_kostenoptimal=round(100*(base.mean()-pure.mean()), 2),
            ersparnis_mit_pruefung=round(100*(base.mean()-with_review.mean()), 2),
            delta_ci95=bootstrap_delta(base, with_review),
            delta_ci95_kostenoptimal=bootstrap_delta(base, pure),
        )
        rows.append(row)

    # Unabhaengige, budgetgebundene Checkliste: top 5% nach P(Critical)
    k = round(0.05*len(ytest))
    selected = np.argsort(-p[:, critical])[:k]
    ycrit = ytest == critical
    hits = int(ycrit[selected].sum())
    totalcrit = int(ycrit.sum())
    review_list = dict(
        markiert=k, n_test=len(ytest), kritische_tickets=totalcrit,
        erkannte_kritische=hits,
        precision=hits/k, recall=hits/totalcrit,
        precision_ci95_wilson=wilson(hits, k),
        recall_ci95_wilson=wilson(hits, totalcrit),
        recall_zufaellige_auswahl_erwartet=0.05,
    )
    output = dict(metadata={"menge": MENGE, "test_year": 2021, "bootstrap_B": B, "seed": SEED,
                            "calibration_year": 2020, "classes": classes,
                            "limitation": "Konfidenzintervalle bedingt auf fixiertes Modell"},
                  szenarien=rows, pruefliste_5_prozent=review_list)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f"c1_sensitivitaet_{MENGE}.json").write_text(json.dumps(output, indent=2, ensure_ascii=False))
    with (OUT/f"c1_sensitivitaet_{MENGE}.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter=";")
        w.writeheader(); w.writerows(rows)
    print(json.dumps(output, indent=2, ensure_ascii=False))
    print("\nGespeichert in", OUT)
    print("Achtung: Eine reale Expertenpruefung ist nicht zwingend fehlerfrei. "
          "Die Mensch-Option in den Sensitivitaeten ist eine ideale Annahme.")

if __name__ == "__main__":
    main()
