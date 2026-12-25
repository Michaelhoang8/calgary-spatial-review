# Calgary Spatial Review

Two map projects. One asks what 35,746 stolen cars in New York City can tell you about the next one. The other measures how Calgary's parks, pathways and natural areas overlap.

## Where did I park?

<p align="center"><img src="docs/screenshots/car-thefts.webp" alt="Cars parked under each hour of the day move as the way of guessing the hour changes, then a map of New York shows picked squares and the thefts that landed in them" width="100%"></p>

When a car is stolen, the owner usually knows two things: when they last saw it and when they found it gone. This project uses those records from 2014 to 2017 to look for patterns in time and place.

**Download the repo and open [`carthefts/index.html`](carthefts/index.html) in a browser.** Nothing to install. Pick 25 squares on the map, play 2017, and see how many thefts land in them.

- **When?** Splitting the difference between the two times puts **39%** of thefts between midnight and 5 a.m. Sharing each theft across its whole gap makes it **30%**. Among the 11,737 thefts pinned down to within an hour, it's **27%**. The usual shortcut makes the night look worse than it is.
- **Again?** The same spot sees about **10 times** the usual number of thefts on the same day, and still 1.4 times as many two to four weeks later. A few hundred metres away, almost nothing changes.
- **Where next?** Watching last week's busiest squares caught **2.2%** of 2017's thefts. Watching the busiest since 2014 caught **5.1%**. Someone who already knew the whole year could have reached only **6.4%** by watching the same 25 squares throughout, so any map that claims to predict car theft deserves some doubt.

<details>
<summary>How it works, and what it can't tell you</summary>

- **Time of day** shares one theft across the hours in its gap, in proportion to the minutes in each. Analysts call this aoristic analysis. Gaps longer than two days are left out, which keeps 30,245 of the 35,746 thefts.
- **Repeats** counts pairs of thefts by distance and days apart, then shuffles the dates 199 times to see how many pairs luck would give (a Knox test).
- **Where next** picks squares 500 metres wide using only earlier weeks, and scores them on 51 weeks of 2017.
- `tests/test_carthefts.py` recomputes the hours, the pairs and the weekly picks in Python, without the JavaScript behind the page. It also checks that thefts scattered at random show no pattern.
- Rebuild with `node carthefts/build.mjs`.

Limits: these are reported thefts, so they show where thefts get reported. Locations are approximate, and "same spot" can mean the same block. Sharing a theft evenly across its gap is fair but still a guess. Thefts within an hour's gap may differ from the rest, so 27% is a comparison and not the true answer. Nothing here is about who took the cars.

Data: [Crime Open Database](https://osf.io/zyaqn/) by Matthew Ashby, from the sample in his [crimedata](https://github.com/mpjashby/crimedata) package (MIT), based on New York City open data. Fonts: Sofia Sans, SIL Open Font License.

</details>

## Calgary parks and pathways

An auditable spatial analysis of **24,212 City of Calgary park, pathway and natural-area records**. Python validates the source geometry, measures overlaps in a projected coordinate system, and produces a relational GeoPackage, metric CSV, interactive map and cartographic report.

![Calgary parks and mapped pathways](docs/screenshots/city-overview.png)

**[Read the two-page map report](reports/map-review.pdf)** · **[Review the GeoPackage](reports/spatial-review.gpkg)** · **[Watch the automated walkthrough](docs/recordings/walkthrough.mp4)**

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

## Documentation and licensing

[Sources and attribution](docs/DATA-SOURCES.md) · [Metric contracts](docs/METRICS.md) · [Architecture](docs/ARCHITECTURE.md) · [Runbook](docs/RUNBOOK.md) · [Evidence index](docs/EVIDENCE.md) · [Validation record](tests/final-validation.json)

Code is MIT-licensed. City data and derived data remain subject to the [City of Calgary Open Data Terms](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa). The City does not endorse this analysis. Leaflet's BSD licence is retained in `web/vendor/LEAFLET-LICENSE.txt`.
