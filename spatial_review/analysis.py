"""Explicit geometry contracts and indexed, union-safe spatial measurements."""
from collections import Counter
import hashlib
import json
import math

import geopandas as gpd
import pandas as pd
from pyproj import Geod, Transformer
from shapely import STRtree, get_coordinates, union_all, transform
from shapely.geometry import GeometryCollection, shape
from shapely.validation import explain_validity

CRS = 'EPSG:32611'  # Local metre projection; sample distortion is checked explicitly.
PROJECT = Transformer.from_crs('EPSG:4326', CRS, always_xy=True)
TO_WGS84 = Transformer.from_crs(CRS, 'EPSG:4326', always_xy=True)
GEOD = Geod(ellps='WGS84')

def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()

def label(value, fallback='Not supplied'):
    return fallback if value is None or pd.isna(value) or not str(value).strip() else str(value)

def prepare_layer(name, rows, geometry_field):
    """Never repair or discard a geometry silently; retained rows reconcile exactly."""
    accepted, excluded = [], []
    expected = {'LineString', 'MultiLineString'} if name == 'pathways' else {'Polygon', 'MultiPolygon'}
    seen = set()
    for source in rows:
        row_id = source.get('source_row_id')
        if not row_id or row_id in seen:
            raise ValueError(f'{name}: missing or duplicate source row ID')
        seen.add(row_id)
        reason = None
        geometry = None
        try:
            geometry = shape(source.get(geometry_field))
            if geometry.is_empty:
                reason = 'empty_geometry'
            elif geometry.geom_type not in expected:
                reason = 'unexpected_geometry_type'
            elif not all(math.isfinite(float(n)) for pair in get_coordinates(geometry) for n in pair):
                reason = 'nonfinite_coordinate'
            elif geometry.has_z:
                reason = 'unexpected_z_dimension'
            elif not (-115 < geometry.bounds[0] <= geometry.bounds[2] < -113 and 50 < geometry.bounds[1] <= geometry.bounds[3] < 52):
                reason = 'outside_review_extent'
            elif not geometry.is_valid:
                reason = 'invalid_geometry: ' + explain_validity(geometry)
        except (ValueError, TypeError, AttributeError):
            reason = 'unreadable_geometry'
        if reason is None and source.get('life_cycle_status') != 'ACTIVE':
            reason = 'outside_active_cohort'
        if reason is None and name == 'pathways' and source.get('operational') != 'OPEN':
            reason = 'pathway_not_reported_open'
        fingerprint = canonical_hash(source)
        if reason:
            excluded.append({'layer': name, 'source_row_id': row_id, 'reason': reason, 'source_sha256': fingerprint})
            continue
        properties = {key: value for key, value in source.items() if key != geometry_field}
        properties['source_sha256'] = fingerprint
        projected = transform(geometry, PROJECT.transform, interleaved=False)
        if not projected.is_valid or projected.is_empty:
            raise ValueError(f'{name}/{row_id}: projection produced invalid geometry')
        accepted.append({**properties, 'geometry': projected})
    if not accepted:
        raise ValueError(f'{name}: no accepted geometry')
    frame = gpd.GeoDataFrame(accepted, geometry='geometry', crs=CRS).sort_values('source_row_id').reset_index(drop=True)
    return frame, excluded

def clipped_union(area, geometries, tree=None):
    """Clip candidate features then dissolve overlaps before measuring."""
    if not geometries:
        return GeometryCollection(), []
    tree = tree or STRtree(geometries)
    candidates = sorted(int(i) for i in tree.query(area, predicate='intersects'))
    clipped = [geometries[i].intersection(area) for i in candidates]
    return union_all(clipped), candidates

def measure(parks, pathways, natural_areas):
    if any(str(frame.crs) != CRS for frame in (parks, pathways, natural_areas)):
        raise ValueError('Measurement requires the declared projected metre CRS')
    lines, natural = list(pathways.geometry), list(natural_areas.geometry)
    line_tree, natural_tree = STRtree(lines), STRtree(natural)
    metrics, relations, clipped_lines = [], [], []
    for _, park in parks.iterrows():
        area = park.geometry
        covered, line_indices = clipped_union(area, lines, line_tree)
        natural_cover, natural_indices = clipped_union(area, natural, natural_tree)
        length = covered.length
        natural_m2 = natural_cover.area
        if natural_m2 > area.area + 0.01:
            raise AssertionError('Dissolved natural-area overlap exceeds park area')
        # Separate positive-length intersection from mere boundary point contact.
        intersecting_rows = 0
        for index in line_indices:
            part = lines[index].intersection(area)
            if part.length > 1e-8:
                intersecting_rows += 1
                relations.append({'park_id': park.source_row_id, 'pathway_id': pathways.iloc[index].source_row_id,
                                  'intersection_m': part.length})
        mapped = area.boundary.intersection(covered).length
        natural_rows = sum(natural[i].intersection(area).area > 1e-8 for i in natural_indices)
        metric = {'source_row_id': park.source_row_id,
            'name': label(park.get('official_park_name'), label(park.get('site_name'), label(park.get('asset_cd'), park.source_row_id))),
            'asset_cd': label(park.get('asset_cd'), ''), 'community': label(park.get('community_name')),
            'typology': label(park.get('city_park_typology')),
            'area_m2': round(area.area, 3), 'pathway_m': round(length, 3),
            'pathway_rows': intersecting_rows, 'natural_m2': round(natural_m2, 3),
            'has_pathway_overlap': intersecting_rows > 0, 'has_natural_overlap': natural_rows > 0,
            'natural_percent': round(100 * natural_m2 / area.area, 3),
            'boundary_pathway_m': round(mapped, 3),
            'natural_feature_rows': natural_rows,
            'source_sha256': park.source_sha256}
        metrics.append(metric)
        if length > 1e-8:
            clipped_lines.append({'park_id': park.source_row_id, 'geometry': covered})
    park_union = union_all(list(parks.geometry))
    all_paths = union_all(lines)
    unique_inside = all_paths.intersection(park_union).length
    summed = sum(row['pathway_m'] for row in metrics)
    summary = {
        'active_parks': len(parks), 'active_open_pathway_rows': len(pathways), 'active_natural_area_rows': len(natural_areas),
        'parks_with_mapped_pathways': sum(row['has_pathway_overlap'] for row in metrics),
        'parks_with_natural_area_overlap': sum(row['has_natural_overlap'] for row in metrics),
        'unique_pathway_length_inside_parks_m': round(unique_inside, 3),
        'sum_of_park_pathway_lengths_m': round(summed, 3),
        'sum_minus_union_m': round(summed - unique_inside, 3),
        'unique_active_pathway_length_m': round(all_paths.length, 3),
        'sum_of_source_pathway_lengths_m': round(sum(line.length for line in lines), 3),
        'sum_park_area_m2': round(sum(p.area for p in parks.geometry), 3),
        'union_park_area_m2': round(park_union.area, 3),
        'measurement_crs': CRS,
    }
    return metrics, relations, clipped_lines, summary

def geodesic_checks(frame, limit=100):
    """Independent ellipsoidal-length comparison for evenly spaced source rows."""
    step = max(1, len(frame) // limit)
    sampled = frame.iloc[::step].head(limit)
    errors = []
    for geometry in sampled.geometry:
        geographic = transform(geometry, TO_WGS84.transform, interleaved=False)
        reference = GEOD.geometry_length(geographic)
        if reference > 0:
            errors.append(abs(geometry.length - reference) / reference)
    return {'method': 'WGS84 ellipsoid geodesic length versus UTM planar length', 'sample_rows': len(errors),
            'max_relative_difference': max(errors), 'mean_relative_difference': sum(errors) / len(errors)}

def quality_report(manifest, accepted, exclusions):
    result = {}
    for name, frame in accepted.items():
        reasons = Counter(row['reason'] for row in exclusions if row['layer'] == name)
        total = manifest['layers'][name]['row_count']
        if len(frame) + sum(reasons.values()) != total:
            raise AssertionError('Source/accepted/excluded control total mismatch')
        result[name] = {'source_rows': total, 'accepted_rows': len(frame), 'excluded_rows': sum(reasons.values()),
                        'reasons': dict(sorted(reasons.items()))}
    return result
