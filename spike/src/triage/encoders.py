"""Satz-Embeddings und Cross-Encoder direkt mit transformers (ohne sentence-transformers, siehe Dockerfile)."""
from __future__ import annotations

import numpy as np
import torch
from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


class Embedder:
    """bge-base-en-v1.5: CLS-Vektor, L2-normiert (Empfehlung der Model Card)."""

    def __init__(self, name: str, max_len: int = 384):
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModel.from_pretrained(name).to(DEVICE).eval()
        self.max_len = max_len

    @torch.no_grad()
    def encode(self, texts: list[str], batch_size: int = 64) -> np.ndarray:
        out = []
        order = np.argsort([len(t) for t in texts])  # ähnliche Längen zusammen = weniger Padding
        for b in range(0, len(texts), batch_size):
            ix = order[b:b + batch_size]
            enc = self.tok([texts[i] for i in ix], truncation=True, max_length=self.max_len, padding=True, return_tensors="pt").to(DEVICE)
            with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE == "cuda"):
                v = self.model(**enc).last_hidden_state[:, 0]
            out.append(torch.nn.functional.normalize(v.float(), dim=-1).cpu().numpy())
        V = np.vstack(out) if out else np.zeros((0, self.model.config.hidden_size), np.float32)
        res = np.empty_like(V)
        res[order] = V
        return res.astype(np.float32)


class CrossEncoder:
    def __init__(self, name: str, max_len: int = 384):
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForSequenceClassification.from_pretrained(name).to(DEVICE).eval()
        self.max_len = max_len

    @torch.no_grad()
    def predict(self, pairs, batch_size: int = 64) -> np.ndarray:
        out = []
        for b in range(0, len(pairs), batch_size):
            a, c = zip(*pairs[b:b + batch_size])
            enc = self.tok(list(a), list(c), truncation=True, max_length=self.max_len, padding=True, return_tensors="pt").to(DEVICE)
            out.append(self.model(**enc).logits.float().view(-1).cpu().numpy())
        return np.concatenate(out)
