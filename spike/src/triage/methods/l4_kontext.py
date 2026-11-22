"""L4: wie L1, zusätzlich die 10 ähnlichsten Trainings-Tickets mit ihrer richtigen Antwort im Prompt (Retrieval).
Prüft, wie viel Kontext aus früheren Fällen dem LLM hilft; Ersatz für Firmenwissen, das der Datensatz nicht enthält."""
from __future__ import annotations

import numpy as np

from .base import embed
from .l1_zero_shot import LLM


class LLMRetrieval(LLM):
    variante = "L4"
    k = 10

    def fit(self, train, cal):
        super().fit(train, cal)
        self.train = train.reset_index(drop=True)
        self.Xtr = embed(self.task.id, self.train)
        self.info.update({"kontext": f"{self.k} ähnlichste Trainings-Tickets mit Label (bge-base)", "variante": "L4"})

    def texts(self, df):
        top = np.argsort(-(embed(self.task.id, df) @ self.Xtr.T), axis=1)[:, :self.k]
        out = []
        for i, (t, d) in enumerate(zip(df["title"], df["desc"].str.slice(0, 1200))):
            ex = "\n".join(f'- "{self.train.at[j, "title"]}" → {self.train.at[j, "y"]}' for j in top[i])
            out.append(f"Similar past tickets and their correct answer:\n{ex}\n\nNEW TICKET\nTitle: {t}\n\nDescription:\n{d}")
        return out
