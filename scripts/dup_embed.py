"""
Duplicate detection with sentence embeddings (GPU), compared against the TF-IDF baseline.

Same ground truth, candidate rules and metrics as duplicates.py:
  - query = later ticket of a "Duplicate" pair, candidates = tickets created before it
  - Cloud/Server copies count as one ticket
  - Recall@k / MRR, for all projects and for the same project

Three rankings are evaluated in one pass:
  embedding   cosine similarity of sentence embeddings
  tfidf       the baseline from duplicates.py
  hybrid      embedding + w * tfidf (both cosine). w is chosen on half of the pairs (tune half)
              and reported on the other half (test half), so the choice is not tuned on the reported data

Embeddings are cached in --cache, so a second run (other --max-pairs, other fusion) takes seconds.

    # from the repository root; uses cuda (NVIDIA/AMD ROCm), Apple mps or CPU automatically
    python scripts/dup_embed.py --data data --out results --max-pairs 3000      # quick check
    python scripts/dup_embed.py --data data --out results                       # all pairs
    python scripts/dup_embed.py --data data --out results --model BAAI/bge-small-en-v1.5   # ~3x faster
"""
import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from common import load, save_json, text_col
from duplicates import KS, dup_pairs, evaluate, twin_map

DEFAULT_MODEL = "BAAI/bge-base-en-v1.5"


def ticket_text(issues, max_chars=2000):
    """Summary first (it carries most signal), then the cleaned original description, trimmed."""
    t = text_col(issues)                                   # summary + cleaned (original) description
    t = t.str.replace(r"\{(?:code|noformat|panel|quote|color)[^}]*\}", " ", regex=True)   # Jira markup
    t = t.str.replace(r"\s+", " ", regex=True).str.strip()
    return t.str.slice(0, max_chars)


def pick_device():
    """cuda (NVIDIA, or AMD via ROCm) > mps (Apple Silicon) > cpu."""
    import torch
    if torch.cuda.is_available():
        return "cuda", torch.cuda.get_device_name(0)
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps", "Apple GPU (Metal)"
    return "cpu", "CPU"


def embed(texts, model_name, cache_dir, max_len, batch_size, fake=False, fp16=None):
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    tag = re.sub(r"[^A-Za-z0-9]+", "_", model_name if not fake else "fake_svd")
    path = cache_dir / f"emb_{tag}_{max_len}_{len(texts)}.npy"
    if path.exists():
        print(f"Using cached embeddings {path}")
        return np.load(path)
    t0 = time.time()
    if fake:   # test hook without GPU / model download: LSA on TF-IDF
        from sklearn.decomposition import TruncatedSVD
        X = TfidfVectorizer(min_df=2, sublinear_tf=True).fit_transform(texts)
        E = TruncatedSVD(128, random_state=0).fit_transform(X)
        E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-9
    else:
        import torch
        from sentence_transformers import SentenceTransformer
        device, name = pick_device()
        half = (device == "cuda") if fp16 is None else fp16      # float16 by default only on cuda; safe float32 on mps
        print(f"Embedding {len(texts):,} tickets with {model_name} on {device} ({name}), "
              f"{'float16' if half else 'float32'}")
        kw = {"torch_dtype": torch.float16} if half else {}
        model = SentenceTransformer(model_name, device=device, model_kwargs=kw)
        model.max_seq_length = max_len
        prefix = "query: " if "e5" in model_name.lower() else ""   # e5 models expect a prefix
        E = model.encode([prefix + x for x in texts], batch_size=batch_size, show_progress_bar=True,
                         normalize_embeddings=True, convert_to_numpy=True)
    E = E.astype(np.float16)
    np.save(path, E)
    print(f"Embedded in {time.time() - t0:.0f} s -> {path}")
    return E


def make_scorers(E, X):
    """Return score_batch functions (rows of query indices -> dense scores) for the three rankings."""
    try:
        import torch
        dev = pick_device()[0]
        dev = None if dev == "cpu" else dev
    except ImportError:
        dev = None
    if dev:
        Et = torch.from_numpy(E).to(dev)                    # float16 on the GPU (cuda or mps)
        emb = lambda qis: (Et[qis] @ Et.T).float().cpu().numpy()
    else:
        E32 = E.astype(np.float32)
        emb = lambda qis: E32[qis] @ E32.T
    Xt = X.T.tocsr()
    tfidf = lambda qis: (X[qis] @ Xt).toarray()

    return emb, tfidf


def metrics(r):
    r = np.asarray(r, dtype=float)
    out = {f"recall@{k}": round(float((r <= k).mean()), 3) for k in KS}
    out["mrr"] = round(float(np.mean(np.where(np.isfinite(r), 1 / r, 0))), 3)
    out["median_rank"] = float(np.median(r))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--max-len", type=int, default=256, help="max tokens per ticket (256 is fast, 512 more complete)")
    ap.add_argument("--batch-size", type=int, default=128)
    ap.add_argument("--max-pairs", type=int, default=0, help="random subset of duplicate pairs (0 = all)")
    ap.add_argument("--cache", default="emb_cache")
    ap.add_argument("--weights", default="0.05,0.1,0.2,0.3,0.5,0.8,1.2", help="TF-IDF weights to try in the hybrid")
    ap.add_argument("--fp16", dest="fp16", action="store_true", default=None,
                    help="float16 model weights (default: on for cuda, off for Apple mps)")
    ap.add_argument("--fake-encoder", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()

    issues, _, links, _ = load(a.data)
    issues = issues.reset_index(drop=True)
    pairs = dup_pairs(issues, links)
    n_all = len(pairs)
    if a.max_pairs and n_all > a.max_pairs:
        pairs = pairs.sample(a.max_pairs, random_state=0).reset_index(drop=True)
    print(f"{len(issues):,} issues, {n_all:,} duplicate pairs, evaluating {len(pairs):,}")

    # TF-IDF exactly as in duplicates.py (baseline + Cloud/Server twin detection)
    text_tfidf = (issues["summary"].fillna("") + " ") * 2 + text_col(issues)
    X = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, strip_accents="unicode",
                        stop_words="english").fit_transform(text_tfidf).astype(np.float32)
    twins = twin_map(X, issues, links)

    E = embed(ticket_text(issues).tolist(), a.model, a.cache, a.max_len, a.batch_size, fake=a.fake_encoder, fp16=a.fp16)
    emb, tfidf = make_scorers(E, X)
    weights = [float(w) for w in a.weights.split(",")]

    res = {"model": a.model if not a.fake_encoder else "fake_svd", "max_len": a.max_len,
           "n_issues": len(issues), "n_duplicate_pairs": n_all, "n_pairs_evaluated": len(pairs)}
    ranks = {}   # (name, setting) -> rank array over all evaluated pairs
    for name, fn in [("embedding", emb), ("tfidf", tfidf)] + \
                    [(f"hybrid_w{w:g}", (lambda w: lambda q: emb(q) + w * tfidf(q))(w)) for w in weights]:
        ev = evaluate(fn, issues, pairs, twins, label=name)
        for setting in ("all", "same"):
            ranks[(name, setting)] = ev[setting][1]

    # tune/test split of the pairs (fixed, random)
    rng = np.random.default_rng(42)
    tune = rng.random(len(pairs)) < 0.5
    best_w = max(weights, key=lambda w: metrics(ranks[(f"hybrid_w{w:g}", "same")][tune])["mrr"])
    res["hybrid_weight_grid_mrr_tune_half"] = {f"{w:g}": metrics(ranks[(f"hybrid_w{w:g}", "same")][tune])["mrr"]
                                              for w in weights}
    res["hybrid_best_weight"] = best_w
    res["n_pairs_test_half"] = int((~tune).sum())
    final = {"embedding": "embedding", "tfidf": "tfidf", "hybrid": f"hybrid_w{best_w:g}"}
    for label, key in final.items():
        for setting, sname in (("all", "all_projects"), ("same", "same_project")):
            res[f"{label}_{sname}"] = metrics(ranks[(key, setting)][~tune])   # reported on the test half
    ranks_out = {label: ranks[(key, "all")] for label, key in final.items()}
    scorers = final
    Path(a.out).mkdir(parents=True, exist_ok=True)
    tag = "fake" if a.fake_encoder else re.sub(r"[^A-Za-z0-9]+", "_", a.model)
    save_json(res, f"{a.out}/duplicates_embed_{tag}.json")
    pairs.assign(test_half=~tune, **{f"rank_{k}": v for k, v in ranks_out.items()}).to_csv(f"{a.out}/duplicate_pairs_embed_{tag}.csv", index=False)

    # compact comparison table
    rows = []
    for name in scorers:
        for setting in ("all_projects", "same_project"):
            r = res[f"{name}_{setting}"]
            rows.append({"method": name, "candidates": setting, **{f"R@{k}": r[f"recall@{k}"] for k in KS},
                         "MRR": r["mrr"], "median_rank": r["median_rank"]})
    print(f"\nHybrid weight chosen on the tune half: w = {best_w:g}  (MRR by weight: {res['hybrid_weight_grid_mrr_tune_half']})")
    print(f"Reported on the test half ({res['n_pairs_test_half']:,} pairs):")
    print(pd.DataFrame(rows).to_string(index=False))
    print(f"\nWrote {a.out}/duplicates_embed_{tag}.json")


if __name__ == "__main__":
    main()
