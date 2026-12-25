"""Recompute the car theft results from the CSV without the JavaScript that made them."""

import csv
import json
import shutil
import subprocess
import unittest
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1] / "carthefts"
SAVED = json.loads((HERE / "results.json").read_text())
ZERO = datetime(2014, 1, 1)


def load():
    rows = list(csv.DictReader((HERE / "thefts.csv").open(encoding="utf-8")))
    when = lambda s: (datetime.fromisoformat(s) - ZERO).total_seconds() / 60
    start = np.array([when(r["last_seen"]) for r in rows])
    end = np.array([when(r["found_missing"] or r["last_seen"]) for r in rows])
    lon = np.array([float(r["lon"]) for r in rows])
    lat = np.array([float(r["lat"]) for r in rows])
    x = np.floor((lon + 74.26) * np.cos(np.radians(40.71)) * 111320 + 0.5)
    y = np.floor((lat - 40.49) * 110950 + 0.5)
    return start, end, x, y


START, END, X, Y = load()
MIDDLE = (START + END) / 2
SHORT = END - START <= 2880


class CarThefts(unittest.TestCase):
    def test_records(self):
        self.assertEqual(len(START), 35746)
        self.assertEqual(SAVED["thefts"], 35746)
        self.assertEqual(SAVED["timed"], int(SHORT.sum()))
        self.assertTrue((END >= START).all())

    def test_sharing_a_theft_across_its_gap(self):
        # Exact overlap of [start, end] with each hour of the clock, over the four days a two-day gap can touch.
        s, e = START[SHORT] % 1440, (END - START)[SHORT] + START[SHORT] % 1440
        hours = np.zeros(24)
        known = e == s
        for hour in range(24):
            for day in range(4):
                lo = day * 1440 + hour * 60
                overlap = np.clip(np.minimum(e, lo + 60) - np.maximum(s, lo), 0, None)
                hours[hour] += (overlap[~known] / (e - s)[~known]).sum()
            hours[hour] += (np.floor(s[known] / 60) == hour).sum()
        self.assertAlmostEqual(hours.sum(), SHORT.sum(), places=4)
        np.testing.assert_allclose(hours, SAVED["hours"]["spread"]["hours"], atol=0.06)
        middle = np.bincount((MIDDLE[SHORT] % 1440 // 60).astype(int), minlength=24)
        np.testing.assert_array_equal(middle, SAVED["hours"]["middle"]["hours"])
        self.assertGreater(middle[:5].sum() / middle.sum(), hours[:5].sum() / hours.sum() + 0.08)

    def test_pairs_of_nearby_thefts(self):
        x, y, day = X[SHORT], Y[SHORT], MIDDLE[SHORT] / 1440
        order = np.argsort(day)
        x, y, day = x[order], y[order], day[order]
        far, gaps = [0, 1, 100, 200, 400, 800], [0, 1, 2, 4, 7, 14, 28]
        seen = np.zeros((5, 6), int)
        for i in range(len(x)):
            j = np.searchsorted(day, day[i] + 28, side="left")
            d = np.hypot(x[i + 1 : j] - x[i], y[i + 1 : j] - y[i])
            near = d < 800
            a = np.searchsorted(far, d[near], side="right") - 1
            b = np.searchsorted(gaps, day[i + 1 : j][near] - day[i], side="right") - 1
            keep = b < 6
            np.add.at(seen, (a[keep], b[keep]), 1)
        np.testing.assert_allclose(seen, SAVED["repeats"]["seen"], atol=1)

    def test_picking_squares_uses_only_the_past(self):
        week = np.floor(MIDDLE / 10080).astype(int)
        square = (Y // 500 * 200 + X // 500).astype(int)
        busiest = lambda m: {k for k, _ in sorted(Counter(square[m].tolist()).items(), key=lambda r: (-r[1], r[0]))[:25]}
        for name, back in (("week", 1), ("month", 4), ("record", 999)):
            hits = []
            for w in range(157, 208):
                picks = busiest((week < w) & (week >= w - back))
                hits.append(sum(q in picks for q in square[week == w].tolist()))
            self.assertEqual(hits, SAVED["rules"][name]["weeks"], name)
        rules = SAVED["rules"]
        self.assertGreater(rules["record"]["hit"], 2 * rules["week"]["hit"])
        self.assertLess(rules["hindsight"]["hit"] / rules["hindsight"]["all"], 0.07)

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_page_is_current_and_shuffling_works(self):
        script = """
          import { readFileSync } from "node:fs";
          import { load, page, repeats, seeded } from "./build.mjs";
          import { knox } from "./near.js";
          const thefts = load(), saved = JSON.parse(readFileSync("results.json"));
          const same = page(thefts, saved) === readFileSync("index.html", "utf8");
          const again = repeats(thefts, 19).times, random = seeded(5);
          const dots = Array.from({ length: 4000 }, () => ({ x: random() * 9000, y: random() * 9000 }));
          const none = knox(dots, dots.map(() => random() * 365), 19, random).times;
          console.log(JSON.stringify({ same, again, none }));
        """
        out = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], cwd=HERE, capture_output=True, text=True, check=True).stdout)
        self.assertTrue(out["same"], "run node carthefts/build.mjs")
        self.assertAlmostEqual(out["again"][0][0], SAVED["repeats"]["times"][0][0], delta=1)
        np.testing.assert_allclose(out["again"][3:], SAVED["repeats"]["times"][3:], atol=0.08)
        # Thefts scattered at random must show no link between place and time.
        np.testing.assert_allclose(out["none"][3:], np.ones((2, 6)), atol=0.12)


if __name__ == "__main__":
    unittest.main()
