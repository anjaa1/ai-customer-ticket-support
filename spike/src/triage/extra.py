"""Folgeversuche V9–V13 (zweite Runde, siehe BEFUNDE.md).

V9   Statistik: 95-%-Bootstrap-Intervalle (2.000×) für Macro-F1 und Fehlerkosten der besten Verfahren je Aufgabe,
     exakter McNemar-Test zwischen den beiden besten. Frage: Sind die Abstände echt?
V10  H2 Merkmals-Ablation: TF-IDF nur Titel gegen Titel + Beschreibung; LightGBM nur Text gegen Text + Strukturmerkmale.
V11  Zweistufiges Routing R1 als echtes Modell: Stufe 1 „Jira-Familie oder Produkt“, Stufe 2 innerhalb der Jira-Familie.
V12  Transfertest auf Datensatz B (synthetischer Kunden-Support, EN/DE): Queue, Priorität, Typ mit TF-IDF und ModernBERT.
V13  Überschätzt das LLM die Dringlichkeit auch dort, wo „hoch“ häufig ist? Qwen3 14B auf der Priorität von Datensatz B.

Aufruf:  python -m triage.extra --v 9,10,11      (V12/V13 brauchen /dataB, V13 zusätzlich Ollama)
Ergebnis: /work/results/folgeversuche_2.json (wird je Versuch ergänzt)
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

from . import config as C
from .tasks import TASKS, Task

OUT = C.RESULTS / "folgeversuche_2.json"
SEED = C.SEED


def save(key, val):
    res = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    res[key] = val
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    print(key, json.dumps(val, ensure_ascii=False, default=float)[:1500], flush=True)


# ---------------------------------------------------------------- V9 Statistik
def _sample_preds(task, method):
    from .followups import _scaled
    d = pd.read_parquet(C.TASKS_DIR / f"{task}.parquet")
    te = d[(d.split == "test") & d["sample"]][["key", "y"]]
    p, cl, _ = _scaled(task, method)
    x = te.merge(p, on="key")
    x = x[x["y"].isin(cl)]
    return x, cl


def v9():
    cand = {"E1": ["E2", "S1", "K1"], "R1": ["E2", "K1", "S1"], "R2": ["S1", "K1", "K2"],
            "D1": ["S1", "K4", "K1"], "D2": ["K4", "K3", "E1", "S1"]}
    rng = np.random.default_rng(SEED)
    out = {}
    for task, methods in cand.items():
        t = TASKS[task]
        base = None
        rows = {}
        for m in methods:
            x, cl = _sample_preds(task, m)
            Cm = t.kosten(cl)
            yi = np.array([cl.index(v) for v in x["y"]])
            P = np.vstack(x["P"])
            E = P @ Cm
            dec = E.argmin(1)
            cost = np.where(E.min(1) <= t.mensch, Cm[yi, dec], t.mensch)   # kostenoptimal mit Mensch
            pred = P.argmax(1)
            if base is None:
                base = x["key"].to_numpy()
            idx = pd.Series(range(len(x)), index=x["key"]).reindex(base).dropna().astype(int).to_numpy()
            yi, pred, cost = yi[idx], pred[idx], cost[idx]
            n = len(yi)
            f1s, cs = [], []
            for _ in range(2000):
                b = rng.integers(0, n, n)
                f1s.append(f1_score(yi[b], pred[b], average="macro", labels=range(len(cl)), zero_division=0))
                cs.append(cost[b].mean() * 100)
            rows[m] = {"macro_f1": round(f1_score(yi, pred, average="macro", labels=range(len(cl)), zero_division=0), 3),
                       "macro_f1_ki95": [round(np.percentile(f1s, 2.5), 3), round(np.percentile(f1s, 97.5), 3)],
                       "kosten_je_100": round(cost.mean() * 100, 1),
                       "kosten_ki95": [round(np.percentile(cs, 2.5), 1), round(np.percentile(cs, 97.5), 1)],
                       "_ok": (pred == yi), "_cost": cost}
        a, b = methods[0], methods[1]
        oa, ob = rows[a]["_ok"], rows[b]["_ok"]
        n01, n10 = int((oa & ~ob).sum()), int((~oa & ob).sum())
        p = binomtest(min(n01, n10), n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
        diff = rows[a]["_cost"] - rows[b]["_cost"]
        bd = [diff[rng.integers(0, len(diff), len(diff))].mean() * 100 for _ in range(2000)]
        out[task] = {"verfahren": {m: {k: v for k, v in r.items() if not k.startswith("_")} for m, r in rows.items()},
                     "mcnemar": {"paar": f"{a} gegen {b}", "nur_a_richtig": n01, "nur_b_richtig": n10, "p": round(float(p), 4)},
                     "kostendifferenz_a_minus_b_je_100": {"mittel": round(float(diff.mean() * 100), 1),
                                                          "ki95": [round(np.percentile(bd, 2.5), 1), round(np.percentile(bd, 97.5), 1)]},
                     "n": int(len(oa))}
    save("V9_statistik", out)


# ---------------------------------------------------------------- V10 Merkmals-Ablation (H2)
def v10():
    from .methods.base import tfidf_text
    from .methods.classic import FEAT, LGBM, TfidfLR
    out = {}
    for task in ["E1", "R1", "D2"]:
        d = pd.read_parquet(C.TASKS_DIR / f"{task}.parquet")
        tr, te = d[d.split == "train"], d[(d.split == "test") & d["sample"]]
        res = {}
        for name, mod in [("nur_titel", lambda x: x.assign(desc="")), ("titel_beschreibung", lambda x: x)]:
            m = TfidfLR(TASKS[task]); m.fit(mod(tr), None)
            res[f"K1_{name}"] = round(f1_score(te["y"], m.classes_[m.predict_proba(mod(te)).argmax(1)], average="macro"), 3)
        trs = tr.sample(min(len(tr), 80_000), random_state=SEED)
        m = LGBM(TASKS[task]); m.fit(trs, None)
        res["K3_text_und_merkmale"] = round(f1_score(te["y"], m.classes_[m.predict_proba(te).argmax(1)], average="macro"), 3)
        res["K3_merkmale_wichtigkeit"] = m.info.get("wichtigkeit_merkmale")
        zero = lambda x: x.assign(**{f: 0 for f in FEAT})
        m = LGBM(TASKS[task]); m.fit(zero(trs), None)
        res["K3_nur_text"] = round(f1_score(te["y"], m.classes_[m.predict_proba(zero(te)).argmax(1)], average="macro"), 3)
        out[task] = res
        print(task, res, flush=True)
    save("V10_merkmale_H2", out)


# ---------------------------------------------------------------- V11 Zweistufiges Routing R1
JIRA = {"Jira", "Jira Software", "Jira Service Management", "Advanced Roadmaps"}


def v11():
    from .methods.classic import TfidfLR
    d = pd.read_parquet(C.TASKS_DIR / "R1.parquet")
    tr, ca, te = d[d.split == "train"], d[(d.split == "cal") & d["sample"]], d[(d.split == "test") & d["sample"]]
    grp = lambda s: s.where(~s.isin(JIRA), "Jira-Familie")
    t1 = Task("R1a", "")
    s1 = TfidfLR(t1); s1.fit(tr.assign(y=grp(tr["y"])), None)
    s2 = TfidfLR(t1); s2.fit(tr[tr["y"].isin(JIRA)], None)
    flat = TfidfLR(TASKS["R1"]); flat.fit(tr, None)
    P1 = s1.predict_proba(te); P2 = s2.predict_proba(te); Pf = flat.predict_proba(te)
    c1, c2 = list(s1.classes_), list(s2.classes_)
    pred1 = np.array(c1)[P1.argmax(1)]
    pred = np.where(pred1 == "Jira-Familie", np.array(c2)[P2.argmax(1)], pred1)
    conf = np.where(pred1 == "Jira-Familie", P1.max(1) * P2.max(1), P1.max(1))
    y = te["y"].to_numpy()

    def with_human(ok, conf, h=0.3):
        best = None
        for thr in np.linspace(0, 1, 41):
            auto = conf >= thr
            k = np.where(auto, (~ok).astype(float), h).mean() * 100
            if best is None or k < best[0]:
                best = (round(k, 1), round(auto.mean() * 100, 1), round(float(thr), 3))
        return {"kosten_je_100": best[0], "automatisch_%": best[1], "schwelle": best[2]}

    okh, okf = pred == y, np.array(flat.classes_)[Pf.argmax(1)] == y
    s1ok = grp(pd.Series(pred1)).to_numpy() == grp(pd.Series(y)).to_numpy()
    out = {"flach_K1": {"accuracy": round(okf.mean(), 3), **with_human(okf, Pf.max(1))},
           "zweistufig_K1": {"accuracy": round(okh.mean(), 3), **with_human(okh, conf)},
           "nur_stufe1": {"accuracy": round(float((pred1 == grp(pd.Series(y)).to_numpy()).mean()), 3), **with_human(s1ok, P1.max(1))},
           "hinweis": "Kosten: Fehler 1, Mensch 0,3; beste Schwelle auf der Test-Stichprobe gewählt (optimistisch, für beide gleich)"}
    save("V11_zweistufiges_routing", out)


# ---------------------------------------------------------------- V12 / V13 Transfer auf Datensatz B
def load_b():
    d = pd.read_csv("/dataB/aa_dataset-tickets-multi-lang-5-2-50-version.csv")
    d = d.dropna(subset=["body"]).drop_duplicates(["subject", "body"]).reset_index(drop=True)
    d["key"] = "B-" + d.index.astype(str)
    d["title"] = d["subject"].fillna("").str.slice(0, 300)
    d["desc"] = d["body"].fillna("").str.slice(0, 2000)
    tr, rest = train_test_split(d, test_size=0.2, random_state=SEED, stratify=d["queue"])
    ca, te = train_test_split(rest, test_size=0.5, random_state=SEED, stratify=rest["queue"])
    for x, s in [(tr, "train"), (ca, "cal"), (te, "test")]:
        d.loc[x.index, "split"] = s
    d["sample"] = False
    d.loc[te.sample(min(1000, len(te)), random_state=SEED).index, "sample"] = True
    d.loc[ca.sample(min(1000, len(ca)), random_state=SEED).index, "sample"] = True
    return d


B_TASKS = {
    "queue": Task("Bq", "Which support queue should handle this customer ticket?"),
    "priority": Task("Bp", "How urgent is this customer ticket?",
                     {"high": "high: urgent, business impact, needs immediate attention", "medium": "medium: normal urgency",
                      "low": "low: minor request, no time pressure"},
                     ordnung=["high", "medium", "low"], unter={"high": 5, "medium": 2}, mensch=1.0, dringend=("high",)),
    "type": Task("Bt", "What type of customer ticket is this?",
                 {"Incident": "Incident: something is broken or not working", "Request": "Request: the customer asks for something",
                  "Problem": "Problem: an underlying, recurring issue", "Change": "Change: a requested change to a system or service"}),
}


def v12():
    from .metriken import bewerten
    from .methods.classic import TfidfLR
    from .methods.neural import EncoderFT
    d = load_b()
    out = {"n": d["split"].value_counts().to_dict(), "sprachen": d["language"].value_counts().to_dict(),
           "hinweis": "synthetischer Datensatz (Tobi-Bueck/customer-support-tickets, CC BY-NC 4.0); zufälliger, nach Queue geschichteter Split"}
    for target, t in B_TASKS.items():
        x = d.assign(y=d[target])
        tr, ca, te = x[x.split == "train"], x[(x.split == "cal") & x["sample"]], x[(x.split == "test") & x["sample"]]
        res = {}
        for name, M in [("K1", TfidfLR), ("E2_ModernBERT", EncoderFT)]:
            t.id = "B" + target  # eigene Embedding-/Cache-Schlüssel
            m = M(t)
            if name.startswith("E2"):
                m.max_train = 20_000
            m.fit(tr.sample(min(len(tr), m.max_train), random_state=SEED), ca)
            r = bewerten(te["y"].to_numpy(), m.predict_proba(te), m.classes_, m.predict_proba(ca), ca["y"].to_numpy(),
                         C=t.kosten(m.classes_), mensch=t.mensch)
            res[name] = {"macro_f1": r["macro_f1"], "accuracy": r["accuracy"], "top3": r["top3"], "ece": r["kalibrierung"]["ece"],
                         "kosten": r.get("kosten"),
                         "macro_f1_en": round(f1_score(te.loc[te.language == "en", "y"], m.classes_[m.predict_proba(te[te.language == "en"]).argmax(1)], average="macro"), 3),
                         "macro_f1_de": round(f1_score(te.loc[te.language == "de", "y"], m.classes_[m.predict_proba(te[te.language == "de"]).argmax(1)], average="macro"), 3)}
            maj = tr["y"].value_counts().index[0]
            yi = np.array([list(m.classes_).index(v) for v in te["y"]])
            res["mehrheit_kosten_je_100"] = round(float(t.kosten(m.classes_)[yi, list(m.classes_).index(maj)].mean() * 100), 1)
            print(target, name, res[name], flush=True)
        out[target] = res
    save("V12_transfer_B", out)


def v13():
    from .metriken import bewerten
    from .methods.llm import LLM
    d = load_b()
    t = B_TASKS["priority"]
    x = d.assign(y=d["priority"])
    tr, ca, te = x[x.split == "train"], x[(x.split == "cal") & x["sample"]], x[(x.split == "test") & x["sample"]]
    m = LLM(t, "qwen3-14b"); m.fit(tr, ca)
    Pt, Pc = m.predict_proba(te), m.predict_proba(ca)
    r = bewerten(te["y"].to_numpy(), Pt, m.classes_, Pc, ca["y"].to_numpy(), C=t.kosten(m.classes_), mensch=t.mensch)
    pred = m.classes_[Pt.argmax(1)]
    save("V13_llm_dringlichkeit_B", {"verteilung_wahr_%": (te["y"].value_counts(normalize=True) * 100).round(1).to_dict(),
                                      "verteilung_vorhergesagt_%": (pd.Series(pred).value_counts(normalize=True) * 100).round(1).to_dict(),
                                      "macro_f1": r["macro_f1"], "accuracy": r["accuracy"], "kosten": r.get("kosten"),
                                      "ece": r["kalibrierung"]["ece"], "fehlgeschlagen": m.info.get("fehlgeschlagen")})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v", required=True)
    for v in ap.parse_args().v.split(","):
        {"9": v9, "10": v10, "11": v11, "12": v12, "13": v13, "14": v14, "17": v17}[v.strip()]()



# ---------------------------------------------------------------- V14 Kontext-Obergrenze für die Priorität
def v14():
    """Hypothese: Die Priorität hängt an Kontext außerhalb des Tickets (betroffene Kunden, Nachfrage).
    Kontextfelder im Datensatz: Support reference count (verknüpfte Support-Fälle), Votes, Watches, UIS, Severity.
    ACHTUNG: Diese Werte liegen nur im Endstand vor (wachsen nach dem Eingang). Das Ergebnis ist eine Obergrenze
    dafür, was CRM-/Monitoring-Daten beitragen könnten, kein einsatzfähiges Modell."""
    import lightgbm as lgb
    from sklearn.decomposition import TruncatedSVD
    from sklearn.metrics import roc_auc_score
    from .data import field_id
    from .methods.base import tfidf_text
    from .methods.classic import vectorizer
    from .metriken import bewerten
    d = pd.read_parquet(C.TASKS_DIR / "D1.parquet")
    ids = {n: field_id(n) for n in ["Support reference count", "UIS", "Symptom Severity"]}
    f = pd.read_parquet(C.PARQUET / "issues_fields.parquet", columns=["key"] + list(ids.values())).drop_duplicates("key").set_index("key")
    core = pd.read_parquet(C.PARQUET / "issues_core.parquet", columns=["key", "votes", "watches"]).drop_duplicates("key").set_index("key")
    sev = f[ids["Symptom Severity"]].map(lambda v: v.get("value") if isinstance(v, dict) else v)
    sevnum = sev.map({"Severity 1 - Critical": 3, "Severity 2 - Major": 2, "Severity 3 - Minor": 1, "Major": 2, "Minor": 1}).fillna(0)
    ctx = pd.DataFrame({"support_refs": pd.to_numeric(f[ids["Support reference count"]], errors="coerce"),
                        "uis": pd.to_numeric(f[ids["UIS"]], errors="coerce"),
                        "severity": sevnum}).join(core)
    d = d.drop(columns=[c for c in ("votes", "watches") if c in d.columns]).join(ctx, on="key")
    cols = ["support_refs", "uis", "severity", "votes", "watches"]
    tr, ca, te = d[d.split == "train"], d[d.split == "cal"], d[d.split == "test"]
    vec, svd = vectorizer(100_000), TruncatedSVD(128, random_state=SEED)
    Ztr = svd.fit_transform(vec.fit_transform(tfidf_text(tr)))
    Z = {s: svd.transform(vec.transform(tfidf_text(x))) for s, x in [("cal", ca), ("test", te)]}
    t = TASKS["D1"]
    out = {"hinweis": "Kontextfelder im Endstand: Obergrenze, kein einsatzfähiges Modell",
           "fuellgrad_test_%": {c: round(float(te[c].notna().mean() * 100), 1) for c in cols}}
    for name, use_text, use_ctx in [("nur_text", True, False), ("nur_kontext", False, True), ("text_und_kontext", True, True)]:
        def X(df, z):
            parts = ([z] if use_text else []) + ([np.log1p(df[cols].clip(lower=0).to_numpy(dtype=float))] if use_ctx else [])
            return np.hstack(parts)
        m = lgb.LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31, random_state=SEED, verbose=-1, n_jobs=8)
        m.fit(X(tr, Ztr), tr["y"])
        Pt, Pc = m.predict_proba(X(te, Z["test"])), m.predict_proba(X(ca, Z["cal"]))
        r = bewerten(te["y"].to_numpy(), Pt, m.classes_, Pc, ca["y"].to_numpy(), C=t.kosten(m.classes_), mensch=t.mensch)
        hi = [list(m.classes_).index(c) for c in ("Highest", "High")]
        auc = roc_auc_score(te["y"].isin(["Highest", "High"]), Pt[:, hi].sum(1))
        out[name] = {"macro_f1": r["macro_f1"], "accuracy": r["accuracy"], "kosten": r.get("kosten"), "dringend_auroc": round(auc, 3)}
        if use_ctx:
            imp = m.feature_importances_[-len(cols):]
            out[name]["wichtigkeit_kontext"] = {c: int(v) for c, v in zip(cols, imp)}
        print(name, out[name], flush=True)
    yi = np.array([list(m.classes_).index(v) for v in te["y"]])
    out["mehrheit_kosten_je_100"] = round(float(t.kosten(m.classes_)[yi, list(m.classes_).index("Low")].mean() * 100), 1)
    save("V14_kontext_prioritaet", out)



# ---------------------------------------------------------------- V17 Frühsignale für die Priorität
def v17():
    """Wie viel der V14-Obergrenze ist früh erreichbar? Kontext zum Zeitpunkt Eingang + h (0, 1, 7 Tage),
    rekonstruiert aus der Änderungshistorie: Support reference count, UIS, Symptom Severity (Stand zu t),
    Anzahl RemoteIssueLink-/Link-/Attachment-Änderungen und Kommentare bis t. Votes/Watches haben keine Historie
    und fehlen deshalb. Ziel: Priorität im Endzustand."""
    import duckdb
    import lightgbm as lgb
    from sklearn.decomposition import TruncatedSVD
    from sklearn.metrics import roc_auc_score
    from .data import field_id, ts
    from .methods.base import tfidf_text
    from .methods.classic import vectorizer
    from .metriken import bewerten
    d = pd.read_parquet(C.TASKS_DIR / "D1.parquet")
    import pyarrow as pa
    keys = pa.table({"key": d["key"].astype(object).tolist()})  # duckdb kennt den pandas-3-Stringtyp nicht
    con = duckdb.connect()
    con.register("k", keys)
    ch = con.execute(f"""select c.issue_key, c.created, c.field, c.from_string, c.to_string
        from '{(C.PARQUET / 'changelog_items.parquet').as_posix()}' c join k on c.issue_key = k.key
        where c.field in ('Support reference count', 'UIS', 'Symptom Severity', 'RemoteIssueLink', 'Link', 'Attachment')""").df()
    ch["created"] = ts(ch["created"])
    cm = con.execute(f"""select c.issue_key, c.created, c.author from '{(C.PARQUET / 'comments.parquet').as_posix()}' c
        join k on c.issue_key = k.key""").df()
    cm["created"] = ts(cm["created"])
    ids = {n: field_id(n) for n in ["Support reference count", "UIS", "Symptom Severity"]}
    fin = pd.read_parquet(C.PARQUET / "issues_fields.parquet", columns=["key"] + list(ids.values())).drop_duplicates("key").set_index("key")
    sevmap = {"Severity 1 - Critical": 3, "Severity 2 - Major": 2, "Severity 3 - Minor": 1, "Major": 2, "Minor": 1, "Critical": 3}
    final = {"Support reference count": pd.to_numeric(fin[ids["Support reference count"]], errors="coerce"),
             "UIS": pd.to_numeric(fin[ids["UIS"]], errors="coerce"),
             "Symptom Severity": fin[ids["Symptom Severity"]].map(lambda v: v.get("value") if isinstance(v, dict) else v).map(sevmap)}
    c0 = d.set_index("key")["created"]

    def as_of(field, h):
        x = ch[ch["field"] == field].copy()
        x["t"] = x["issue_key"].map(c0) + pd.Timedelta(days=h)
        x = x.sort_values("created")
        before = x[x["created"] <= x["t"]].groupby("issue_key")["to_string"].last()
        first_from = x.groupby("issue_key")["from_string"].first()
        val = pd.Series(index=d["key"], dtype=object)
        val[:] = final[field].reindex(d["key"]).to_numpy() if field != "Symptom Severity" else final[field].reindex(d["key"]).to_numpy()
        has = d["key"][d["key"].isin(first_from.index)]
        val.loc[has] = first_from.reindex(has).to_numpy()   # vor der ersten Änderung galt from_string
        val.loc[before.index.intersection(val.index)] = before.reindex(before.index.intersection(val.index)).to_numpy()
        if field == "Symptom Severity":
            return pd.to_numeric(val.map(lambda v: sevmap.get(v, np.nan) if isinstance(v, str) else v), errors="coerce").fillna(0).to_numpy()
        return pd.to_numeric(val, errors="coerce").fillna(0).to_numpy()

    def count_until(frame, field, h):
        x = frame if field is None else frame[frame["field"] == field]
        lim = x["issue_key"].map(c0) + pd.Timedelta(days=h)
        n = x[x["created"] <= lim].groupby("issue_key").size()
        return n.reindex(d["key"]).fillna(0).to_numpy()

    feats = {}
    for h in [0, 1, 7]:
        feats[h] = np.column_stack([as_of("Support reference count", h), as_of("UIS", h), as_of("Symptom Severity", h),
                                    count_until(ch, "RemoteIssueLink", h), count_until(ch, "Link", h),
                                    count_until(ch, "Attachment", h), count_until(cm, None, h)])
    names = ["support_refs", "uis", "severity", "remote_links", "links", "attachments", "kommentare"]
    sp = d["split"].to_numpy()
    tr, ca, te = sp == "train", sp == "cal", sp == "test"
    vec, svd = vectorizer(100_000), TruncatedSVD(128, random_state=SEED)
    Z = np.zeros((len(d), 128))
    Z[tr] = svd.fit_transform(vec.fit_transform(tfidf_text(d[tr])))
    for m in (ca, te):
        Z[m] = svd.transform(vec.transform(tfidf_text(d[m])))
    t = TASKS["D1"]
    y = d["y"].to_numpy()
    out = {"hinweis": "Kontext rekonstruiert zum Zeitpunkt Eingang + h Tage; Votes/Watches ohne Historie, daher nicht enthalten",
           "anteil_mit_signal_test_%": {f"{h}_tage": {n: round(float((feats[h][te][:, i] > 0).mean() * 100), 1) for i, n in enumerate(names)} for h in feats}}
    for h in [0, 1, 7]:
        for name, X in [(f"kontext_{h}_tage", np.log1p(feats[h])), (f"text_und_kontext_{h}_tage", np.hstack([Z, np.log1p(feats[h])]))]:
            m = lgb.LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31, random_state=SEED, verbose=-1, n_jobs=8)
            m.fit(X[tr], y[tr])
            Pt, Pc = m.predict_proba(X[te]), m.predict_proba(X[ca])
            r = bewerten(y[te], Pt, m.classes_, Pc, y[ca], C=t.kosten(m.classes_), mensch=t.mensch)
            hi = [list(m.classes_).index(c) for c in ("Highest", "High")]
            out[name] = {"macro_f1": r["macro_f1"], "kosten_optimal": r["kosten"]["kosten_je_100_kostenoptimal"],
                         "dringend_auroc": round(roc_auc_score(np.isin(y[te], ["Highest", "High"]), Pt[:, hi].sum(1)), 3)}
            if name.startswith("kontext"):
                out[name]["wichtigkeit"] = {n: int(v) for n, v in zip(names, m.feature_importances_)}
            print(name, out[name], flush=True)
    save("V17_fruehsignale_prioritaet", out)


if __name__ == "__main__":
    main()
