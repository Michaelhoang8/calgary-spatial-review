# Reproduction and recovery

Create the Python 3.13 virtual environment and install the pinned requirements as shown in the README. No API key, cloud account, GIS subscription or database server is required. The npm package is only used to vendor Leaflet; the committed UI runs without Node.

## Frozen snapshot

```text
python -m spatial_review.build --verify
python -m unittest discover -s tests -v
python scripts/verify_reference.py
python -m spatial_review.serve
```

`--verify` checks the exact committed artifact bytes. The independent verifier checks all source rows against the GeoPackage, 32 representative brute-force overlays, all contacts below reporting precision, and the citywide union. The reference still shares GEOS/PROJ with the implementation; hand-computed fixture tests cover point contacts, boundary lines, holes, tiny positive slivers and overlapping features.

## Rebuild or update

Stop the preview first. For a clean reproduction without replacing the reviewed outputs, use `python -m spatial_review.build --output runtime/rebuild` followed by `python scripts/verify_reference.py --reports runtime/rebuild`. GeoPackage timestamps/binary bytes may differ across platforms; compare semantic results, not whole rebuilt database hashes.

To deliberately refresh public data, run `python -m spatial_review.sources`, then rebuild and regenerate the PDF with `python -m spatial_review.build` and `python -m spatial_review.report`. Inspect the source manifest diff, exclusions and changed totals before capturing new evidence. The current browser regression contains assertions for the frozen cohort; update these only after independently explaining a source change. Old content-addressed raw responses are not automatically removed.

If retrieval fails, the previous source manifest remains the committed snapshot. If build publication is interrupted, verification fails; rebuild from the hash-checked source manifest. Do not edit hashes to silence a failure. The PDF must be regenerated after the analysis changes.

## Browser and PDF evidence

```text
python -m playwright install chromium
python scripts/capture_review.py --browser chromium --no-record
python -m spatial_review.report
pdftoppm -scale-to 1500 -png reports/map-review.pdf runtime/report/page
```

Inspect both PDF pages for clipped text, legends and labels. Browser evidence covers desktop and a 390 px viewport, selected-record persistence, actual download contents, layer toggles, search/filter/empty states, dialog keyboard dismissal, horizontal overflow and GET/HEAD allowlist enforcement. Run without `--no-record` to record; FFmpeg on PATH converts the actual Playwright video to MP4. The capture server uses port 8798 and shuts down in a `finally` block.

## Known limits

The snapshot is modest enough for in-memory geometry. The build makes a full global union and is not an out-of-core nationwide GIS engine. The source extent check is deliberately Calgary-specific. Current artifacts are static review outputs; there is no live map refresh, route finding, entrance identification, topology repair, accessibility assessment or ecological model. Commercial GIS tools have not been executed.
