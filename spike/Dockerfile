# Spike-Worker: Datenaufbereitung, klassisches ML, Encoder, Laya und Auswertung.
# Baut auf dem Image des NLP-Projekts auf (torch mit CUDA, laya 0.4.29, scikit-learn 1.9.1, transformers),
# damit torch und Laya nicht neu geladen werden. Ohne dieses Image: FROM python:3.12-slim + torch + laya==0.4.29.
FROM nlp-experiment:latest

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/cache/huggingface \
    PYTHONPATH=/app/src \
    MPLBACKEND=Agg

WORKDIR /app

# libgomp1: OpenMP-Laufzeit für LightGBM
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

# Versionen fest (Stand 15.11.2026). Ohne sentence-transformers: es stuft huggingface_hub herunter und bricht datasets/laya.
RUN pip install \
    duckdb==1.4.2 \
    lightgbm==4.6.0 \
    rank-bm25==0.2.2 \
    statsmodels==0.14.5 \
    requests==2.32.5

COPY src/ /app/src/
COPY prompts/ /app/prompts/

ENTRYPOINT ["python", "-m"]
CMD ["triage.data"]
