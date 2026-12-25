"""W26: Severity (D2) – K4 gegen die heutige Einstufung beim Anlegen statt gegen „immer Minor“.

Heutige Einstufung = Wert des Feldes „Symptom Severity“ beim Anlegen des Tickets, rekonstruiert aus der
Änderungshistorie wie in spike/DATEN.md Schritt 2: alter Wert (from_string) der ersten Änderung des Feldes
(früheste created, bei Gleichstand kleinste item_no); ohne Änderung gilt der Endwert (Label y).
Altes Schema wird auf das neue abgebildet: Critical → Severity 1, Major → Severity 2, Minor → Severity 3.

Kosten: Kostenmatrix aus spike/src/triage/tasks.py (Task D2), Kennzahl wie spike/src/triage/s03_laeufe.py
(kosten_mehrheit_je_100) und metriken.kosten (kostenoptimal nach Temperature Scaling auf der Kalibrierung).
Kein Modelllauf: K4-Wahrscheinlichkeiten aus spike/work/results/D2/K4.npz.

Start vom Repo-Ordner:  spike/.venv/Scripts/python.exe praesentation/nachrechnung/sev_ist_einstufung.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "spike" / "src"))
os.environ.setdefault("SPIKE_WORK", str(REPO / "spike" / "work"))
os.environ.setdefault("SPIKE_DATA", str(REPO / "analysis" / "data"))

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from triage import config as C  # noqa: E402
from triage.metriken import skaliere, temperatur  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

OUT = Path(__file__).resolve().parent / "sev_ist_einstufung.json"
ALT = {"Critical": "Severity 1 - Critical", "Major": "Severity 2 - Major", "Minor": "Severity 3 - Minor"}
CRIT, MINOR = "Severity 1 - Critical", "Severity 3 - Minor"
B, SEED = 2000, 42


def norm(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == "":
        return None
    v = str(v).strip()
    return ALT.get(v, v)


def r1(x):
    return round(float(x), 1)


def main():
    t = TASKS["D2"]
    d = pd.read_parquet(C.TASKS_DIR / "D2.parquet", columns=["key", "split", "sample", "y", "created"])
    tr, ca, te = d[d.split == "train"], d[d.split == "cal"], d[d.split == "test"]

    z = np.load(C.RESULTS / "D2" / "K4.npz", allow_pickle=True)
    cl = list(z["classes"])
    Cm = t.kosten(cl)
    assert list(z["keys_test"]) == te["key"].tolist() and list(z["keys_cal"]) == ca["key"].tolist()
    pos = {k: i for i, k in enumerate(cl)}
    yt = te["y"].map(pos).to_numpy()
    yc = ca["y"].map(pos).to_numpy()
    maj = tr["y"].value_counts().index[0]

    # --- Änderungshistorie: erste Änderung des Feldes je Ticket
    p = (C.PARQUET / "changelog_items.parquet").as_posix()
    keys = te["key"].tolist()
    ch = duckdb.sql(f"""select issue_key, created, item_no, from_string, to_string from '{p}'
                        where field = 'Symptom Severity'""").df()
    ch = ch[ch["issue_key"].isin(keys)].copy()
    ch["ts"] = pd.to_datetime(ch["created"], utc=True, errors="coerce", format="ISO8601")
    ch = ch.sort_values(["issue_key", "ts", "item_no"])
    first = ch.groupby("issue_key").head(1).set_index("issue_key")
    n_chg = ch.groupby("issue_key").size()

    x = te[["key", "sample", "y", "created"]].copy().reset_index(drop=True)
    x["hat_aenderung"] = x["key"].isin(first.index)
    x["anfang_roh"] = x["key"].map(first["from_string"])
    x["anfang"] = np.where(x["hat_aenderung"], x["anfang_roh"].map(norm), x["y"])
    x["anfang"] = x["anfang"].where(x["anfang"].notna(), None)
    x["leer"] = x["anfang"].isna()
    x["geaendert"] = ~x["leer"] & (x["anfang"] != x["y"])
    x["erste_aenderung_h"] = (x["key"].map(first["ts"]) - pd.to_datetime(x["created"], utc=True)).dt.total_seconds() / 3600
    unbekannt = sorted(set(x.loc[~x["leer"], "anfang"]) - set(cl))
    assert not unbekannt, unbekannt

    def kennz(m):
        s = x[m]
        n = len(s)
        crit = s["y"] == CRIT
        hoch = crit & s["geaendert"]
        leer_h = s.loc[s["leer"] & s["hat_aenderung"], "erste_aenderung_h"]
        return {
            "n": int(n),
            "leer_beim_anlegen": {"n": int(s["leer"].sum()), "anteil_%": r1(s["leer"].mean() * 100),
                                  "davon_erster_eintrag_binnen_1_min": int((leer_h <= 1 / 60).sum()),
                                  "davon_erster_eintrag_binnen_1_h": int((leer_h <= 1).sum()),
                                  "median_stunden_bis_erster_eintrag": r1(leer_h.median()) if len(leer_h) else None},
            "wert_geaendert_klasse": {"n": int(s["geaendert"].sum()), "anteil_%": r1(s["geaendert"].mean() * 100),
                                      "hinweis": "Anfangswert nicht leer und nach Abbildung aufs neue Schema ungleich Endwert"},
            "mit_irgendeinem_historieneintrag": {"n": int(s["hat_aenderung"].sum()),
                                                 "anteil_%": r1(s["hat_aenderung"].mean() * 100)},
            "nur_schema_umbenennung": int((s["hat_aenderung"] & ~s["leer"] & ~s["geaendert"]).sum()),
            "critical_endwert": int(crit.sum()),
            "critical_hochgestuft_aus_major_oder_minor": int(hoch.sum()),
            "critical_anfangs_leer": int((crit & s["leer"]).sum()),
            "critical_schon_beim_anlegen": int((crit & ~s["leer"] & ~s["geaendert"]).sum()),
            "kreuztabelle_anfang_x_endwert": pd.crosstab(s["anfang"].fillna("(leer)"), s["y"]).to_dict(),
        }

    # --- Kosten je Ticket
    def k4_kosten(mask_te, mask_ca):
        T = temperatur(z["P_cal"][mask_ca], yc[mask_ca])
        Ps = skaliere(z["P_test"][mask_te], T)
        dec = (Ps @ Cm).argmin(1)
        return Cm[yt[mask_te], dec], T

    out = {"definition": __doc__.split("\n\n")[1].replace("\n", " "),
           "kostenmatrix": {"zeilen_wahr_spalten_vorhersage": cl, "C": Cm.tolist()},
           "quellen": {"label": "spike/work/tasks/D2.parquet · y (Symptom Severity im Endzustand)",
                       "historie": "analysis/data/parquet/changelog_items.parquet · field = 'Symptom Severity', from_string",
                       "k4": "spike/work/results/D2/K4.npz · P_test, P_cal (Temperature Scaling wie metriken.bewerten)"}}
    rng = np.random.default_rng(SEED)
    for name, mte, mca in [("voll", np.ones(len(x), bool), np.ones(len(ca), bool)),
                           ("S1000", x["sample"].to_numpy(), ca["sample"].to_numpy())]:
        res = {"kennzahlen": kennz(mte)}
        yi = yt[mte]
        base = Cm[yi, pos[maj]]
        k4, T = k4_kosten(mte, mca)
        a = x.loc[mte, "anfang"]
        a_idx = a.map(pos).to_numpy()
        heute_a = Cm[yi, np.where(np.isnan(a_idx.astype(float)), pos[MINOR], a_idx).astype(int)]
        nl = a.notna().to_numpy()
        heute_b = Cm[yi[nl], a_idx[nl].astype(int)]
        res["kontrolle"] = {"immer_minor_je_100": r1(base.mean() * 100),
                            "k4_kostenoptimal_je_100": r1(k4.mean() * 100), "temperatur": round(T, 3)}
        res["heute_a_leer_als_minor"] = {"n": int(mte.sum()), "je_100": r1(heute_a.mean() * 100)}
        res["heute_b_leer_ausgeschlossen"] = {"n": int(nl.sum()), "je_100": r1(heute_b.mean() * 100),
                                             "k4_auf_gleicher_menge_je_100": r1(k4[nl].mean() * 100),
                                             "immer_minor_auf_gleicher_menge_je_100": r1(base[nl].mean() * 100)}
        for var, h, k in [("a", heute_a, k4), ("b", heute_b, k4[nl])]:
            diff = k - h
            n = len(diff)
            bs = np.array([diff[rng.integers(0, n, n)].mean() for _ in range(B)]) * 100
            res[f"bootstrap_k4_minus_heute_{var}"] = {
                "n": n, "differenz_je_100": r1(diff.mean() * 100),
                "ki95": [r1(np.percentile(bs, 2.5)), r1(np.percentile(bs, 97.5))],
                "ziehungen": B, "seed": SEED}
        out[name] = res
        print(name, json.dumps({k: v for k, v in res.items() if k != "kennzahlen"}, ensure_ascii=False))
        print(name, json.dumps({k: v for k, v in res["kennzahlen"].items() if k != "kreuztabelle_anfang_x_endwert"},
                               ensure_ascii=False))
        print(pd.crosstab(x.loc[mte, "anfang"].fillna("(leer)"), x.loc[mte, "y"], margins=True))

    ok = (out["voll"]["kontrolle"]["immer_minor_je_100"] == 62.6 and out["S1000"]["kontrolle"]["immer_minor_je_100"] == 63.2
          and out["voll"]["kontrolle"]["k4_kostenoptimal_je_100"] == 33.1
          and out["S1000"]["kontrolle"]["k4_kostenoptimal_je_100"] == 31.6)
    out["kontrolle_ok"] = bool(ok)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print("Kontrolle ok:", ok, "→", OUT)


if __name__ == "__main__":
    main()
