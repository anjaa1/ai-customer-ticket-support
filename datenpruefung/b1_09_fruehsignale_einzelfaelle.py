"""B1-09: Frühsignale V17 für 10 Tickets einzeln nachvollziehen (Paket B1, Punkt „~10 Tickets“).

Für 10 D1-Testtickets (5 vom V17-Fehler betroffen, 5 nicht betroffen, aber mit Änderungen) werden für
Support reference count, UIS und Symptom Severity die Werte nach 0, 1 und 7 Tagen auf drei Wegen bestimmt:
  original   = as_of() aus s07_folgeversuche_2.v17 (groupby first/last, überspringt NULL)
  korrigiert = dieselbe Logik mit skipna=False (Fassung aus b1_05)
  hand       = unabhängige Schleife je Ticket direkt über die Änderungshistorie
Erwartung: hand == korrigiert für alle Tickets; original weicht nur bei den betroffenen ab.
Ausgabe: ergebnisse/b1_09_einzelfaelle.md (lesbare Tabelle), b1_09_werte.csv, b1_09_historie.csv, b1_09_ergebnis.json."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pyarrow as pa

from triage import s07_folgeversuche_2 as V
from triage.s01_daten import field_id, ts

C = V.C
OUT = Path(__file__).resolve().parent / "ergebnisse"
FIELDS = ["Support reference count", "UIS", "Symptom Severity"]
KURZ = {"Support reference count": "support_refs", "UIS": "uis", "Symptom Severity": "severity"}
SEV = {"Severity 1 - Critical": 3, "Severity 2 - Major": 2, "Severity 3 - Minor": 1, "Major": 2, "Minor": 1, "Critical": 3}
HS = [0, 1, 7]

d = pd.read_parquet(C.TASKS_DIR / "D1.parquet")
con = duckdb.connect()
con.register("k", pa.table({"key": d["key"].astype(object).tolist()}))
ch = con.execute(f"""select c.issue_key, c.created, c.field, c.from_string, c.to_string
    from '{(C.PARQUET / 'changelog_items.parquet').as_posix()}' c join k on c.issue_key = k.key
    where c.field in ('Support reference count', 'UIS', 'Symptom Severity')""").df()
ch["created"] = ts(ch["created"])
ids = {n: field_id(n) for n in FIELDS}
fin = pd.read_parquet(C.PARQUET / "issues_fields.parquet", columns=["key"] + list(ids.values())).drop_duplicates("key").set_index("key")
final = {"Support reference count": pd.to_numeric(fin[ids["Support reference count"]], errors="coerce"),
         "UIS": pd.to_numeric(fin[ids["UIS"]], errors="coerce"),
         "Symptom Severity": fin[ids["Symptom Severity"]].map(lambda v: v.get("value") if isinstance(v, dict) else v).map(SEV)}
c0 = d.set_index("key")["created"]


def zahl(field, v):
    if field == "Symptom Severity" and isinstance(v, str):
        v = SEV.get(v, np.nan)
    v = pd.to_numeric(pd.Series([v], dtype=object), errors="coerce").iloc[0]
    return 0.0 if pd.isna(v) else float(v)


def as_of(field, h, skipna):
    """Nachbau von v17.as_of; skipna=True entspricht dem Team-Code, False der Korrektur."""
    x = ch[ch["field"] == field].copy()
    x["t"] = x["issue_key"].map(c0) + pd.Timedelta(days=h)
    x = x.sort_values("created")
    before = x[x["created"] <= x["t"]].groupby("issue_key")["to_string"].last(skipna=skipna)
    first_from = x.groupby("issue_key")["from_string"].first(skipna=skipna)
    val = pd.Series(final[field].reindex(d["key"]).to_numpy(), index=d["key"], dtype=object)
    has = d["key"][d["key"].isin(first_from.index)]
    val.loc[has] = first_from.reindex(has).to_numpy()
    idx = before.index.intersection(val.index)
    val.loc[idx] = before.reindex(idx).to_numpy()
    return val.map(lambda v: zahl(field, v))


# Prüfung, dass der Nachbau mit skipna=True dem Team-Code entspricht: gleiche Zahl betroffener Testtickets wie b1_05
te_keys = d.loc[d["split"] == "test", "key"]
orig = {(f, h): as_of(f, h, True) for f in FIELDS for h in HS}
korr = {(f, h): as_of(f, h, False) for f in FIELDS for h in HS}
betroffen_h0 = {KURZ[f]: int((orig[(f, 0)][te_keys] != korr[(f, 0)][te_keys]).sum()) for f in FIELDS}
ref = json.loads((OUT / "b1_05_v17.json").read_text(encoding="utf-8"))["tickets_mit_anderem_wert_h0"]
assert all(betroffen_h0[k] == ref[k]["test"] for k in betroffen_h0), (betroffen_h0, ref)


def hand(key, field, h):
    """Unabhängig: letzter to_string bis t; sonst from_string der ersten Änderung; ohne Änderung der Endwert."""
    ev = ch[(ch["issue_key"] == key) & (ch["field"] == field)].sort_values("created", kind="stable")
    if ev.empty:
        v = final[field].get(key, np.nan)
        return 0.0 if pd.isna(v) else float(v)
    t = c0[key] + pd.Timedelta(days=h)
    bis = ev[ev["created"] <= t]
    return zahl(field, bis.iloc[-1]["to_string"] if len(bis) else ev.iloc[0]["from_string"])


# Auswahl: deterministisch nach Schlüssel sortiert, Zufall mit festem Seed
rng = np.random.default_rng(42)
mit_aenderung = sorted(set(ch["issue_key"]) & set(te_keys))
diff_any = {k for f in FIELDS for h in HS for k in te_keys[(orig[(f, h)][te_keys] != korr[(f, h)][te_keys]).to_numpy()]}
diff_h0 = sorted({k for f in FIELDS for k in te_keys[(orig[(f, 0)][te_keys] != korr[(f, 0)][te_keys]).to_numpy()]})
ok = sorted(set(mit_aenderung) - diff_any)
auswahl = [("betroffen", k) for k in rng.choice(diff_h0, 5, replace=False)] + \
          [("nicht betroffen", k) for k in rng.choice(ok, 5, replace=False)]

zeilen, hist = [], []
for gruppe, key in auswahl:
    for f in FIELDS:
        for h in HS:
            o, k_, m = orig[(f, h)][key], korr[(f, h)][key], hand(key, f, h)
            zeilen.append({"gruppe": gruppe, "key": key, "feld": KURZ[f], "tage": h, "original": o, "korrigiert": k_,
                           "hand": m, "hand_gleich_korrigiert": m == k_, "original_falsch": o != m})
    ev = ch[ch["issue_key"] == key].sort_values("created", kind="stable")
    for _, r in ev.iterrows():
        hist.append({"key": key, "feld": KURZ[r["field"]], "tage_nach_anlegen": round((r["created"] - c0[key]).total_seconds() / 86400, 2),
                     "von": r["from_string"], "nach": r["to_string"]})
W, H = pd.DataFrame(zeilen), pd.DataFrame(hist)
W.to_csv(OUT / "b1_09_werte.csv", index=False, encoding="utf-8")
H.to_csv(OUT / "b1_09_historie.csv", index=False, encoding="utf-8")

res = {"betroffene_testtickets_h0_nachbau": betroffen_h0,
       "tickets": [k for _, k in auswahl],
       "werte_geprueft": len(W),
       "hand_gleich_korrigiert": int(W["hand_gleich_korrigiert"].sum()),
       "original_falsch": {g: int(x["original_falsch"].sum()) for g, x in W.groupby("gruppe")},
       "original_falsch_je_tag": {int(h): int(x["original_falsch"].sum()) for h, x in W.groupby("tage")}}
(OUT / "b1_09_ergebnis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


# Lesbare Tabelle
def fmt(v):
    return "–" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v)


md = ["# B1-09 · Frühsignale V17 für 10 Tickets nachvollzogen", "",
      "Werte von Support reference count / UIS / Symptom Severity (1–3) zum Zeitpunkt Anlegen + 0, 1, 7 Tage.",
      "**original** = Team-Code (v17), **korrigiert** = mit `skipna=False`, **hand** = unabhängig je Ticket aus der Historie.",
      "Fett: Team-Code weicht von der Hand-Rechnung ab.", "",
      f"Ergebnis: {res['hand_gleich_korrigiert']} von {res['werte_geprueft']} Werten stimmen zwischen Hand-Rechnung und korrigierter Fassung überein. "
      f"Der Team-Code liegt bei den betroffenen Tickets {res['original_falsch'].get('betroffen', 0)}-mal daneben, "
      f"bei den nicht betroffenen {res['original_falsch'].get('nicht betroffen', 0)}-mal.", ""]
for gruppe, key in auswahl:
    md += [f"## {key} ({gruppe})", "", "| Feld | 0 Tage | 1 Tag | 7 Tage |", "|---|---|---|---|"]
    for f in FIELDS:
        zellen = []
        for h in HS:
            r = W[(W["key"] == key) & (W["feld"] == KURZ[f]) & (W["tage"] == h)].iloc[0]
            z = f"{r['hand']:g}" if not r["original_falsch"] else f"**{r['original']:g} → {r['hand']:g}**"
            zellen.append(z)
        md.append(f"| {KURZ[f]} | " + " | ".join(zellen) + " |")
    md += ["", "Historie: " + ("; ".join(f"{x['feld']} nach {x['tage_nach_anlegen']} T.: {fmt(x['von'])} → {fmt(x['nach'])}"
                                        for _, x in H[H["key"] == key].iterrows()) or "keine Änderung"), ""]
(OUT / "b1_09_einzelfaelle.md").write_text("\n".join(md), encoding="utf-8")
print(json.dumps(res, indent=1, ensure_ascii=False))
