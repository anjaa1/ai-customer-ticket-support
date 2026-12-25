# Rebuild from scratch (Windows 11 + AMD GPU, PowerShell)

> On a Mac use [REBUILD_macOS.md](REBUILD_macOS.md) instead. Tip for Windows too: steps 2–3 (MongoDB) can be skipped
> with `python scripts\export_jira.py --dump <dump file> --out data --sample 30000`, which reads the dump directly.

Tested setup: Ryzen 7 7700, 32 GB RAM, Radeon RX 7800 XT (16 GB). Free disk space needed: **about 30 GB**.
All commands run from the **repository root** unless stated otherwise. Times are rough estimates.

| Step | What | Time |
|---|---|---|
| 1 | Python environment | 10 min |
| 2 | MongoDB + download dataset | 30–60 min |
| 3 | Restore the Jira collection | 15–45 min |
| 4 | Export to Parquet | 10–30 min |
| 5 | Baseline analyses (CPU) | 10–20 min |
| 6 | GPU setup + embeddings for duplicates | 30–60 min |
| 7 | Local-LLM labels for missing info (not run yet) | ~1 h for 2,000 comments |

---

## 1. Python environment (one environment for everything)

AMD's PyTorch wheels for Windows need **Python 3.12**, so use 3.12 for the whole project.

```powershell
winget install Python.Python.3.12          # skip if already installed
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1               # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
python --version                           # must show 3.12.x
python -m pip install --upgrade pip
pip install -r requirements.txt
python tests\test_export.py                # should print ALL TESTS PASSED
```

## 2. MongoDB and the dataset

```powershell
winget install MongoDB.Server              # or MSI from https://www.mongodb.com/try/download/community (as a service)
winget install MongoDB.DatabaseTools       # or https://www.mongodb.com/try/download/database-tools
```
Reopen PowerShell. If `mongorestore --version` is not found:
`$env:Path += ";C:\Program Files\MongoDB\Tools\100\bin"`. `Get-Service MongoDB` should show *Running*.

Download `2025-06-23 ThePublicJiraDataset.zip` (5.8 GB) from https://zenodo.org/records/15719919, then:

```powershell
mkdir D:\jira ; cd D:\jira                 # any folder outside the repo with enough space
Expand-Archive ".\2025-06-23 ThePublicJiraDataset.zip" -DestinationPath .\dataset
Get-ChildItem .\dataset -Recurse -Include *.archive,*.gz,*.bson | Select-Object FullName, Length
```

## 3. Restore only the `Jira` collection

The collection is `JiraReposAnon.Jira` (see `reference/schema_sample.json`). Use the path found in step 2:

```powershell
mongorestore --gzip --archive="D:\jira\dataset\...\<file>" --nsInclude="*.Jira"
```
(If the dump is a folder of `.bson` files: `mongorestore --dir="<folder>" --nsInclude="*.Jira"`. If you get a gzip error, drop `--gzip`.)

## 4. Export to Parquet

Back in the repository, with `.venv` active:

```powershell
python scripts\export_jira.py --inspect                     # seconds; should report JiraReposAnon.Jira
python scripts\export_jira.py --out data --sample 30000     # full export + 30k random sample in data\sample
```

Check `data\summary.json` against `reference\full_data\export_summary.json`: 274,545 issues, 779,104 comments.
At load time the scripts remove 10 issues stored twice in the dump; that is expected.

## 5. Baseline analyses (CPU)

```powershell
python scripts\classify.py     --data data --out results
python scripts\duplicates.py   --data data --out results --max-pairs 3000   # quick; drop --max-pairs for all 22,609 pairs
python scripts\missing_info.py --data data --out results
python scripts\build_report_data.py --data data --results results --summary data\summary.json --out report_data
```

Compare `results\*.json` with `reference\full_data\*.json`. They should match closely; `duplicates.py` with `--max-pairs`
gives slightly different numbers because it uses a subset of the pairs.

## 6. GPU (ROCm) and embeddings for duplicates

1. Update the AMD Adrenalin driver to at least the version listed on AMD's PyTorch page (link below), then restart.
2. Install PyTorch for Radeon into `.venv`. Copy the **two PowerShell `pip install` commands** from AMD's page
   "PyTorch via PIP installation" for Radeon on Windows (ROCm runtime first, then torch/torchvision/torchaudio):
   https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/install/installrad/windows/install-pytorch.html
3. Check it, then add the embedding packages:
   ```powershell
   python scripts\gpu_check.py                    # expect: AMD Radeon RX 7800 XT, ~17 GB, ~8 TFLOPS
   pip install -r requirements-gpu.txt
   python -c "import torch; print(torch.__version__, torch.cuda.is_available())"   # must still end in +rocm…  True
   ```
   If the version no longer says `+rocm`, pip replaced AMD's PyTorch: re-run AMD's two commands.
4. Run:
   ```powershell
   python scripts\dup_embed.py --data data --out results --max-pairs 3000
   ```
   The first run downloads `BAAI/bge-base-en-v1.5` (~440 MB) and embeds all tickets into `emb_cache\`. Later runs reuse the cache.
   Reference: `reference\full_data\duplicates_embed_BAAI_bge_base_en_v1_5.json` (hybrid Recall@10 same project = 61.3%).

## 7. Missing info with a local LLM (next step, not run yet)

```powershell
# install Ollama from https://ollama.com/download, then:
ollama pull qwen2.5:7b
python scripts\llm_label.py label     --data data --n 200      # test run
python scripts\llm_label.py label     --data data --n 2000     # resumable (Ctrl+C and run again)
python scripts\llm_label.py review    --data data --k 40       # mark y/n in review.csv (LOCAL ONLY: contains names)
python scripts\llm_label.py summarize --data data --out results --review-file review.csv
```
Only `results\llm_summary.json` is safe to share: aggregates, no text.

---

## Troubleshooting we already hit

| Symptom | Cause | Fix |
|---|---|---|
| `The truth value of a Series is ambiguous` in `duplicates.py` | issues stored twice in the dump | fixed: `common.load()` de-duplicates |
| `duplicates.py` silent for a long time | old version ranked one ticket at a time | fixed: batched + progress bar; use `--max-pairs` |
| `PyTorch is not installed` / no GPU | wrong Python (3.14) or CPU-only torch | use the 3.12 `.venv`, AMD wheels (step 6) |
| Hybrid worse than embeddings | old score fusion | fixed: weighted fusion, weight tuned on half the pairs |
