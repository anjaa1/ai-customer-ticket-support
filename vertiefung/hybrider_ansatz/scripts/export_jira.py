"""
Step 1 - Export the Atlassian "Jira" collection of The Public Jira Dataset into Parquet files.

Two sources:
  --dump PATH   read the mongodump file directly (archive, .bson(.gz) or dump folder). NO MongoDB needed.
  (default)     read from a running MongoDB after mongorestore (--uri, --db, --collection)

Usage (from the repository root):
    python scripts/export_jira.py --dump <archive> --inspect               # what is in the dump + schema_sample.json
    python scripts/export_jira.py --dump <archive> --out data --sample 30000
    python scripts/export_jira.py --out data --sample 30000                # from MongoDB instead

Output tables (one row per ...):
    issues.parquet      issue      - fields from the data catalog (flattened)
    comments.parquet    comment    - issue_key, author, created, body
    links.parquet       issue link - issue_key, link type, direction, other issue key
    changelog.parquet   change     - status/resolution/issuetype/link/... changes over time
                                     (long text fields: only length of the new value is kept)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

# --------------------------------------------------------------------------------------
# Schemas (explicit, so batches with all-null columns don't break the Parquet writer)
# --------------------------------------------------------------------------------------
STR, INT, BOOL, TS = pa.string(), pa.int64(), pa.bool_(), pa.timestamp("us", tz="UTC")
LIST_STR = pa.list_(pa.string())

ISSUE_SCHEMA = pa.schema([
    ("key", STR), ("id", STR), ("project_key", STR), ("project_name", STR),
    ("issuetype", STR), ("status", STR), ("status_category", STR),
    ("resolution", STR), ("priority", STR),
    ("created", TS), ("updated", TS), ("resolutiondate", TS), ("first_response", TS),
    ("summary", STR), ("description", STR), ("environment", STR),
    # Text as originally submitted (before the first edit, from the changelog); equals current if never edited
    ("summary_original", STR), ("description_original", STR), ("environment_original", STR),
    ("n_description_edits", INT),
    ("components", LIST_STR), ("labels", LIST_STR), ("versions", LIST_STR),
    ("fix_versions", LIST_STR),
    ("reporter", STR), ("creator", STR), ("assignee", STR),
    ("votes", INT), ("watches", INT),
    ("n_comments", INT), ("n_links", INT), ("n_attachments", INT), ("n_subtasks", INT),
    ("parent_key", STR), ("symptom_severity", STR),
    # Leakage probes: custom fields that look tied to the issue type (verify in EDA!)
    ("has_cf10250_bug_msg", BOOL), ("has_cf19330_bugfix_policy", BOOL),
    ("has_cf14830_pm_suggestion", BOOL), ("has_cf14930_feedback_policy", BOOL),
    ("has_cf10200_support_msg", BOOL),
])
COMMENT_SCHEMA = pa.schema([
    ("issue_key", STR), ("comment_id", STR), ("idx", INT), ("author", STR),
    ("is_reporter", BOOL), ("created", TS), ("updated", TS), ("body", STR),
])
LINK_SCHEMA = pa.schema([
    ("issue_key", STR), ("link_type", STR), ("direction", STR),
    ("relation", STR), ("other_key", STR),
])
CHANGE_SCHEMA = pa.schema([
    ("issue_key", STR), ("created", TS), ("author", STR), ("field", STR),
    ("from_string", STR), ("to_string", STR), ("to_length", INT),
])

TS_COLS = {
    "issues": ["created", "updated", "resolutiondate", "first_response"],
    "comments": ["created", "updated"],
    "links": [],
    "changelog": ["created"],
}
SCHEMAS = {"issues": ISSUE_SCHEMA, "comments": COMMENT_SCHEMA,
           "links": LINK_SCHEMA, "changelog": CHANGE_SCHEMA}

# Changelog fields worth keeping. Long text fields keep only the new length.
KEEP_CHANGE_FIELDS = {"status", "resolution", "issuetype", "Link", "priority", "assignee",
                      "labels", "Component", "Version", "Fix Version", "Attachment",
                      "description", "summary", "environment"}
TEXT_CHANGE_FIELDS = {"description", "summary", "environment"}


# --------------------------------------------------------------------------------------
# Small helpers that tolerate the different shapes Jira values come in
# --------------------------------------------------------------------------------------
def name_of(x):
    """Jira option/object -> its display name."""
    if x is None:
        return None
    if isinstance(x, dict):
        for k in ("name", "value", "key", "id"):
            if x.get(k) not in (None, ""):
                return str(x[k])
        return None
    return str(x)


def names(lst):
    if not lst:
        return []
    if not isinstance(lst, list):
        lst = [lst]
    return [n for n in (name_of(i) for i in lst) if n is not None]


def person(x):
    """Person field -> stable id (dataset masks persons with UUIDs)."""
    if x is None:
        return None
    if isinstance(x, dict):
        for k in ("accountId", "key", "name", "emailAddress", "displayName"):
            if x.get(k):
                return str(x[k])
        return None
    return str(x)


def to_int(x, *keys):
    if isinstance(x, dict):
        for k in keys:
            if k in x:
                x = x[k]
                break
        else:
            return None
    try:
        return int(x) if x is not None else None
    except (TypeError, ValueError):
        return None


def filled(x):
    return x not in (None, "", [], {})


def text(x):
    if x is None:
        return None
    if isinstance(x, str):
        return x
    return json.dumps(x, ensure_ascii=False, default=str)  # e.g. Atlassian Document Format


def find_comments(doc, f):
    """Comments may live in fields.comments, fields.comment.comments or doc.comments."""
    for cand in (f.get("comments"), (f.get("comment") or {}).get("comments")
                 if isinstance(f.get("comment"), dict) else None, doc.get("comments")):
        if isinstance(cand, list):
            return cand
    return []


def find_histories(doc, f):
    cl = doc.get("changelog") or f.get("changelog") or {}
    if isinstance(cl, dict):
        return cl.get("histories") or []
    if isinstance(cl, list):
        return cl
    return []


# --------------------------------------------------------------------------------------
# Transform one MongoDB document into rows for the four tables
# --------------------------------------------------------------------------------------
def transform(doc):
    f = doc.get("fields") or {}
    key = doc.get("key") or f.get("key")
    reporter = person(f.get("reporter"))
    comments = find_comments(doc, f)
    links = f.get("issuelinks") or []
    status = f.get("status") or {}

    issue = {
        "key": key, "id": str(doc.get("id")) if doc.get("id") is not None else None,
        "project_key": (f.get("project") or {}).get("key"),
        "project_name": (f.get("project") or {}).get("name"),
        "issuetype": name_of(f.get("issuetype")),
        "status": name_of(status),
        "status_category": name_of(status.get("statusCategory")) if isinstance(status, dict) else None,
        "resolution": name_of(f.get("resolution")),
        "priority": name_of(f.get("priority")),
        "created": f.get("created"), "updated": f.get("updated"),
        "resolutiondate": f.get("resolutiondate"),
        "first_response": f.get("customfield_13230"),
        "summary": text(f.get("summary")), "description": text(f.get("description")),
        "environment": text(f.get("environment")),
        "components": names(f.get("components")), "labels": names(f.get("labels")),
        "versions": names(f.get("versions")), "fix_versions": names(f.get("fixVersions")),
        "reporter": reporter, "creator": person(f.get("creator")),
        "assignee": person(f.get("assignee")),
        "votes": to_int(f.get("votes"), "votes"),
        "watches": to_int(f.get("watches"), "watchCount"),
        "n_comments": len(comments), "n_links": len(links),
        "n_attachments": len(f["attachment"]) if isinstance(f.get("attachment"), list) else None,
        "n_subtasks": len(f.get("subtasks") or []),
        "parent_key": (f.get("parent") or {}).get("key") if isinstance(f.get("parent"), dict) else None,
        "symptom_severity": name_of(f.get("customfield_17130")),
        "has_cf10250_bug_msg": filled(f.get("customfield_10250")),
        "has_cf19330_bugfix_policy": filled(f.get("customfield_19330")),
        "has_cf14830_pm_suggestion": filled(f.get("customfield_14830")),
        "has_cf14930_feedback_policy": filled(f.get("customfield_14930")),
        "has_cf10200_support_msg": filled(f.get("customfield_10200")),
    }

    comment_rows = []
    for i, c in enumerate(comments):
        if not isinstance(c, dict):
            continue
        author = person(c.get("author"))
        comment_rows.append({
            "issue_key": key, "comment_id": str(c.get("id")) if c.get("id") is not None else None,
            "idx": i, "author": author,
            "is_reporter": (author is not None and author == reporter),
            "created": c.get("created"), "updated": c.get("updated"),
            "body": text(c.get("body")),
        })

    link_rows = []
    for l in links:
        if not isinstance(l, dict):
            continue
        t = l.get("type") or {}
        if l.get("outwardIssue"):
            direction, rel, other = "outward", t.get("outward"), l["outwardIssue"].get("key")
        elif l.get("inwardIssue"):
            direction, rel, other = "inward", t.get("inward"), l["inwardIssue"].get("key")
        else:
            continue
        link_rows.append({"issue_key": key, "link_type": t.get("name"),
                          "direction": direction, "relation": rel, "other_key": other})

    # Original text = fromString of the chronologically first change of that field
    first_from, n_desc_edits = {}, 0
    for h in sorted((h for h in find_histories(doc, f) if isinstance(h, dict)),
                    key=lambda h: str(h.get("created") or "")):
        for it in h.get("items") or []:
            fld = it.get("field")
            if fld in TEXT_CHANGE_FIELDS:
                first_from.setdefault(fld, it.get("fromString"))
                n_desc_edits += fld == "description"
    for fld in ("summary", "description", "environment"):
        issue[f"{fld}_original"] = first_from[fld] if fld in first_from else issue[fld]
    issue["n_description_edits"] = n_desc_edits

    change_rows = []
    for h in find_histories(doc, f):
        if not isinstance(h, dict):
            continue
        for it in h.get("items") or []:
            fld = it.get("field")
            if fld not in KEEP_CHANGE_FIELDS:
                continue
            to_s = it.get("toString")
            is_text = fld in TEXT_CHANGE_FIELDS
            change_rows.append({
                "issue_key": key, "created": h.get("created"), "author": person(h.get("author")),
                "field": fld,
                "from_string": None if is_text else it.get("fromString"),
                "to_string": None if is_text else to_s,
                "to_length": len(to_s) if isinstance(to_s, str) else None,
            })

    return issue, comment_rows, link_rows, change_rows


# --------------------------------------------------------------------------------------
# Parquet writing
# --------------------------------------------------------------------------------------
def to_table(rows, name):
    df = pd.DataFrame(rows, columns=SCHEMAS[name].names)
    for c in TS_COLS[name]:
        df[c] = pd.to_datetime(df[c], utc=True, errors="coerce", format="ISO8601")
    return pa.Table.from_pandas(df, schema=SCHEMAS[name], preserve_index=False)


class Writers:
    def __init__(self, out: Path):
        out.mkdir(parents=True, exist_ok=True)
        self.w = {n: pq.ParquetWriter(out / f"{n}.parquet", s, compression="zstd")
                  for n, s in SCHEMAS.items()}
        self.buf = {n: [] for n in SCHEMAS}
        self.counts = {n: 0 for n in SCHEMAS}

    def add(self, name, rows):
        if isinstance(rows, dict):
            rows = [rows]
        self.buf[name].extend(rows)

    def flush(self):
        for n, rows in self.buf.items():
            if rows:
                self.w[n].write_table(to_table(rows, n))
                self.counts[n] += len(rows)
                self.buf[n] = []

    def close(self):
        self.flush()
        for w in self.w.values():
            w.close()


# --------------------------------------------------------------------------------------
# MongoDB access
# --------------------------------------------------------------------------------------
def connect(args):
    from pymongo import MongoClient
    client = MongoClient(args.uri, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    return client


def find_collection(client, args):
    dbs = [d for d in client.list_database_names() if d not in ("admin", "local", "config")]
    if args.db:
        dbs = [args.db]
    for d in dbs:
        if args.collection in client[d].list_collection_names():
            return client[d][args.collection]
    sys.exit(f"Collection '{args.collection}' not found in databases {dbs}. "
             f"Run with --inspect to see what is there.")


def shape(x, depth=0, max_depth=4):
    """Compact structure of a document: types + short example values."""
    if depth >= max_depth:
        return type(x).__name__
    if isinstance(x, dict):
        return {k: shape(v, depth + 1, max_depth) for k, v in list(x.items())[:60]}
    if isinstance(x, list):
        return [shape(x[0], depth + 1, max_depth), f"... {len(x)} items"] if x else []
    if isinstance(x, str):
        return x[:60] + ("..." if len(x) > 60 else "")
    return x if isinstance(x, (int, float, bool)) or x is None else type(x).__name__


def inspect_dump(args):
    from dump_reader import describe, iter_dump
    info = describe(args.dump)
    print(f"Dump: {args.dump} ({info['kind']})")
    for c in info.get("collections", []):
        print(f"  {c['db']}.{c['collection']}: {(c.get('size') or 0) / 1e9:.2f} GB uncompressed")
    for fname in info.get("bson_files", []):
        print(f"  {fname}")
    print(f"Looking for the first document of '{args.collection}' (may take a minute) ...")
    doc = next(iter_dump(args.dump, args.collection, args.db), None)
    if doc is None:
        sys.exit(f"No documents of collection '{args.collection}' found.")
    write_schema_sample(doc, f"{args.db or '?'}.{args.collection} (from dump)")


def write_schema_sample(doc, collection_name):
    sample = {"collection": collection_name,
              "top_level_keys": sorted(doc.keys()),
              "fields_keys": sorted((doc.get("fields") or {}).keys()),
              "structure": shape(doc)}
    Path("schema_sample.json").write_text(json.dumps(sample, indent=2, default=str), encoding="utf-8")
    issue, cm, ln, ch = transform(doc)
    print(f"\nUsing collection {collection_name}")
    print(f"Top-level keys: {sample['top_level_keys']}")
    print(f"Test transform of {issue['key']}: {len(cm)} comments, {len(ln)} links, {len(ch)} changes")
    print("Wrote schema_sample.json")


def inspect(args):
    if args.dump:
        return inspect_dump(args)
    client = connect(args)
    print("Databases and collections:")
    for d in client.list_database_names():
        if d in ("admin", "local", "config"):
            continue
        for c in sorted(client[d].list_collection_names()):
            print(f"  {d}.{c}: ~{client[d][c].estimated_document_count():,} docs")
    coll = find_collection(client, args)
    # Prefer a document that has comments, links and changelog, so all shapes are visible
    doc = (coll.find_one({"fields.issuelinks.0": {"$exists": True},
                          "changelog.histories.0": {"$exists": True}})
           or coll.find_one())
    write_schema_sample(doc, f"{coll.database.name}.{coll.name}")


def export(args):
    from tqdm import tqdm
    out = Path(args.out)
    if args.dump:
        from dump_reader import iter_dump
        cursor, total = iter_dump(args.dump, args.collection, args.db), None
        print(f"Exporting '{args.collection}' straight from {args.dump} -> {out.resolve()}")
        print("(the whole dump is read once; other collections are skipped)")
    else:
        client = connect(args)
        coll = find_collection(client, args)
        total = coll.estimated_document_count()
        cursor = coll.find({}, batch_size=1000)
        print(f"Exporting {coll.database.name}.{coll.name} (~{total:,} issues) -> {out.resolve()}")
    w = Writers(out)
    n = 0
    try:
        for doc in tqdm(cursor, total=total, unit="issue"):
            issue, cm, ln, ch = transform(doc)
            w.add("issues", issue); w.add("comments", cm); w.add("links", ln); w.add("changelog", ch)
            n += 1
            if n % args.batch == 0:
                w.flush()
    finally:
        if hasattr(cursor, "close"):
            cursor.close()
        w.close()
    summarize(out, w.counts)
    if args.sample:
        make_sample(out, args.sample)


def summarize(out: Path, counts):
    issues = pd.read_parquet(out / "issues.parquet",
                             columns=["issuetype", "resolution", "n_comments", "n_attachments"])
    links = pd.read_parquet(out / "links.parquet", columns=["link_type"])
    summary = {
        "rows": counts,
        "issuetype": issues["issuetype"].value_counts().to_dict(),
        "resolution_top15": issues["resolution"].fillna("(unresolved)").value_counts()
                                  .head(15).to_dict(),
        "issues_with_comments_pct": round(100 * (issues["n_comments"] > 0).mean(), 1),
        "attachment_field_present_pct": round(100 * issues["n_attachments"].notna().mean(), 1),
        "link_types": links["link_type"].value_counts().to_dict(),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    print("\n" + json.dumps(summary, indent=2, default=str))
    print(f"\nWrote {out / 'summary.json'}")


def make_sample(out: Path, n: int, seed: int = 42):
    s = out / "sample"
    s.mkdir(exist_ok=True)
    issues = pd.read_parquet(out / "issues.parquet")
    issues = issues.sample(n=min(n, len(issues)), random_state=seed)
    keys = set(issues["key"])
    issues.to_parquet(s / "issues.parquet", compression="zstd", index=False)
    for name in ("comments", "links", "changelog"):
        t = pq.read_table(out / f"{name}.parquet")
        df = t.to_pandas()
        df[df["issue_key"].isin(keys)].to_parquet(s / f"{name}.parquet", compression="zstd", index=False)
    size = sum(p.stat().st_size for p in s.glob("*.parquet")) / 1e6
    print(f"Wrote sample of {len(issues):,} issues to {s} ({size:.0f} MB)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dump", default=None,
                   help="mongodump archive / .bson(.gz) / dump folder to read directly (no MongoDB needed)")
    p.add_argument("--uri", default="mongodb://localhost:27017")
    p.add_argument("--db", default=None, help="database name (auto-detected if omitted)")
    p.add_argument("--collection", default="Jira")
    p.add_argument("--inspect", action="store_true", help="only show structure, no export")
    p.add_argument("--out", default="data")
    p.add_argument("--batch", type=int, default=5000, help="issues per Parquet write")
    p.add_argument("--sample", type=int, default=0, help="also write a random sample of N issues")
    args = p.parse_args()
    inspect(args) if args.inspect else export(args)


if __name__ == "__main__":
    main()
