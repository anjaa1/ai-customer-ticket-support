"""K4: ordinale Klassifikation nach Frank & Hall (je Stufengrenze ein Modell „höher als Stufe k?“).
Für Priorität und Severity, weil eine Stufe daneben weniger schlimm ist als zwei."""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression

from .base import Method, tfidf_text, vectorizer


class Ordinal(Method):
    name = "K4"

    def fit(self, train, cal):
        order = self.task.ordnung[::-1]  # niedrigste Stufe zuerst
        self.vec = vectorizer()
        X = self.vec.fit_transform(tfidf_text(train))
        rank = train["y"].map({c: i for i, c in enumerate(order)}).to_numpy()
        self.models = [LogisticRegression(max_iter=1000, C=2.0).fit(X, (rank > k).astype(int)) for k in range(len(order) - 1)]
        self.order = order
        self.classes_ = np.array(sorted(order))

    def predict_proba(self, df):
        X = self.vec.transform(tfidf_text(df))
        G = np.column_stack([m.predict_proba(X)[:, 1] for m in self.models])  # P(Stufe > k)
        G = np.minimum.accumulate(G, axis=1)
        cum = np.hstack([np.ones((len(df), 1)), G, np.zeros((len(df), 1))])
        Pord = np.clip(cum[:, :-1] - cum[:, 1:], 1e-6, None)
        Pord /= Pord.sum(1, keepdims=True)
        return Pord[:, [self.order.index(c) for c in self.classes_]]
