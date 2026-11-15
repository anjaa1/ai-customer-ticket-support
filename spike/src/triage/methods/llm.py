"""LLM-Verfahren: L1 (zero-shot) und L2 (Beschreibungen + ein Beispiel je Klasse), austauschbares Backend.

Backends stehen in config.LLM_BACKENDS. Im Spike nur Ollama (lokal); für den finalen Lauf kommen
Anthropic/OpenAI über dieselbe Funktion `chat_json` dazu (Plan 3.7). Thinking ist aus, Temperatur 0.
Die Konfidenz ist verbalisiert (0–1); die Wahrscheinlichkeitsmatrix setzt sie auf die gewählte Klasse
und verteilt den Rest gleichmäßig.
"""
from __future__ import annotations

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import requests

from .. import config as C
from .base import Method


def chat_json(backend: str, system: str, user: str, schema: dict) -> tuple[dict, dict]:
    cfg = C.LLM_BACKENDS[backend]
    if cfg["kind"] == "ollama":
        body = {"model": cfg["model"], "stream": False, "think": False, "format": schema,
                "options": {"temperature": 0, "num_ctx": 4096, "seed": C.SEED},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        for attempt in range(4):
            try:
                r = requests.post(cfg["base_url"] + "/api/chat", json=body, timeout=300)
                r.raise_for_status()
                j = r.json()
                return json.loads(j["message"]["content"]), {"in": j.get("prompt_eval_count", 0), "out": j.get("eval_count", 0)}
            except (requests.RequestException, json.JSONDecodeError, KeyError):
                if attempt == 3:
                    raise
                time.sleep(2 * (attempt + 1))
    raise NotImplementedError(f"Backend {cfg['kind']} ist erst für den finalen Lauf vorgesehen (Plan 3.7)")


def load_prompt(name: str) -> str:
    return (C.PROMPTS / name).read_text(encoding="utf-8")


class LLM(Method):
    only_sample = True
    variante = "L1"

    def __init__(self, task, backend):
        super().__init__(task)
        self.backend = backend
        self.name = f"{self.variante}@{backend}"

    def options_text(self, train):
        lines = []
        for c in self.classes_:
            lines.append(f"- {c}: {self.task.describe(c)}" if self.task.describe(c) != c else f"- {c}")
        return "\n".join(lines)

    def fit(self, train, cal):
        self.classes_ = np.array(sorted(train["y"].unique()))
        self.system = load_prompt("klassifikation.txt").format(frage=self.task.frage, optionen=self.options_text(train))
        self.schema = {"type": "object", "properties": {"label": {"type": "string", "enum": list(self.classes_)},
                                                        "confidence": {"type": "number"}}, "required": ["label", "confidence"]}
        self.info = {"backend": C.LLM_BACKENDS[self.backend], "prompt": "prompts/klassifikation.txt", "variante": self.variante,
                     "system_prompt_zeichen": len(self.system)}

    def _one(self, text):
        try:
            out, use = chat_json(self.backend, self.system, text, self.schema)
            return out.get("label"), float(out.get("confidence", 0.5)), use
        except Exception as e:
            return None, None, {"fehler": str(e)[:200]}

    def predict_proba(self, df):
        texts = ("Ticket title: " + df["title"] + "\n\nTicket description:\n" + df["desc"].str.slice(0, 1500)).tolist()
        with ThreadPoolExecutor(int(os.environ.get("LLM_PARALLEL", "1"))) as ex:
            res = list(ex.map(self._one, texts))
        k = len(self.classes_)
        P = np.full((len(df), k), 1.0 / k)
        pos = {c: i for i, c in enumerate(self.classes_)}
        fails, tin, tout = 0, 0, 0
        for r, (lab, conf, use) in enumerate(res):
            tin += use.get("in", 0); tout += use.get("out", 0)
            if lab not in pos:
                fails += 1
                continue
            conf = min(max(conf if conf <= 1 else conf / 100, 1.0 / k), 0.999)
            P[r, :] = (1 - conf) / (k - 1)
            P[r, pos[lab]] = conf
        self.info["fehlgeschlagen"] = self.info.get("fehlgeschlagen", 0) + fails
        self.info["tokens_ein"] = self.info.get("tokens_ein", 0) + tin
        self.info["tokens_aus"] = self.info.get("tokens_aus", 0) + tout
        return P


class LLMFewShot(LLM):
    """L2: Klassenbeschreibungen plus je Klasse ein Beispiel-Titel aus dem Training."""
    variante = "L2"

    def options_text(self, train):
        rng = np.random.default_rng(C.SEED)
        lines = []
        for c in self.classes_:
            ex = train.loc[train["y"] == c, "title"]
            ex = ex[ex.str.len().between(20, 140)]
            sample = ex.iloc[rng.choice(len(ex), min(2, len(ex)), replace=False)].tolist() if len(ex) else []
            desc = self.task.describe(c)
            head = f"- {c}: {desc}" if desc != c else f"- {c}"
            lines.append(head + "".join(f'\n    example: "{s}"' for s in sample))
        return "\n".join(lines)


METHODS = {}
for b in C.LLM_BACKENDS:
    METHODS[f"L1@{b}"] = (lambda t, b=b: LLM(t, b))
    METHODS[f"L2@{b}"] = (lambda t, b=b: LLMFewShot(t, b))


class LLMBaseRate(LLM):
    """L3 (Folgeversuch V7): wie L1, zusätzlich die Häufigkeit jeder Klasse im Training im Prompt."""
    variante = "L3"

    def options_text(self, train):
        share = train["y"].value_counts(normalize=True)
        lines = []
        for c in self.classes_:
            desc = self.task.describe(c)
            head = f"- {c}: {desc}" if desc != c else f"- {c}"
            lines.append(f"{head} (about {share.get(c, 0) * 100:.0f} % of past tickets)")
        return "\n".join(lines) + "\nMost tickets belong to the most frequent option; choose a rarer option only if the text clearly supports it."


for b in C.LLM_BACKENDS:
    METHODS[f"L3@{b}"] = (lambda t, b=b: LLMBaseRate(t, b))


class LLMRetrieval(LLM):
    """L4 (Folgeversuch V16): Kontext aus ähnlichen, bereits zugeordneten Tickets.
    Für jedes Ticket kommen die k ähnlichsten Trainings-Tickets (bge-Embeddings) mit ihrer richtigen Antwort in den Prompt.
    Annäherung an Kontext Engineering mit Firmenwissen, das der Datensatz hergibt (keine interne Dokumentation)."""
    variante = "L4"
    k = 10

    def fit(self, train, cal):
        from .neural import embed
        super().fit(train, cal)
        self.train = train.reset_index(drop=True)
        self.Xtr = embed(self.task.id, self.train)
        self.info.update({"kontext": f"{self.k} ähnlichste Trainings-Tickets mit Label (bge-base)", "variante": "L4"})

    def predict_proba(self, df):
        from .neural import embed
        Q = embed(self.task.id, df)
        S = Q @ self.Xtr.T
        top = np.argsort(-S, axis=1)[:, :self.k]
        texts = []
        for i, (t, d) in enumerate(zip(df["title"], df["desc"].str.slice(0, 1200))):
            ex = "\n".join(f'- "{self.train.at[j, "title"]}" → {self.train.at[j, "y"]}' for j in top[i])
            texts.append(f"Similar past tickets and their correct answer:\n{ex}\n\nNEW TICKET\nTitle: {t}\n\nDescription:\n{d}")
        df = df.assign(title="", desc="")  # Text steckt komplett in texts
        return self._predict_texts(texts, len(df))

    def _predict_texts(self, texts, n):
        with ThreadPoolExecutor(int(os.environ.get("LLM_PARALLEL", "1"))) as ex:
            res = list(ex.map(self._one, texts))
        k = len(self.classes_)
        P = np.full((n, k), 1.0 / k)
        pos = {c: i for i, c in enumerate(self.classes_)}
        fails, tin, tout = 0, 0, 0
        for r, (lab, conf, use) in enumerate(res):
            tin += use.get("in", 0); tout += use.get("out", 0)
            if lab not in pos:
                fails += 1
                continue
            conf = min(max(conf if conf <= 1 else conf / 100, 1.0 / k), 0.999)
            P[r, :] = (1 - conf) / (k - 1)
            P[r, pos[lab]] = conf
        self.info["fehlgeschlagen"] = self.info.get("fehlgeschlagen", 0) + fails
        self.info["tokens_ein"] = self.info.get("tokens_ein", 0) + tin
        self.info["tokens_aus"] = self.info.get("tokens_aus", 0) + tout
        return P


for b in C.LLM_BACKENDS:
    METHODS[f"L4@{b}"] = (lambda t, b=b: LLMRetrieval(t, b))
