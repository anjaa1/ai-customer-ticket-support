"""Gemeinsame Schnittstelle und Hilfsfunktionen aller Verfahren.

Jedes Verfahren: fit(train, cal), predict_proba(df) -> Matrix Tickets × Klassen in der Reihenfolge classes_.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from .. import config as C

FEAT = ["f_desc_len", "f_title_len", "f_template", "f_code", "f_url", "f_stack", "f_env", "f_lines"]


class Method:
    name = "?"
    only_sample = False      # True: läuft nur auf der Stichprobe (LLM, Laya)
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


def vectorizer(max_features=200_000):
    return TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=max_features, sublinear_tf=True, strip_accents="unicode")


def binary(task) -> bool:
    return task.id in ("E2", "D3")


def onehot(pred, classes, conf: float = 1.0) -> np.ndarray:
    classes = list(classes)
    P = np.full((len(pred), len(classes)), (1 - conf) / max(len(classes) - 1, 1))
    for i, p in enumerate(pred):
        P[i, classes.index(p)] = conf
    return P


def ticket(df: pd.DataFrame, n_desc=1500) -> list[str]:
    return (df["title"] + "\n\n" + df["desc"].str.slice(0, n_desc)).tolist()


_EMB = {}


def embed(task_id: str, df: pd.DataFrame) -> np.ndarray:
    """bge-Embeddings je Ticket, gecacht unter work/emb/<Aufgabe>.parquet."""
    path = C.WORK / "emb" / f"{task_id}.parquet"
    cache = pd.read_parquet(path) if path.exists() else pd.DataFrame(columns=["key", "v"])
    todo = df[~df["key"].isin(set(cache["key"]))]
    if len(todo):
        if "m" not in _EMB:
            from ..encoders import Embedder
            _EMB["m"] = Embedder(C.EMBED_MODEL, max_len=384)
        V = _EMB["m"].encode(ticket(todo), batch_size=64)
        cache = pd.concat([cache, pd.DataFrame({"key": todo["key"].to_numpy(), "v": list(V)})], ignore_index=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        cache.to_parquet(path)
    m = dict(zip(cache["key"], cache["v"]))
    return np.vstack([m[k] for k in df["key"]])
