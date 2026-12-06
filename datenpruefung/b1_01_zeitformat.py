"""B1-01: Zeitstempel der Änderungshistorie. s01_daten.first_value sortiert per DuckDB arg_min über den
Zeitstempel als TEXT. Das ist nur korrekt, wenn alle Einträge dieselbe Zeitzone und dasselbe Format haben.
Außerdem: Gibt es je Ticket und Feld mehrere Einträge mit identischem Zeitstempel (dann ist „erster“ unbestimmt)?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import umgebung  # noqa: E402,F401  (Pfade zum Spike-Repository, siehe README)
import os
from pathlib import Path

import duckdb

P = (Path(os.environ["SPIKE_DATA"]) / "parquet" / "changelog_items.parquet").as_posix()
F = "('summary','description','environment','issuetype','priority','Symptom Severity','Component')"

print("Zeitzonen-Suffix der Änderungseinträge:")
print(duckdb.sql(f"select right(created, 5) as suffix, count(*) as n from '{P}' group by 1 order by 2 desc").df().to_string(index=False))
print("\nLänge des Zeitstempels:")
print(duckdb.sql(f"select length(created) as laenge, count(*) as n from '{P}' group by 1 order by 2 desc").df().to_string(index=False))
print("\nTickets mit mehreren Einträgen desselben Felds zum selben Zeitpunkt:")
print(duckdb.sql(f"""select field, count(*) as tickets_feld_zeit, sum(c) as eintraege
                     from (select issue_key, field, created, count(*) c from '{P}' where field in {F} group by 1,2,3 having c > 1)
                     group by 1 order by 2 desc""").df().to_string(index=False))
print("\nDavon: Ist bei diesen Gleichständen der früheste from_string mehrdeutig (verschiedene Werte)?")
print(duckdb.sql(f"""with first_t as (select issue_key, field, min(created) t from '{P}' where field in {F} group by 1,2),
                     tied as (select c.issue_key, c.field, count(distinct coalesce(c.from_string,'∅')) v, count(*) n
                              from '{P}' c join first_t f using (issue_key, field) where c.created = f.t group by 1,2 having n > 1)
                     select field, count(*) as gleichstand_beim_ersten, sum(case when v > 1 then 1 else 0 end) as mehrdeutig
                     from tied group by 1 order by 2 desc""").df().to_string(index=False))
