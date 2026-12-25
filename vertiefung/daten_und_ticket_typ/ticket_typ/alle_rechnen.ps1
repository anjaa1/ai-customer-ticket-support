# Rechnet die Ticket-Typ-Experimente 01–06 neu (CPU). 07 (ModernBERT) braucht eine Grafikkarte, siehe README.
# Aufruf aus diesem Ordner oder von überall:
#   & ".\ticket_typ\alle_rechnen.ps1" [-Repo "<Pfad zum Spike-Repository>"] [-Datensaetze] [-Stichprobe]
#   -Repo        Spike-Repository (Standard: Nachbarordner ai-customer-ticket-support-spike-methodenvergleich)
#   -Datensaetze vorher die Aufgaben-Datensätze mit triage.s01_daten neu erzeugen (dauert einige Minuten)
#   -Stichprobe  danach die gemeinsame Stichprobe übernehmen (datenpruefung/STICHPROBE.md)
# Voraussetzung: im Repository analysis/data (parquet, metadata) und spike/.venv (pip install -r spike/requirements.txt).
param([string]$Repo = "", [switch]$Datensaetze, [switch]$Stichprobe)
$ErrorActionPreference = "Stop"
$Ordner = Split-Path $PSScriptRoot -Parent
if (-not $Repo) { $Repo = Join-Path (Split-Path $Ordner -Parent) "ai-customer-ticket-support-spike-methodenvergleich" }
$Repo = (Resolve-Path $Repo).Path
$env:SPIKE_REPO = $Repo
$env:SPIKE_DATA = Join-Path $Repo "analysis\data"
$env:SPIKE_WORK = Join-Path $Repo "spike\work"
$env:PYTHONPATH = Join-Path $Repo "spike\src"
$env:PYTHONIOENCODING = "utf-8"
$py = Join-Path $Repo "spike\.venv\Scripts\python.exe"
if ($Datensaetze) { & $py -m triage.s01_daten; if ($LASTEXITCODE -ne 0) { throw "s01_daten fehlgeschlagen" } }
if ($Stichprobe) {
    & $py (Join-Path $Ordner "datenpruefung\stichprobe_teilen.py") apply (Join-Path $Ordner "datenpruefung\ergebnisse\stichprobe_schluessel.csv")
    if ($LASTEXITCODE -ne 0) { throw "Stichprobe nicht übernommen" }
}
foreach ($s in "01_baseline_spike_kopie", "02_herkunft", "03_vorlage_maskiert", "04_e1b_konto_drift", "05_e1b_bootstrap", "06_datenklassifikation") {
    Write-Host "=== $s"
    & $py (Join-Path $PSScriptRoot "$s.py")
    if ($LASTEXITCODE -ne 0) { throw "$s fehlgeschlagen" }
}
