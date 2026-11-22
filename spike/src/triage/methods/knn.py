"""kNN: die 25 ähnlichsten Trainings-Tickets (bge-Embeddings) stimmen gewichtet ab. Für R3 (Bearbeiter),
weil dort viele kleine Klassen sind und ähnliche Fälle oft bei derselben Person landen."""
from __future__ import annotations

import numpy as np

from .. import config as C
from .base import Method, embed


class KNN(Method):
    name = "kNN"
    gpu = True

    def fit(self, train, cal):
        self.X = embed(self.task.id, train)
        self.y = train["y"].to_numpy()
        self.classes_ = np.array(sorted(set(self.y)))
        self.info = {"modell": C.EMBED_MODEL, "k": 25}

    def predict_proba(self, df):
        S = embed(self.task.id, df) @ self.X.T
        idx = np.argpartition(-S, 25, axis=1)[:, :25]
        pos = {c: i for i, c in enumerate(self.classes_)}
        P = np.full((len(df), len(self.classes_)), 1e-3)
        for r in range(len(df)):
            for j in idx[r]:
                P[r, pos[self.y[j]]] += max(S[r, j], 0) ** 4
        return P / P.sum(1, keepdims=True)
