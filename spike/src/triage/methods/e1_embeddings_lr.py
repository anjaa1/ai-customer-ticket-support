"""E1: Satz-Embeddings (bge-base) + logistische Regression. Erfasst Bedeutung statt Wortlaut, ohne Fine-Tuning."""
from __future__ import annotations

from sklearn.linear_model import LogisticRegression

from .. import config as C
from .base import Method, binary, embed


class EmbedLR(Method):
    name = "E1"
    gpu = True

    def fit(self, train, cal):
        X = embed(self.task.id, train)
        self.clf = LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced" if binary(self.task) else None).fit(X, train["y"])
        self.classes_ = self.clf.classes_
        self.info["modell"] = C.EMBED_MODEL

    def predict_proba(self, df):
        return self.clf.predict_proba(embed(self.task.id, df))
