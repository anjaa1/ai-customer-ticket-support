"""B1-02b: Ursache der Abweichung bei Beschreibung/Priorität an Einzelfällen prüfen.
Hypothese: DuckDB arg_min(from_string, created) und pandas groupby().first() überspringen NULL-Werte.
Ist die Beschreibung beim Anlegen leer (erster Historieneintrag hat from_string = NULL), nimmt die Pipeline
den from_string eines SPÄTEREN Eintrags, also einen nachträglich geschriebenen Text."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import os
from pathlib import Path

import duckdb

P = (Path(os.environ["SPIKE_DATA"]) / "parquet" / "changelog_items.parquet").as_posix()
for key, fld in [("SRCTREEWIN-9315", "description"), ("SRCTREEWIN-9089", "description"), ("MIG-391", "priority")]:
    print(f"\n=== {key} / {fld}")
    print(duckdb.sql(f"""select created, author, item_no, left(coalesce(from_string,'<NULL>'),60) von, left(coalesce(to_string,'<NULL>'),60) nach
                         from '{P}' where issue_key='{key}' and field='{fld}' order by created, item_no""").df().to_string(index=False))
    print("arg_min      :", duckdb.sql(f"select left(arg_min(from_string, created),60) from '{P}' where issue_key='{key}' and field='{fld}'").fetchone())
    print("arg_min_null :", duckdb.sql(f"select left(arg_min_null(from_string, created),60) from '{P}' where issue_key='{key}' and field='{fld}'").fetchone())
