"""Laden der Parquet-Tabellen mit typisierten Zeitstempeln."""
from __future__ import annotations

import json
from functools import lru_cache

import duckdb
import pandas as pd

from .config import METADATA, PARQUET

TS_FORMAT = "%Y-%m-%dT%H:%M:%S.%f%z"


def ts(s: pd.Series) -> pd.Series:
    """Jira-Zeitstempel ('2019-12-27T15:08:36.000+0000') → UTC-datetime."""
    return pd.to_datetime(s, format=TS_FORMAT, utc=True, errors="coerce")


def path(name: str) -> str:
    return str(PARQUET / f"{name}.parquet")


def con() -> duckdb.DuckDBPyConnection:
    """DuckDB-Verbindung mit Views auf alle Tabellen (für große Aggregationen)."""
    c = duckdb.connect()
    for n in ("issues_core", "issues_fields", "changelog_items", "comments", "issuelinks", "issues_raw"):
        c.execute(f"CREATE VIEW {n} AS SELECT * FROM read_parquet('{path(n)}')")
    return c


@lru_cache(maxsize=2)
def issues(with_text: bool = True, dedupe: bool = True) -> pd.DataFrame:
    """Issues mit typisierten Zeitstempeln. dedupe: entfernt die 10 doppelt geladenen Issues (gleicher key)."""
    cols = None if with_text else [
        c for c in duckdb.sql(f"DESCRIBE SELECT * FROM read_parquet('{path('issues_core')}')").df()["column_name"]
        if c not in ("summary", "description", "environment")]
    df = pd.read_parquet(path("issues_core"), columns=cols)
    if dedupe:
        df = df.drop_duplicates("key").reset_index(drop=True)
    for c in ("created", "updated", "resolutiondate", "duedate"):
        df[c] = ts(df[c])
    df["family"] = product_family(df["project"])
    return df


@lru_cache(maxsize=1)
def changes() -> pd.DataFrame:
    df = pd.read_parquet(path("changelog_items")).drop_duplicates(["issue_key", "history_id", "item_no"])
    df["created"] = ts(df["created"])
    return df


def comments(with_body: bool = False) -> pd.DataFrame:
    cols = ["issue_key", "comment_id", "author", "update_author", "created", "updated"] + (["body"] if with_body else [])
    df = pd.read_parquet(path("comments"), columns=cols).drop_duplicates(["issue_key", "comment_id"])
    df["created"] = ts(df["created"])
    df["updated"] = ts(df["updated"])
    return df


def links() -> pd.DataFrame:
    return pd.read_parquet(path("issuelinks")).drop_duplicates(["issue_key", "link_id", "direction"])


FAMILY = {
    "JRASERVER": "Jira", "JRACLOUD": "Jira", "CONFSERVER": "Confluence", "CONFCLOUD": "Confluence",
    "BCLOUD": "Bitbucket", "BSERV": "Bitbucket", "JSWSERVER": "Jira Software", "JSWCLOUD": "Jira Software",
    "JSDSERVER": "Jira Service Management", "JSDCLOUD": "Jira Service Management",
    "SRCTREEWIN": "Sourcetree", "SRCTREE": "Sourcetree", "BAM": "Bamboo", "CRUC": "Crucible", "FE": "FishEye",
    "CWD": "Crowd", "CLOUD": "Atlassian Cloud", "JPOSERVER": "Advanced Roadmaps", "CLOV": "Clover",
    "JWMCLOUD": "Jira Work Management", "JIRAAUTOSERVER": "Automation for Jira",
    # Alte Projekt-Schlüssel derselben Produkte (aus der Änderungshistorie, Feld „Key“)
    "JRA": "Jira", "JRADEV": "Jira", "CONF": "Confluence", "CONFDEV": "Confluence", "CONFSRVDEV": "Confluence",
    "GHS": "Jira Software", "JSW": "Jira Software", "JSD": "Jira Service Management", "BSERVDEV": "Bitbucket",
    "JPOCLOUD": "Advanced Roadmaps", "JPO": "Advanced Roadmaps",
}


def product_family(project: pd.Series) -> pd.Series:
    """Produktfamilie für Grob-Routing: Server-/Cloud-Projekte und Plattformvarianten zusammengefasst."""
    return project.map(FAMILY).fillna(project)


def twin_prefix(project: pd.Series) -> pd.Series:
    """Präfix für Server/Cloud-Zwillinge: nur JRA, CONF, JSW, JSD wurden mit gleicher Nummer geklont."""
    return project.str.replace(r"^(JRA|CONF|JSW|JSD)(SERVER|CLOUD)$", r"\1", regex=True)


def metadata(name: str):
    return json.loads((METADATA / f"{name}.json").read_text(encoding="utf-8"))


def field_names() -> dict[str, str]:
    """Feld-ID → Anzeigename für die Instanz Jira (z. B. customfield_12931 → Epic Link)."""
    info = metadata("jira_field_information").get("Jira", [])
    if isinstance(info, dict):
        info = list(info.values())
    return {f["id"]: f.get("name", f["id"]) for f in info if isinstance(f, dict) and "id" in f}

# Haupttypen für die Analysen: die drei für Customer Support relevanten Issue-Typen
MAIN_TYPES = ["Suggestion", "Bug", "Support Request"]
