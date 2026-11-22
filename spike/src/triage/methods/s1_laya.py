"""S1b / S1: Laya, ein Entscheidungsmodell, das zu Text und Frage mit Antwortoptionen eine Wahrscheinlichkeit je Option liefert.
S1b ohne Anpassung, S1 auf die Aufgabe fine-getunt. Optional: braucht Paket `laya` und einen Checkpoint (LAYA_BASE)."""
from __future__ import annotations

import json
import time

import numpy as np

from .. import config as C
from .base import Method, ticket

BUDGET = {"max_len": 1024, "head_max_len": 896}
QID = "label"


class LayaBase(Method):
    name = "S1b"
    gpu = True
    only_sample = True   # Einzelanfragen, daher nur auf der Stichprobe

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
                probs = self.agent.system_one(text, q, **BUDGET)["answers"][QID].get("probabilities") or {}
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
