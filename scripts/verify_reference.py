"""Independent raw-source reconciliation; does not import the application pipeline."""
import argparse
from collections import Counter
from contextlib import closing
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3

import geopandas as gpd
import numpy as np
from pyproj import Transformer
import shapely

ROOT = Path(__file__).resolve().parents[1]

def verify_reference(reports):
    reports = Path(reports)
    manifest = json.loads((ROOT/'data/source-manifest.json').read_text())
    report = json.loads((reports/'analysis.json').read_text())
    transform = Transformer.from_crs(4326, 32611, always_xy=True)
    layers, controls = {}, {}
    raw_total = 0
    for name, spec in manifest['layers'].items():
        compressed = (ROOT/spec['file']).read_bytes()
        assert hashlib.sha256(compressed).hexdigest() == spec['compressed_sha256']
        raw = gzip.decompress(compressed)
        assert hashlib.sha256(raw).hexdigest() == spec['response_sha256']
        rows = json.loads(raw)
        assert len(rows) == spec['row_count']
        source_ids = [row['source_row_id'] for row in rows]
        assert len(source_ids) == len(set(source_ids))
        excluded = {row['source_row_id']: row for row in report['excluded'] if row['layer'] == name}
        frame = gpd.read_file(reports/'spatial-review.gpkg', layer=name).set_index('source_row_id')
        assert str(frame.crs) == 'EPSG:32611'
        assert not (set(frame.index) & set(excluded))
        assert set(source_ids) == set(frame.index) | set(excluded)
        raw_total += len(rows)
        reasons = Counter()
        for row in rows:
            identifier = row['source_row_id']
            digest = hashlib.sha256(json.dumps(row, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()
            geometry = shapely.geometry.shape(row[spec['geometry']])
            expected_invalid = not geometry.is_valid
            expected_inactive = row['life_cycle_status'] != 'ACTIVE'
            expected_closed = name == 'pathways' and row['operational'] != 'OPEN'
            if identifier in excluded:
                entry = excluded[identifier]
                assert entry['source_sha256'] == digest
                assert expected_invalid or expected_inactive or expected_closed
                reasons[entry['reason'].split(':', 1)[0]] += 1
            else:
                assert not (expected_invalid or expected_inactive or expected_closed)
                stored = frame.loc[identifier]
                assert stored['source_sha256'] == digest
                projected = shapely.transform(geometry, transform.transform, interleaved=False)
                assert stored.geometry.equals_exact(projected, 1e-7)
        assert len(frame) == report['quality'][name]['accepted_rows']
        controls[name] = {'source': len(rows), 'accepted': len(frame), 'excluded': len(excluded), 'reasons': dict(reasons)}
        layers[name] = frame

    # Brute-force every candidate for a deterministic sample, with no STRtree or
    # application measurement helper. This still shares GEOS/PROJ with the app.
    parks = layers['parks'].sort_index()
    lines = np.asarray(layers['pathways'].geometry)
    natural = np.asarray(layers['natural_areas'].geometry)
    metrics = {p['source_row_id']: p for p in report['parks']}
    tiny_indices = [index for index, identifier in enumerate(parks.index) if
                    metrics[identifier]['has_natural_overlap'] and metrics[identifier]['natural_m2']==0]
    sample = sorted(set(np.linspace(0, len(parks)-1, 32, dtype=int)) | set(tiny_indices))
    checked = []
    for index in sample:
        identifier = parks.index[index]
        area = parks.iloc[index].geometry
        clipped_lines = shapely.intersection(lines, area)
        clipped_natural = shapely.intersection(natural, area)
        result = metrics[identifier]
        assert abs(shapely.union_all(clipped_lines).length - result['pathway_m']) <= .00051
        assert abs(shapely.union_all(clipped_natural).area - result['natural_m2']) <= .00051
        assert int(np.count_nonzero(shapely.length(clipped_lines) > 1e-8)) == result['pathway_rows']
        assert result['has_pathway_overlap'] == bool(np.any(shapely.length(clipped_lines) > 1e-8))
        assert result['has_natural_overlap'] == bool(np.any(shapely.area(clipped_natural) > 1e-8))
        assert abs(area.area - result['area_m2']) <= .00051
        checked.append(identifier)
    independent_union = shapely.union_all(lines).intersection(shapely.union_all(np.asarray(parks.geometry))).length
    assert abs(independent_union-report['summary']['unique_pathway_length_inside_parks_m']) <= .00051
    assert sum(p['has_natural_overlap'] for p in metrics.values()) == report['summary']['parks_with_natural_area_overlap']
    assert sum(p['has_pathway_overlap'] for p in metrics.values()) == report['summary']['parks_with_mapped_pathways']
    with closing(sqlite3.connect(reports/'spatial-review.gpkg')) as connection:
        assert connection.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert not connection.execute('PRAGMA foreign_key_check').fetchall()
        relationships = connection.execute('SELECT COUNT(*) FROM park_pathway').fetchone()[0]
        assert relationships == sum(p['pathway_rows'] for p in metrics.values())
    result = {'status':'pass', 'method':'Raw JSON and GeoPackage full-row reconciliation; 32 evenly spaced park overlays plus all natural-area contacts below reporting precision, without spatial index or project helpers.',
              'shared_dependency_limit':'GEOS and PROJ remain shared dependencies; fixture tests supply manually derived boundary cases.',
              'source_rows':raw_total, 'controls':controls, 'sampled_parks':checked, 'subprecision_natural_contacts':len(tiny_indices),
              'all_accepted_geometries_match_projected_raw_sources':True, 'relationship_rows':relationships,
              'unique_inside_metres':independent_union}
    print(json.dumps(result, indent=2))
    return result

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--reports', type=Path, default=ROOT/'reports');parser.add_argument('--output', type=Path)
    args=parser.parse_args();result=verify_reference(args.reports)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('w', encoding='utf-8', newline='\n') as handle:json.dump(result,handle,indent=2);handle.write('\n')
