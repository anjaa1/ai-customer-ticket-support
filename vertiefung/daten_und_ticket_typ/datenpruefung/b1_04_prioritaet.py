"""B1-04: Warum passt bei ~7 % der Tickets mit Prioritätsänderung der letzte Historienwert nicht zum Endwert
(auch nach Umrechnung altes → neues Schema)? Und betrifft das die Aufgabe D1 (Bugs ab 2015)?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import json
import os
from pathlib import Path

import pandas as pd

D = Path(os.environ["SPIKE_DATA"]) / "parquet"
OUT = Path(__file__).resolve().parent / "ergebnisse"
PRIO_MAP = {"Blocker": "Highest", "Critical": "High", "Major": "Medium", "Minor": "Low", "Trivial": "Low"}

core = pd.read_parquet(D / "issues_core.parquet", columns=["key", "priority", "issuetype", "created"]).drop_duplicates("key").set_index("key")
core["created"] = pd.to_datetime(core["created"], utc=True, format="ISO8601")
ch = pd.read_parquet(D / "changelog_items.parquet", columns=["issue_key", "created", "item_no", "field", "from_string", "to_string", "author"])
ch = ch[ch["field"] == "priority"].sort_values(["issue_key", "created", "item_no"])
last = ch.groupby("issue_key").last()
x = last.join(core, how="inner", rsuffix="_final")
x["last_mapped"] = x["to_string"].replace(PRIO_MAP)
x["final"] = x["priority"]
x["ok"] = x["last_mapped"].fillna("∅") == x["final"].fillna("∅")
bad = x[~x["ok"]].copy()
bad["jahr_letzte_aenderung"] = bad["created"].str.slice(0, 4)
res = {"mit_aenderung": len(x), "inkonsistent": len(bad), "inkonsistent_%": round(len(bad) / len(x) * 100, 2)}
print(res)
print("\nHäufigste Paare (letzter Historienwert → Endwert):")
pairs = bad.groupby(["to_string", "final"], dropna=False).size().sort_values(ascending=False)
print(pairs.head(15).to_string())
print("\nJahr der letzten Prioritätsänderung bei Inkonsistenz:")
print(bad["jahr_letzte_aenderung"].value_counts().sort_index().to_string())
# Betroffen in D1-Gebiet: Bugs ab 2015
d1 = x[(x["issuetype"] == "Bug") & (x["created_final"] >= pd.Timestamp("2015-01-01", tz="UTC"))]
res["d1_gebiet_mit_aenderung"] = len(d1)
res["d1_gebiet_inkonsistent"] = int((~d1["ok"]).sum())
res["d1_gebiet_inkonsistent_%"] = round((~d1["ok"]).mean() * 100, 2)
res["paare_top"] = {f"{a} -> {b}": int(n) for (a, b), n in pairs.head(15).items()}
print("\nD1-Gebiet (Bugs ab 2015):", {k: res[k] for k in res if k.startswith("d1")})
# Prüfen: Endwert im neuen Schema, Historie endet im alten Schema, aber Abbildung weicht ab → stille Umstellung mit anderer Zuordnung?
print("\nD1-Gebiet, häufigste Paare:")
print(d1[~d1["ok"]].groupby(["to_string", "final"], dropna=False).size().sort_values(ascending=False).head(10).to_string())
(OUT / "b1_04_ergebnis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
