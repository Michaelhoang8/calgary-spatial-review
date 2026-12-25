import json
import unittest

import numpy as np
from shapely import distance
from shapely.geometry import LineString

from loose import measure


class LooseEnds(unittest.TestCase):
    def test_touching_paths_are_one_piece(self):
        paths = np.array([LineString([(0, 0), (1000, 0)]), LineString([(1001, 0), (1500, 0)]), LineString([(1520, 0), (1600, 0)])])
        label, sizes = measure.pieces(paths)
        self.assertEqual(label.tolist(), [0, 0, 1])
        self.assertAlmostEqual(sizes[0], 1.499)
        ((x, y, metres, _),) = measure.gaps(paths, label)
        self.assertEqual((x, y, metres), (0, 1, 20))

    def test_committed_results_are_current(self):
        paths = measure.load()
        label, sizes = measure.pieces(paths)
        found = measure.gaps(paths, label)
        kept = json.loads((measure.HERE / "results.json").read_text())
        self.assertEqual((kept["pieces"], kept["gaps"]), (len(sizes), len(found)))
        links = [(x, y, d) for x, y, d, _ in found]
        average, order = measure.follow(sizes.tolist(), links, True)
        self.assertEqual(order, kept["order"])
        self.assertAlmostEqual(average[99], kept["smart"][99], 2)

    def test_gaps_really_are_the_narrowest(self):
        paths = measure.load()
        label, _ = measure.pieces(paths)
        for x, y, metres, _ in measure.gaps(paths, label)[::400]:
            one, other = paths[label == x], paths[label == y]
            self.assertAlmostEqual(min(distance(p, other).min() for p in one), metres, 6)


if __name__ == "__main__":
    unittest.main()
