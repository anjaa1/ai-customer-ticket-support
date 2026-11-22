# Spike-Worker mit Grafikkarte: alle Verfahren außer dem LLM (das läuft im Container "llm").
# torch für CUDA 12.8 (läuft auch auf RTX-50-Karten). Laya ist optional: LAYA=1 in .env.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/cache/huggingface \
    PYTHONPATH=/app/src \
    MPLBACKEND=Agg

WORKDIR /app

# libgomp1: wird von LightGBM gebraucht
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

RUN pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu128
COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt transformers==4.57.1

ARG LAYA=0
RUN if [ "$LAYA" = "1" ]; then pip install laya==0.4.29; fi

COPY src/ /app/src/
COPY prompts/ /app/prompts/

ENTRYPOINT ["python", "-m"]
CMD ["triage.s01_daten"]
