"""L3: wie L1, zusätzlich die Häufigkeit jeder Klasse im Training im Prompt.
Prüft, ob das LLM seltene Klassen (z. B. „Highest“) dann weniger oft wählt."""
from __future__ import annotations

from .l1_zero_shot import LLM


class LLMBaseRate(LLM):
    variante = "L3"

    def options_text(self, train):
        share = train["y"].value_counts(normalize=True)
        lines = []
        for c in self.classes_:
            desc = self.task.describe(c)
            head = f"- {c}: {desc}" if desc != c else f"- {c}"
            lines.append(f"{head} (about {share.get(c, 0) * 100:.0f} % of past tickets)")
        return "\n".join(lines) + "\nMost tickets belong to the most frequent option; choose a rarer option only if the text clearly supports it."
