"""B1-06: Textbereinigung abhängig von der Umgebung (DATEN.md: 355 von 38.553 D2-Beschreibungen).
Vermutung: pandas 3 nutzt für .str.replace auf PyArrow-Strings RE2; dort gilt \\s/\\S nur für ASCII, im Python-Modul re
gilt ein geschütztes Leerzeichen (U+00A0) als Leerraum. Der Link-Filter https?://\\S+ schneidet dann unterschiedlich ab.
Vergleich: s01_daten.clean (pandas, diese Umgebung) gegen dieselbe Logik mit Python re, auf allen Tickets ab 2015."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import json
import re
import sys
from pathlib import Path

import pandas as pd

from triage import s01_daten as S

OUT = Path(__file__).resolve().parent / "ergebnisse"


def clean_re(t: str, n: int) -> str:
    t = "" if t is None or (isinstance(t, float)) else str(t)
    t = re.sub(r"\{(code|noformat)[^}]*\}.*?\{\1\}", " [code] ", t, flags=re.S)
    t = re.sub(r"\{panel[^}]*\}|\{panel\}", " ", t)
    t = re.sub(r"https?://\S+", " [url] ", t)
    t = re.sub(r"[ \t]+", " ", t).strip()
    return t[:n]


allx, df = S.base()
print("pandas", pd.__version__, "| String-Dtype:", df["description"].dtype, flush=True)
res = {"pandas": pd.__version__, "dtype": str(df["description"].dtype)}
for col, src, n in [("desc", "description", 2000), ("title", "summary", 300)]:
    a = df[col]
    b = df[src].map(lambda t: clean_re(t, n))
    diff = a.fillna("") != b.fillna("")
    nb = df[src].fillna("").str.contains(" ", regex=False)
    res[col] = {"tickets": len(df), "abweichend": int(diff.sum()), "mit_nbsp": int(nb.sum()),
                "abweichend_und_nbsp": int((diff & nb).sum())}
    ex = df.loc[diff, "key"].head(3).tolist()
    res[col]["beispiele"] = ex
    print(col, res[col], flush=True)
    for k in ex[:2]:
        i = df.index[df["key"] == k][0]
        print(f"  {k}\n    pandas: {a[i][:160]!r}\n    re    : {b[i][:160]!r}")
# D2 gezielt
d2 = pd.read_parquet(Path(S.C.TASKS_DIR) / "D2.parquet", columns=["key"])
m = df["key"].isin(set(d2["key"]))
a, b = df.loc[m, "desc"], df.loc[m, "description"].map(lambda t: clean_re(t, 2000))
res["D2_beschreibungen"] = {"n": int(m.sum()), "abweichend": int((a.fillna("") != b.fillna("")).sum())}
print("D2:", res["D2_beschreibungen"])
(OUT / "b1_06_ergebnis.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
