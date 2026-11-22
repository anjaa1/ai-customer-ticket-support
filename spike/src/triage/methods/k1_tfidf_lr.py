"""K1: TF-IDF (Wörter und Wortpaare) + logistische Regression. Schnelle, gut kalibrierte Standard-Baseline."""
from __future__ import annotations

from sklearn.linear_model import LogisticRegression

from .base import Method, binary, tfidf_text, vectorizer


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
