# Report

`index.html` is the page source of the online report (a Claude dashboard). `data/*.csv` are the aggregated
tables it reads, produced by `scripts/build_report_data.py` on the full data.

The page is written for the dashboard runtime (it uses its `dash` and `d3` objects), so it does not open as a plain
local HTML file. To refresh the report after a new run, regenerate `report_data/` with `build_report_data.py` and ask
Claude to update the dashboard with the new CSVs.
