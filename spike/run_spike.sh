#!/usr/bin/env bash
# Spike komplett, strikt nacheinander und hardwareschonend:
# - immer nur ein GPU-Job; das LLM läuft nur in seiner Welle, sonst ist der Ollama-Container gestoppt
# - vor jedem Job warten, bis die GPU unter COOL_C abgekühlt ist
# - Wächter im Hintergrund: über HOT_C werden laufende Spike-Container pausiert, bis die GPU unter COOL_C ist
# Erledigte Teilergebnisse werden übersprungen; ein Abbruch kann mit demselben Befehl fortgesetzt werden.
# Aufruf (Git Bash, im Ordner spike/):  bash run_spike.sh
set -u
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
HOT_C=${HOT_C:-83}
COOL_C=${COOL_C:-65}
LOG=work/logs/spike_$(date +%Y%m%d_%H%M).log
mkdir -p work/logs

temp() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | head -1 | tr -d ' \r'; }
say() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG"; }

cooldown() {
  local t; t=$(temp)
  while [ "${t:-0}" -ge "$COOL_C" ]; do say "GPU ${t} °C, warte auf < ${COOL_C} °C"; sleep 60; t=$(temp); done
}

guard() {
  while true; do
    t=$(temp)
    if [ "${t:-0}" -ge "$HOT_C" ]; then
      ids=$(docker ps -q --filter "name=spike")
      say "WÄCHTER: GPU ${t} °C ≥ ${HOT_C} °C, pausiere Container"
      [ -n "$ids" ] && docker pause $ids >/dev/null 2>&1
      while [ "$(temp)" -ge "$COOL_C" ]; do sleep 30; done
      [ -n "$ids" ] && docker unpause $ids >/dev/null 2>&1
      say "WÄCHTER: abgekühlt, weiter"
    fi
    sleep 20
  done
}

job() {  # job <Beschreibung> <Argumente für den worker>
  local name=$1; shift
  cooldown
  say "START $name"
  docker compose run --rm --no-deps worker "$@" >> "$LOG" 2>&1
  say "ENDE  $name (Exit $?)"
}

guard & GUARD=$!
trap 'kill $GUARD 2>/dev/null' EXIT

say "Spike startet (Grenzen: Pause ab ${HOT_C} °C, Start erst unter ${COOL_C} °C)"
docker compose stop llm >> "$LOG" 2>&1

job "CPU: klassische Verfahren"        triage.s03_laeufe --task all --method R,K1,K2,K3,K4,G
job "E3: TF-IDF und BM25 (CPU)"        triage.s02_duplikate --method tfidf,bm25
job "E3: Dense, Hybrid, Cross-Encoder" triage.s02_duplikate --method dense,hybrid,ce
job "GPU: Embeddings und kNN"          triage.s03_laeufe --task all --method E1,kNN
job "GPU: Encoder-Fine-Tuning"         triage.s03_laeufe --task all --method E2
job "GPU: Laya Basis"                  triage.s03_laeufe --task all --method S1b

docker compose up -d llm >> "$LOG" 2>&1; sleep 10
job "LLM: Qwen3 8B"                    triage.s03_laeufe --task all --method L1@qwen3-8b,L2@qwen3-8b
job "LLM: E3 Reranking Qwen3 8B"       triage.s02_duplikate --method llm@qwen3-8b
job "LLM: Qwen3 14B"                   triage.s03_laeufe --task all --method L1@qwen3-14b,L2@qwen3-14b
docker compose stop llm >> "$LOG" 2>&1

job "GPU: Laya fine-tuned (lang)"      triage.s03_laeufe --task all --method S1
job "Bericht"                          triage.s04_bericht
say "Spike fertig"
