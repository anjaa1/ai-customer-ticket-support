"""Encoder-Verfahren auf der GPU: E1 (Embeddings + LR), kNN, E2 (Encoder-Fine-Tuning), S1b/S1 (Laya Basis / fine-tuned)."""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression

from .. import config as C
from .base import Method

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def ticket(df: pd.DataFrame, n_desc=1500) -> list[str]:
    return (df["title"] + "\n\n" + df["desc"].str.slice(0, n_desc)).tolist()


# ---------------------------------------------------------------- Embeddings (gecacht je Aufgabe)
_EMB = {}


def embedder():
    if "m" not in _EMB:
        from ..encoders import Embedder
        _EMB["m"] = Embedder(C.EMBED_MODEL, max_len=384)
    return _EMB["m"]


def embed(task_id: str, df: pd.DataFrame) -> np.ndarray:
    path = C.WORK / "emb" / f"{task_id}.parquet"
    cache = pd.read_parquet(path) if path.exists() else pd.DataFrame(columns=["key", "v"])
    known = set(cache["key"])
    todo = df[~df["key"].isin(known)]
    if len(todo):
        V = embedder().encode(ticket(todo), batch_size=64)
        cache = pd.concat([cache, pd.DataFrame({"key": todo["key"].to_numpy(), "v": list(V)})], ignore_index=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        cache.to_parquet(path)
    m = dict(zip(cache["key"], cache["v"]))
    return np.vstack([m[k] for k in df["key"]])


class EmbedLR(Method):
    name = "E1"
    gpu = True

    def fit(self, train, cal):
        X = embed(self.task.id, train)
        binary = self.task.id in ("E2", "D3")
        self.clf = LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced" if binary else None).fit(X, train["y"])
        self.classes_ = self.clf.classes_
        self.info["modell"] = C.EMBED_MODEL

    def predict_proba(self, df):
        return self.clf.predict_proba(embed(self.task.id, df))


class KNN(Method):
    """Ähnliche Tickets aus dem Training, gewichtete Abstimmung (für Bearbeiter-Routing)."""
    name = "kNN"
    gpu = True

    def fit(self, train, cal):
        self.X = embed(self.task.id, train)
        self.y = train["y"].to_numpy()
        self.classes_ = np.array(sorted(set(self.y)))
        self.info = {"modell": C.EMBED_MODEL, "k": 25}

    def predict_proba(self, df):
        Q = embed(self.task.id, df)
        S = Q @ self.X.T
        idx = np.argpartition(-S, 25, axis=1)[:, :25]
        pos = {c: i for i, c in enumerate(self.classes_)}
        P = np.full((len(df), len(self.classes_)), 1e-3)
        for r in range(len(df)):
            for j in idx[r]:
                P[r, pos[self.y[j]]] += max(S[r, j], 0) ** 4
        return P / P.sum(1, keepdims=True)


# ---------------------------------------------------------------- E2: Encoder-Fine-Tuning (ModernBERT-base)
class EncoderFT(Method):
    name = "E2"
    gpu = True
    max_train = 20_000

    def fit(self, train, cal):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.classes_ = np.array(sorted(train["y"].unique()))
        lab = {c: i for i, c in enumerate(self.classes_)}
        self.tok = AutoTokenizer.from_pretrained(C.ENCODER_MODEL)
        self.model = AutoModelForSequenceClassification.from_pretrained(C.ENCODER_MODEL, num_labels=len(self.classes_)).to(DEVICE)
        texts, y = ticket(train, 1200), train["y"].map(lab).to_numpy()
        w = None
        if self.task.id in ("E2", "D3"):
            cnt = np.bincount(y, minlength=len(self.classes_))
            w = torch.tensor(len(y) / (len(cnt) * np.maximum(cnt, 1)), dtype=torch.float32, device=DEVICE)
        opt = torch.optim.AdamW(self.model.parameters(), lr=3e-5, weight_decay=0.01)
        epochs, bs = 2, 32
        steps = epochs * int(np.ceil(len(texts) / bs))
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=3e-5, total_steps=steps, pct_start=0.1)
        rng = np.random.default_rng(C.SEED)
        self.model.train()
        lossf = torch.nn.CrossEntropyLoss(weight=w)
        for ep in range(epochs):
            order = rng.permutation(len(texts))
            for b in range(0, len(order), bs):
                ix = order[b:b + bs]
                enc = self.tok([texts[i] for i in ix], truncation=True, max_length=256, padding=True, return_tensors="pt").to(DEVICE)
                with torch.autocast("cuda", dtype=torch.bfloat16, enabled=DEVICE == "cuda"):
                    loss = lossf(self.model(**enc).logits.float(), torch.tensor(y[ix], device=DEVICE))
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                opt.step(); sched.step(); opt.zero_grad()
            print(f"    Epoche {ep + 1}/{epochs}, letzter Loss {loss.item():.3f}", flush=True)
        self.model.eval()
        self.info = {"modell": C.ENCODER_MODEL, "epochen": epochs, "batch": bs, "lr": 3e-5, "max_len": 256}

    @torch.no_grad()
    def predict_proba(self, df):
        texts, out = ticket(df, 1200), []
        for b in range(0, len(texts), 128):
            enc = self.tok(texts[b:b + 128], truncation=True, max_length=256, padding=True, return_tensors="pt").to(DEVICE)
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=DEVICE == "cuda"):
                out.append(torch.softmax(self.model(**enc).logits.float(), -1).cpu().numpy())
        return np.vstack(out)


# ---------------------------------------------------------------- S1: Laya (System-1-Entscheidungsmodell)
BUDGET = {"max_len": 1024, "head_max_len": 896}
QID = "label"


class LayaBase(Method):
    name = "S1b"
    gpu = True
    only_sample = True   # Inferenz auf der Stichprobe (Einzelanfragen wie im NLP-Projekt)

    def question(self):
        return {QID: {"type": "choice", "instructions": self.task.frage, "criteria": [self.task.describe(c) for c in self.classes_]}}

    def load(self, path):
        import laya
        self.agent = laya.load(path)

    def fit(self, train, cal):
        self.classes_ = np.array(sorted(train["y"].unique()))
        self.load(C.LAYA_BASE)
        self.info = {"checkpoint": C.LAYA_BASE, "budget": BUDGET, "optionen": [self.task.describe(c) for c in self.classes_]}

    def predict_proba(self, df):
        q = self.question()
        back = {self.task.describe(c): i for i, c in enumerate(self.classes_)}
        P = np.full((len(df), len(self.classes_)), 1.0 / len(self.classes_))
        fails = 0
        for r, text in enumerate(ticket(df, 1500)):
            try:
                ans = self.agent.system_one(text, q, **BUDGET)["answers"][QID]
                probs = ans.get("probabilities") or {}
                for k, v in probs.items():
                    if k in back:
                        P[r, back[k]] = float(v)
            except Exception:
                fails += 1
        self.info["fehlgeschlagen"] = fails
        return np.clip(P, 1e-6, None) / np.clip(P, 1e-6, None).sum(1, keepdims=True)


class LayaFT(LayaBase):
    name = "S1"
    max_train = 10_000

    def fit(self, train, cal):
        from laya.train import TrainConfig, finetune, resolve_checkpoint_dir
        self.classes_ = np.array(sorted(train["y"].unique()))
        q = self.question()
        d = C.WORK / "laya" / self.task.id
        d.mkdir(parents=True, exist_ok=True)

        def write(path, rows):
            with open(path, "w", encoding="utf-8") as f:
                for text, y in zip(ticket(rows, 1500), rows["y"]):
                    f.write(json.dumps({"state": text, "questions": q, "expected": {QID: self.task.describe(y)}}, ensure_ascii=False) + "\n")

        write(d / "train.jsonl", train)
        write(d / "dev.jsonl", cal.sample(min(500, len(cal)), random_state=C.SEED))
        out = C.CHECKPOINTS / f"laya-{self.task.id}"
        if not (out / "model.safetensors").exists():
            cfg = TrainConfig(epochs=2, loss="soft-ce", seed=C.SEED, max_len=BUDGET["max_len"], head_max_len=BUDGET["head_max_len"],
                              eval_data=str(d / "dev.jsonl"), question_id=QID)
            t0 = time.time()
            summary = finetune(str(d / "train.jsonl"), resolve_checkpoint_dir(C.LAYA_BASE), str(out), cfg)
            self.info["finetune"] = {k: v for k, v in dict(summary).items() if isinstance(v, (int, float, str))}
            self.info["finetune_min"] = round((time.time() - t0) / 60, 1)
        self.load(str(out))
        self.info.update({"checkpoint": str(out), "budget": BUDGET, "verlust": "soft-ce", "epochen": 2})


METHODS = {"E1": EmbedLR, "kNN": KNN, "E2": EncoderFT, "S1b": LayaBase, "S1": LayaFT}
