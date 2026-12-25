"""G: Poisson-Regression auf Votes je Jahr (nur D3), danach isotonisch in P(relevant) übersetzt.
Votes sind Zählwerte; eine Zähl-Regression nutzt mehr Information als nur „relevant ja/nein“."""
from __future__ import annotations

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import PoissonRegressor

from .base import Method, tfidf_text, vectorizer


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
