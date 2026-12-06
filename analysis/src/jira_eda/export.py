"""Exportiert die MongoDB-Collection `Jira` ohne Feldverlust nach Parquet.

Tabellen unter data/parquet/:
  issues_core.parquet      1 Zeile pro Issue, typisierte Kernfelder + Zählwerte
  issues_fields.parquet    1 Zeile pro Issue, ALLE Felder unter `fields` flach als Text
  changelog_items.parquet  1 Zeile pro geändertem Feld
  comments.parquet         1 Zeile pro Kommentar
  issuelinks.parquet       1 Zeile pro Link (aus Sicht des Issues)
  issues_raw.parquet       1 Zeile pro Issue, vollständiges Original-JSON
Zusätzlich reports/results/schema_paths.json (Feldpfade, Füllgrad, Datentypen) für Notebook 01.

Aufruf:  uv run python -m jira_eda.export
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter, defaultdict

import pyarrow as pa
import pyarrow.parquet as pq
from bson import json_util
from pymongo import MongoClient

from .config import MONGO_COLLECTION, MONGO_DB, MONGO_URI, PARQUET, RESULTS

BATCH = 5_000
UUID_RE = re.compile(r"<<\|[a-zA-Z_]+\|([0-9a-f-]{36})\|>>")
NAME_KEYS = ("name", "value", "key", "displayName", "id")


def user_id(u):
    """Anonymisierte UUID eines Benutzerobjekts (aus `key`), sonst None."""
    if not isinstance(u, dict):
        return None
    for k in ("key", "name", "displayName"):
        m = UUID_RE.search(str(u.get(k) or ""))
        if m:
            return m.group(1)
    return None


def label(v):
    """Lesbarer Wert eines Jira-Objekts (name/value/key …)."""
    if isinstance(v, dict):
        if "key" in v and UUID_RE.search(str(v.get("key"))):
            return user_id(v)
        for k in NAME_KEYS:
            if v.get(k) is not None:
                return str(v[k])
        return json.dumps(v, default=str, ensure_ascii=False)
    return None if v is None else str(v)


def flat(v):
    """Flacht einen beliebigen Feldwert verlustarm zu Text ab."""
    if v is None:
        return None
    if isinstance(v, (str, int, float, bool)):
        return str(v)
    if isinstance(v, dict):
        return label(v)
    if isinstance(v, list):
        return json.dumps([label(x) if isinstance(x, dict) else x for x in v], default=str, ensure_ascii=False)
    return str(v)


def names(lst):
    return [label(x) for x in (lst or []) if x is not None]


def walk(obj, prefix, out: dict, depth=0):
    """Sammelt Pfade und Typen (pro Dokument einmal) für die Schema-Analyse."""
    if depth > 4:
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            if p.startswith("fields.customfield_") and depth >= 1:
                out.setdefault(p, type_name(v))
                continue
            out.setdefault(p, type_name(v))
            walk(v, p, out, depth + 1)
    elif isinstance(obj, list):
        for x in obj[:50]:
            walk(x, prefix + "[]", out, depth + 1)


def type_name(v):
    if v is None:
        return "null"
    if isinstance(v, list):
        return "array_empty" if not v else "array"
    if isinstance(v, dict):
        return "object"
    if isinstance(v, str):
        return "string_empty" if not v.strip() else "string"
    return type(v).__name__


class Writer:
    """Schreibt Zeilen batchweise in eine Parquet-Datei mit festem Schema."""

    def __init__(self, name, schema: pa.Schema):
        self.path = PARQUET / f"{name}.parquet"
        self.schema = schema
        self.rows: list[dict] = []
        self.n = 0
        self.w = pq.ParquetWriter(self.path, schema, compression="zstd")

    def add(self, row):
        self.rows.append(row)
        if len(self.rows) >= BATCH:
            self.flush()

    def flush(self):
        if self.rows:
            self.w.write_table(pa.Table.from_pylist(self.rows, schema=self.schema))
            self.n += len(self.rows)
            self.rows = []

    def close(self):
        self.flush()
        self.w.close()
        return self.n


S = pa.string()
TS = pa.string()  # Zeitstempel bleiben Text (Jira-Format mit +0000); Parsen in loaders.py
I = pa.int64()
LS = pa.list_(pa.string())

CORE_SCHEMA = pa.schema([
    ("key", S), ("id", S), ("project", S), ("project_name", S), ("issuetype", S), ("priority", S),
    ("status", S), ("status_category", S), ("resolution", S),
    ("created", TS), ("updated", TS), ("resolutiondate", TS), ("duedate", TS),
    ("components", LS), ("labels", LS), ("versions", LS), ("fix_versions", LS),
    ("reporter", S), ("creator", S), ("assignee", S),
    ("summary", S), ("description", S), ("environment", S),
    ("votes", I), ("watches", I),
    ("timeoriginalestimate", I), ("timeestimate", I), ("timespent", I),
    ("n_comments", I), ("n_issuelinks", I), ("n_subtasks", I), ("n_attachments", I),
    ("changelog_total", I), ("changelog_len", I), ("parent_key", S),
])
CHANGE_SCHEMA = pa.schema([
    ("issue_key", S), ("history_id", S), ("created", TS), ("author", S), ("item_no", I),
    ("field", S), ("fieldtype", S), ("from", S), ("from_string", S), ("to", S), ("to_string", S),
])
COMMENT_SCHEMA = pa.schema([
    ("issue_key", S), ("comment_id", S), ("author", S), ("update_author", S),
    ("created", TS), ("updated", TS), ("body", S),
])
LINK_SCHEMA = pa.schema([
    ("issue_key", S), ("link_id", S), ("type_name", S), ("direction", S), ("description", S),
    ("linked_key", S), ("linked_issuetype", S), ("linked_status", S),
])
RAW_SCHEMA = pa.schema([("key", S), ("json", S)])


def as_int(v):
    try:
        return None if v is None else int(v)
    except (TypeError, ValueError):
        return None


def core_row(d):
    f = d.get("fields") or {}
    ch = d.get("changelog") or {}
    status = f.get("status") or {}
    parent = f.get("parent")
    return {
        "key": d.get("key"), "id": str(d.get("id")),
        "project": (f.get("project") or {}).get("key"), "project_name": (f.get("project") or {}).get("name"),
        "issuetype": label(f.get("issuetype")), "priority": label(f.get("priority")),
        "status": label(status), "status_category": ((status or {}).get("statusCategory") or {}).get("name"),
        "resolution": label(f.get("resolution")),
        "created": f.get("created"), "updated": f.get("updated"),
        "resolutiondate": f.get("resolutiondate"), "duedate": f.get("duedate"),
        "components": names(f.get("components")), "labels": [str(x) for x in (f.get("labels") or [])],
        "versions": names(f.get("versions")), "fix_versions": names(f.get("fixVersions")),
        "reporter": user_id(f.get("reporter")), "creator": user_id(f.get("creator")),
        "assignee": user_id(f.get("assignee")),
        "summary": f.get("summary"), "description": f.get("description"), "environment": f.get("environment"),
        "votes": as_int((f.get("votes") or {}).get("votes")),
        "watches": as_int((f.get("watches") or {}).get("watchCount")),
        "timeoriginalestimate": as_int(f.get("timeoriginalestimate")),
        "timeestimate": as_int(f.get("timeestimate")), "timespent": as_int(f.get("timespent")),
        "n_comments": len(f["comments"]) if isinstance(f.get("comments"), list) else None,
        "n_issuelinks": len(f.get("issuelinks") or []), "n_subtasks": len(f.get("subtasks") or []),
        "n_attachments": len(f.get("attachment") or []),
        "changelog_total": as_int(ch.get("total")), "changelog_len": len(ch.get("histories") or []),
        "parent_key": parent.get("key") if isinstance(parent, dict) else None,
    }


def main():
    t0 = time.time()
    coll = MongoClient(MONGO_URI)[MONGO_DB][MONGO_COLLECTION]
    n_docs = coll.estimated_document_count()
    print(f"{n_docs:,} Dokumente in {MONGO_DB}.{MONGO_COLLECTION}", flush=True)

    # Feste Spaltenliste für issues_fields: Vereinigung aller Schlüssel unter `fields`
    keys = sorted(r["_id"] for r in coll.aggregate([
        {"$project": {"k": {"$objectToArray": "$fields"}}}, {"$unwind": "$k"}, {"$group": {"_id": "$k.k"}}],
        allowDiskUse=True))
    print(f"{len(keys)} verschiedene Felder unter `fields`", flush=True)
    fields_schema = pa.schema([("key", S)] + [(k, S) for k in keys])

    w = {
        "core": Writer("issues_core", CORE_SCHEMA),
        "fields": Writer("issues_fields", fields_schema),
        "changes": Writer("changelog_items", CHANGE_SCHEMA),
        "comments": Writer("comments", COMMENT_SCHEMA),
        "links": Writer("issuelinks", LINK_SCHEMA),
        "raw": Writer("issues_raw", RAW_SCHEMA),
    }
    path_present: Counter = Counter()
    path_nonempty: Counter = Counter()
    path_types: dict[str, Counter] = defaultdict(Counter)

    for i, d in enumerate(coll.find({}, batch_size=500, no_cursor_timeout=True), 1):
        key = d.get("key")
        f = d.get("fields") or {}

        w["core"].add(core_row(d))
        w["fields"].add({"key": key, **{k: flat(f.get(k)) for k in keys}})

        for h in (d.get("changelog") or {}).get("histories") or []:
            for n, it in enumerate(h.get("items") or []):
                w["changes"].add({
                    "issue_key": key, "history_id": str(h.get("id")), "created": h.get("created"),
                    "author": user_id(h.get("author")), "item_no": n,
                    "field": it.get("field"), "fieldtype": it.get("fieldtype"),
                    "from": flat(it.get("from")), "from_string": flat(it.get("fromString")),
                    "to": flat(it.get("to")), "to_string": flat(it.get("toString")),
                })
        for c in f.get("comments") or []:
            w["comments"].add({
                "issue_key": key, "comment_id": str(c.get("id")), "author": user_id(c.get("author")),
                "update_author": user_id(c.get("updateAuthor")),
                "created": c.get("created"), "updated": c.get("updated"), "body": c.get("body"),
            })
        for l in f.get("issuelinks") or []:
            t = l.get("type") or {}
            direction, other = ("outward", l.get("outwardIssue")) if l.get("outwardIssue") else ("inward", l.get("inwardIssue"))
            of = (other or {}).get("fields") or {}
            w["links"].add({
                "issue_key": key, "link_id": str(l.get("id")), "type_name": t.get("name"), "direction": direction,
                "description": t.get(direction), "linked_key": (other or {}).get("key"),
                "linked_issuetype": label(of.get("issuetype")), "linked_status": label(of.get("status")),
            })
        w["raw"].add({"key": key, "json": json_util.dumps(d)})

        # Schema-Analyse
        paths: dict = {}
        walk({k: v for k, v in d.items() if k != "_id"}, "", paths)
        for p, t in paths.items():
            path_present[p] += 1
            path_types[p][t] += 1
            if t not in ("null", "array_empty", "string_empty"):
                path_nonempty[p] += 1

        if i % 20_000 == 0:
            print(f"{i:,}/{n_docs:,} Issues | {time.time() - t0:.0f}s", flush=True)

    counts = {k: v.close() for k, v in w.items()}
    schema = [{"path": p, "present": path_present[p], "nonempty": path_nonempty[p],
               "types": dict(path_types[p])} for p in sorted(path_present)]
    (RESULTS / "schema_paths.json").write_text(json.dumps({"n_docs": i, "paths": schema}, ensure_ascii=False))
    stats = {"n_docs_mongo": n_docs, "rows": counts, "seconds": round(time.time() - t0),
             "files_mb": {p.name: round(p.stat().st_size / 1e6, 1) for p in PARQUET.glob("*.parquet")}}
    (RESULTS / "export_stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2), flush=True)


if __name__ == "__main__":
    main()
