"""Produce a verified GeoPackage, review JSON and source reconciliation."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

import geopandas as gpd
import pandas as pd
import pyogrio

from .analysis import CRS, canonical_hash, geodesic_checks, measure, prepare_layer, quality_report
from .sources import ROOT, atomic_json, load_snapshot

def build(output=None):
    output = Path(output or ROOT / 'reports')
    output.mkdir(parents=True, exist_ok=True)
    manifest, sources = load_snapshot()
    layers, excluded = {}, []
    for name, rows in sources.items():
        frame, rejected = prepare_layer(name, rows, manifest['layers'][name]['geometry'])
        layers[name] = frame
        excluded.extend(rejected)
    metrics, relations, clips, summary = measure(layers['parks'], layers['pathways'], layers['natural_areas'])
    quality = quality_report(manifest, layers, excluded)
    geodesic = geodesic_checks(layers['pathways'])
    if geodesic['max_relative_difference'] > 0.002:
        raise AssertionError('Projection distortion exceeds declared sample bound')
    metrics_frame = pd.DataFrame(metrics)
    enriched = layers['parks'][['source_row_id', 'geometry']].merge(metrics_frame, on='source_row_id', validate='one_to_one')
    signature = canonical_hash({'source_hashes': {name: spec['response_sha256'] for name, spec in manifest['layers'].items()},
                                'contract': 2, 'crs': CRS, 'cohort': 'ACTIVE; pathways OPEN'})
    results = {'build_id': signature, 'summary': summary, 'quality': quality, 'geodesic_check': geodesic,
               'parks': metrics, 'excluded': excluded,
               'sources': {name: {key: spec[key] for key in ('dataset', 'catalogue_url', 'row_count', 'response_sha256', 'retrieved_at_utc', 'publisher_updated_at')}
                           for name, spec in manifest['layers'].items()},
               'limits': ['Mapped line intersection includes coincident boundaries; it does not establish entrances or a connected route.',
                          'Administrative natural-area overlap is not habitat quality, biodiversity or a legal designation.',
                          'Layer snapshots have different publication dates. Non-active and invalid geometries are excluded explicitly.',
                          'Per-park lengths overlap when park polygons overlap; the citywide total uses the union of parks and pathways.']}
    with tempfile.TemporaryDirectory(prefix='spatial-build-', dir=output) as staging:
        staging = Path(staging)
        database = staging / 'spatial-review.gpkg'
        for name, frame in {**layers, 'park_metrics': enriched}.items():
            frame.to_file(database, layer=name, driver='GPKG', engine='pyogrio')
        with closing(sqlite3.connect(database)) as connection:
            connection.execute('PRAGMA foreign_keys=ON')
            connection.execute('CREATE UNIQUE INDEX park_source_id ON parks(source_row_id)')
            connection.execute('CREATE UNIQUE INDEX pathway_source_id ON pathways(source_row_id)')
            connection.execute('CREATE TABLE park_pathway (park_id TEXT NOT NULL REFERENCES parks(source_row_id), pathway_id TEXT NOT NULL REFERENCES pathways(source_row_id), intersection_m REAL NOT NULL CHECK(intersection_m > 0), PRIMARY KEY(park_id,pathway_id))')
            connection.executemany('INSERT INTO park_pathway VALUES (:park_id,:pathway_id,:intersection_m)', relations)
            connection.execute('CREATE TABLE analysis_contract (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
            connection.executemany('INSERT INTO analysis_contract VALUES (?,?)', [('build_id', signature), ('measurement_crs', CRS), ('metric_contract', '2')])
            connection.commit()
            if connection.execute('PRAGMA integrity_check').fetchone()[0] != 'ok' or connection.execute('PRAGMA foreign_key_check').fetchall():
                raise AssertionError('GeoPackage integrity/relationship validation failed')
        for name, frame in {**layers, 'park_metrics': enriched}.items():
            loaded = gpd.read_file(database, layer=name, engine='pyogrio')
            if len(loaded) != len(frame) or str(loaded.crs) != CRS or not loaded.geometry.is_valid.all():
                raise AssertionError(f'{name}: GeoPackage round-trip mismatch')
            if not all(a.equals_exact(b, 1e-7) for a, b in zip(frame.geometry, loaded.geometry)):
                raise AssertionError(f'{name}: coordinates changed on GeoPackage round trip')
        metrics_frame.to_csv(staging / 'park-metrics.csv', index=False, lineterminator='\n')
        atomic_json(staging / 'analysis.json', results)
        # Display geometry is simplified in metres; analytical exports remain full precision.
        map_layers = {}
        for name, frame in [('parks', enriched), ('pathways', layers['pathways']), ('natural_areas', layers['natural_areas'])]:
            display = frame.copy()
            display.geometry = display.geometry.simplify(2.0, preserve_topology=True)
            display = display.to_crs('EPSG:4326')
            if name == 'pathways':
                display = display[['source_row_id', 'asset_type', 'geometry']]
            elif name == 'natural_areas':
                display = display[['source_row_id', 'asset_type', 'geometry']]
            map_layers[name] = json.loads(display.to_json(drop_id=True, na='null'))
        atomic_json(staging / 'map-data.json', {'build_id': signature, 'display_simplification_metres': 2, 'layers': map_layers}, indent=None)
        entries = {}
        for file in staging.iterdir():
            entries[file.name] = {'sha256': hashlib.sha256(file.read_bytes()).hexdigest(), 'bytes': file.stat().st_size}
        # Individual artifacts replace atomically; the manifest is the final commit
        # marker. Verification rejects interrupted multi-file publication.
        for file in staging.iterdir():
            os.replace(file, output / file.name)
        atomic_json(output / 'build-manifest.json', {'build_id': signature, 'artifacts': entries,
                    'roundtrip_layers_verified': 4, 'relation_rows': len(relations), 'display_simplification_metres': 2})
    print(json.dumps({'summary': summary, 'quality': quality, 'geodesic': geodesic, 'output': str(output)}, indent=2))
    return results

def verify(output):
    output = Path(output)
    manifest = json.loads((output / 'build-manifest.json').read_text(encoding='utf-8'))
    for name, spec in manifest['artifacts'].items():
        path = (output / name).resolve()
        if path.parent != output.resolve():
            raise ValueError('Artifact path leaves report directory')
        if hashlib.sha256(path.read_bytes()).hexdigest() != spec['sha256']:
            raise ValueError(f'{name}: artifact hash mismatch or interrupted publication')
    return manifest

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / 'reports')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        print(json.dumps(verify(args.output)))
    else:
        build(args.output)
