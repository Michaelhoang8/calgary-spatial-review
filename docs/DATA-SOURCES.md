# Sources and attribution

Contains information licensed under the **City of Calgary Open Data Terms**. The City of Calgary is the source of the municipal datasets and does not endorse this project. Original and derived data are provided subject to the City's terms, without a claim of completeness or positional accuracy.

| Layer | Official catalogue | Data API ID | Retrieved records |
|---|---|---|---:|
| Parks | [Parks](https://data.calgary.ca/d/g9tt-m7s3) | `g9tt-m7s3` | 3,351 |
| Pathways | [Calgary Pathways](https://data.calgary.ca/d/grtb-2v3j) | `qndb-27qm` | 20,210 |
| Natural areas | [Natural Areas](https://data.calgary.ca/d/icxc-6yk3) | `szzc-mugz` | 651 |

The pathway and natural-area catalogue IDs identify map views. Their underlying data API IDs were read from the official view metadata. Querying the map IDs as data would return an empty response. The exact query URL, selected fields, catalogue URL, publisher update timestamp, retrieval timestamp, row count, raw-byte SHA-256 and compressed-byte SHA-256 are retained in [source-manifest.json](../data/source-manifest.json).

Retrieved on 29 November 2026 from the public Socrata JSON API, not scraped from map images. Source geometries are WGS84 longitude/latitude. Each layer fits in one bounded response, ordered by publisher `:id`; metadata update timestamps and counts are checked before and after the request. These checks detect observable concurrent revisions but cannot establish a cross-layer transaction or catch every possible upstream change.

`data/raw/*.json.gz` contains the exact response bytes after decompression. The snapshot contains selected public spatial asset fields, not residential addresses. Publisher row IDs identify records within this snapshot; the application does not assume they remain stable business keys across refreshes. No source geometry is automatically repaired or manually changed.

Derived outputs add active/open cohort filtering, projection to EPSG:32611, spatial clipping and dissolved measurements. Display-only geometry is simplified by 2 metres and transformed back to WGS84. Analytical geometry in the GeoPackage remains at full source resolution.

[City of Calgary Open Data Terms](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa). Any downstream distribution should retain attribution and consult those terms. No emergency response, navigation, accessibility or legal decision should be inferred from this exploratory spatial inventory.

Leaflet 1.9.4 is vendored from the pinned npm package. Its [licence](../web/vendor/LEAFLET-LICENSE.txt) is retained; the [lockfile](../package-lock.json) records package integrity. No third-party basemap is used. GeoPandas/Shapely/PROJ and other Python dependencies are pinned in [requirements.txt](../requirements.txt).
