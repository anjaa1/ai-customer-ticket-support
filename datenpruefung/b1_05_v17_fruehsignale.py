"""B1-05: Frühsignale V17 (Priorität, Rolle D). as_of() in s07_folgeversuche_2.v17 nimmt den Wert vor der ersten
Änderung per groupby().first() und den letzten Wert bis t per groupby().last(). Beide überspringen NULL:
War ein Feld beim Anlegen leer und wurde später gesetzt, gilt für den Zeitpunkt „Eingang“ fälschlich ein späterer Wert.

Vorgehen: v17 unverändert und korrigiert (first/last mit skipna=False) auf denselben Daten rechnen.
Ergebnisse landen NICHT in folgeversuche_2.json, sondern in ergebnisse/b1_05_v17.json (dieser Ordner). Der Team-Code wird nur gelesen, nicht geändert.
Zusätzlich: Wie viele D1-Tickets bekommen zum Zeitpunkt h=0 einen anderen Wert?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import inspect
import json
import textwrap
from pathlib import Path

from triage import s07_folgeversuche_2 as V

OUT = Path(__file__).resolve().parent / "ergebnisse"
src = textwrap.dedent(inspect.getsource(V.v17))
fixed = src.replace('["to_string"].last()', '["to_string"].last(skipna=False)') \
           .replace('["from_string"].first()', '["from_string"].first(skipna=False)')
assert fixed.count("skipna=False") == 2, "Ersetzung nicht eindeutig"
fixed = fixed.replace("def v17():", "def v17_fix():")
# Merkmale für den Vergleich je Ticket mitschreiben
for s in (src, fixed):
    assert "feats[h] = np.column_stack(" in s
hook = '    save("V17_fruehsignale_prioritaet", out)'
src_h = src.replace(hook, '    out["_feats0"] = feats[0]; out["_keys"] = d["key"].to_numpy(); out["_split"] = sp\n' + hook)
fix_h = fixed.replace(hook, '    out["_feats0"] = feats[0]; out["_keys"] = d["key"].to_numpy(); out["_split"] = sp\n' + hook)

got = {}
V.save = lambda key, val: got.setdefault(len(got), val)
ns = V.__dict__
exec(compile(src_h, "v17_original", "exec"), ns)
exec(compile(fix_h, "v17_fix", "exec"), ns)
print("=== v17 unverändert", flush=True)
ns["v17"]()
print("=== v17 korrigiert", flush=True)
ns["v17_fix"]()

a, b = got[0], got[1]
import numpy as np
names = ["support_refs", "uis", "severity", "remote_links", "links", "attachments", "kommentare"]
diff = a["_feats0"] != b["_feats0"]
te = a["_split"] == "test"
res = {"tickets_mit_anderem_wert_h0": {n: {"alle": int(diff[:, i].sum()), "test": int(diff[te, i].sum())} for i, n in enumerate(names[:3])},
       "vergleich": {}}
for k in a:
    if k.startswith("kontext") or k.startswith("text_und"):
        res["vergleich"][k] = {"original_kosten": a[k]["kosten_optimal"], "korrigiert_kosten": b[k]["kosten_optimal"],
                               "original_auroc": a[k]["dringend_auroc"], "korrigiert_auroc": b[k]["dringend_auroc"]}
print(json.dumps(res, indent=1, ensure_ascii=False, default=float))
(OUT / "b1_05_v17.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
