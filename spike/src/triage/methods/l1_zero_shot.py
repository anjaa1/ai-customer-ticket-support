"""L1: lokales LLM (Qwen3 über Ollama) wählt ohne Beispiele eine Klasse und nennt seine Sicherheit (0–1).
Prüft, ob ein allgemeines Sprachmodell die Aufgabe ohne Training löst. Backend austauschbar über config.LLM_BACKENDS."""
from __future__ import annotations

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests

from .. import config as C
from .base import Method


def chat_json(backend: str, system: str, user: str, schema: dict) -> tuple[dict, dict]:
    """Eine Anfrage, Antwort als JSON nach Schema. Temperatur 0, Thinking aus."""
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
    raise NotImplementedError(f"Backend {cfg['kind']} ist noch nicht angebunden")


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
        return "\n".join(f"- {c}: {self.task.describe(c)}" if self.task.describe(c) != c else f"- {c}" for c in self.classes_)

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

    def texts(self, df):
        return ("Ticket title: " + df["title"] + "\n\nTicket description:\n" + df["desc"].str.slice(0, 1500)).tolist()

    def predict_proba(self, df):
        """Sicherheit des LLM auf die gewählte Klasse, Rest gleichmäßig verteilt."""
        texts = self.texts(df)
        with ThreadPoolExecutor(int(os.environ.get("LLM_PARALLEL", "1"))) as ex:
            res = list(ex.map(self._one, texts))
        k = len(self.classes_)
        P = np.full((len(texts), k), 1.0 / k)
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
