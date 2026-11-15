"""E3 Duplikat-Erkennung: Retrieval-Verfahren über alle älteren Tickets.

Verfahren: tfidf, bm25, dense (bge), hybrid (Rangfusion bm25 + dense), ce (Cross-Encoder über Top-50 von hybrid),
llm@<backend> (lokales LLM wählt aus den Top-20 von hybrid das Original oder „keines“).
Kandidaten: alle Tickets, die vor der Abfrage angelegt wurden, ohne den eigenen Zwilling.
Kennzahlen: Recall@k, MRR, und für einen Duplikat-Hinweis die Trennschärfe des Top-1-Scores (AUROC).

Aufruf:  python -m triage.retrieval --method tfidf,bm25,dense,hybrid,ce,llm@qwen3-8b
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import roc_auc_score

from . import config as C

K = 50


def load():
    q = pd.read_parquet(C.TASKS_DIR / "E3.parquet")
    corpus = pd.read_parquet(C.TASKS_DIR / "E3_corpus.parquet").reset_index(drop=True)
    corpus["txt"] = corpus["title"] + " . " + corpus["title"] + " . " + corpus["desc"].str.slice(0, 600)
    q["txt"] = q["title"] + " . " + q["title"] + " . " + q["desc"].str.slice(0, 600)
    return q, corpus


def masks(q, corpus):
    cre = corpus["created"].to_numpy()
    gids = corpus["gid"].to_numpy()
    return [(cre < c) & (gids != g) for c, g in zip(q["created"].to_numpy(), q["gid"].to_numpy())]


def topk(S: np.ndarray, valid: np.ndarray, k=K):
    s = np.where(valid, S, -np.inf)
    idx = np.argpartition(-s, k)[:k]
    idx = idx[np.argsort(-s[idx])]
    return idx, s[idx]


def score_tfidf(q, corpus, M):
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=300_000, sublinear_tf=True, strip_accents="unicode")
    X = vec.fit_transform(corpus["txt"])
    Q = vec.transform(q["txt"])
    out = []
    for i in range(len(q)):
        out.append(topk((Q[i] @ X.T).toarray().ravel(), M[i]))
    return out


def score_bm25(q, corpus, M, k1=1.5, b=0.75):
    """BM25 Okapi (gleiche Formel und Parameter wie rank_bm25.BM25Okapi) als Sparse-Matrix.
    rank_bm25 rechnet je Abfrage in einer Python-Schleife über alle Dokumente (Stunden bei 274.000 Tickets)."""
    from scipy import sparse
    from sklearn.feature_extraction.text import CountVectorizer
    cv = CountVectorizer(token_pattern=r"[a-z0-9]+", lowercase=True)
    tf = cv.fit_transform(corpus["txt"]).tocsc().astype(np.float32)
    n = tf.shape[0]
    dl = np.asarray(tf.sum(1)).ravel()
    df = np.diff(tf.indptr)
    idf = np.log((n - df + 0.5) / (df + 0.5))
    idf = np.where(idf < 0, 0.25 * idf[idf > 0].mean(), idf)  # wie rank_bm25: negative IDF durch epsilon * mittlere IDF
    tf = tf.tocoo()
    denom = tf.data + k1 * (1 - b + b * dl[tf.row] / dl.mean())
    W = sparse.csr_matrix((tf.data * (k1 + 1) / denom * idf[tf.col], (tf.row, tf.col)), shape=tf.shape)
    Q = cv.transform(q["txt"])  # Häufigkeit des Begriffs in der Abfrage zählt wie in rank_bm25 mehrfach
    S = (Q @ W.T).toarray() if len(q) * n < 2e8 else None
    return [topk((S[i] if S is not None else (Q[i] @ W.T).toarray().ravel()), M[i]) for i in range(len(q))]


def score_dense(q, corpus, M):
    from .encoders import Embedder
    path = C.WORK / "emb" / "E3_corpus.npy"
    m = Embedder(C.EMBED_MODEL, max_len=256)
    if path.exists():
        X = np.load(path)
    else:
        X = m.encode((corpus["title"] + "\n" + corpus["desc"].str.slice(0, 600)).tolist(), batch_size=128)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, X)
    Q = m.encode((q["title"] + "\n" + q["desc"].str.slice(0, 600)).tolist())
    return [topk(X @ Q[i], M[i]) for i in range(len(q))]


def fuse(a, b, k=K):
    """Reciprocal Rank Fusion zweier Ranglisten."""
    out = []
    for (ia, _), (ib, _) in zip(a, b):
        sc = {}
        for lst in (ia, ib):
            for r, j in enumerate(lst):
                sc[j] = sc.get(j, 0) + 1 / (60 + r)
        top = sorted(sc, key=sc.get, reverse=True)[:k]
        out.append((np.array(top), np.array([sc[j] for j in top])))
    return out


def rerank_ce(q, corpus, base):
    from .encoders import CrossEncoder
    ce = CrossEncoder(C.CROSS_ENCODER, max_len=384)
    out = []
    for i, (idx, _) in enumerate(base):
        pairs = [(q["txt"].iloc[i], corpus["txt"].iloc[j]) for j in idx]
        s = ce.predict(pairs, batch_size=64)
        o = np.argsort(-s)
        out.append((idx[o], s[o]))
    return out


def rerank_llm(q, corpus, base, backend, n=20):
    from .methods.llm import chat_json, load_prompt
    system = load_prompt("duplikat.txt")
    out, tin, tout = [], 0, 0
    for i, (idx, sc) in enumerate(base):
        cand = idx[:n]
        lines = [f"[{r + 1}] {corpus['title'].iloc[j]} :: {corpus['desc'].iloc[j][:200]}" for r, j in enumerate(cand)]
        user = f"NEW TICKET:\n{q['title'].iloc[i]}\n{q['desc'].iloc[i][:800]}\n\nCANDIDATES:\n" + "\n".join(lines)
        schema = {"type": "object", "properties": {"match": {"type": "integer", "minimum": 0, "maximum": len(cand)},
                                                   "confidence": {"type": "number"}}, "required": ["match", "confidence"]}
        try:
            ans, use = chat_json(backend, system, user, schema)
            tin += use["in"]; tout += use["out"]
            m = int(ans.get("match", 0)); conf = float(ans.get("confidence", 0.5))
        except Exception:
            m, conf = 0, 0.0
        order = list(range(len(idx)))
        if 1 <= m <= len(cand):
            order.remove(m - 1); order = [m - 1] + order
        s = np.linspace(1, 0, len(idx)); s[0] = conf if m else 0.0
        out.append((idx[order], s))
    return out, {"tokens_ein": tin, "tokens_aus": tout}


def evaluate(q, corpus, ranked):
    gids = corpus["gid"].to_numpy()
    ranks, top1s, top1ok = [], [], []
    for i, (idx, sc) in enumerate(ranked):
        tg = set(q["targets"].iloc[i])
        hit = [r for r, j in enumerate(idx) if gids[j] in tg]
        ranks.append(hit[0] + 1 if hit else 10_000)
        top1s.append(float(sc[0])); top1ok.append(bool(hit and hit[0] == 0))
    ranks = np.array(ranks)
    res = {"n": len(ranks), **{f"recall@{k}": round(float((ranks <= k).mean()), 3) for k in [1, 3, 5, 10, 20, 50]},
           "mrr": round(float(np.mean(np.where(ranks <= K, 1 / ranks, 0))), 3)}
    if 0 < np.mean(top1ok) < 1:
        res["top1_score_trennt_auroc"] = round(roc_auc_score(top1ok, top1s), 3)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="tfidf,bm25,dense,hybrid,ce")
    args = ap.parse_args()
    q, corpus = load()
    M = masks(q, corpus)
    out_dir = C.RESULTS / "E3"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache = {}
    rank_dir = C.WORK / "emb"

    def get(name):
        """Ranglisten werden auf Platte gespeichert, damit parallele Prozesse sie wiederverwenden (z. B. hybrid aus bm25 + dense)."""
        f = rank_dir / f"E3_rank_{name.replace('@', '_')}.pkl"
        if name not in cache and f.exists():
            import pickle
            cache[name], cache[name + ":s"], cache[name + ":info"] = pickle.loads(f.read_bytes())
        if name not in cache:
            t0 = time.time()
            if name == "tfidf": cache[name] = score_tfidf(q, corpus, M)
            elif name == "bm25": cache[name] = score_bm25(q, corpus, M)
            elif name == "dense": cache[name] = score_dense(q, corpus, M)
            elif name == "hybrid": cache[name] = fuse(get("bm25"), get("dense"))
            elif name == "ce": cache[name] = rerank_ce(q, corpus, get("hybrid"))
            elif name.startswith("llm@"):
                cache[name], extra = rerank_llm(q, corpus, get("hybrid"), name.split("@")[1])
                cache[name + ":info"] = extra
            cache[name + ":s"] = round(time.time() - t0, 1)
            import pickle
            rank_dir.mkdir(parents=True, exist_ok=True)
            f.write_bytes(pickle.dumps((cache[name], cache[name + ":s"], cache.get(name + ":info", {}))))
        return cache[name]

    for m in args.method.split(","):
        path = out_dir / f"{m}.json"
        if path.exists():
            print(f"E3/{m}: schon erledigt"); continue
        ranked = get(m)
        res = {"task": "E3", "method": m, "laufzeit_s": cache[m + ":s"], "info": cache.get(m + ":info", {}),
               "alle": evaluate(q, corpus, ranked),
               "test": evaluate(q[q.split == "test"].reset_index(drop=True), corpus, [r for r, s in zip(ranked, q["split"]) if s == "test"])}
        path.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"E3/{m}: {res['alle']}", flush=True)


if __name__ == "__main__":
    main()
