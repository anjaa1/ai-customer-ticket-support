"""B1-02: Unabhängige Rekonstruktion des Anfangszustands direkt aus dem Original-JSON (issues_raw.parquet)
und Vergleich mit dem, was die Pipeline verwendet (s01_daten.base: Texte; issues_initial_state: Typ, Priorität).

Unabhängig heißt: eigener Parser über fields + changelog.histories des Original-JSON, nicht changelog_items.parquet.
Zusätzlich die Konsistenzprüfung, die für Texte bisher fehlt: letzter toString der Historie = Endwert im Feld.

Ausgabe: Übereinstimmung je Feld, Konsistenz je Feld, Beispiele für Abweichungen, 20 zufällige Tickets zum Ansehen.
Schreibt ergebnisse/b1_02_*.csv/json."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from triage import s01_daten as S

OUT = Path(__file__).resolve().parent / "ergebnisse"
OUT.mkdir(exist_ok=True)
DATA = Path(os.environ["SPIKE_DATA"]) / "parquet"
TEXT = ["summary", "description", "environment"]
SCAL = {"issuetype": "issuetype_initial", "priority": "priority_initial"}
PRIO_MAP = {"Blocker": "Highest", "Critical": "High", "Major": "Medium", "Minor": "Low", "Trivial": "Low"}


def t(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%f%z")


def norm(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    v = str(v)
    return "" if v.strip() in ("", "None", "null") else v


def final_value(f, field):
    v = f.get(field)
    if isinstance(v, dict):
        return v.get("name") or v.get("value")
    return v


# --- Pipeline-Sicht
allx, df = S.base()
keys = set(df["key"])
pipe = df.set_index("key")
print(f"Pipeline: {len(df):,} Tickets ab 2015", flush=True)

# --- Unabhängiger Parser über das Original-JSON
rows = []
pf = pq.ParquetFile(DATA / "issues_raw.parquet")
for b in pf.iter_batches(batch_size=5000, columns=["key", "json"]):
    for key, js in zip(b.column("key").to_pylist(), b.column("json").to_pylist()):
        if key not in keys:
            continue
        d = json.loads(js)
        f = d.get("fields") or {}
        items = []
        for h in (d.get("changelog") or {}).get("histories") or []:
            for n, it in enumerate(h.get("items") or []):
                items.append((t(h["created"]), int(h.get("id") or 0), n, it.get("field"), it.get("fromString"), it.get("toString")))
        items.sort(key=lambda x: (x[0], x[1], x[2]))
        rec = {"key": key, "n_hist": len((d.get("changelog") or {}).get("histories") or []),
               "hist_total": (d.get("changelog") or {}).get("total")}
        for fld in TEXT + list(SCAL):
            its = [x for x in items if x[3] == fld]
            fin = final_value(f, fld)
            rec[f"{fld}_final"] = fin
            rec[f"{fld}_changed"] = bool(its)
            rec[f"{fld}_initial"] = its[0][4] if its else fin
            rec[f"{fld}_consistent"] = (norm(its[-1][5]) == norm(fin)) if its else True
        rows.append(rec)
ind = pd.DataFrame(rows).set_index("key")
print(f"Unabhängig geparst: {len(ind):,} Tickets", flush=True)

init = pd.read_parquet(DATA / "issues_initial_state.parquet")
init = init[~init.index.duplicated()]

res = {"tickets": len(ind), "historie_unvollstaendig": int((ind["hist_total"].fillna(0) > ind["n_hist"]).sum())}
ex = []
for fld in TEXT + list(SCAL):
    if fld in TEXT:
        mine = ind[f"{fld}_initial"].map(norm)
        theirs = pipe.loc[ind.index, fld].map(norm)
    else:
        mine = ind[f"{fld}_initial"].map(norm)
        if fld == "priority":
            mine = mine.replace(PRIO_MAP)
        theirs = init.reindex(ind.index)[SCAL[fld]].map(norm)
    eq = mine == theirs
    ch = ind[f"{fld}_changed"]
    cons = ind.loc[ch, f"{fld}_consistent"]
    res[fld] = {"geaendert": int(ch.sum()), "anfang_gleich_%": round(eq.mean() * 100, 3), "abweichend": int((~eq).sum()),
                "konsistent_letzte_aenderung_=_endwert_%": round(cons.mean() * 100, 2) if len(cons) else None,
                "inkonsistent": int((~cons).sum())}
    for k in eq[~eq].index[:5]:
        ex.append({"feld": fld, "key": k, "unabhaengig": mine[k][:200], "pipeline": theirs[k][:200]})
    print(fld, res[fld], flush=True)

print("Historie unvollständig (total > geliefert):", res["historie_unvollstaendig"])
(OUT / "b1_02_ergebnis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
pd.DataFrame(ex).to_csv(OUT / "b1_02_abweichungen_beispiele.csv", index=False, encoding="utf-8-sig")

# Inkonsistente Texte genauer: Was unterscheidet letzten toString und Endwert?
for fld in ["description", "summary"]:
    bad = ind[ind[f"{fld}_changed"] & ~ind[f"{fld}_consistent"]]
    print(f"\n{fld}: {len(bad)} inkonsistent; Beispiele:")
    sample = bad.sample(min(3, len(bad)), random_state=1) if len(bad) else bad
    for k in sample.index:
        print(f"  {k}: Endwert-Länge {len(norm(bad.at[k, f'{fld}_final']))}")

# 20 zufällige geänderte Tickets zum Ansehen (Titel/Beschreibung: Anfang vs. Ende)
pick = ind[ind["description_changed"] | ind["summary_changed"]].sample(20, random_state=42)
look = pd.DataFrame({
    "key": pick.index,
    "titel_anfang": pick["summary_initial"].map(norm).str.slice(0, 120),
    "titel_ende": pick["summary_final"].map(norm).str.slice(0, 120),
    "beschr_anfang": pick["description_initial"].map(norm).str.slice(0, 300),
    "beschr_ende": pick["description_final"].map(norm).str.slice(0, 300),
    "pipeline_beschr": pipe.loc[pick.index, "description"].map(norm).str.slice(0, 300).values,
})
look.to_csv(OUT / "b1_02_stichprobe_20.csv", index=False, encoding="utf-8-sig")
print("\ngeschrieben:", OUT)
