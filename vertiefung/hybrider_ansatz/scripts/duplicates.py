"""
Duplicate detection as retrieval: for each ticket that duplicates an earlier one, rank all tickets
created before it and check where the true original lands (Recall@k, MRR).

Ground truth: links of type "Duplicate". Query = later ticket of the pair, target = earlier ticket.
Cloud/Server copies (Cloners links, or Reference links with near-identical text) are handled as one
ticket: the query's own copies are not candidates, and a copy of the target counts as a hit.

    python scripts/duplicates.py --data data/sample --out results            # TF-IDF (fast, scales to full data)
    python scripts/duplicates.py --data data/sample --out results --bm25     # + BM25 (slower)
    python scripts/duplicates.py --data data --out results --max-pairs 3000  # full corpus, random 3000 pairs (fast)
"""
import argparse

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from common import load, save_json, text_col

KS = (1, 5, 10, 20)


def dup_pairs(issues, links):
    d = links[links["link_type"] == "Duplicate"]
    a = d[d["direction"] == "outward"][["issue_key", "other_key"]].values.tolist()
    a += d[d["direction"] == "inward"][["other_key", "issue_key"]].values.tolist()
    created = issues.drop_duplicates("key").set_index("key")["created"].to_dict()
    pairs = set()
    for x, y in a:
        if x in created and y in created and x != y:
            q, t = (x, y) if created[x] >= created[y] else (y, x)   # query = later ticket
            pairs.add((q, t))
    return pd.DataFrame(sorted(pairs), columns=["query", "target"])


def twin_map(X, issues, links, min_sim=0.9):
    """Cloud/Server copies of the same ticket: Cloners or Reference links with near-identical text."""
    idx = pd.Series(np.arange(len(issues)), index=issues["key"])
    l = links[links["link_type"].isin(["Cloners", "Reference"]) & links["other_key"].isin(idx.index)]
    if not len(l):
        return {}
    sim = np.asarray(X[idx[l["issue_key"]].values].multiply(X[idx[l["other_key"]].values]).sum(axis=1)).ravel()
    l = l[(sim >= min_sim) | (l["link_type"] == "Cloners")]
    return l.groupby("issue_key")["other_key"].apply(set).to_dict()


def evaluate(score_batch, issues, pairs, twins, label="", batch=128):
    """Rank candidates for every pair, for all projects and same-project in ONE pass.
    score_batch(list_of_row_indices) -> dense array (n_queries x n_issues)."""
    from tqdm import tqdm
    idx = {k: i for i, k in enumerate(issues["key"])}
    created = issues["created"].values
    proj = issues["project_key"].values
    qs = pairs[["query", "target"]].values.tolist()
    ranks = {"all": [], "same": []}
    for start in tqdm(range(0, len(qs), batch), desc=f"ranking {label}", unit="batch"):
        chunk = qs[start:start + batch]
        S = score_batch([idx[q] for q, _ in chunk])
        for (q, t), row in zip(chunk, S):
            qi, ti = idx[q], idx[t]
            base = created < created[qi]                 # only tickets that existed before the query
            for c in twins.get(q, ()):                    # the query's own copies are not candidates
                if c in idx and c != t:
                    base[idx[c]] = False
            group0 = [ti] + [idx[c] for c in twins.get(t, ()) if c in idx and c != q]
            for setting, mask in (("all", base), ("same", base & (proj == proj[qi]))):
                group = [g for g in group0 if mask[g]]    # target or its copies count as a hit
                if not group:
                    ranks[setting].append(np.inf)
                    continue
                sc = np.where(mask, row, -np.inf)
                best = max(sc[g] for g in group)
                sc[group] = -np.inf
                ranks[setting].append(int((sc > best).sum()) + 1)
    out = {}
    for setting, rr in ranks.items():
        r = np.array(rr, dtype=float)
        o = {f"recall@{k}": round(float((r <= k).mean()), 3) for k in KS}
        o["mrr"] = round(float(np.mean(np.where(np.isfinite(r), 1 / r, 0))), 3)
        o["median_rank"] = float(np.median(r))
        out[setting] = (o, r)
    return out


def pair_similarity(X, issues, links, link_type, n=2000, seed=0):
    idx = pd.Series(np.arange(len(issues)), index=issues["key"])
    l = links[(links["link_type"] == link_type) & links["other_key"].isin(idx.index)]
    l = l.sample(min(n, len(l)), random_state=seed)
    a, b = idx[l["issue_key"]].values, idx[l["other_key"]].values
    return np.asarray(X[a].multiply(X[b]).sum(axis=1)).ravel()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/sample")
    ap.add_argument("--out", default="results")
    ap.add_argument("--bm25", action="store_true")
    ap.add_argument("--max-pairs", type=int, default=0,
                    help="evaluate a random subset of N duplicate pairs (0 = all); 3000 gives stable numbers")
    a = ap.parse_args()
    issues, _, links, _ = load(a.data)
    issues = issues.reset_index(drop=True)
    pairs = dup_pairs(issues, links)
    n_all_pairs = len(pairs)
    if a.max_pairs and len(pairs) > a.max_pairs:
        pairs = pairs.sample(a.max_pairs, random_state=0).reset_index(drop=True)
    print(f"{len(issues):,} issues, {n_all_pairs:,} duplicate pairs, evaluating {len(pairs):,}")

    text = (issues["summary"].fillna("") + " ") * 2 + text_col(issues)   # weight the summary x3
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, strip_accents="unicode",
                          stop_words="english")
    X = vec.fit_transform(text).astype(np.float32)
    Xt = X.T.tocsr()
    tfidf = lambda qis: (X[qis] @ Xt).toarray()
    twins = twin_map(X, issues, links)

    res = {"n_issues_in_corpus": len(issues), "n_duplicate_pairs": n_all_pairs, "n_pairs_evaluated": len(pairs),
           "note": "Corpus size strongly affects these numbers; a 30k sample has ~9x fewer distractors than the full 274k."}
    ev = evaluate(tfidf, issues, pairs, twins, label="TF-IDF")
    res["tfidf_all_projects"], r_all = ev["all"]
    res["tfidf_same_project"], _ = ev["same"]
    if a.bm25:
        from rank_bm25 import BM25Okapi
        tok = text.str.lower().str.findall(r"[a-z0-9_]{2,}")
        bm = BM25Okapi(tok.tolist())
        ev = evaluate(lambda qis: np.vstack([bm.get_scores(tok[q]) for q in qis]), issues, pairs, twins,
                      label="BM25", batch=16)
        res["bm25_all_projects"], _ = ev["all"]
        res["bm25_same_project"], _ = ev["same"]

    # How separable are duplicates from merely related tickets?
    sims = {}
    for lt in ("Duplicate", "Reference", "Cloners"):
        s = pair_similarity(X, issues, links, lt)
        if len(s):
            sims[lt] = {"n": len(s), "median": round(float(np.median(s)), 3),
                        "p25": round(float(np.percentile(s, 25)), 3), "p75": round(float(np.percentile(s, 75)), 3)}
    rng = np.random.default_rng(0)
    ra, rb = rng.integers(0, len(issues), 2000), rng.integers(0, len(issues), 2000)
    rs = np.asarray(X[ra].multiply(X[rb]).sum(axis=1)).ravel()
    sims["random pairs"] = {"n": 2000, "median": round(float(np.median(rs)), 3),
                            "p25": round(float(np.percentile(rs, 25)), 3), "p75": round(float(np.percentile(rs, 75)), 3)}
    res["cosine_similarity_by_link_type"] = sims
    res["n_issues_with_twins"] = len(twins)
    save_json(res, f"{a.out}/duplicates.json")
    pairs.assign(rank=r_all).to_csv(f"{a.out}/duplicate_pairs_ranked.csv", index=False)
    import json; print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
