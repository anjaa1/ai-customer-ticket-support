"""Folgeversuch V6: Cross-Encoder auf Jira-Duplikaten nachtrainieren und als Reranker testen.

Hypothese (BEFUNDE B9): Der vortrainierte Cross-Encoder (MS MARCO, Websuche) kennt „gleiches Problem“ in Jira nicht.
Training: Duplikate aus 2015–2019 mit Link auf ein älteres Original. Positive Paare = (Duplikat, Original);
schwere negative Paare = die 4 ähnlichsten älteren Tickets laut Dense-Suche, die kein Original sind.
Bewertung: Reranking der Top-50 aus „hybrid“ für dieselben 426 Abfragen wie alle E3-Verfahren (2020 – 09/2021).

Aufruf:  python -m triage.v6_cross      Ergebnis: /work/results/E3/ce_ft.json
"""
from __future__ import annotations

import json
import pickle
import time

import numpy as np
import pandas as pd
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from . import config as C
from .retrieval import evaluate, load

DEVICE = "cuda"


def train_pairs(corpus: pd.DataFrame, X: np.ndarray, rng, neg_from: int = 0, neg_to: int = 4) -> list[tuple[str, str, float]]:
    links = pd.read_parquet(C.PARQUET / "issuelinks.parquet", columns=["issue_key", "type_name", "linked_key"])
    links = links[links["type_name"] == "Duplicate"]
    core = pd.read_parquet(C.PARQUET / "issues_core.parquet", columns=["key", "resolution"]).drop_duplicates("key")
    pos = pd.Series(np.arange(len(corpus)), index=corpus["key"])
    cre = corpus["created"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy(dtype="datetime64[ns]")
    gid = corpus["gid"].to_numpy()
    dup = set(core.loc[core["resolution"] == "Duplicate", "key"])
    lo, hi = pd.Timestamp("2015-01-01", tz="UTC"), pd.Timestamp(C.SPLITS["train"][1], tz="UTC")
    p = links[links["issue_key"].isin(dup) & links["issue_key"].isin(pos.index) & links["linked_key"].isin(pos.index)]
    qi, ti = pos[p["issue_key"]].to_numpy(), pos[p["linked_key"]].to_numpy()
    keep = (cre[ti] < cre[qi]) & (cre[qi] >= lo.tz_localize(None).to_datetime64()) & (cre[qi] < hi.tz_localize(None).to_datetime64())
    qi, ti = qi[keep], ti[keep]
    txt = (corpus["title"] + " . " + corpus["desc"].str.slice(0, 600)).to_numpy()
    pairs = []
    for q, t in zip(qi, ti):
        pairs.append((txt[q], txt[t], 1.0))
        s = X @ X[q]
        s[(cre >= cre[q]) | (gid == gid[q]) | (gid == gid[t])] = -1
        top = np.argpartition(-s, neg_to)[:neg_to]
        top = top[np.argsort(-s[top])][neg_from:]
        for j in (rng.choice(top, 4, replace=False) if len(top) > 4 else top):
            pairs.append((txt[q], txt[j], 0.0))
    rng.shuffle(pairs)
    return pairs


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--neg-from", type=int, default=0, help="Negative aus den Dense-Rängen ab hier (V6: 0, V6b: 10)")
    ap.add_argument("--neg-to", type=int, default=4)
    ap.add_argument("--epochs", type=int, default=1)
    ap.add_argument("--name", default="ce_ft")
    args = ap.parse_args()
    t0 = time.time()
    rng = np.random.default_rng(C.SEED)
    q, corpus = load()
    X = np.load(C.WORK / "emb" / "E3_corpus.npy")
    pairs = train_pairs(corpus, X, rng, args.neg_from, args.neg_to)
    print(f"V6: {len(pairs)} Trainingspaare ({sum(p[2] for p in pairs):.0f} positiv)", flush=True)
    tok = AutoTokenizer.from_pretrained(C.CROSS_ENCODER)
    model = AutoModelForSequenceClassification.from_pretrained(C.CROSS_ENCODER).to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    lossf = torch.nn.BCEWithLogitsLoss()
    model.train()
    bs = 32
    pairs = pairs * args.epochs
    for b in range(0, len(pairs), bs):
        a, c, y = zip(*pairs[b:b + bs])
        enc = tok(list(a), list(c), truncation=True, max_length=384, padding=True, return_tensors="pt").to(DEVICE)
        loss = lossf(model(**enc).logits.view(-1), torch.tensor(y, device=DEVICE))
        loss.backward(); opt.step(); opt.zero_grad()
        if (b // bs) % 200 == 0:
            print(f"  Schritt {b // bs}, Loss {loss.item():.3f}", flush=True)
    model.eval()
    hybrid, _, _ = pickle.loads((C.WORK / "emb" / "E3_rank_hybrid.pkl").read_bytes())
    ranked = []
    with torch.no_grad():
        for i, (idx, _) in enumerate(hybrid):
            a = [q["txt"].iloc[i]] * len(idx)
            c = corpus["txt"].iloc[idx].tolist()
            enc = tok(a, c, truncation=True, max_length=384, padding=True, return_tensors="pt").to(DEVICE)
            s = model(**enc).logits.view(-1).float().cpu().numpy()
            o = np.argsort(-s)
            ranked.append((idx[o], s[o]))
    res = {"task": "E3", "method": args.name, "laufzeit_s": round(time.time() - t0, 1),
           "info": {"basis": C.CROSS_ENCODER, "trainingspaare": len(pairs) // args.epochs, "epochen": args.epochs, "lr": 2e-5,
                    "negative": f"4 zufällige aus den Dense-Rängen {args.neg_from + 1}–{args.neg_to} je positivem Paar"},
           "alle": evaluate(q, corpus, ranked),
           "test": evaluate(q[q.split == "test"].reset_index(drop=True), corpus, [r for r, s in zip(ranked, q["split"]) if s == "test"])}
    (C.RESULTS / "E3" / f"{args.name}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"E3/{args.name}:", res["alle"], flush=True)


if __name__ == "__main__":
    main()
