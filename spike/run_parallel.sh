#!/usr/bin/env bash
# Spike mit voller Auslastung: drei Spuren parallel, Grafikspeicher (16 GB) nach Phasen aufgeteilt.
#
#   CPU-Spur:     Duplikatsuche TF-IDF + BM25, K4 neu (ordinal ohne Klassengewichte)
#   Encoder-Spur: Embeddings, kNN, Dense/Hybrid/Cross-Encoder, Encoder-Fine-Tuning, Laya Basis, Laya fine-tuned
#   LLM-Spur:     Qwen3 8B (4 parallele Anfragen) → Duplikat-Reranking → wartet auf Laya-Fine-Tuning → Qwen3 14B
#
# Grafikspeicher: 8B (~8 GB) läuft neben den kleinen Encoder-Jobs (≤ 6 GB). Laya-Fine-Tuning (~8–10 GB) und
# 14B (~12,5 GB) passen nicht zusammen, darum startet 14B erst nach dem Laya-Fine-Tuning.
# Sicherheit: Wächter pausiert alle Spike-Container ab HOT_C und setzt sie unter COOL_C fort.
# Erledigtes wird übersprungen. Aufruf (Git Bash, im Ordner spike/):  bash run_parallel.sh
set -u
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1 OLLAMA_NUM_PARALLEL=4 LLM_PARALLEL=4
HOT_C=${HOT_C:-83}
COOL_C=${COOL_C:-72}
STAMP=$(date +%Y%m%d_%H%M)
LOGDIR=work/logs; FLAGS=work/flags
mkdir -p "$LOGDIR" "$FLAGS"
MAIN=$LOGDIR/parallel_$STAMP.log

temp() { nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | head -1 | tr -d ' \r'; }
say() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$MAIN"; }
waitfile() { while [ ! -e "$1" ]; do sleep 30; done; }

job() {  # job <Spur> <Beschreibung> <Argumente>
  local lane=$1 name=$2; shift 2
  say "[$lane] START $name"
  docker compose run --rm --no-deps worker "$@" >> "$LOGDIR/${lane}_$STAMP.log" 2>&1
  say "[$lane] ENDE  $name (Exit $?)"
}

guard() {
  while true; do
    t=$(temp)
    if [ "${t:-0}" -ge "$HOT_C" ]; then
      ids=$(docker ps -q --filter "name=spike")
      say "WÄCHTER: GPU ${t} °C ≥ ${HOT_C} °C, pausiere alle Spike-Container"
      [ -n "$ids" ] && docker pause $ids >/dev/null 2>&1
      while [ "$(temp)" -ge "$COOL_C" ]; do sleep 20; done
      [ -n "$ids" ] && docker unpause $ids >/dev/null 2>&1
      say "WÄCHTER: GPU $(temp) °C, weiter"
    fi
    sleep 15
  done
}

lane_cpu() {
  job cpu "Duplikate TF-IDF + BM25"  triage.s02_duplikate --method tfidf,bm25
  job cpu "K4 ordinal neu (D1, D2)"  triage.s03_laeufe --task D1,D2 --method K4 --force
  touch $FLAGS/cpu_done
}

lane_enc() {
  job enc "Embeddings + kNN"             triage.s03_laeufe --task all --method E1,kNN
  job enc "Duplikate Dense"              triage.s02_duplikate --method dense
  waitfile work/emb/E3_rank_bm25.pkl
  job enc "Duplikate Hybrid + Cross-Enc." triage.s02_duplikate --method hybrid,ce
  touch $FLAGS/hybrid_done
  job enc "Encoder-Fine-Tuning"          triage.s03_laeufe --task all --method E2
  job enc "Laya Basis"                   triage.s03_laeufe --task all --method S1b
  waitfile $FLAGS/llm8_done             # Laya-Fine-Tuning nicht neben dem 8B-Modell (Grafikspeicher)
  job enc "Laya fine-tuned"              triage.s03_laeufe --task all --method S1
  touch $FLAGS/laya_done
}

lane_llm() {
  docker compose up -d llm >> "$MAIN" 2>&1; sleep 10
  job llm "Qwen3 8B"                     triage.s03_laeufe --task all --method L1@qwen3-8b,L2@qwen3-8b
  waitfile $FLAGS/hybrid_done
  job llm "Duplikat-Reranking 8B"        triage.s02_duplikate --method llm@qwen3-8b
  docker compose stop llm >> "$MAIN" 2>&1    # gibt den Grafikspeicher für das Laya-Fine-Tuning frei
  touch $FLAGS/llm8_done
  waitfile $FLAGS/laya_done
  docker compose up -d llm >> "$MAIN" 2>&1; sleep 10
  job llm "Qwen3 14B"                    triage.s03_laeufe --task all --method L1@qwen3-14b,L2@qwen3-14b
  docker compose stop llm >> "$MAIN" 2>&1
  touch $FLAGS/llm_done
}

rm -f $FLAGS/*
guard & GUARD=$!
trap 'kill $GUARD 2>/dev/null' EXIT
say "Start parallel (Wächter: Pause ab ${HOT_C} °C bis ${COOL_C} °C)"
lane_cpu & P1=$!
lane_enc & P2=$!
lane_llm & P3=$!
wait $P1 $P2 $P3
job main "Bericht" triage.s04_bericht
say "Spike fertig"
