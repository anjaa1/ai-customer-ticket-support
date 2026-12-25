"""R: Regel aus Stichwörtern oder Mehrheitsklasse. Untergrenze, die jedes Modell schlagen muss."""
from __future__ import annotations

import re

import numpy as np

from .base import Method, onehot

FAMILY_RULES = [
    (r"\bsource ?tree\b", "Sourcetree"), (r"\bbitbucket\b|\bpull request", "Bitbucket"), (r"\bbamboo\b", "Bamboo"),
    (r"\bconfluence\b", "Confluence"), (r"\bcrowd\b", "Crowd"), (r"\bfisheye\b", "FishEye"), (r"\bcrucible\b", "Crucible"),
    (r"service ?desk|service management|\bjsd\b|\bjsm\b|customer portal|\bsla\b|queue", "Jira Service Management"),
    (r"advanced roadmaps|portfolio", "Advanced Roadmaps"),
    (r"\bboard\b|\bsprint|backlog|scrum|kanban|jira software|\bepic\b", "Jira Software"),
]
SEV_RULE = re.compile(r"data loss|outage|security|vulnerab|cannot log ?in|unable to log ?in|crash|corrupt|down\b", re.I)


class Rule(Method):
    name = "R"

    def fit(self, train, cal):
        self.classes_ = np.array(sorted(train["y"].unique()))
        self.majority = train["y"].value_counts().index[0]
        self.info["regel"] = {"E1": "Bug-Vorlage im Text → Bug, sonst Suggestion",
                              "E2": "kürzere Beschreibung → eher Rückfrage (Rang)",
                              "R1": "Produktname/Stichwort im Text, sonst Mehrheitsklasse",
                              "D2": "Stichwörter (data loss, outage, security, crash …) → Severity 2, sonst Mehrheit"}.get(self.task.id, "Mehrheitsklasse")
        if self.task.id == "R1":
            self.rules = [(re.compile(p, re.I), c) for p, c in FAMILY_RULES if c in set(self.classes_)]

    def predict_proba(self, df):
        t = self.task.id
        if t == "E1":
            return onehot(np.where(df["f_template"] == 1, "Bug", "Suggestion"), self.classes_)
        if t == "E2":
            p = 1 - df["f_desc_len"].rank(pct=True).to_numpy()
            i = list(self.classes_).index("Rückfrage")
            P = np.zeros((len(df), 2)); P[:, i] = p; P[:, 1 - i] = 1 - p
            return P
        if t == "R1":
            out = []
            for title, desc in zip(df["title"], df["desc"]):
                hit = next((c for rx, c in self.rules if rx.search(title)), None) or next((c for rx, c in self.rules if rx.search(desc)), None)
                out.append(hit or self.majority)
            return onehot(out, self.classes_)
        if t == "D2":
            hit = (df["title"] + " " + df["desc"]).str.contains(SEV_RULE).to_numpy()
            return onehot(np.where(hit, "Severity 2 - Major", self.majority), self.classes_)
        return onehot([self.majority] * len(df), self.classes_)
