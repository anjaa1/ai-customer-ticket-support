"""Zentrale Einstellungen des Spikes. Pfade gelten im Container; lokal über Umgebungsvariablen änderbar."""
from __future__ import annotations

import os
from pathlib import Path

DATA = Path(os.environ.get("SPIKE_DATA", "/data"))          # analysis/data: parquet/ und metadata/
WORK = Path(os.environ.get("SPIKE_WORK", "/work"))          # Ergebnisse, Datensätze, Checkpoints
PARQUET = DATA / "parquet"
METADATA = DATA / "metadata"
TASKS_DIR = WORK / "tasks"
RESULTS = WORK / "results"
CHECKPOINTS = WORK / "checkpoints"
PROMPTS = Path(os.environ.get("SPIKE_PROMPTS", Path(__file__).resolve().parents[2] / "prompts"))

SEED = 42

# Zeitliche Aufteilung (Team-Sync, Beschluss d4)
SPLITS = {"train": ("2015-01-01", "2020-01-01"), "cal": ("2020-01-01", "2021-01-01"), "test": ("2021-01-01", "2022-01-01")}
# Späte Labels (Duplikat, Rückfrage) sind am Datenende unvollständig: Test endet am 30.09.2021
LATE_END = "2021-10-01"
# D3: Votes brauchen Zeit; nur Tickets, die beim Datenstand (01/2022) mindestens zwei Jahre alt sind
SPLITS_D3 = {"train": ("2015-01-01", "2018-01-01"), "cal": ("2018-01-01", "2019-01-01"), "test": ("2019-01-01", "2020-01-01")}

# Stichprobe, auf der alle Verfahren (auch LLMs) verglichen werden
SAMPLE_N = 1000

# Lokales LLM (Ollama) bzw. später ein API-Modell: nur diese Werte ändern sich
LLM_BACKENDS = {
    "qwen3-8b": {"kind": "ollama", "base_url": os.environ.get("OLLAMA_URL", "http://llm:11434"), "model": "qwen3:8b"},
    "qwen3-14b": {"kind": "ollama", "base_url": os.environ.get("OLLAMA_URL", "http://llm:11434"), "model": "qwen3:14b"},
    # Finaler Lauf (Plan 3.7), noch nicht aktiv:
    # "haiku-5-5": {"kind": "anthropic", "model": "claude-haiku-5-5"},
    # "gpt-6-luna": {"kind": "openai", "model": "gpt-6-luna"},
}

# Hugging-Face-Modelle (Downloads freigegeben am 15.11.2026)
EMBED_MODEL = "BAAI/bge-base-en-v1.5"
ENCODER_MODEL = "answerdotai/ModernBERT-base"
CROSS_ENCODER = "cross-encoder/ms-marco-MiniLM-L6-v2"
LAYA_BASE = os.environ.get("LAYA_BASE", "/laya/laya-base-7b928d8")
