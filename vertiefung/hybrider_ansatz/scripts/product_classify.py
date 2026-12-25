"""
Which product does a ticket belong to? Predicted from summary + description only.

Labels come for free from the Jira project (e.g. CONFSERVER = Confluence Server/DC). Four targets:
  family     product family, e.g. Confluence, Jira Software, Bitbucket            (~14 classes)
  family3    like family, but Jira / Jira Software / Jira Service Mgmt merged     (~12 classes)
  project    the exact project, incl. Cloud vs Server                             (~24 classes)
  deploy     Cloud vs Server/Data Center, for projects that have both

Methods (each target):
  tfidf      TF-IDF (1-2 grams) + logistic regression                             (always)
  emb        logistic regression on the sentence embeddings from dup_embed.py      (if emb_cache/ has them)
  hybrid     average of both probability outputs                                   (if emb is available)

Reported: top-1 / top-3 accuracy, macro-F1, accuracy per class, the most common confusions, and
"ask when unsure": how many tickets can be routed automatically at which accuracy (confidence thresholds).

    uv run python scripts/product_classify.py --data data --out results                  # time split (train < 2018)
    uv run python scripts/product_classify.py --data data --out results --split random   # for comparison
    uv run python scripts/product_classify.py --data data --out results --save-model models/product_family.joblib
    uv run python scripts/product_classify.py predict --model models/product_family.joblib "Page tree macro shows no pages after upgrade"
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

from common import load, save_json, text_col

FAMILY = {
    "JRASERVER": "Jira", "JRACLOUD": "Jira",
    "JSWSERVER": "Jira Software", "JSWCLOUD": "Jira Software",
    "JSDSERVER": "Jira Service Management", "JSDCLOUD": "Jira Service Management",
    "JWMCLOUD": "Jira Work Management",
    "CONFSERVER": "Confluence", "CONFCLOUD": "Confluence",
    "BSERV": "Bitbucket", "BCLOUD": "Bitbucket",
    "SRCTREE": "Sourcetree", "SRCTREEWIN": "Sourcetree",
    "BAM": "Bamboo", "CRUC": "Crucible", "FE": "FishEye", "CWD": "Crowd", "CLOV": "Clover",
    "JPOSERVER": "Advanced Roadmaps", "JIRAAUTOSERVER": "Automation for Jira",
    "CLOUD": "Atlassian Cloud platform", "ID": "Atlassian Cloud platform", "ACCESS": "Atlassian Cloud platform",
    "MIG": "Migration",
}
JIRA_MERGE = {"Jira Software": "Jira", "Jira Service Management": "Jira", "Jira Work Management": "Jira",
              "Automation for Jira": "Jira", "Advanced Roadmaps": "Jira"}
THRESHOLDS = (0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95)


def deploy_of(key: str):
    if "CLOUD" in key and key != "CLOUD":
        return "Cloud"
    if "SERVER" in key or key == "BSERV":
        return "Server/DC"
    return None


def add_labels(issues, min_count):
    df = issues.copy()
    df["family"] = df["project_key"].map(FAMILY).fillna("Other")
    df["family3"] = df["family"].replace(JIRA_MERGE)
    df["project"] = df["project_key"]
    df["deploy"] = df["project_key"].map(deploy_of)
    for col in ("family", "family3", "project"):          # rare classes -> Other
        vc = df[col].value_counts()
        df.loc[df[col].isin(vc[vc < min_count].index), col] = "Other"
    return df


def find_embeddings(cache_dir, n, explicit=None):
    if explicit:
        return Path(explicit)
    hits = sorted(Path(cache_dir).glob(f"emb_*_{n}.npy"), key=lambda p: ("fake" in p.name, -p.stat().st_mtime))
    return hits[0] if hits else None


def topk_hits(P, classes, y, k):
    top = np.argsort(-P, axis=1)[:, :k]
    idx = {c: i for i, c in enumerate(classes)}
    yi = np.array([idx.get(v, -1) for v in y])
    return float(np.mean((top == yi[:, None]).any(axis=1)))


def evaluate(P, classes, y):
    pred = classes[P.argmax(1)]
    conf = P.max(1)
    out = {"top1": round(topk_hits(P, classes, y, 1), 3),
           "top3": round(topk_hits(P, classes, y, min(3, len(classes))), 3),
           "macro_f1": round(float(f1_score(y, pred, average="macro")), 3)}
    out["ask_when_unsure"] = {f"conf>={t:g}": {"auto_routed": round(float((conf >= t).mean()), 3),
                                              "accuracy_of_auto_routed": round(float((pred[conf >= t] == y[conf >= t]).mean()), 3)
                                              if (conf >= t).any() else None}
                              for t in THRESHOLDS}
    return out, pred


def per_class(y, pred, train_counts):
    df = pd.DataFrame({"y": y, "pred": pred})
    rows = []
    for c, g in df.groupby("y"):
        rows.append({"class": c, "n_test": len(g), "n_train": int(train_counts.get(c, 0)),
                     "accuracy": round(float((g["pred"] == c).mean()), 3),
                     "most_confused_with": g.loc[g["pred"] != c, "pred"].value_counts().head(1).index.tolist()[:1]})
    return sorted(rows, key=lambda r: -r["n_test"])


def fit_lr(X, y, C, sparse=True):
    """saga is 10-20x faster than lbfgs on sparse TF-IDF with the same accuracy; lbfgs for dense embeddings."""
    import warnings
    from sklearn.exceptions import ConvergenceWarning
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        if sparse:
            return LogisticRegression(C=C, solver="saga", max_iter=200, tol=1e-3).fit(X, y)
        return LogisticRegression(C=C, max_iter=3000).fit(X, y)


def run(a):
    issues, _, _, _ = load(a.data)
    issues = issues.reset_index(drop=True)                 # same order as dup_embed.py -> embeddings line up
    df = add_labels(issues, a.min_class_count)
    df["text"] = text_col(df)                              # summary + cleaned original description (banners removed)
    emb_path = find_embeddings(a.emb_cache, len(df), a.emb_file)
    E = None
    if emb_path and emb_path.exists() and not a.no_emb:
        E = np.load(emb_path).astype(np.float32)
        if len(E) != len(df):
            print(f"Embeddings {emb_path} do not match ({len(E)} vs {len(df)} issues) -> TF-IDF only")
            E = None
        else:
            print(f"Using embeddings {emb_path}")
    else:
        print("No embeddings found (run dup_embed.py first to add the 'emb' and 'hybrid' methods) -> TF-IDF only")

    if a.split == "time":
        is_train = (df["created"] < a.split_date).values
    else:
        tr_idx, _ = train_test_split(np.arange(len(df)), test_size=0.2, random_state=0)
        is_train = np.zeros(len(df), bool); is_train[tr_idx] = True

    res = {"split": a.split if a.split == "random" else f"time (train < {a.split_date})",
           "n_train": int(is_train.sum()), "n_test": int((~is_train).sum()),
           "embeddings": str(emb_path) if E is not None else None, "targets": {}}
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=a.max_features, sublinear_tf=True,
                          strip_accents="unicode")
    vec.fit(df.loc[is_train, "text"])                       # vocabulary from training tickets only
    X = vec.transform(df["text"])
    saved = None
    for target in a.targets.split(","):
        mask = df[target].notna().values
        tr, te = mask & is_train, mask & ~is_train
        y_tr, y_te = df.loc[tr, target].values, df.loc[te, target].values
        print(f"\n== {target}: {df.loc[tr, target].nunique()} classes, train {tr.sum():,}, test {te.sum():,}")
        r = {"n_classes": int(df.loc[tr, target].nunique()),
             "majority_baseline": round(float(pd.Series(y_te).value_counts(normalize=True).iloc[0]), 3), "methods": {}}
        m_t = fit_lr(X[tr], y_tr, a.C)
        P_t = m_t.predict_proba(X[te])
        probs = {"tfidf": P_t}
        if E is not None:
            m_e = fit_lr(E[tr], y_tr, a.C_emb, sparse=False)
            assert list(m_e.classes_) == list(m_t.classes_)
            probs["emb"] = m_e.predict_proba(E[te])
            probs["hybrid"] = (P_t + probs["emb"]) / 2
        for name, P in probs.items():
            ev, pred = evaluate(P, m_t.classes_, y_te)
            r["methods"][name] = ev
            print(f"  {name:7s} top1={ev['top1']:.3f} top3={ev['top3']:.3f} macroF1={ev['macro_f1']:.3f}")
        best = max(r["methods"], key=lambda k: r["methods"][k]["top1"])
        _, best_pred = evaluate(probs[best], m_t.classes_, y_te)
        r["best_method"] = best
        r["per_class_best_method"] = per_class(y_te, best_pred, df.loc[tr, target].value_counts())
        pairs = pd.Series([f"{t} -> {p}" for t, p in zip(y_te, best_pred) if t != p]).value_counts().head(10)
        r["top_confusions_best_method"] = pairs.to_dict()
        res["targets"][target] = r
        if a.save_model and target == a.model_target:
            saved = {"vectorizer": vec, "model": m_t, "target": target, "classes": list(m_t.classes_)}

    Path(a.out).mkdir(parents=True, exist_ok=True)
    save_json(res, f"{a.out}/product_classify.json")
    rows = [{"target": t, **row} for t, r in res["targets"].items() for row in r["per_class_best_method"]]
    pd.DataFrame(rows).to_csv(f"{a.out}/product_classify_per_class.csv", index=False)
    print(f"\nWrote {a.out}/product_classify.json and product_classify_per_class.csv")
    for t, r in res["targets"].items():
        b = r["methods"][r["best_method"]]["ask_when_unsure"]
        print(f"{t:8s} best={r['best_method']:6s} | " + " | ".join(
            f"conf>={k.split('>=')[1]}: {v['auto_routed']:.0%} routed @ {v['accuracy_of_auto_routed']:.0%}"
            for k, v in b.items() if k in ("conf>=0", "conf>=0.7", "conf>=0.9") and v["accuracy_of_auto_routed"] is not None))

    if saved is not None:
        import joblib
        # refit on ALL labeled tickets for use as a tool (evaluation above used the split)
        mask = df[saved["target"]].notna().values
        saved["model"] = fit_lr(X[mask], df.loc[mask, saved["target"]].values, a.C)
        Path(a.save_model).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({k: saved[k] for k in ("vectorizer", "model", "target")}, a.save_model)
        print(f"Saved TF-IDF model for '{saved['target']}' (trained on all tickets) -> {a.save_model}")


def predict(a):
    import joblib
    bundle = joblib.load(a.model)
    text = " ".join(a.text) if a.text else sys.stdin.read()
    text = re.sub(r"\s+", " ", text)
    P = bundle["model"].predict_proba(bundle["vectorizer"].transform([text]))[0]
    order = np.argsort(-P)[:3]
    out = {"target": bundle["target"], "top3": [{"product": bundle["model"].classes_[i], "confidence": round(float(P[i]), 3)}
                                                for i in order]}
    out["suggestion"] = ("route automatically" if P[order[0]] >= a.threshold
                         else "unsure - show the top 3 / ask the reporter")
    print(json.dumps(out, indent=2))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "predict":
        ap = argparse.ArgumentParser(prog="product_classify.py predict")
        ap.add_argument("--model", required=True)
        ap.add_argument("--threshold", type=float, default=0.7)
        ap.add_argument("text", nargs="*", help="ticket text (or pipe it in)")
        return predict(ap.parse_intermixed_args(sys.argv[2:]))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results")
    ap.add_argument("--targets", default="family,family3,project,deploy")
    ap.add_argument("--split", choices=["time", "random"], default="time")
    ap.add_argument("--split-date", default="2018-01-01")
    ap.add_argument("--min-class-count", type=int, default=50, help="classes with fewer tickets become 'Other'")
    ap.add_argument("--max-features", type=int, default=200_000)
    ap.add_argument("--C", type=float, default=4.0, help="regularisation for the TF-IDF model")
    ap.add_argument("--C-emb", type=float, default=10.0, help="regularisation for the embedding model")
    ap.add_argument("--emb-cache", default="emb_cache")
    ap.add_argument("--emb-file", default=None, help="explicit .npy file from dup_embed.py")
    ap.add_argument("--no-emb", action="store_true")
    ap.add_argument("--save-model", default=None, help="save the TF-IDF model (refit on all tickets) for 'predict'")
    ap.add_argument("--model-target", default="family", help="which target --save-model stores")
    run(ap.parse_args())


if __name__ == "__main__":
    main()
