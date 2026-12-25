"""L2: wie L1, zusätzlich je Klasse zwei Beispiel-Titel aus dem Training im Prompt.
Prüft, ob Beispiele dem LLM die Bedeutung der Klassen in dieser Organisation zeigen."""
from __future__ import annotations

import numpy as np

from .. import config as C
from .l1_zero_shot import LLM


class LLMFewShot(LLM):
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
