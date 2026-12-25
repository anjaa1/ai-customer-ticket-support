"""K3: LightGBM auf Text (TF-IDF, auf 256 Dimensionen verdichtet) plus Strukturmerkmalen (Länge, Vorlage, Code, Stacktrace …).
Prüft, ob Merkmale außer dem Wortlaut etwas beitragen."""
from __future__ import annotations

import numpy as np
from sklearn.decomposition import TruncatedSVD

from .base import FEAT, Method, binary, tfidf_text, vectorizer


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
