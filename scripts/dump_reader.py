"""
Read documents straight from a mongodump output, without a MongoDB server.

Supported inputs
  * archive file   (mongodump --archive, optionally --gzip)   e.g. mongodump-JiraRepos.archive
  * .bson / .bson.gz file of one collection                    e.g. dump/JiraReposAnon/Jira.bson.gz
  * a dump directory (searched for <collection>.bson[.gz])

Archive format (mongo-tools common/archive/spec.md):
  magic 0x8199e26d | header doc | collection-metadata docs... | 0xffffffff |
  ( namespace-header doc {db, collection, EOF:false} | data docs... | 0xffffffff
  | eof-header doc {db, collection, EOF:true} | 0xffffffff )*
Segments of different collections can be interleaved. With --gzip the whole archive is gzip-compressed.
Only BSON decoding is needed, which ships with pymongo (`bson` package).
"""
from __future__ import annotations

import gzip
import struct
from pathlib import Path
from typing import Iterator

import bson

MAGIC = 0x8199E26D
TERMINATOR = 0xFFFFFFFF


def _open(path: Path):
    with open(path, "rb") as f:
        head = f.read(2)
    return gzip.open(path, "rb") if head == b"\x1f\x8b" else open(path, "rb")


def _read_doc_bytes(f, length: int) -> bytes:
    rest = f.read(length - 4)
    if len(rest) != length - 4:
        raise EOFError("truncated BSON document")
    return struct.pack("<i", length) + rest


def _iter_bson_stream(f) -> Iterator[bytes]:
    while True:
        raw = f.read(4)
        if len(raw) < 4:
            return
        (length,) = struct.unpack("<i", raw)
        yield _read_doc_bytes(f, length)


def is_archive(path: Path) -> bool:
    with _open(path) as f:
        raw = f.read(4)
    return len(raw) == 4 and struct.unpack("<I", raw)[0] == MAGIC


def archive_prelude(path: Path) -> dict:
    """Header + collection metadata (fast: only reads the start of the archive)."""
    with _open(path) as f:
        if struct.unpack("<I", f.read(4))[0] != MAGIC:
            raise ValueError(f"{path} is not a mongodump archive")
        header = bson.decode(next(_iter_bson_stream(f)))
        collections = []
        while True:
            (length,) = struct.unpack("<I", f.read(4))
            if length == TERMINATOR:
                break
            meta = bson.decode(_read_doc_bytes(f, length))
            collections.append({k: meta.get(k) for k in ("db", "collection", "size", "type")})
    return {"header": header, "collections": collections}


def iter_archive(path: Path, collection: str, db: str | None = None) -> Iterator[dict]:
    """Yield decoded documents of one collection from an archive; other collections are skipped undecoded."""
    with _open(path) as f:
        if struct.unpack("<I", f.read(4))[0] != MAGIC:
            raise ValueError(f"{path} is not a mongodump archive")
        next(_iter_bson_stream(f))                       # header
        while True:                                       # collection metadata until terminator
            (length,) = struct.unpack("<I", f.read(4))
            if length == TERMINATOR:
                break
            f.read(length - 4)
        current = None                                    # None = expecting a namespace header
        while True:
            raw = f.read(4)
            if len(raw) < 4:
                return
            (length,) = struct.unpack("<I", raw)
            if length == TERMINATOR:                      # end of a segment
                current = None
                continue
            doc = _read_doc_bytes(f, length)
            if current is None:                           # namespace header or eof header
                h = bson.decode(doc)
                wanted = h.get("collection") == collection and (db is None or h.get("db") == db)
                current = "skip" if h.get("EOF") or not wanted else "take"
            elif current == "take":
                yield bson.decode(doc)


def find_bson_file(directory: Path, collection: str) -> Path:
    hits = [p for p in directory.rglob("*") if p.name in (f"{collection}.bson", f"{collection}.bson.gz")]
    if not hits:
        raise FileNotFoundError(f"No {collection}.bson(.gz) below {directory}")
    return hits[0]


def iter_dump(path: str | Path, collection: str = "Jira", db: str | None = None) -> Iterator[dict]:
    """Documents of `collection` from an archive, a .bson(.gz) file or a dump directory."""
    p = Path(path)
    if p.is_dir():
        p = find_bson_file(p, collection)
    if is_archive(p):
        yield from iter_archive(p, collection, db)
    else:
        with _open(p) as f:
            for raw in _iter_bson_stream(f):
                yield bson.decode(raw)


def describe(path: str | Path) -> dict:
    """What is in the dump (for --inspect)."""
    p = Path(path)
    if p.is_dir():
        files = sorted(str(x.relative_to(p)) for x in p.rglob("*.bson*"))
        return {"kind": "directory", "bson_files": files}
    if is_archive(p):
        return {"kind": "archive", **archive_prelude(p)}
    return {"kind": "bson file", "file": p.name}
