# Rebuild from scratch on macOS (Apple Silicon, uv, no MongoDB)

Written for a MacBook Pro M1. All commands run in **Terminal (zsh)** from the **repository root**.
You install only **uv**, and later **Ollama** for step 6. uv downloads Python 3.12 itself.
Free disk space needed: **about 15 GB** (zip 5.8 GB + unzipped dump + Parquet + model cache).
Times are rough estimates.

| Step | What | Time |
|---|---|---|
| 1 | uv + Python 3.12 environment | 5 min |
| 2 | Download and unzip the dataset | 20–40 min |
| 3 | Export the Jira collection straight from the dump | 15–45 min |
| 4 | Baseline analyses (CPU) | 10–20 min |
| 5 | Embeddings for duplicates (M1 GPU via Metal) | 1–3 h, once (cached) |
| 6 | Local-LLM labels for missing info (not run yet) | 1.5–3 h for 2,000 comments |

---

## 1. uv and the environment

```zsh
curl -LsSf https://astral.sh/uv/install.sh | sh     # installs uv into ~/.local/bin (no admin rights); or: brew install uv
exec zsh                                            # reload the shell so `uv` is found
cd ~/path/to/jira-ticket-ai                         # your clone of the repository
uv sync                                             # creates .venv with Python 3.12 (see .python-version) + all core packages
uv run python --version                             # Python 3.12.x
uv run python tests/test_export.py                  # ALL TESTS PASSED
uv run python tests/test_dump_reader.py             # DUMP READER TESTS PASSED
```

`uv run …` always uses the project's `.venv`, so you never need to activate it. (If you prefer to activate it:
`source .venv/bin/activate`, after which plain `python …` works too.)

## 2. Dataset

Download `2025-06-23 ThePublicJiraDataset.zip` (5.8 GB) from https://zenodo.org/records/15719919 into, e.g., `~/jira`.
Use `ditto` to unzip it: it handles zip files over 4 GB reliably, unlike the old `unzip` built into macOS.

```zsh
mkdir -p ~/jira && cd ~/jira
ditto -x -k "2025-06-23 ThePublicJiraDataset.zip" dataset
find dataset \( -name "*.archive" -o -name "*.bson*" -o -name "*.gz" \) -exec ls -lh {} \;
cd -                                                # back to the repository
```

Note the path of the dump file (an `.archive` file, or a folder with `Jira.bson(.gz)`).

## 3. Export to Parquet, without MongoDB

`export_jira.py --dump` reads the mongodump file directly (format: mongo-tools archive spec) and keeps only the `Jira` collection.

```zsh
DUMP=~/jira/dataset/…/<dump file or folder>         # path from step 2
uv run python scripts/export_jira.py --dump "$DUMP" --inspect                     # lists collections, writes schema_sample.json
uv run python scripts/export_jira.py --dump "$DUMP" --out data --sample 30000     # reads the whole dump once
```

Check `data/summary.json` against `reference/full_data/export_summary.json` (274,545 issues, 779,104 comments).

> **Fallback, only if `--dump` fails** (please send me the error): install MongoDB, restore, export, uninstall.
> ```zsh
> brew tap mongodb/brew && brew install mongodb-community mongodb-database-tools
> brew services start mongodb-community
> mongorestore --gzip --archive="$DUMP" --nsInclude="*.Jira"
> uv run python scripts/export_jira.py --out data --sample 30000
> brew services stop mongodb-community && brew uninstall mongodb-community mongodb-database-tools
> ```

## 4. Baseline analyses (CPU)

```zsh
uv run python scripts/classify.py     --data data --out results
uv run python scripts/duplicates.py   --data data --out results --max-pairs 3000
uv run python scripts/missing_info.py --data data --out results
uv run python scripts/build_report_data.py --data data --results results --summary data/summary.json --out report_data
```
Compare `results/*.json` with `reference/full_data/*.json`. At load time the scripts drop 10 issues stored twice in the dump; that is expected.

## 5. Embeddings for duplicates (Apple GPU)

```zsh
uv sync --extra embed                               # adds torch (with Metal/mps support) + sentence-transformers
uv run python scripts/gpu_check.py                  # expect: "Apple Silicon via Metal (mps)"
caffeinate -i uv run python scripts/dup_embed.py --data data --out results --max-pairs 3000
```

* `caffeinate -i` keeps the Mac awake for the long first run. Keep it plugged in.
* The first run downloads `BAAI/bge-base-en-v1.5` (~440 MB) and embeds all ~274k tickets into `emb_cache/`. Later runs take minutes.
* On the M1 it runs in float32 (safe on Metal). `--fp16` tries float16, which is faster, but check that the results match.
  `--model BAAI/bge-small-en-v1.5` is about 3× faster, at slightly lower quality (results then differ from `reference/`).
* Reference: `reference/full_data/duplicates_embed_BAAI_bge_base_en_v1_5.json` (hybrid Recall@10 same project = 61.3%).
  The same model should give very similar numbers on the Mac.

## 6. Missing info with a local LLM (next step, not run yet)

```zsh
brew install ollama        # or the app from https://ollama.com/download; runs on the M1 GPU via Metal
ollama serve &             # not needed if you use the app
ollama pull qwen2.5:7b     # ~4.7 GB
uv run python scripts/llm_label.py label     --data data --n 200      # test run
uv run python scripts/llm_label.py label     --data data --n 2000     # resumable (Ctrl+C, run again)
uv run python scripts/llm_label.py review    --data data --k 40       # mark y/n in review.csv (LOCAL ONLY: contains names)
uv run python scripts/llm_label.py summarize --data data --out results --review-file review.csv
```
Only `results/llm_summary.json` is safe to share: aggregates, no text.

---

## What differs from the Windows/AMD setup

| | Windows + RX 7800 XT | macOS + M1 |
|---|---|---|
| MongoDB | needed (mongorestore) | **not needed** (`--dump`) |
| Python env | venv + pip | **uv** (`uv sync`, lock file) |
| PyTorch | AMD ROCm wheels, device `cuda` | PyPI wheel, device **`mps`** (chosen automatically) |
| Embedding speed | ~10–30 min | ~1–3 h (once, then cached) |
| Fine-tuning (later steps) | feasible | slow; better on the Windows GPU or in the cloud |
