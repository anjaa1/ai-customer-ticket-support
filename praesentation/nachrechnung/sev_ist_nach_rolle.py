"""W26b: Severity (D2) – Einstufung beim Anlegen, K4 und „immer Minor“ getrennt nach Rolle des anlegenden Kontos.

Rolle „Bearbeiter-Konto“ = das Melderkonto (issues_core.reporter) hatte VOR dem Anlegen des Tickets an einem
fremden Ticket Status, Lösung, Komponente, Priorität, Bearbeiter oder Typ geändert (kein Zukunftswissen).
Definition 1:1 aus Rolle B, Branch origin/vertiefung/daten_und_ticket_typ, ticket_typ/hilfen.py · bearbeiter_flags
(verwendet von ticket_typ/02_herkunft.py → ergebnisse/02_herkunft.json · E1.test.bearbeiter_beim_anlegen_%).
Kontrolle: E1-Test 2021 muss 60,0 % ergeben (n = 10.971).

Einstufung beim Anlegen, Kosten, K4 und Bootstrap wie in sev_ist_einstufung.py (Variante a: leer beim Anlegen
zählt als Minor). Kein Modelllauf: K4-Wahrscheinlichkeiten aus spike/work/results/D2/K4.npz; Temperature
Scaling auf der jeweils ganzen Kalibrierung (voll bzw. S1000), wie im Grundskript.

Start vom Repo-Ordner:  spike/.venv/Scripts/python.exe praesentation/nachrechnung/sev_ist_nach_rolle.py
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

OUT = Path(__file__).resolve().parent / "sev_ist_nach_rolle.json"
ALT = {"Critical": "Severity 1 - Critical", "Major": "Severity 2 - Major", "Minor": "Severity 3 - Minor"}
CRIT, MINOR = "Severity 1 - Critical", "Severity 3 - Minor"
B, SEED = 2000, 42
STAFF_FIELDS = ("status", "resolution", "Component", "priority", "assignee", "issuetype")


def r1(x):
    return round(float(x), 1)


def norm(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == "":
        return None
    v = str(v).strip()
    return ALT.get(v, v)


def bearbeiter_beim_anlegen(keys_created: pd.DataFrame) -> pd.Series:
    """Kopie von Rolle B hilfen.bearbeiter_flags (nur die Spalte bearbeiter_beim_anlegen)."""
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
    d = keys_created.merge(core[["key", "reporter"]], on="key", how="left")
    ts = d["reporter"].map(t_staff)
    return pd.Series((ts.notna() & (ts < d["created"])).to_numpy(), index=d["key"].to_numpy())


def main():
    # --- Schritt 1: Kontrolle E1-Test
    e1 = pd.read_parquet(C.TASKS_DIR / "E1.parquet", columns=["key", "split", "created"])
    e1t = e1[e1.split == "test"]
    f_e1 = bearbeiter_beim_anlegen(e1t[["key", "created"]])
    kontrolle = {"E1_test_n": int(len(f_e1)), "E1_test_bearbeiter_beim_anlegen_%": r1(f_e1.mean() * 100),
                 "soll": {"n": 10971, "%": 60.0}}
    kontrolle["ok"] = kontrolle["E1_test_n"] == 10971 and kontrolle["E1_test_bearbeiter_beim_anlegen_%"] == 60.0
    print("Kontrolle E1:", kontrolle, flush=True)
    if not kontrolle["ok"]:
        OUT.write_text(json.dumps({"kontrolle_e1": kontrolle}, indent=1, ensure_ascii=False), encoding="utf-8")
        raise SystemExit("Kontrolle E1 nicht erfüllt – keine weiteren Zahlen.")

    # --- D2 wie sev_ist_einstufung.py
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
    assert maj == MINOR

    p = (C.PARQUET / "changelog_items.parquet").as_posix()
    keys = te["key"].tolist()
    ch = duckdb.sql(f"""select issue_key, created, item_no, from_string from '{p}'
                        where field = 'Symptom Severity'""").df()
    ch = ch[ch["issue_key"].isin(keys)].copy()
    ch["ts"] = pd.to_datetime(ch["created"], utc=True, errors="coerce", format="ISO8601")
    ch = ch.sort_values(["issue_key", "ts", "item_no"])
    first = ch.groupby("issue_key").head(1).set_index("issue_key")

    x = te[["key", "sample", "y", "created"]].copy().reset_index(drop=True)
    x["hat_aenderung"] = x["key"].isin(first.index)
    x["anfang"] = np.where(x["hat_aenderung"], x["key"].map(first["from_string"]).map(norm), x["y"])
    x["anfang"] = x["anfang"].where(x["anfang"].notna(), None)
    x["leer"] = x["anfang"].isna()
    x["geaendert"] = ~x["leer"] & (x["anfang"] != x["y"])
    x["bearbeiter"] = x["key"].map(bearbeiter_beim_anlegen(x[["key", "created"]])).astype(bool).to_numpy()

    out = {"definition": __doc__.split("\n\n")[1].replace("\n", " "),
           "methode": __doc__.split("\n\n")[2].replace("\n", " "),
           "kontrolle_e1": kontrolle,
           "quellen": {"rolle": "origin/vertiefung/daten_und_ticket_typ:ticket_typ/hilfen.py · bearbeiter_flags; "
                                "Daten: analysis/data/parquet/issues_core.parquet (reporter), changelog_items.parquet",
                       "label": "spike/work/tasks/D2.parquet · y",
                       "historie": "analysis/data/parquet/changelog_items.parquet · field = 'Symptom Severity'",
                       "k4": "spike/work/results/D2/K4.npz"}}
    rng = np.random.default_rng(SEED)
    for name, mte, mca in [("voll", np.ones(len(x), bool), np.ones(len(ca), bool)),
                           ("S1000", x["sample"].to_numpy(), ca["sample"].to_numpy())]:
        T = temperatur(z["P_cal"][mca], yc[mca])
        Ps = skaliere(z["P_test"][mte], T)
        yi = yt[mte]
        k4 = Cm[yi, (Ps @ Cm).argmin(1)]
        base = Cm[yi, pos[MINOR]]
        a_idx = x.loc[mte, "anfang"].map(pos).to_numpy().astype(float)
        heute = Cm[yi, np.where(np.isnan(a_idx), pos[MINOR], a_idx).astype(int)]
        s = x[mte].reset_index(drop=True)
        res = {"gesamt_kontrolle": {"n": int(mte.sum()), "heute_je_100": r1(heute.mean() * 100),
                                    "k4_je_100": r1(k4.mean() * 100), "immer_minor_je_100": r1(base.mean() * 100),
                                    "temperatur": round(T, 3)}}
        for g, gm in [("bearbeiter_konto", s["bearbeiter"].to_numpy()), ("anderes_konto", ~s["bearbeiter"].to_numpy())]:
            sg = s[gm]
            crit = sg["y"] == CRIT
            diff = k4[gm] - heute[gm]
            n = len(diff)
            bs = np.array([diff[rng.integers(0, n, n)].mean() for _ in range(B)]) * 100
            res[g] = {
                "n": int(n), "anteil_an_gesamt_%": r1(n / len(s) * 100),
                "critical_endwert": int(crit.sum()),
                "heute_einstufung_beim_anlegen_je_100": r1(heute[gm].mean() * 100),
                "k4_kostenoptimal_je_100": r1(k4[gm].mean() * 100),
                "immer_minor_je_100": r1(base[gm].mean() * 100),
                "severity_geaendert": {"n": int(sg["geaendert"].sum()), "anteil_%": r1(sg["geaendert"].mean() * 100)},
                "leer_beim_anlegen": int(sg["leer"].sum()),
                "spaeter_auf_critical_hochgestuft": int((crit & sg["geaendert"]).sum()),
                "bootstrap_k4_minus_heute": {"differenz_je_100": r1(diff.mean() * 100),
                                             "ki95": [r1(np.percentile(bs, 2.5)), r1(np.percentile(bs, 97.5))],
                                             "ziehungen": B, "seed": SEED},
            }
        out[name] = res
        print(name, json.dumps(res, ensure_ascii=False), flush=True)
    ok = (out["voll"]["gesamt_kontrolle"]["heute_je_100"] == 4.3 and out["voll"]["gesamt_kontrolle"]["k4_je_100"] == 33.1
          and out["voll"]["gesamt_kontrolle"]["immer_minor_je_100"] == 62.6)
    out["kontrolle_gesamt_wie_sev_ist_einstufung"] = bool(ok)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print("Kontrolle gesamt ok:", ok, "→", OUT)


if __name__ == "__main__":
    main()
