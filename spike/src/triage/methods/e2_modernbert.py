"""E2: ModernBERT-base auf die Aufgabe fine-getunt (2 Epochen, max. 20.000 Tickets). Stärkstes Textmodell
ohne LLM; zeigt, was ein angepasstes Sprachmodell gegenüber TF-IDF bringt."""
from __future__ import annotations

import numpy as np
import torch

from .. import config as C
from .base import Method, ticket

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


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
