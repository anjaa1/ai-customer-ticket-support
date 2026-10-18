"""Pfade und Konstanten für die Jira-EDA."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DUMP = DATA / "dump"
PARQUET = DATA / "parquet"
METADATA = DATA / "metadata"
REPORTS = ROOT / "reports"
RESULTS = REPORTS / "results"
FIGURES = REPORTS / "figures"
CACHE = REPORTS / "cache"

# Port muss zu JIRA_MONGO_PORT in docker-compose.yml passen
MONGO_URI = os.environ.get("JIRA_MONGO_URI", f"mongodb://localhost:{os.environ.get('JIRA_MONGO_PORT', '27017')}")
MONGO_DB = "JiraReposAnon"
MONGO_COLLECTION = "Jira"
JIRA_NAME = "Jira"  # Schlüssel in den DataDefinition-JSONs

# Download-Zeitpunkt laut Datensatz-README (Januar 2022); offene Issues sind ab hier zensiert
SNAPSHOT = "2022-01-01"

for p in (PARQUET, METADATA, RESULTS, FIGURES, CACHE):
    p.mkdir(parents=True, exist_ok=True)
