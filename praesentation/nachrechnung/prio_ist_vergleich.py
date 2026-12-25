"""Priorität (D1): Modell Text + Kontext gegen den Ticketstand zum selben Zeitpunkt t nach dem Anlegen.

Frage: Vergleichen wir das Modell mit dem Richtigen? Bisher stand das Modell gegen „immer Low“. Hier zusätzlich:
(a) Ticketstand: Priorität, die zum Zeitpunkt Anlegen + t im Ticket steht. Rekonstruiert aus
    changelog_items (field = 'priority') wie signale._as_of mit skipna=False: letzter to_string mit created ≤ t
    (Sortierung created, item_no), sonst from_string der ersten Änderung, sonst Endwert (Label y).
    Altes Schema → neues wie spike/DATEN.md Schritt 2 (Blocker → Highest, Critical → High, Major → Medium,
    Minor/Trivial → Low). Leerer Wert (NaN) = Standardwert Low (Anzahl wird ausgewiesen).
(b) Modell Text + Kontext(t): gleicher Code wie vertiefung/prioritaet_fix/04_robustheit.py (K1_FIX=1, korrigiert),
    Kosten je Ticket nach Temperature Scaling, kostenoptimale Entscheidung.
(c) Regel nur aus der Zahl verknüpfter Support-Fälle zum Zeitpunkt t (signale.Signale.merkmale(t)[:, 0], roh):
    Anzahl ≥ s_Highest → Highest, sonst ≥ s_High → High, sonst ≥ s_Medium → Medium, sonst Low
    (s_Highest ≥ s_High ≥ s_Medium; „nie“ erlaubt). Schwellen kostenminimal auf Training 2015–2019
    bzw. auf Kalibrierung 2020 gewählt, ausgewertet auf Test 2021. Keine Schwellenwahl auf dem Test.
(d) Kombination: Ticketstand, wo er zum Zeitpunkt t nicht mehr Low ist; sonst Entscheidung des Modells (b).

Label: Priorität im Endzustand (spike/work/tasks/D1.parquet · y). Kosten: spike/src/triage/tasks.py, Task D1.
Bootstrap: gepaart, 2.000 Ziehungen, Seed 42, je Zeitpunkt dieselben Indizes für alle Differenzen.

Start vom Repo-Ordner:  K1_FIX=1 spike/.venv/Scripts/python.exe praesentation/nachrechnung/prio_ist_vergleich.py
(das Skript setzt K1_FIX=1 selbst).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ["K1_FIX"] = "1"
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "vertiefung" / "prioritaet_fix"))
from signale import Signale, lgbm, K1_FIX  # noqa: E402

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from triage import config as C  # noqa: E402
from triage.metriken import skaliere, temperatur  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

assert K1_FIX
OUT = Path(__file__).resolve().parent / "prio_ist_vergleich.json"
T = TASKS["D1"]
STUNDEN = [0, 24, 48, 168]
ALT = {"Blocker": "Highest", "Critical": "High", "Major": "Medium", "Minor": "Low", "Trivial": "Low"}
B, SEED = 2000, 42
SOLL = {"immer_low": 50.9, "text_kontext_0h": 48.0, "text_kontext_24h": 41.9, "text_kontext_48h": 39.1, "text_kontext_168h": 34.2}


def r1(x):
    return round(float(x), 1)


def modell_kosten(X, y, tr, ca, te, Cm, cl):
    """Wie 04_robustheit.kosten_je_ticket, liefert zusätzlich die Entscheidung je Test-Ticket."""
    m = lgbm(C.SEED).fit(X[tr], y[tr])
    assert list(m.classes_) == cl
    yc = np.array([cl.index(v) for v in y[ca]])
    yt = np.array([cl.index(v) for v in y[te]])
    P = skaliere(m.predict_proba(X[te]), temperatur(m.predict_proba(X[ca]), yc))
    dec = (P @ Cm).argmin(1)
    return Cm[yt, dec], dec


def ticketstand(d: pd.DataFrame, ch: pd.DataFrame, h: float) -> tuple[pd.Series, int]:
    """Priorität zum Zeitpunkt Anlegen + h (Logik wie signale._as_of, skipna=False)."""
    c0 = d.set_index("key")["created"]
    x = ch.copy()
    lim = x["issue_key"].map(c0) + pd.Timedelta(hours=h)
    before = x[x["ts"] <= lim].groupby("issue_key")["to_v"].last(skipna=False)
    first_from = x.groupby("issue_key")["from_v"].first(skipna=False)
    val = pd.Series(d["y"].to_numpy(), index=d["key"], dtype=object)
    has = first_from.index.intersection(val.index)
    val.loc[has] = first_from.reindex(has).to_numpy()
    idx = before.index.intersection(val.index)
    val.loc[idx] = before.reindex(idx).to_numpy()
    leer = int(val.isna().sum())
    return val.fillna("Low"), leer


def regel_kosten(cnt, yi, Cm, cl, grid):
    """Kosten je Ticket der Schwellenregel für alle monotonen Schwellen-Tripel; liefert (bestes Tripel, Mittel)."""
    iH, ih, im, il = cl.index("Highest"), cl.index("High"), cl.index("Medium"), cl.index("Low")
    best = None
    for a in grid:              # s_Highest
        for b in grid:          # s_High
            if b > a:
                continue
            for c in grid:      # s_Medium
                if c > b:
                    continue
                dec = np.where(cnt >= a, iH, np.where(cnt >= b, ih, np.where(cnt >= c, im, il)))
                k = Cm[yi, dec].mean()
                if best is None or k < best[1] - 1e-12:
                    best = ((a, b, c), k)
    return best


def regel_anwenden(cnt, s, cl):
    a, b, c = s
    return np.where(cnt >= a, cl.index("Highest"), np.where(cnt >= b, cl.index("High"),
                    np.where(cnt >= c, cl.index("Medium"), cl.index("Low"))))


def main():
    s = Signale()
    d = s.d
    sp, y = d["split"].to_numpy(), d["y"].to_numpy()
    tr, ca, te = sp == "train", sp == "cal", sp == "test"
    cl = sorted(set(y))
    Cm = T.kosten(np.array(cl))
    pos = {k: i for i, k in enumerate(cl)}
    yi_all = np.array([pos[v] for v in y])
    yt = yi_all[te]
    n = int(te.sum())

    # Änderungshistorie Priorität
    p = (C.PARQUET / "changelog_items.parquet").as_posix()
    ch = duckdb.sql(f"select issue_key, created, item_no, from_string, to_string from '{p}' where field = 'priority'").df()
    ch = ch[ch["issue_key"].isin(set(d["key"]))].copy()
    ch["ts"] = pd.to_datetime(ch["created"], utc=True, format="ISO8601")
    ch = ch.sort_values(["issue_key", "ts", "item_no"])
    ch["from_v"] = ch["from_string"].map(lambda v: ALT.get(v, v) if isinstance(v, str) else None)
    ch["to_v"] = ch["to_string"].map(lambda v: ALT.get(v, v) if isinstance(v, str) else None)
    unb = sorted((set(ch["from_v"].dropna()) | set(ch["to_v"].dropna())) - set(cl))
    assert not unb, unb

    dte = d[te]
    st_end, _ = ticketstand(dte, ch, 100_000)
    konsistenz_endwert = float((st_end.to_numpy() == y[te]).mean())
    st0, leer0 = ticketstand(dte, ch, 0)
    cte = ch[ch["issue_key"].isin(set(dte["key"]))]
    dt_h = (cte["ts"] - cte["issue_key"].map(dte.set_index("key")["created"])).dt.total_seconds() / 3600

    # Kontrollen
    Z = s.text()
    immer_low = Cm[yt, pos["Low"]]
    kontrolle = {"immer_low_je_100": r1(immer_low.mean() * 100)}
    F, mod = {}, {}
    for h in STUNDEN:
        F[h] = s.merkmale(h)
        mod[h] = modell_kosten(np.hstack([Z, np.log1p(F[h])]), y, tr, ca, te, Cm, cl)
        kontrolle[f"text_kontext_{h}h_je_100"] = r1(mod[h][0].mean() * 100)
        print("Modell", h, "h:", kontrolle[f"text_kontext_{h}h_je_100"], flush=True)
    abw = {k.replace("_je_100", ""): r1(v - SOLL[k.replace("_je_100", "")]) for k, v in kontrolle.items()}
    kontrolle_ok = abs(abw["immer_low"]) <= 0.2 and abs(abw["text_kontext_48h"]) <= 0.2
    print("Kontrolle:", kontrolle, "Abweichung:", abw, "ok:", kontrolle_ok, flush=True)
    out = {"definition": __doc__.strip(),
           "quellen": {"label": "spike/work/tasks/D1.parquet · y (Priorität im Endzustand), split test = 2021",
                       "historie": "analysis/data/parquet/changelog_items.parquet · field = 'priority'",
                       "schema_alt_neu": "spike/DATEN.md Schritt 2",
                       "modell_und_kontext": "vertiefung/prioritaet_fix/signale.py, 04_robustheit.py (K1_FIX=1)",
                       "kosten": "spike/src/triage/tasks.py · TASKS['D1'].kosten",
                       "soll_werte": "praesentation/nachrechnung/prio_04_robustheit_korrigiert.json, prio_02_fruehsignale_48h_korrigiert.json"},
           "kostenmatrix": {"zeilen_wahr_spalten_entscheidung": cl, "C": Cm.tolist()},
           "kontrolle": {"ist": kontrolle, "soll": SOLL, "abweichung": abw, "ok_toleranz_0_2": bool(kontrolle_ok)},
           "historie_test": {"n_test": n, "tickets_mit_prioritaetsaenderung": int(cte["issue_key"].nunique()),
                             "aenderungen": int(len(cte)),
                             "endwert_rekonstruktion_gleich_label_%": r1(konsistenz_endwert * 100),
                             "anlagewert_low_%": r1((st0 == "Low").mean() * 100),
                             "anlagewert_leer_als_low": leer0,
                             "kreuztabelle_anlagewert_x_label": pd.crosstab(st0.to_numpy(), y[te]).to_dict(),
                             "aenderungen_binnen_1_min_nach_anlegen": int((dt_h < 1 / 60).sum()),
                             "median_stunden_bis_aenderung": r1(dt_h.median())}}
    if not kontrolle_ok:
        OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        print("STOPP: Kontrolle weicht ab →", OUT)
        return

    # Regel-Schwellen: Raster aus den beobachteten Anzahlen (bis 50) plus „nie“
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, n, (B, n))
    out["zeitpunkte"] = {}
    for h in STUNDEN:
        st, leer = ticketstand(dte, ch, h)
        st_i = st.map(pos).to_numpy().astype(int)
        k_a = Cm[yt, st_i]
        k_b, dec_b = mod[h]
        cnt = F[h][:, 0]
        grid = sorted({int(v) for v in np.unique(cnt[tr | ca]) if 1 <= v <= 50}) + [10 ** 9]
        regel = {}
        for wahl, m in (("training", tr), ("kalibrierung", ca)):
            sch, k_fit = regel_kosten(cnt[m], yi_all[m], Cm, cl, grid)
            dec = regel_anwenden(cnt[te], sch, cl)
            regel[wahl] = {"schwellen_highest_high_medium": ["nie" if v == 10 ** 9 else v for v in sch],
                           "kosten_auf_wahlmenge_je_100": r1(k_fit * 100), "kosten": Cm[yt, dec],
                           "anteil_nicht_low_%": r1((dec != pos["Low"]).mean() * 100)}
        dec_d = np.where(st_i != pos["Low"], st_i, dec_b)
        k_d = Cm[yt, dec_d]
        abweich = (st.to_numpy() != st0.to_numpy())
        z = {"n": n, "anteil_prioritaet_abweichend_vom_anlagewert_%": r1(abweich.mean() * 100),
             "anteil_ticketstand_nicht_low_%": r1((st_i != pos["Low"]).mean() * 100),
             "anteil_ticketstand_gleich_label_%": r1((st_i == yt).mean() * 100),
             "ticketstand_leer_als_low": leer,
             "anteil_mit_support_fall_%": r1((cnt[te] > 0).mean() * 100),
             "je_100": {"immer_low": r1(immer_low.mean() * 100), "a_ticketstand": r1(k_a.mean() * 100),
                        "b_modell_text_kontext": r1(k_b.mean() * 100),
                        "c_regel_support_faelle_training": r1(regel["training"]["kosten"].mean() * 100),
                        "c_regel_support_faelle_kalibrierung": r1(regel["kalibrierung"]["kosten"].mean() * 100),
                        "d_ticketstand_sonst_modell": r1(k_d.mean() * 100)},
             "regel": {w: {k: v for k, v in r.items() if k != "kosten"} for w, r in regel.items()},
             "bootstrap": {}}
        paare = {"b_minus_a": k_b - k_a, "b_minus_c_training": k_b - regel["training"]["kosten"],
                 "b_minus_c_kalibrierung": k_b - regel["kalibrierung"]["kosten"],
                 "d_minus_a": k_d - k_a, "d_minus_b": k_d - k_b, "a_minus_immer_low": k_a - immer_low}
        for name, diff in paare.items():
            bs = diff[idx].mean(1) * 100
            z["bootstrap"][name] = {"differenz_je_100": r1(diff.mean() * 100),
                                    "ki95": [r1(np.percentile(bs, 2.5)), r1(np.percentile(bs, 97.5))]}
        out["zeitpunkte"][f"{h}h"] = z
        print(h, "h:", json.dumps({k: v for k, v in z.items() if k not in ("regel",)}, ensure_ascii=False), flush=True)
        print("   Regel:", z["regel"], flush=True)
    out["bootstrap"] = {"ziehungen": B, "seed": SEED, "gepaart": True,
                        "hinweis": "je Zeitpunkt dieselben Bootstrap-Indizes für alle Differenzen; negative Differenz = erstes Verfahren besser"}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print("gespeichert:", OUT)


if __name__ == "__main__":
    main()
