"""
Ticket-type classification baselines (CPU, minutes).

Task A - final issue type: Bug vs Suggestion (the label after triage corrections).
Task B - triage outcome for tickets filed as Bug: real bug vs support case / not a bug.

Evaluation: time split (train on tickets created before SPLIT_DATE, test on later ones).

    python scripts/classify.py --data data/sample --out results
"""
import argparse

import numpy as np
import pandas as pd
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, classification_report,
                             confusion_matrix, f1_score, roc_auc_score)
from sklearn.preprocessing import OneHotEncoder

from common import SUPPORT_LIKE_RES, load, save_json, text_col

SPLIT_DATE = "2018-01-01"
LEAK_COLS = ["has_cf10250_bug_msg", "has_cf19330_bugfix_policy", "has_cf14830_pm_suggestion",
             "has_cf14930_feedback_policy", "has_cf10200_support_msg"]
NEG_RES = {"Fixed", "Won't Fix", "Done", "Tracked Elsewhere"}   # confirmed real bugs


def type_at_creation(issues, changelog):
    it = changelog[changelog["field"] == "issuetype"].sort_values("created")
    first = it.groupby("issue_key")["from_string"].first()
    return issues["key"].map(first).fillna(issues["issuetype"])


def featurize(train, test, use_text=True, use_project=True, use_leak=False, text_kind="full"):
    mats_tr, mats_te, names = [], [], []
    if use_text:
        if text_kind == "summary":
            ttr, tte = train["summary"].fillna(""), test["summary"].fillna("")
        else:
            ttr, tte = text_col(train), text_col(test)
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=200_000,
                              sublinear_tf=True, strip_accents="unicode")
        mats_tr.append(vec.fit_transform(ttr)); mats_te.append(vec.transform(tte))
        names += list(vec.get_feature_names_out())
    if use_project:
        oh = OneHotEncoder(handle_unknown="ignore")
        mats_tr.append(oh.fit_transform(train[["project_key"]])); mats_te.append(oh.transform(test[["project_key"]]))
        names += [f"project={c}" for c in oh.categories_[0]]
    if use_leak:
        mats_tr.append(csr_matrix(train[LEAK_COLS].astype(float).values))
        mats_te.append(csr_matrix(test[LEAK_COLS].astype(float).values))
        names += LEAK_COLS
    return hstack(mats_tr).tocsr(), hstack(mats_te).tocsr(), np.array(names)


def top_features(clf, names, k=15):
    coef = clf.coef_[0]
    order = np.argsort(coef)
    return {"negative_class": names[order[:k]].tolist(), "positive_class": names[order[-k:][::-1]].tolist()}


def task_a(issues):
    df = issues[issues["issuetype"].isin(["Bug", "Suggestion"])].copy()
    tr, te = df[df["created"] < SPLIT_DATE], df[df["created"] >= SPLIT_DATE]
    ytr, yte = (tr["issuetype"] == "Suggestion").astype(int), (te["issuetype"] == "Suggestion").astype(int)
    res = {"n_train": len(tr), "n_test": len(te),
           "test_class_share_suggestion": round(yte.mean(), 3),
           "majority_baseline_acc": round(max(yte.mean(), 1 - yte.mean()), 3), "variants": {}}
    variants = {
        "project_only": dict(use_text=False),
        "summary_only": dict(text_kind="summary", use_project=False),
        "text_only": dict(use_project=False),
        "text+project": dict(),
        "LEAKY text+project+customfields": dict(use_leak=True),
    }
    for name, kw in variants.items():
        Xtr, Xte, names = featurize(tr, te, **kw)
        clf = LogisticRegression(C=4, max_iter=2000, class_weight="balanced").fit(Xtr, ytr)
        p = clf.predict_proba(Xte)[:, 1]
        pred = (p >= 0.5).astype(int)
        res["variants"][name] = {"accuracy": round(accuracy_score(yte, pred), 3),
                                 "macro_f1": round(f1_score(yte, pred, average="macro"), 3),
                                 "roc_auc": round(roc_auc_score(yte, p), 3)}
        if name == "text+project":
            res["top_features"] = {"Bug": top_features(clf, names)["negative_class"],
                                   "Suggestion": top_features(clf, names)["positive_class"]}
            res["confusion_matrix [Bug,Suggestion]"] = confusion_matrix(yte, pred).tolist()
            errs = te.assign(p=p, y=yte.values)
            errs = errs[(errs["p"] >= .5) != (errs["y"] == 1)]
            res["error_examples_keys"] = errs.sort_values("p")["key"].head(10).tolist() + \
                                         errs.sort_values("p")["key"].tail(10).tolist()
    return res


def task_b(issues, changelog):
    df = issues.copy()
    df["type0"] = type_at_creation(issues, changelog)
    df = df[df["type0"] == "Bug"]
    pos = df["resolution"].isin(SUPPORT_LIKE_RES) | (df["issuetype"] == "Support Request")
    neg = df["resolution"].isin(NEG_RES) & (df["issuetype"] == "Bug")
    df = df[pos | neg].assign(y=pos[pos | neg].astype(int))
    tr, te = df[df["created"] < SPLIT_DATE], df[df["created"] >= SPLIT_DATE]
    res = {"definition": {"positive (support/not-a-bug)": sorted(SUPPORT_LIKE_RES) + ["moved to Support Request"],
                          "negative (real bug)": sorted(NEG_RES)},
           "n_train": len(tr), "n_test": len(te),
           "positive_share_train": round(tr["y"].mean(), 3), "positive_share_test": round(te["y"].mean(), 3)}
    Xtr, Xte, names = featurize(tr, te)
    clf = LogisticRegression(C=2, max_iter=2000, class_weight="balanced").fit(Xtr, tr["y"])
    p = clf.predict_proba(Xte)[:, 1]
    k = max(1, int(0.1 * len(te)))
    top = np.argsort(-p)[:k]
    res.update({"roc_auc": round(roc_auc_score(te["y"], p), 3),
                "pr_auc": round(average_precision_score(te["y"], p), 3),
                "precision_at_top10pct": round(te["y"].values[top].mean(), 3),
                "top_features": top_features(clf, names)})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/sample")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    issues, _, _, changelog = load(a.data)
    out = {"split_date": SPLIT_DATE, "task_a_bug_vs_suggestion": task_a(issues),
           "task_b_bug_vs_support_case": task_b(issues, changelog)}
    save_json(out, f"{a.out}/classify.json")
    import json; print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
