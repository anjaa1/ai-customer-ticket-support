"""Notebook 00 – Datenzugang (CRISP-DM: Collect Initial Data).

Prüft den Export: Anzahlen in MongoDB und in den Parquet-Tabellen müssen übereinstimmen.
"""
from __future__ import annotations

import json

import duckdb
import pandas as pd

from .config import MONGO_COLLECTION, MONGO_DB, MONGO_URI, PARQUET, RESULTS
from .loaders import path
from .results import Result


def mongo_counts() -> dict | None:
    try:
        from pymongo import MongoClient

        c = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)[MONGO_DB][MONGO_COLLECTION]
        agg = list(c.aggregate([{"$project": {
            "h": {"$reduce": {"input": {"$ifNull": ["$changelog.histories", []]}, "initialValue": 0,
                              "in": {"$add": ["$$value", {"$size": {"$ifNull": ["$$this.items", []]}}]}}},
            "c": {"$size": {"$ifNull": ["$fields.comments", []]}},
            "l": {"$size": {"$ifNull": ["$fields.issuelinks", []]}}}},
            {"$group": {"_id": None, "issues": {"$sum": 1}, "changelog_items": {"$sum": "$h"},
                        "comments": {"$sum": "$c"}, "issuelinks": {"$sum": "$l"}}}], allowDiskUse=True))[0]
        agg.pop("_id")
        return agg
    except Exception as e:  # MongoDB läuft nur bei der Person, die den Export macht
        print(f"MongoDB nicht erreichbar ({type(e).__name__}); Vergleich übersprungen.")
        return None


def run() -> Result:
    r = Result("00_access", "Datenzugang und Export", "Collect Initial Data", ["P1", "P2", "P3", "P4", "P5", "P6", "P7"],
               "Sind alle Daten der Instanz Jira vollständig und ohne Feldverlust in Parquet angekommen?")
    stats = json.loads((RESULTS / "export_stats.json").read_text())
    pq_counts = {
        "issues": duckdb.sql(f"SELECT count(*) FROM read_parquet('{path('issues_core')}')").fetchone()[0],
        "changelog_items": duckdb.sql(f"SELECT count(*) FROM read_parquet('{path('changelog_items')}')").fetchone()[0],
        "comments": duckdb.sql(f"SELECT count(*) FROM read_parquet('{path('comments')}')").fetchone()[0],
        "issuelinks": duckdb.sql(f"SELECT count(*) FROM read_parquet('{path('issuelinks')}')").fetchone()[0],
        "issues_raw": duckdb.sql(f"SELECT count(*) FROM read_parquet('{path('issues_raw')}')").fetchone()[0],
    }
    mc = mongo_counts()
    if mc:
        (RESULTS / "mongo_counts.json").write_text(json.dumps(mc))
    elif (RESULTS / "mongo_counts.json").exists():
        mc = json.loads((RESULTS / "mongo_counts.json").read_text())
    rows = []
    for k in ["issues", "changelog_items", "comments", "issuelinks"]:
        rows.append({"tabelle": k, "mongodb": mc.get(k) if mc else None, "parquet": pq_counts[k],
                     "gleich": (mc.get(k) == pq_counts[k]) if mc else None})
    rows.append({"tabelle": "issues_raw (Original-JSON)", "mongodb": mc.get("issues") if mc else None,
                 "parquet": pq_counts["issues_raw"], "gleich": (mc.get("issues") == pq_counts["issues_raw"]) if mc else None})
    t = pd.DataFrame(rows)
    r.table("checksum", "Prüfsummen MongoDB ↔ Parquet", t)
    files = pd.DataFrame([{"datei": p.name, "MB": round(p.stat().st_size / 1e6, 1)} for p in sorted(PARQUET.glob("*.parquet"))])
    r.table("files", "Parquet-Dateien", files)
    r.metric("issues", "Issues", pq_counts["issues"])
    r.metric("changelog_items", "Änderungseinträge", pq_counts["changelog_items"])
    r.metric("comments", "Kommentare", pq_counts["comments"])
    r.metric("issuelinks", "Link-Einträge", pq_counts["issuelinks"])
    r.metric("export_min", "Laufzeit Export", round(stats["seconds"] / 60, 1), "min")
    r.metric("mongo_gb", "Größe Collection in MongoDB (unkomprimiert)", 7.6, "GB", "db.Jira.stats().size")
    r.metric("parquet_mb", "Größe aller Parquet-Dateien", round(files["MB"].sum()), "MB")
    ok = bool(t["gleich"].all()) if mc else None
    r.befund("Prüfsummen stimmen überein: Issues, Änderungen, Kommentare und Links sind vollständig exportiert."
             if ok else "Prüfsummen weichen ab oder MongoDB war nicht erreichbar (siehe Tabelle).", ["P1", "P4"])
    r.befund(f"Wiederhergestellt wurde nur die Collection `Jira` (7,6 GB statt ~60 GB für alle 16 Instanzen). "
             f"Die Parquet-Dateien sind {files['MB'].sum():,.0f} MB groß und lassen sich ohne MongoDB lesen.", ["P6"])
    return r.save()
