# Data folder

The data files are **not in Git**. Each member creates them locally:

```powershell
uv venv --python 3.12 .venv
uv pip install -r requirements.txt
.venv\Scripts\python.exe python\download_data.py
```

If the download stops, run the last command again. Finished files are skipped.

| Path in `data/raw/` | Source | One row is |
|---|---|---|
| `bus_ridership/<week start>.csv.gz` | S1 | Route and hour, fare types summed |
| `bus_speeds/2023-<month>.csv.gz` | S2 | Segment, month, day of week and hour |
| `express_capacity.csv.gz` | S3 | Route, direction, week, day type and hour |
| `subway_ridership/<week start>.csv.gz` | S4 | Station complex and hour, fare types summed |
| `subway_complexes.csv.gz` | S5 | Station complex |
| `traffic_counts.csv.gz` | S6 | Site, direction and 15 minutes, normally |
| `detail_week/` | S1, S4 | 8-14 May 2023 at full detail, used to check the sums |
| `manifest.json` | All | The exact query, row count, checksum and time for every file |

**Rules**

- Never edit anything in `data/raw/`. Cleaning scripts read from it and write to `data/processed/`.
- Files are the portal's own CSV responses, only compressed. Two duplicate coordinate columns in S2 were not requested.
- Portals can revise data. If your row counts differ from `documentation/phase2_exploration.md`, compare manifests first.
