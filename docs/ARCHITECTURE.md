# Architecture

```text
Official City JSON APIs
  -> immutable compressed response bytes + source manifest
  -> geometry/status validation + explicit exclusion ledger
  -> EPSG:32611 full-resolution layers
  -> indexed clip/dissolve measurements + citywide union
  -> GeoPackage / metric CSV / analysis JSON / display GeoJSON
  -> loopback Leaflet review + cartographic PDF
```

`spatial_review/sources.py` separates retrieval from processing. A source manifest is replaced only after every layer has reconciled. Existing content-addressed bytes are checked before reuse. Network retrieval has time and size bounds; ordinary rebuilds need no network.

`analysis.py` owns the metric contract. A canonical hash ties every accepted or excluded record to its source properties. It never repairs invalid geometry. The independent source verifier additionally compares every accepted GeoPackage geometry to the projected raw source.

`build.py` writes four spatial layers and a relationship table to a staged GeoPackage. Source IDs are unique. `park_pathway` has a composite primary key, positive-length check and foreign keys to parks/pathways. SQLite integrity and foreign-key checks run before publication. Every spatial layer is read back to verify count, CRS, validity and coordinates within `1e-7` metres.

Output files are individually replaced atomically. **This is not a multi-file transaction.** The build manifest is the final commit marker; `--verify` rehashes each listed artifact, and the preview server refuses to start after an interrupted or mixed publication. The browser also rejects mismatched analytical/display build IDs. The build ID binds source hashes and the declared metric contract; it is not a full code signature. Git identifies the implementation version.

The PDF is a separately rendered derivative of verified analysis. It is not included in the core build manifest; its final hash and page count are recorded in the delivery evidence. Regenerate it after a data rebuild. Server verification happens at startup; do not mutate reports while a preview is running.

The server binds only `127.0.0.1`. GET and HEAD share a narrow path allowlist. The application uses text nodes for source labels, has no write endpoint, stores no credentials and makes no external runtime requests. It is a local review tool, not an authenticated production service. Opening multiple snapshots or hosting publicly would require a different deployment/authorization design.

The map simplifies display geometry in projected metres while preserving the original analytical geometry. A neutral background avoids external tile dependencies and makes all visible geometry attributable to the retained source layers. The list shows the first 100 matching records by mapped length; search narrows it. Filters apply to the record list, while the map retains context layers.
