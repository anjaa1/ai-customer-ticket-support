"""Richtet die Daten für die EDA ein: Zip → MongoDB (nur Collection "Jira") → Parquet.

Aufruf (im Ordner analysis/):
    uv run python -m jira_eda.setup_data --zip "C:/Downloads/2025-06-23 ThePublicJiraDataset.zip"

Schritte, jeder wird übersprungen, wenn sein Ergebnis schon vorliegt:
  1. Aus der Zip entpacken: das MongoDB-Archiv nach data/dump/, die DataDefinition-JSONs nach data/metadata/
  2. MongoDB per docker compose starten (docker-compose.yml)
  3. Nur JiraReposAnon.Jira wiederherstellen und die Anzahl Dokumente prüfen
  4. Nach Parquet exportieren (jira_eda.export) → data/parquet/
Optionen: --skip-export, --stop (Container danach stoppen), --force-export (Parquet neu erzeugen).
Die Zip kommt von Zenodo: https://zenodo.org/records/15719919 (Datei 2025-06-23 ThePublicJiraDataset.zip).
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from .config import DUMP, METADATA, MONGO_COLLECTION, MONGO_DB, MONGO_URI, PARQUET, ROOT

ARCHIVE_MEMBER = "ThePublicJiraDataset/3. DataDump/mongodump-JiraReposAnon.archive"
METADATA_PREFIX = "ThePublicJiraDataset/0. DataDefinition/"
ARCHIVE = DUMP / "mongodump-JiraReposAnon.archive"
EXPECTED_DOCS = 274_545  # Dokumente in JiraReposAnon.Jira (Stand der Zenodo-Version vom 2025-06-23)
PARQUET_TABLES = ["issues_core", "issues_fields", "changelog_items", "comments", "issuelinks", "issues_raw"]


def log(msg: str) -> None:
    print(f"[setup_data] {msg}", flush=True)


def extract(zip_path: Path | None) -> None:
    """Schritt 1: Archiv und Metadaten aus der Zip holen."""
    DUMP.mkdir(parents=True, exist_ok=True)
    METADATA.mkdir(parents=True, exist_ok=True)
    if zip_path is None:
        if ARCHIVE.exists():
            log(f"Archiv vorhanden: {ARCHIVE}")
            return
        sys.exit("Archiv fehlt. Bitte die Zip angeben: --zip <Pfad zu 2025-06-23 ThePublicJiraDataset.zip>")
    with zipfile.ZipFile(zip_path) as zf:
        info = zf.getinfo(ARCHIVE_MEMBER)
        if ARCHIVE.exists() and ARCHIVE.stat().st_size == info.file_size:
            log(f"Archiv vorhanden und vollständig ({info.file_size / 1e9:.1f} GB), übersprungen")
        else:
            log(f"Entpacke Archiv ({info.file_size / 1e9:.1f} GB) nach {ARCHIVE} …")
            with zf.open(info) as src, open(ARCHIVE, "wb") as dst:
                shutil.copyfileobj(src, dst, length=16 * 1024 * 1024)
        # Nur die aktuellen Metadaten, nicht den Unterordner May2021
        for m in zf.namelist():
            if m.startswith(METADATA_PREFIX) and m.endswith(".json") and "/May2021/" not in m:
                target = METADATA / Path(m).name
                with zf.open(m) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)
        log(f"Metadaten: {len(list(METADATA.glob('*.json')))} JSON-Dateien in {METADATA}")


def compose(*args: str, capture: bool = False) -> subprocess.CompletedProcess:
    if shutil.which("docker") is None:
        sys.exit("Docker wurde nicht gefunden. Bitte Docker Desktop installieren und starten.")
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, check=True, text=True,
                          capture_output=capture)


def count_docs() -> int | None:
    from pymongo import MongoClient

    try:
        c = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        c.admin.command("ping")
        return c[MONGO_DB][MONGO_COLLECTION].estimated_document_count()
    except Exception:
        return None


def start_mongo() -> None:
    """Schritt 2: Container starten und warten, bis MongoDB antwortet."""
    log("Starte MongoDB (docker compose up -d) …")
    compose("up", "-d")
    for _ in range(60):
        if count_docs() is not None:
            log(f"MongoDB erreichbar unter {MONGO_URI}")
            return
        time.sleep(1)
    sys.exit(f"MongoDB unter {MONGO_URI} antwortet nicht. Läuft der Container? (docker compose ps)")


def restore() -> None:
    """Schritt 3: nur die Collection Jira wiederherstellen."""
    n = count_docs()
    if n == EXPECTED_DOCS:
        log(f"Collection {MONGO_DB}.{MONGO_COLLECTION} vorhanden ({n:,} Dokumente), übersprungen")
        return
    if not ARCHIVE.exists():
        sys.exit(f"Archiv fehlt: {ARCHIVE}. Bitte mit --zip aufrufen.")
    log(f"Stelle {MONGO_DB}.{MONGO_COLLECTION} wieder her (liest das ganze Archiv, dauert ca. 5–15 min) …")
    compose("exec", "-T", "mongo", "mongorestore", "--gzip", "--archive=/dump/mongodump-JiraReposAnon.archive",
            f"--nsInclude={MONGO_DB}.{MONGO_COLLECTION}", "--drop", "--numInsertionWorkersPerCollection=4")
    n = count_docs()
    if n != EXPECTED_DOCS:
        sys.exit(f"Anzahl Dokumente stimmt nicht: {n} statt {EXPECTED_DOCS:,}")
    log(f"Wiederhergestellt: {n:,} Dokumente")


def export(force: bool) -> None:
    """Schritt 4: Parquet-Export."""
    done = all((PARQUET / f"{t}.parquet").exists() for t in PARQUET_TABLES)
    if done and not force:
        log(f"Parquet-Dateien vorhanden in {PARQUET}, übersprungen (neu erzeugen: --force-export)")
        return
    from . import export as exp

    log("Exportiere nach Parquet (ca. 5 min) …")
    exp.main()


def main() -> None:
    ap = argparse.ArgumentParser(description="Zip → MongoDB (nur Collection Jira) → Parquet")
    ap.add_argument("--zip", type=Path, help="Pfad zu '2025-06-23 ThePublicJiraDataset.zip'")
    ap.add_argument("--skip-export", action="store_true", help="nur bis zur MongoDB, keinen Parquet-Export")
    ap.add_argument("--force-export", action="store_true", help="Parquet-Dateien neu erzeugen")
    ap.add_argument("--stop", action="store_true", help="Container am Ende stoppen")
    a = ap.parse_args()
    if a.zip is not None and not a.zip.exists():
        sys.exit(f"Zip nicht gefunden: {a.zip}")

    t0 = time.time()
    extract(a.zip)
    start_mongo()
    restore()
    if not a.skip_export:
        export(a.force_export)
    if a.stop:
        log("Stoppe Container (docker compose stop)")
        compose("stop")
    log(f"Fertig nach {(time.time() - t0) / 60:.1f} min. Notebooks: uv run jupyter lab")


if __name__ == "__main__":
    main()
