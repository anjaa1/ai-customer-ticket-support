"""Builds mongodump archives exactly per mongo-tools spec.md and checks that export_jira --dump reads them."""
import gzip, struct, subprocess, sys, tempfile
from pathlib import Path
import bson
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from dump_reader import describe, iter_dump, MAGIC, TERMINATOR

T = struct.pack("<I", TERMINATOR)

def jira_doc(i):
    return {"key": f"JRA-{i}", "id": str(i), "fields": {
        "project": {"key": "JRA"}, "issuetype": {"name": "Bug" if i % 2 else "Suggestion"},
        "created": "2015-03-02T10:11:12.000+0000", "summary": f"Issue {i}", "description": "Steps to reproduce",
        "reporter": {"key": "<<|author_key|u1|>>"}, "comments": [{"id": "c", "author": {"key": "<<|author_key|u2|>>"},
        "created": "2015-03-03T09:00:00.000+0000", "body": "Which version?"}], "issuelinks": []},
        "changelog": {"histories": []}}

def other_doc(i):
    return {"key": f"ECO-{i}", "fields": {"summary": "not jira"}}

def build_archive(n_jira=250, n_other=120):
    out = struct.pack("<I", MAGIC)
    out += bson.encode({"concurrent_collections": 4, "version": "0.1", "server_version": "7.0", "tool_version": "100.9"})
    for c in ("Jira", "JiraEcosystem"):
        out += bson.encode({"db": "JiraReposAnon", "collection": c, "metadata": "{}", "size": 12345, "type": ""})
    out += T
    jira = [jira_doc(i) for i in range(n_jira)]
    other = [other_doc(i) for i in range(n_other)]
    hdr = lambda c, eof=False: bson.encode({"db": "JiraReposAnon", "collection": c, "EOF": eof, "CRC": 0})
    # interleaved segments of different sizes
    for k in range(0, max(n_jira, n_other), 50):
        if k < n_jira:
            out += hdr("Jira") + b"".join(bson.encode(d) for d in jira[k:k + 50]) + T
        if k < n_other:
            out += hdr("JiraEcosystem") + b"".join(bson.encode(d) for d in other[k:k + 30]) + T
    out += hdr("Jira", True) + T + hdr("JiraEcosystem", True) + T
    return out, jira

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    raw, jira = build_archive()
    (d / "plain.archive").write_bytes(raw)
    (d / "zipped.archive").write_bytes(gzip.compress(raw))
    (d / "dump" / "JiraReposAnon").mkdir(parents=True)
    (d / "dump" / "JiraReposAnon" / "Jira.bson.gz").write_bytes(gzip.compress(b"".join(bson.encode(x) for x in jira)))
    for src in ("plain.archive", "zipped.archive", "dump"):
        docs = list(iter_dump(d / src, "Jira"))
        assert [x["key"] for x in docs] == [x["key"] for x in jira], src
    info = describe(d / "zipped.archive")
    assert [c["collection"] for c in info["collections"]] == ["Jira", "JiraEcosystem"]
    assert list(iter_dump(d / "plain.archive", "Jira", db="OtherDb")) == []
    # end-to-end through the export script
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "export_jira.py"), "--dump", str(d / "zipped.archive"),
                        "--out", str(d / "out"), "--sample", "40"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-2000:]
    iss = pd.read_parquet(d / "out" / "issues.parquet")
    com = pd.read_parquet(d / "out" / "comments.parquet")
    assert len(iss) == 250 and iss["key"].str.startswith("JRA-").all() and len(com) == 250
    assert len(pd.read_parquet(d / "out" / "sample" / "issues.parquet")) == 40
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "export_jira.py"), "--dump", str(d / "plain.archive"),
                        "--inspect"], capture_output=True, text=True, cwd=d)
    assert r.returncode == 0 and "JiraReposAnon.Jira" in r.stdout and (d / "schema_sample.json").exists(), r.stdout + r.stderr
print("DUMP READER TESTS PASSED")
