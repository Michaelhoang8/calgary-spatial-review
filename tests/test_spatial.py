"""Geometry and publication failures that would change reported conclusions."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest

import geopandas as gpd
from shapely.geometry import LineString, Polygon, box, mapping

from spatial_review.analysis import CRS, clipped_union, measure, prepare_layer
from spatial_review.build import verify
from spatial_review.sources import atomic_json, load_snapshot

class GeometryTests(unittest.TestCase):
    def test_positive_slivers_survive_storage_and_count_before_rounding(self):
        parks = gpd.GeoDataFrame([{'source_row_id':'p', 'source_sha256':'a', 'geometry':box(0,0,10,10)}], crs=CRS)
        paths = gpd.GeoDataFrame([{'source_row_id':'l', 'geometry':LineString([(0,5),(0.0000004,5)])}], crs=CRS)
        natural = gpd.GeoDataFrame([{'source_row_id':'n', 'geometry':box(0,0,0.0002,0.0002)}], crs=CRS)
        rows, relations, _, summary = measure(parks, paths, natural)
        self.assertGreater(relations[0]['intersection_m'], 0)
        self.assertAlmostEqual(relations[0]['intersection_m'], 0.0000004)
        self.assertEqual(rows[0]['pathway_m'], 0)
        self.assertEqual(rows[0]['natural_m2'], 0)
        self.assertTrue(rows[0]['has_pathway_overlap'])
        self.assertTrue(rows[0]['has_natural_overlap'])
        self.assertEqual(summary['parks_with_mapped_pathways'], 1)
        self.assertEqual(summary['parks_with_natural_area_overlap'], 1)

    def test_overlapping_lines_are_not_added_twice(self):
        result, indices = clipped_union(box(0, 0, 10, 10), [LineString([(0, 5), (8, 5)]), LineString([(2, 5), (10, 5)])])
        self.assertAlmostEqual(result.length, 10)
        self.assertEqual(indices, [0, 1])

    def test_boundary_point_contact_has_zero_length(self):
        result, _ = clipped_union(box(0, 0, 10, 10), [LineString([(-2, -2), (0, 0)])])
        self.assertEqual(result.length, 0)

    def test_coincident_boundary_is_included(self):
        result, _ = clipped_union(box(0, 0, 10, 10), [LineString([(0, 0), (10, 0)])])
        self.assertEqual(result.length, 10)

    def test_polygon_hole_does_not_count(self):
        park = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)], [[(3, 3), (7, 3), (7, 7), (3, 7)]])
        result, _ = clipped_union(park, [LineString([(-1, 5), (11, 5)])])
        self.assertEqual(result.length, 6)

    def test_overlapping_natural_areas_are_dissolved(self):
        result, _ = clipped_union(box(0, 0, 10, 10), [box(-1, -1, 8, 11), box(2, -1, 11, 11)])
        self.assertEqual(result.area, 100)

    def test_overlapping_parks_have_separate_union_total(self):
        parks = gpd.GeoDataFrame([{'source_row_id':'p1', 'source_sha256':'a', 'geometry':box(0,0,10,10)},
                                 {'source_row_id':'p2', 'source_sha256':'b', 'geometry':box(5,0,15,10)}], crs=CRS)
        paths = gpd.GeoDataFrame([{'source_row_id':'l1', 'geometry':LineString([(0,5),(15,5)])}], crs=CRS)
        natural = gpd.GeoDataFrame([{'source_row_id':'n1', 'geometry':box(0,0,15,10)}], crs=CRS)
        rows, relations, _, summary = measure(parks, paths, natural)
        self.assertEqual(summary['sum_of_park_pathway_lengths_m'], 20)
        self.assertEqual(summary['unique_pathway_length_inside_parks_m'], 15)
        self.assertEqual(summary['sum_minus_union_m'], 5)
        self.assertEqual(len(relations), 2)
        self.assertEqual(rows[0]['natural_percent'], 100)
        with self.assertRaises(ValueError):
            measure(parks.to_crs(4326), paths, natural)

    def test_source_geometry_policy_and_reconciliation(self):
        good = {'source_row_id':'a', 'life_cycle_status':'ACTIVE', 'the_geom':mapping(box(-114.1,51,-114.09,51.01))}
        invalid = {'source_row_id':'b', 'life_cycle_status':'ACTIVE', 'the_geom':mapping(Polygon([(-114.1,51),(-114.09,51.01),(-114.1,51.01),(-114.09,51),(-114.1,51)]))}
        planned = {**good, 'source_row_id':'c', 'life_cycle_status':'PLANNED'}
        wrong = {**good, 'source_row_id':'d', 'the_geom':mapping(box(0,0,1,1))}
        empty = {**good, 'source_row_id':'e', 'the_geom':None}
        frame, rejected = prepare_layer('parks', [good, invalid, planned, wrong, empty], 'the_geom')
        self.assertEqual(len(frame), 1)
        self.assertEqual(len(rejected), 4)
        self.assertEqual(str(frame.crs), CRS)
        self.assertGreater(frame.geometry.iloc[0].area, 100_000)
        self.assertTrue(any(r['reason'].startswith('invalid_geometry') for r in rejected))
        self.assertTrue(any(r['reason']=='outside_active_cohort' for r in rejected))
        with self.assertRaises(ValueError):
            prepare_layer('parks', [good, good], 'the_geom')

    def test_path_cohort_requires_open_and_active(self):
        row = {'source_row_id':'a', 'life_cycle_status':'ACTIVE', 'operational':'OPEN',
               'the_geom':mapping(LineString([(-114.1,51),(-114.09,51.01)]))}
        frame, rejected = prepare_layer('pathways', [row, {**row, 'source_row_id':'b', 'operational':'CLOSED'}], 'the_geom')
        self.assertEqual(len(frame), 1)
        self.assertEqual(rejected[0]['reason'], 'pathway_not_reported_open')

class PublicationTests(unittest.TestCase):
    def test_source_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'data/raw').mkdir(parents=True)
            (root/'data/raw/a.json.gz').write_bytes(gzip.compress(b'[]'))
            atomic_json(root/'data/source-manifest.json', {'layers': {'parks': {'file':'data/raw/a.json.gz','compressed_sha256':'incorrect'}}})
            with self.assertRaisesRegex(ValueError, 'compressed source hash'):
                load_snapshot(root)

    def test_source_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            atomic_json(root/'data/source-manifest.json', {'layers': {'parks': {'file':'../outside'}}})
            with self.assertRaisesRegex(ValueError, 'leaves raw'):
                load_snapshot(root)

    def test_interrupted_artifact_publication_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'analysis.json').write_text('{}')
            atomic_json(root/'build-manifest.json', {'artifacts': {'analysis.json': {'sha256':'old'}}})
            with self.assertRaisesRegex(ValueError, 'interrupted publication'):
                verify(root)

    def test_invalid_json_does_not_replace_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'manifest.json'
            atomic_json(path, {'accepted':True})
            with self.assertRaises(ValueError):
                atomic_json(path, {'invalid':float('nan')})
            self.assertEqual(json.loads(path.read_text()), {'accepted':True})

if __name__ == '__main__':
    unittest.main()
