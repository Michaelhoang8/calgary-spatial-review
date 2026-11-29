# Explaining the project

Use these notes after running the project and tracing the relevant functions yourself. They describe the repository's behavior, not employment experience or unaided authorship.

## A conversational introduction

“This is a spatial analysis of Calgary's public park and pathway data. I wanted to answer which park polygons actually overlap the mapped paths, while making the numbers auditable. The pipeline keeps the original API responses, checks the geometry and status fields, projects everything into metres, and exports a GeoPackage plus a map and report. One useful finding was that summing each park's path length overcounts the citywide total because park polygons overlap.”

## Where did the data come from?

Three official City of Calgary open-data JSON endpoints: parks, pathways and natural areas. The exact URLs and source hashes are in `data/source-manifest.json`. These are real published records, not generated fixtures or a manually drawn map. Two catalogue pages were map views; their metadata pointed to separate underlying data IDs.

## What was technically difficult?

The geometry and denominator matter more than drawing a coloured map. Measuring longitude/latitude directly would produce meaningless degree-based lengths. Adding every intersecting feature would count overlapping lines repeatedly. Adding per-park values also repeats shared linework when park polygons overlap. The implementation projects into WGS84/UTM 11N, clips and dissolves, and retains a separate global union total.

## How did you handle bad records?

Thirteen invalid geometries were excluded without automatic repair. Another 2,590 were outside the active cohort. Every exclusion retains a reason and source fingerprint, and accepted plus excluded rows reconcile to all 24,212 source rows. That makes the decision reviewable instead of hiding it in a drop-null operation.

## How do you know the result is correct?

Small tests have manually calculable answers for holes, point touches, coincident boundaries, tiny positive slivers and overlapping polygons/lines. The independent script checks the exact source bytes, every accepted projected geometry, all source IDs and relationship totals. It brute-forces 32 representative park overlays plus all three natural-area contacts below reporting precision, and reproduces the citywide union. A separate ellipsoidal comparison checks projection consistency across 100 source lines. These checks do not prove the municipality's original survey accuracy.

## What can a reviewer inspect?

The 3,213 park records, full-resolution geometry and 14,258 park/pathway relationships are in an actual GeoPackage. The map can select Bowness Park, show the source ID/hash and download the selected analytical record. The PDF is a concise two-page review. Screenshots and the recording show actual automated browser interactions.

## What would you improve for a team deployment?

Introduce an immutable snapshot/version catalogue, separately published build directories and a pointer swap, scheduled source checks, analytical diff review and a documented sign-off for geometry repair. For larger regions, benchmark partitioned overlays and a spatial database. Confirm the intended business question and source positional accuracy before treating small boundary overlaps as meaningful.

## Claims to keep precise

The project demonstrates Python, spatial SQL/GeoPackage structure, geometry validation, cartography and testing. It does not demonstrate ArcGIS/FME/AutoCAD execution, commercial project delivery, field surveying, pedestrian connectivity or legal/environmental compliance. It is an independent portfolio project based on a public job description. Be transparent about development assistance and explain the decisions you actually understand.
