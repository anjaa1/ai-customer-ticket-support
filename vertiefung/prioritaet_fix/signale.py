"""KOPIE (Rolle A, Schritt 3) von vertiefung/prioritaet/signale.py (origin/vertiefung/prioritaet, 97fbcc6).
Einzige Änderung: Umgebungsvariable K1_FIX=1 setzt skipna=False in _as_of (Korrektur K1 aus B1).
Ohne K1_FIX rechnet die Kopie wie das Original (Kontrolle).

Frühsignale für die Priorität zu beliebigen Zeitpunkten (Eingang + h Stunden) und das Modell aus V17.

Übernommen aus spike/src/triage/s07_folgeversuche_2.py (v17), dort fest auf 0, 1, 7 Tage. Hier
parametrisiert, damit 02 ff. dieselben Merkmale und dasselbe Modell nutzen.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import basis  # noqa: E402,F401  (setzt Pfade und Umgebungsvariablen)

import duckdb  # noqa: E402
import lightgbm as lgb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow as pa  # noqa: E402
from sklearn.decomposition import TruncatedSVD  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402

from triage import config as C  # noqa: E402
from triage.methods.base import tfidf_text, vectorizer  # noqa: E402
from triage.metriken import bewerten  # noqa: E402
from triage.s01_daten import field_id, ts  # noqa: E402
from triage.tasks import TASKS  # noqa: E402

NAMES = ["support_refs", "uis", "severity", "remote_links", "links", "attachments", "kommentare"]
SEVMAP = {"Severity 1 - Critical": 3, "Severity 2 - Major": 2, "Severity 3 - Minor": 1, "Major": 2, "Minor": 1, "Critical": 3}
DRINGEND = ("Highest", "High")
K1_FIX = os.environ.get("K1_FIX") == "1"
VARIANTE = "korrigiert" if K1_FIX else "original"
OUT = Path(__file__).resolve().parents[2] / "praesentation" / "nachrechnung"


def speichern(skript: str, daten: dict) -> Path:
    """Schreibt praesentation/nachrechnung/<Skript>_<Variante>.json."""
    import json
    OUT.mkdir(parents=True, exist_ok=True)
    daten = {"variante": VARIANTE, "k1_fix_skipna_false": K1_FIX} | daten
    p = OUT / f"prio_{Path(skript).stem}_{VARIANTE}.json"
    p.write_text(json.dumps(daten, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    return p


class Signale:
    """Lädt D1 und die Änderungshistorie einmal; `merkmale(h)` liefert die Signale zum Zeitpunkt Eingang + h Stunden."""

    def __init__(self):
        d = pd.read_parquet(C.TASKS_DIR / "D1.parquet")
        con = duckdb.connect()
        con.register("k", pa.table({"key": d["key"].astype(object).tolist()}))
        ch = con.execute(f"""select c.issue_key, c.created, c.field, c.from_string, c.to_string
            from '{(C.PARQUET / 'changelog_items.parquet').as_posix()}' c join k on c.issue_key = k.key
            where c.field in ('Support reference count', 'UIS', 'Symptom Severity', 'RemoteIssueLink', 'Link', 'Attachment')""").df()
        ch["created"] = ts(ch["created"])
        cm = con.execute(f"""select c.issue_key, c.created from '{(C.PARQUET / 'comments.parquet').as_posix()}' c
            join k on c.issue_key = k.key""").df()
        cm["created"] = ts(cm["created"])
        ids = {n: field_id(n) for n in ["Support reference count", "UIS", "Symptom Severity"]}
        fin = pd.read_parquet(C.PARQUET / "issues_fields.parquet", columns=["key"] + list(ids.values())).drop_duplicates("key").set_index("key")
        self.final = {"Support reference count": pd.to_numeric(fin[ids["Support reference count"]], errors="coerce"),
                      "UIS": pd.to_numeric(fin[ids["UIS"]], errors="coerce"),
                      "Symptom Severity": fin[ids["Symptom Severity"]].map(lambda v: v.get("value") if isinstance(v, dict) else v).map(SEVMAP)}
        self.d, self.ch, self.cm = d, ch, cm
        self.c0 = d.set_index("key")["created"]

    def _as_of(self, field: str, h: float) -> np.ndarray:
        """Wert des Felds zum Zeitpunkt t: letzte Änderung bis t, sonst from_string der ersten Änderung, sonst Endwert."""
        d = self.d
        x = self.ch[self.ch["field"] == field].copy()
        x["t"] = x["issue_key"].map(self.c0) + pd.Timedelta(hours=h)
        x = x.sort_values("created")
        g = x[x["created"] <= x["t"]].groupby("issue_key")["to_string"]
        before = g.last(skipna=False) if K1_FIX else g.last()
        gf = x.groupby("issue_key")["from_string"]
        first_from = gf.first(skipna=False) if K1_FIX else gf.first()
        val = pd.Series(self.final[field].reindex(d["key"]).to_numpy(), index=d["key"], dtype=object)
        has = d["key"][d["key"].isin(first_from.index)]
        val.loc[has] = first_from.reindex(has).to_numpy()
        idx = before.index.intersection(val.index)
        val.loc[idx] = before.reindex(idx).to_numpy()
        if field == "Symptom Severity":
            val = val.map(lambda v: SEVMAP.get(v, np.nan) if isinstance(v, str) else v)
        return pd.to_numeric(val, errors="coerce").fillna(0).to_numpy()

    def _count_until(self, frame: pd.DataFrame, field: str | None, h: float) -> np.ndarray:
        x = frame if field is None else frame[frame["field"] == field]
        lim = x["issue_key"].map(self.c0) + pd.Timedelta(hours=h)
        return x[x["created"] <= lim].groupby("issue_key").size().reindex(self.d["key"]).fillna(0).to_numpy()

    def merkmale(self, h: float) -> np.ndarray:
        """Matrix (Tickets × NAMES) zum Zeitpunkt Eingang + h Stunden."""
        return np.column_stack([self._as_of("Support reference count", h), self._as_of("UIS", h), self._as_of("Symptom Severity", h),
                                self._count_until(self.ch, "RemoteIssueLink", h), self._count_until(self.ch, "Link", h),
                                self._count_until(self.ch, "Attachment", h), self._count_until(self.cm, None, h)])

    def text(self, splits=("train", "cal", "test"), fit_split="train") -> np.ndarray:
        """TF-IDF + SVD(128) wie in V17, gelernt auf `fit_split`."""
        sp = self.d["split"].to_numpy()
        vec, svd = vectorizer(100_000), TruncatedSVD(128, random_state=C.SEED)
        Z = np.zeros((len(self.d), 128))
        fit = sp == fit_split
        Z[fit] = svd.fit_transform(vec.fit_transform(tfidf_text(self.d[fit])))
        for s in splits:
            if s != fit_split:
                m = sp == s
                Z[m] = svd.transform(vec.transform(tfidf_text(self.d[m])))
        return Z


def lgbm(seed: int = C.SEED) -> lgb.LGBMClassifier:
    return lgb.LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31, random_state=seed, verbose=-1, n_jobs=8)


def bewerte_modell(X: np.ndarray, y: np.ndarray, tr, ca, te, seed: int = C.SEED) -> tuple[dict, lgb.LGBMClassifier]:
    """Trainiert LightGBM wie in V17 und bewertet auf dem ganzen Test-Split: Fehlerkosten, Macro-F1, AUROC „dringend“."""
    t = TASKS["D1"]
    m = lgbm(seed)
    m.fit(X[tr], y[tr])
    Pt, Pc = m.predict_proba(X[te]), m.predict_proba(X[ca])
    r = bewerten(y[te], Pt, m.classes_, Pc, y[ca], C=t.kosten(m.classes_), mensch=t.mensch)
    hi = [list(m.classes_).index(c) for c in DRINGEND]
    return {"macro_f1": round(float(r["macro_f1"]), 3), "kosten_optimal": r["kosten"]["kosten_je_100_kostenoptimal"],
            "dringend_auroc": round(float(roc_auc_score(np.isin(y[te], DRINGEND), Pt[:, hi].sum(1))), 3)}, m
