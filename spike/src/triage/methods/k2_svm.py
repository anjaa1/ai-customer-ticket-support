"""K2: TF-IDF + lineare SVM, Wahrscheinlichkeiten über Sigmoid-Kalibrierung. Oft etwas stärker als K1 bei Text."""
from __future__ import annotations

from sklearn.calibration import CalibratedClassifierCV
from sklearn.svm import LinearSVC

from .base import Method, binary, tfidf_text, vectorizer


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
