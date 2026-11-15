"""Baselines und klassisches ML: R, K1, K2, K3, K4, G."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression, PoissonRegressor
from sklearn.svm import LinearSVC

from .base import Method, onehot, tfidf_text

FEAT = ["f_desc_len", "f_title_len", "f_template", "f_code", "f_url", "f_stack", "f_env", "f_lines"]


def vectorizer(max_features=200_000):
    return TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=max_features, sublinear_tf=True, strip_accents="unicode")


def binary(task) -> bool:
    return task.id in ("E2", "D3")


# ---------------------------------------------------------------- R: Regel oder Mehrheitsklasse
FAMILY_RULES = [
    (r"\bsource ?tree\b", "Sourcetree"), (r"\bbitbucket\b|\bpull request", "Bitbucket"), (r"\bbamboo\b", "Bamboo"),
    (r"\bconfluence\b", "Confluence"), (r"\bcrowd\b", "Crowd"), (r"\bfisheye\b", "FishEye"), (r"\bcrucible\b", "Crucible"),
    (r"service ?desk|service management|\bjsd\b|\bjsm\b|customer portal|\bsla\b|queue", "Jira Service Management"),
    (r"advanced roadmaps|portfolio", "Advanced Roadmaps"),
    (r"\bboard\b|\bsprint|backlog|scrum|kanban|jira software|\bepic\b", "Jira Software"),
]
SEV_RULE = re.compile(r"data loss|outage|security|vulnerab|cannot log ?in|unable to log ?in|crash|corrupt|down\b", re.I)


class Rule(Method):
    name = "R"

    def fit(self, train, cal):
        self.classes_ = np.array(sorted(train["y"].unique()))
        self.majority = train["y"].value_counts().index[0]
        self.info["regel"] = {"E1": "Bug-Vorlage im Text → Bug, sonst Suggestion",
                              "E2": "kürzere Beschreibung → eher Rückfrage (Rang)",
                              "R1": "Produktname/Stichwort im Text, sonst Mehrheitsklasse",
                              "D2": "Stichwörter (data loss, outage, security, crash …) → Severity 2, sonst Mehrheit"}.get(self.task.id, "Mehrheitsklasse")
        if self.task.id == "R1":
            self.rules = [(re.compile(p, re.I), c) for p, c in FAMILY_RULES if c in set(self.classes_)]

    def predict_proba(self, df):
        t = self.task.id
        if t == "E1":
            return onehot(np.where(df["f_template"] == 1, "Bug", "Suggestion"), self.classes_)
        if t == "E2":
            r = df["f_desc_len"].rank(pct=True).to_numpy()
            p = 1 - r
            i = list(self.classes_).index("Rückfrage")
            P = np.zeros((len(df), 2)); P[:, i] = p; P[:, 1 - i] = 1 - p
            return P
        if t == "R1":
            out = []
            for title, desc in zip(df["title"], df["desc"]):
                hit = next((c for rx, c in self.rules if rx.search(title)), None) or next((c for rx, c in self.rules if rx.search(desc)), None)
                out.append(hit or self.majority)
            return onehot(out, self.classes_)
        if t == "D2":
            hit = (df["title"] + " " + df["desc"]).str.contains(SEV_RULE).to_numpy()
            return onehot(np.where(hit, "Severity 2 - Major", self.majority), self.classes_)
        return onehot([self.majority] * len(df), self.classes_)


# ---------------------------------------------------------------- K1: TF-IDF + logistische Regression
class TfidfLR(Method):
    name = "K1"

    def fit(self, train, cal):
        self.vec = vectorizer()
        X = self.vec.fit_transform(tfidf_text(train))
        self.clf = LogisticRegression(max_iter=1000, C=1.0 if binary(self.task) else 4.0,
                                      class_weight="balanced" if binary(self.task) else None)
        self.clf.fit(X, train["y"])
        self.classes_ = self.clf.classes_

    def predict_proba(self, df):
        return self.clf.predict_proba(self.vec.transform(tfidf_text(df)))


# ---------------------------------------------------------------- K2: lineare SVM, kalibriert
class TfidfSVM(Method):
    name = "K2"

    def fit(self, train, cal):
        self.vec = vectorizer()
        X = self.vec.fit_transform(tfidf_text(train))
        self.clf = CalibratedClassifierCV(LinearSVC(C=0.5, class_weight="balanced" if binary(self.task) else None), cv=3, method="sigmoid")
        self.clf.fit(X, train["y"])
        self.classes_ = self.clf.classes_

    def predict_proba(self, df):
        return self.clf.predict_proba(self.vec.transform(tfidf_text(df)))


# ---------------------------------------------------------------- K3: LightGBM auf Text-SVD + Merkmalen
class LGBM(Method):
    name = "K3"
    max_train = 80_000

    def _X(self, df, fit=False):
        T = self.vec.fit_transform(tfidf_text(df)) if fit else self.vec.transform(tfidf_text(df))
        Z = self.svd.fit_transform(T) if fit else self.svd.transform(T)
        F = df[FEAT].to_numpy(dtype=float, copy=True)
        F[:, :2] = np.log1p(F[:, :2])
        return np.hstack([Z, F])

    def fit(self, train, cal):
        import lightgbm as lgb
        self.vec = vectorizer(100_000)
        self.svd = TruncatedSVD(256, random_state=42)
        X = self._X(train, fit=True)
        self.clf = lgb.LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=63, subsample=0.8, subsample_freq=1,
                                      colsample_bytree=0.8, class_weight="balanced" if binary(self.task) else None,
                                      random_state=42, verbose=-1, n_jobs=4)
        self.clf.fit(X, train["y"])
        self.classes_ = self.clf.classes_
        imp = self.clf.feature_importances_
        self.info["wichtigkeit_merkmale"] = {f: int(v) for f, v in zip(FEAT, imp[-len(FEAT):])}
        self.info["wichtigkeit_text_anteil_%"] = round(float(imp[:-len(FEAT)].sum() / imp.sum() * 100), 1)

    def predict_proba(self, df):
        return self.clf.predict_proba(self._X(df))


# ---------------------------------------------------------------- K4: ordinale Klassifikation (Frank & Hall)
class Ordinal(Method):
    name = "K4"

    def fit(self, train, cal):
        order = self.task.ordnung[::-1]  # niedrigste Stufe zuerst
        self.vec = vectorizer()
        X = self.vec.fit_transform(tfidf_text(train))
        rank = train["y"].map({c: i for i, c in enumerate(order)}).to_numpy()
        self.models = [LogisticRegression(max_iter=1000, C=2.0).fit(X, (rank > k).astype(int))
                       for k in range(len(order) - 1)]
        self.order = order
        self.classes_ = np.array(sorted(order))

    def predict_proba(self, df):
        X = self.vec.transform(tfidf_text(df))
        G = np.column_stack([m.predict_proba(X)[:, 1] for m in self.models])  # P(Stufe > k)
        G = np.minimum.accumulate(G, axis=1)
        cum = np.hstack([np.ones((len(df), 1)), G, np.zeros((len(df), 1))])
        Pord = np.clip(cum[:, :-1] - cum[:, 1:], 1e-6, None)
        Pord /= Pord.sum(1, keepdims=True)
        idx = [self.order.index(c) for c in self.classes_]
        return Pord[:, idx]


# ---------------------------------------------------------------- G: Zähl-Regression (D3, Votes)
class CountReg(Method):
    name = "G"

    def fit(self, train, cal):
        self.vec = vectorizer(50_000)
        self.svd = TruncatedSVD(128, random_state=42)
        Z = self.svd.fit_transform(self.vec.fit_transform(tfidf_text(train)))
        rate = train["votes"].to_numpy() / np.maximum(train["age_days"].to_numpy(), 30) * 365
        self.reg = PoissonRegressor(alpha=1e-3, max_iter=500).fit(Z, rate)
        zc = self.svd.transform(self.vec.transform(tfidf_text(cal)))
        self.iso = IsotonicRegression(out_of_bounds="clip").fit(self.reg.predict(zc), (cal["y"] == "relevant").astype(int))
        self.classes_ = np.array(["normal", "relevant"])
        self.info["ziel"] = "Votes je Jahr Alter (Poisson), auf Kalibrierung isotonisch in P(relevant) übersetzt"

    def predict_proba(self, df):
        p = self.iso.predict(self.reg.predict(self.svd.transform(self.vec.transform(tfidf_text(df)))))
        p = np.clip(p, 1e-4, 1 - 1e-4)
        return np.column_stack([1 - p, p])


METHODS = {"R": Rule, "K1": TfidfLR, "K2": TfidfSVM, "K3": LGBM, "K4": Ordinal, "G": CountReg}
