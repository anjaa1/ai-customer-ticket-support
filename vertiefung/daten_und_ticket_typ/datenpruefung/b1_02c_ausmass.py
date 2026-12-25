"""B1-02c: Ausmaß und Art des NULL-Überspringens (siehe b1_02b).
Betroffen = Beschreibung (bzw. Priorität) war laut erster Änderung beim Anlegen leer, die Pipeline nutzt aber einen Text.
Fragen: Wer hat den Text eingetragen (Melder selbst oder andere Person), wie lange nach dem Anlegen,
und wie viele Tickets je Aufgabe und Split sind betroffen?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import json
import os
from pathlib import Path

import duckdb
import pandas as pd

D = Path(os.environ["SPIKE_DATA"]) / "parquet"
T = Path(os.environ["SPIKE_WORK"]) / "tasks"
OUT = Path(__file__).resolve().parent / "ergebnisse"
P = (D / "changelog_items.parquet").as_posix()

res = {}
for fld in ["description", "summary", "environment", "priority", "issuetype"]:
    q = duckdb.sql(f"""
        with c as (select issue_key, created, author, from_string, to_string,
                          row_number() over (partition by issue_key order by created, item_no) rn
                   from '{P}' where field = '{fld}'),
             f as (select * from c where rn = 1 and (from_string is null or trim(from_string) = '')),
             nn as (select issue_key, min(rn) rn_nn from c where from_string is not null and trim(from_string) <> '' group by 1)
        select f.issue_key as "key", f.created as t_first, f.author a_first, nn.rn_nn
        from f join nn using (issue_key)""").df()
    res[fld] = q
    print(fld, "betroffen (erste Änderung von leer, später nicht-leerer from_string):", len(q), flush=True)

core = pd.read_parquet(D / "issues_core.parquet", columns=["key", "created", "reporter"]).drop_duplicates("key").set_index("key")
core["created"] = pd.to_datetime(core["created"], utc=True, format="ISO8601")
out = {}
for fld, q in res.items():
    q = q.join(core, on="key")
    q = q[q["created"] >= pd.Timestamp("2015-01-01", tz="UTC")]
    q["min"] = (pd.to_datetime(q["t_first"], utc=True, format="ISO8601") - q["created"]).dt.total_seconds() / 60
    q["melder"] = q["a_first"] == q["reporter"]
    o = {"betroffen_ab_2015": len(q),
         "erster_eintrag_durch_melder_%": round(q["melder"].mean() * 100, 1) if len(q) else None,
         "minuten_bis_erster_eintrag_median": round(q["min"].median(), 1) if len(q) else None,
         "innerhalb_10_min_%": round((q["min"] <= 10).mean() * 100, 1) if len(q) else None,
         "nach_mehr_als_1_tag_%": round((q["min"] > 1440).mean() * 100, 1) if len(q) else None}
    out[fld] = o
    res[fld] = q
    print(fld, o, flush=True)

# Je Aufgabe und Split: Anteil der Tickets mit betroffener Beschreibung
desc = set(res["description"]["key"])
melder_fast = set(res["description"].query("melder and min <= 10")["key"])
per = {}
for p in sorted(T.glob("*.parquet")):
    if p.stem == "E3_corpus":
        continue
    d = pd.read_parquet(p, columns=["key", "split", "sample"])
    per[p.stem] = {s: {"n": int((d.split == s).sum()),
                       "betroffen_%": round(d.loc[d.split == s, "key"].isin(desc).mean() * 100, 2),
                       "davon_nicht_melder_sofort_%": round(d.loc[d.split == s, "key"].isin(desc - melder_fast).mean() * 100, 2)}
                   for s in ["train", "cal", "test"] if (d.split == s).any()}
    print(p.stem, per[p.stem], flush=True)
out["je_aufgabe"] = per
(OUT / "b1_02c_ergebnis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
# Liste der betroffenen Tickets (für b1_08); ohne Personenkennungen, damit sie klein bleibt
res["description"][["key", "created", "t_first", "min", "melder"]].to_csv(
    OUT / "b1_02c_beschreibung_betroffen.csv", index=False, encoding="utf-8-sig")
