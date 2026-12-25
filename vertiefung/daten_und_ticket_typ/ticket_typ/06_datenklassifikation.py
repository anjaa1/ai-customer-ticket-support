"""06 Datenklassifikation: Welche Felder liegen beim Anlegen vor, welche werden erst später gesetzt oder geändert?
Für alle Bugs und Suggestions der Aufgabe E1, getrennt nach Training (2015–2019) und Test (2021).
Gefüllt beim Anlegen = erste Änderung hatte einen nicht-leeren Ausgangswert, oder keine Änderung und Endwert gefüllt.
Für Mengenfelder (Komponente, Labels, Versionen) ist das eine Näherung: Ein Ticket gilt als „beim Anlegen gefüllt“,
wenn der erste Historieneintrag des Felds einen Ausgangswert hatte oder das Feld nie geändert wurde und gefüllt ist.
Anfangswerte mit skipna=False (siehe B1, Korrektur K6). Votes, Watches, Kommentare und Links haben keine Feldhistorie
und wachsen erst nach dem Anlegen; sie werden als „entsteht später“ geführt."""
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from basis import C, laden, speichern  # noqa: E402
from hilfen import DATEN  # noqa: E402
from triage.s01_daten import field_id  # noqa: E402

tr, ca, te = laden("E1")
pop = pd.concat([tr.assign(zeit="Training 2015–2019"), te.assign(zeit="Test 2021")])[["key", "zeit"]]
P = C.PARQUET
core = pd.read_parquet(P / "issues_core.parquet", columns=["key", "priority", "components", "labels", "versions", "fix_versions",
                                                           "assignee", "resolution", "environment", "description"]).drop_duplicates("key").set_index("key")
ids = {n: field_id(n) for n in ["Symptom Severity", "Support reference count", "UIS"]}
fx = pd.read_parquet(P / "issues_fields.parquet", columns=["key"] + list(ids.values())).drop_duplicates("key").set_index("key")


def leer(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return True
    if isinstance(v, (list, np.ndarray)):
        return len(v) == 0
    s = str(v).strip()
    return s in ("", "None", "null", "[]", "0")


FELDER = {  # Anzeige -> (Feld in der Historie, Endwert)
    "Beschreibung": ("description", core["description"]),
    "Umgebung": ("environment", core["environment"]),
    "Priorität": ("priority", core["priority"]),
    "Komponente": ("Component", core["components"]),
    "Labels": ("labels", core["labels"]),
    "Betroffene Version": ("Version", core["versions"]),
    "Symptom Severity": ("Symptom Severity", fx[ids["Symptom Severity"]]),
    "Bearbeiter": ("assignee", core["assignee"]),
    "Support-Fälle (Anzahl)": ("Support reference count", fx[ids["Support reference count"]]),
    "Impact-Score UIS": ("UIS", fx[ids["UIS"]]),
    "Fix-Version": ("Fix Version", core["fix_versions"]),
    "Lösung": ("resolution", core["resolution"]),
}
con = duckdb.connect()
con.register("k", pd.DataFrame({"key": pop["key"].astype(object)}))
ch = con.execute(f"""select issue_key, field, from_string, row_number() over (partition by issue_key, field order by created, item_no) rn
                     from '{(P / 'changelog_items.parquet').as_posix()}' c join k on c.issue_key = k.key
                     where field in {tuple(v[0] for v in FELDER.values()) + ('issuetype', 'Key')}""").df()
first = ch[ch["rn"] == 1].set_index(["issue_key", "field"])["from_string"]
changed = ch.groupby(["issue_key", "field"]).size()

rows = []
for name, (fld, final) in FELDER.items():
    f0 = first.xs(fld, level="field") if fld in first.index.get_level_values("field") else pd.Series(dtype=object)
    for zeit, g in pop.groupby("zeit"):
        keys = g["key"]
        has_hist = keys.isin(f0.index)
        start = np.where(has_hist, ~keys.map(f0).map(leer), ~keys.map(final).map(leer))
        end = ~keys.map(final).map(leer)
        rows.append({"feld": name, "zeitraum": zeit, "gefuellt_beim_anlegen_%": round(float(start.mean() * 100), 1),
                     "gefuellt_im_endzustand_%": round(float(end.mean() * 100), 1),
                     "spaeter_geaendert_oder_gesetzt_%": round(float(has_hist.mean() * 100), 1)})
for name, fld in [("Typ", "issuetype"), ("Projekt (Key)", "Key")]:
    f0 = changed.xs(fld, level="field") if fld in changed.index.get_level_values("field") else pd.Series(dtype=int)
    for zeit, g in pop.groupby("zeit"):
        rows.append({"feld": name, "zeitraum": zeit, "gefuellt_beim_anlegen_%": 100.0, "gefuellt_im_endzustand_%": 100.0,
                     "spaeter_geaendert_oder_gesetzt_%": round(float(g["key"].isin(f0.index).mean() * 100), 1)})
tab = pd.DataFrame(rows)
wide = tab.pivot(index="feld", columns="zeitraum", values=["gefuellt_beim_anlegen_%", "gefuellt_im_endzustand_%", "spaeter_geaendert_oder_gesetzt_%"])
print(wide.to_string())
spaeter = ["Votes", "Watches", "Kommentare", "Links", "Anhänge (nach Anlage)", "Status-Verlauf"]
out = {"daten": DATEN, "tabelle": tab.to_dict(orient="records"), "ohne_historie_entsteht_spaeter": spaeter,
       "immer_beim_anlegen": ["Titel", "Typ", "Projekt/Produkt", "Melder", "Erstellzeitpunkt"]}
print("gespeichert:", speichern(__file__, out))
