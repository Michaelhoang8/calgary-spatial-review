# Measurement contract

The analytical grain is **one accepted source park polygon record**, not one named destination. A named park can comprise several records. Names are display labels; joins use the source row ID.

1. Parse geometry, reject empty, non-finite, unexpected types, Z coordinates, grossly out-of-Calgary bounds or invalid geometry. Missing/repeated source IDs fail the build. Projection errors fail rather than silently remove records.
2. Retain `life_cycle_status == ACTIVE`. Pathways must additionally have `operational == OPEN`. These are publisher statuses, not a current field inspection. Validation runs before cohort filtering; the first exclusion reason is retained.
3. Project with longitude/latitude axis order into **EPSG:32611, WGS84 / UTM zone 11N**, and measure in metres. Do not measure length/area in degrees or Web Mercator display units.
4. Query candidate intersections with an STRtree. Clip each candidate to the park, dissolve overlapping pieces, then measure. Natural-area overlaps are dissolved before measuring area.

| Field | Contract |
|---|---|
| `area_m2` | Full-resolution projected area of the accepted park record |
| `pathway_m` | Length of the union of pathway pieces intersecting that park |
| `pathway_rows` | Source pathway records whose intersection is longer than `1e-8` metres; not a route count |
| `natural_m2` | Union area of accepted administrative natural polygons intersecting the park |
| `natural_percent` | `100 * natural_m2 / area_m2`; not a biodiversity score |
| `boundary_pathway_m` | Length coincident with the park's boundary; included in `pathway_m` |
| `natural_feature_rows` | Source natural polygons with positive intersection area above `1e-8` square metres |
| `unique_pathway_length_inside_parks_m` | Length of `union(pathways) intersect union(parks)` |

Coincident boundary linework counts; a point-only touch has zero length. Polygon holes exclude their interior from the clipped result. Disconnected pieces are measured without claiming route continuity. Overlapping parks retain their own values; only the citywide union total is appropriate for a non-duplicated citywide statement.

Per-park measurements are rounded to three decimal places for stable reporting. Relationship lengths retain their positive floating-point value: rounding a tiny admitted intersection to zero would violate its database constraint. Explicit `has_pathway_overlap` and `has_natural_overlap` flags use positive source intersections above the declared `1e-8` numerical thresholds before reporting rounding. Counts and list filters use those flags. These thresholds distinguish numerical contacts; they do not assert nanometre survey accuracy. `sum_minus_union_m` subtracts the unrounded citywide union from the sum of rounded per-park lengths, then rounds to three decimals. Its sub-metre rounding component is explicit. Browser presentation rounds further for readability; exported metrics keep the reporting precision.

The 29 November snapshot yields 843,733.261 metres inside the park union. The per-park sum is 844,237.036 metres. Independent verification reproduces the union as 843,733.2611958383 metres before rounding.

The ellipsoidal check compares 100 evenly spaced accepted pathway source rows with WGS84 geodesic length. Maximum relative difference is 0.0180716%; the declared build bound is 0.2%. This checks projection/measurement consistency, not source survey accuracy. The separate brute-force reference shares GEOS/PROJ dependencies but does not import the pipeline or use its spatial index.

No snapping or tolerance-based geometry repair is performed. Layer publication dates differ. Small overlaps near boundaries, source digitizing errors and administrative park definitions remain interpretation limits.
