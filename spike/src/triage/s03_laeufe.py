"""Schritt 3: führt Verfahren auf Aufgaben aus und bewertet sie (metriken.py).

Aufruf:   python -m triage.s03_laeufe --task R1 --method K1
          python -m triage.s03_laeufe --task all --method plan      (alles laut PLAN; erledigte werden übersprungen)
Ergebnis: work/results/<Aufgabe>/<Verfahren>.json und .npz (Wahrscheinlichkeiten)
Bewertet wird auf dem ganzen Test-Split und auf der Stichprobe (1.000 Tickets); verglichen wird auf der Stichprobe.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from . import config as C
from .metriken import bewerten
from .tasks import TASKS

PLAN = {  # welche Verfahren auf welcher Aufgabe laufen
    "E1": ["R", "K1", "K2", "K3", "E1", "E2", "S1b", "S1", "L1@qwen3-8b", "L1@qwen3-14b"],
    "E1b": ["R", "K1", "E1", "E2", "S1", "L1@qwen3-14b"],  # V15
    "E2": ["R", "K1", "E1", "L1@qwen3-8b", "L1@qwen3-14b", "L2@qwen3-8b", "L2@qwen3-14b"],  # L2: V1
    "R1": ["R", "K1", "K2", "K3", "E1", "E2", "S1b", "S1", "L1@qwen3-8b", "L1@qwen3-14b", "L2@qwen3-8b", "L2@qwen3-14b", "L4@qwen3-14b"],  # L4: V16
    "R2": ["R", "K1", "K2", "E1", "E2", "S1b", "S1", "L2@qwen3-8b", "L2@qwen3-14b", "L4@qwen3-14b"],  # L4: V16
    "R3": ["R", "K1", "E1", "kNN"],
    "D1": ["R", "K1", "K4", "S1b", "S1", "L1@qwen3-8b", "L1@qwen3-14b", "L3@qwen3-8b"],  # L3: V7
    "D2": ["R", "K1", "K2", "K3", "K4", "E1", "E2", "S1b", "S1", "L1@qwen3-8b", "L1@qwen3-14b", "L2@qwen3-8b", "L2@qwen3-14b", "L3@qwen3-8b"],  # L3: V7
    "D3": ["R", "K1", "K3", "G", "E1"],
}


def registry():
    """Kürzel → Verfahren. GPU- und LLM-Verfahren nur, wenn die Pakete installiert sind."""
    from .methods.g_zaehlregression import CountReg
    from .methods.k1_tfidf_lr import TfidfLR
    from .methods.k2_svm import TfidfSVM
    from .methods.k3_lightgbm import LGBM
    from .methods.k4_ordinal import Ordinal
    from .methods.r_regel import Rule
    reg = {"R": Rule, "K1": TfidfLR, "K2": TfidfSVM, "K3": LGBM, "K4": Ordinal, "G": CountReg}
    try:
        from .methods.e1_embeddings_lr import EmbedLR
        from .methods.e2_modernbert import EncoderFT
        from .methods.knn import KNN
        from .methods.s1_laya import LayaBase, LayaFT
        reg.update({"E1": EmbedLR, "kNN": KNN, "E2": EncoderFT, "S1b": LayaBase, "S1": LayaFT})
    except ImportError as e:
        print("Hinweis: neuronale Verfahren nicht geladen:", e)
    try:
        from .methods.l1_zero_shot import LLM
        from .methods.l2_beispiele import LLMFewShot
        from .methods.l3_basisraten import LLMBaseRate
        from .methods.l4_kontext import LLMRetrieval
        for b in C.LLM_BACKENDS:
            for k, cls in (("L1", LLM), ("L2", LLMFewShot), ("L3", LLMBaseRate), ("L4", LLMRetrieval)):
                reg[f"{k}@{b}"] = lambda t, b=b, cls=cls: cls(t, b)
    except ImportError as e:
        print("Hinweis: LLM-Verfahren nicht geladen:", e)
    return reg


def flag_metrics(y, P, classes, dringend):
    idx = [list(classes).index(c) for c in dringend if c in list(classes)]
    if not idx:
        return None
    p = P[:, idx].sum(1)
    wahr = np.isin(y, dringend)
    if wahr.all() or not wahr.any():
        return None
    rows = []
    for anteil in [0.02, 0.05, 0.10, 0.20]:
        k = max(1, int(round(anteil * len(p))))
        top = np.argsort(-p)[:k]
        f = np.zeros(len(p), bool); f[top] = True
        rows.append({"markiert_%": anteil * 100, "berechtigt_precision_%": round(wahr[f].mean() * 100, 1),
                     "erkannt_recall_%": round(wahr[f].sum() / wahr.sum() * 100, 1)})
    return {"auroc": round(roc_auc_score(wahr, p), 3), "anteil_dringend_%": round(wahr.mean() * 100, 1), "nach_anteil_markiert": rows}


def run_one(task_id: str, method_id: str, force=False) -> dict | None:
    out = C.RESULTS / task_id / f"{method_id}.json"
    if out.exists() and not force:
        print(f"{task_id}/{method_id}: schon erledigt")
        return json.loads(out.read_text(encoding="utf-8"))
    task = TASKS[task_id]
    d = pd.read_parquet(C.TASKS_DIR / f"{task_id}.parquet")
    M = registry()[method_id](task)
    tr = d[d.split == "train"]
    if len(tr) > M.max_train:
        tr = tr.sample(M.max_train, random_state=C.SEED)
    ca, te = d[d.split == "cal"], d[d.split == "test"]
    if M.only_sample:
        ca, te = ca[ca["sample"]], te[te["sample"]]
    print(f"{task_id}/{method_id}: train {len(tr)}, cal {len(ca)}, test {len(te)}", flush=True)
    t0 = time.time()
    M.fit(tr, ca)
    t_fit = time.time() - t0
    t1 = time.time()
    Pc = M.predict_proba(ca)
    Pt = M.predict_proba(te)
    t_pred = (time.time() - t1) / max(len(ca) + len(te), 1) * 1000
    cl = M.classes_
    res = {"task": task_id, "method": method_id, "n_train": len(tr), "info": M.info,
           "laufzeit": {"fit_s": round(t_fit, 1), "ms_je_ticket": round(t_pred, 2)}}
    C_ = task.kosten(cl)
    for name, mask in [("test", np.ones(len(te), bool)), ("stichprobe", te["sample"].to_numpy())]:
        if mask.sum() == 0 or (name == "test" and M.only_sample):
            continue
        cmask = ca["sample"].to_numpy() if name == "stichprobe" else np.ones(len(ca), bool)
        yt = te["y"].to_numpy()[mask]
        keep = np.isin(yt, cl)
        r = bewerten(yt[keep], Pt[mask][keep], cl, Pc[cmask], ca["y"].to_numpy()[cmask], C=C_, mensch=task.mensch)
        r["unbekannte_klasse_im_test"] = int((~keep).sum())
        maj = tr["y"].value_counts().index[0]
        yi = np.array([list(cl).index(v) for v in yt[keep]])
        mi = list(cl).index(maj) if maj in list(cl) else 0
        r["kosten_mehrheit_je_100"] = round(float(C_[yi, mi].mean() * 100), 1)
        if task.dringend:
            r["dringend"] = flag_metrics(yt[keep], Pt[mask][keep], cl, task.dringend)
        res[name] = r
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out.with_suffix(".npz"), classes=np.array(cl, dtype=object), keys_test=te["key"].to_numpy(dtype=object),
                        P_test=Pt, keys_cal=ca["key"].to_numpy(dtype=object), P_cal=Pc)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    s = res.get("stichprobe", {})
    print(f"  → acc {s.get('accuracy')} macro-F1 {s.get('macro_f1')} ECE {s.get('kalibrierung', {}).get('ece')} "
          f"Kosten {s.get('kosten')}  ({t_fit:.0f}s fit, {t_pred:.1f} ms/Ticket)", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="all")
    ap.add_argument("--method", required=True, help="Kürzel, kommagetrennt (R,K1,…) oder 'plan'")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    tasks = list(PLAN) if args.task == "all" else args.task.split(",")
    for t in tasks:
        want = args.method.split(",")
        methods = PLAN[t] if args.method == "plan" else [m for m in PLAN[t] if m in want or m.split("@")[0] in want]
        for m in methods:
            try:
                run_one(t, m, args.force)
            except Exception:
                print(f"FEHLER {t}/{m}:\n{traceback.format_exc()}", flush=True)


if __name__ == "__main__":
    main()
