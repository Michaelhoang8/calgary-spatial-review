# Calgary Spatial Review

An auditable spatial analysis of **24,212 City of Calgary park, pathway and natural-area records**. Python validates the source geometry, measures overlaps in a projected coordinate system, and produces a relational GeoPackage, metric CSV, interactive map and cartographic report.

![Calgary parks and mapped pathways](docs/screenshots/city-overview.png)

**[Read the two-page map report](reports/map-review.pdf)** · **[Review the GeoPackage](reports/spatial-review.gpkg)** · **[Watch the automated walkthrough](docs/recordings/walkthrough.mp4)** · **[Interview guide](docs/INTERVIEW.md)**

## The analytical question

Which accepted active park polygons intersect mapped pathways and administrative natural areas? How much do invalid geometry, source status and overlapping park boundaries change the answer?

The retained snapshot was retrieved on **29 November 2026**. It contains real municipal geometry, not generated demonstration data. After explicit exclusions, the analysis retains 3,213 park polygons, 17,786 active/open pathway records and 610 natural-area records.

| Finding | Measured result |
|---|---:|
| Parks with positive mapped pathway overlap | 1,773 |
| Parks with positive natural-area contact | 646 |
| Unique mapped pathway length inside the park union | 843.733 km |
| Sum of individual parks' pathway lengths | 844.237 km |
| Difference caused by shared geometry and reporting rounding | 503.775 m |
| Invalid geometries excluded, without automatic repair | 13 |
| Other records excluded from the active cohort | 2,590 |

The union total prevents a pathway shared by overlapping park polygons from being counted twice. Three natural-area contacts are smaller than the 0.001 m² reporting precision; they remain explicitly flagged for review, leaving 643 with nonzero rounded area. Numerical contact does not establish meaningful ecological overlap. Overlap describes the source geometry; it does not establish entrances, accessibility, connected routes, ecological quality or legal status. A zero is not proof that real-world access is absent.

## Inspect the work

- **Map:** search by park, community or asset code; inspect exact source IDs and hashes; toggle layers; export the selected record; share a selection through its URL. No external tiles or runtime API calls are needed.
- **GeoPackage:** four full-resolution spatial layers, 14,258 park/pathway relationship rows, uniqueness constraints, foreign keys and a measurement-contract table. It can be opened in GIS software; this project was executed with Python/GeoPandas, not ArcGIS or FME.
- **Source QA:** all 24,212 rows reconcile to accepted or excluded records. Exclusions retain the original row ID, reason and canonical record hash. Source response bytes are compressed and hashed in the repository.
- **Measurement:** WGS84 / UTM zone 11N, spatial-index candidate search, clipped/dissolved geometry, separate per-park and citywide totals, and a geodesic comparison on 100 source lines.
- **Verification:** 13 focused geometry/publication tests, independent full-source/GeoPackage reconciliation, 35 brute-force overlay checks (32 representative parks plus all three tiny natural-area contacts), four GeoPackage round trips, and 25 browser checks including actual exported file content and denied server paths.

![Selected Bowness Park geometry and source lineage](docs/screenshots/bowness-detail.png)

## Run locally

Requires Python 3.13. The frozen data and rendered outputs are included, so reviewing them needs no municipal API access.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m spatial_review.build --verify
.venv/Scripts/python.exe -m spatial_review.serve
```

Open `http://127.0.0.1:8797/web/`. On Linux/macOS, use `.venv/bin/python` in place of `.venv/Scripts/python.exe`.

```powershell
# Rebuild from the committed, hash-checked source snapshot.
.venv/Scripts/python.exe -m spatial_review.build
.venv/Scripts/python.exe -m spatial_review.report
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe scripts/verify_reference.py

# Exercise the browser; Chromium installation is a one-time download.
.venv/Scripts/python.exe -m playwright install chromium
.venv/Scripts/python.exe scripts/capture_review.py --browser chromium --no-record
```

To retain a fresh recording, install FFmpeg on PATH, install Playwright's browser/FFmpeg runtime and omit `--no-record`. The committed evidence was captured in Microsoft Edge through Playwright. Recordings show actual automated interactions, not a manual development session.

Refreshing the municipal sources is an explicit separate command: `python -m spatial_review.sources`. Read the [runbook](docs/RUNBOOK.md) before refreshing; dates, source IDs, exclusions and measured totals can change.

## Job reference and documentation

This independent project draws on the spatial data, GIS database, cartography and Python/SQL responsibilities in [Onterris's Junior GIS Analyst posting](https://onterris.wd1.myworkdayjobs.com/ONT/job/CAN-Alberta-Calgary/Junior-GIS-Analyst_R9037), verified on 29 November 2026. Calgary is explicitly listed; the role asks for 1–3 years. It is not employer work or an affiliation. [Dated role record](docs/job-source.json).

[Sources and attribution](docs/DATA-SOURCES.md) · [Metric contracts](docs/METRICS.md) · [Architecture](docs/ARCHITECTURE.md) · [Runbook](docs/RUNBOOK.md) · [Evidence index](docs/EVIDENCE.md) · [Validation record](tests/final-validation.json)

Code is MIT-licensed. City data and derived data remain subject to the [City of Calgary Open Data Terms](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa). The City does not endorse this analysis. Leaflet's BSD licence is retained in `web/vendor/LEAFLET-LICENSE.txt`.
