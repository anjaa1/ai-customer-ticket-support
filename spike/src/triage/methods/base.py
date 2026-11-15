"""Gemeinsame Schnittstelle aller Verfahren.

Klassifikation: fit(train, cal) und predict_proba(df) -> Matrix (Tickets × Klassen) in der Reihenfolge self.classes_.
Ein Verfahren mit only_sample=True (LLM) wird nur auf der festen Stichprobe von Kalibrierung und Test ausgeführt.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


class Method:
    name = "?"
    only_sample = False      # nur auf der Stichprobe (teure Verfahren)
    max_train = 120_000      # Obergrenze Trainingstickets
    gpu = False

    def __init__(self, task):
        self.task = task
        self.classes_: np.ndarray | None = None
        self.info: dict = {}

    def fit(self, train: pd.DataFrame, cal: pd.DataFrame) -> None:
        raise NotImplementedError

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        raise NotImplementedError


def tfidf_text(df: pd.DataFrame) -> pd.Series:
    """Titel doppelt gewichtet, dann Beschreibung."""
    return df["title"] + " . " + df["title"] + " . " + df["desc"]


def onehot(pred, classes, conf: float = 1.0) -> np.ndarray:
    classes = list(classes)
    P = np.full((len(pred), len(classes)), (1 - conf) / max(len(classes) - 1, 1))
    for i, p in enumerate(pred):
        P[i, classes.index(p)] = conf
    return P
