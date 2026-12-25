# Calgary Spatial Review

Maps are full of small mistakes that add up. This project finds the ones that matter in Calgary’s path map, and says which to check first.

<p align="center"><img src="loose/film.webp" alt="A cork board with a map of Calgary’s paths. Pins mark where two pieces nearly touch. Red string ties five of them and the average connected length climbs" width="100%"></p>

**Download the repo and open [`loose/index.html`](loose/index.html) in a browser.** Nothing to install.

| Try this | What it does |
| --- | --- |
| **You have five bits of string** | The city’s 1,170 km of paths are in 3,718 pieces. Tie the five gaps that matter most. |
| **The right 100 beat the easiest 2,000** | Joining the longest pieces first gets further with 100 gaps than closing the 2,000 shortest ones. |
| **Where to look first** | A ranked list of every gap, with a map link for each. Mark what you find and download it as a spreadsheet, or load the first 100 into a map app on your phone. |

There’s more in here: [what 35,746 stolen cars can tell you](#where-did-i-park) and [how much path is in each park](#parks-and-paths).

<details>
<summary>How it works, and its limits</summary>

- [`loose/measure.py`](loose/measure.py) treats paths within 2 metres of each other as one piece, then finds the narrowest gap between every two pieces that come within 60 metres.
- The score is the length of the piece you’d land on if you were dropped somewhere on a path at random. It starts at 3.1 km. The order takes the gap that raises it most, then looks again. A cleverer search might do a little better.
- `python -m loose.measure` works it all out again, and `node loose/build.mjs` packs the page. The page redoes all 2,533 joins in JavaScript, and a test checks they match the Python ones.
- A gap on the map isn’t always a gap on the ground. It could be a street to cross, a bridge that’s on another list, or a path nobody drew. That’s why the result is a list to check and not a list to build.
</details>

## Where did I park?

<p align="center"><img src="docs/screenshots/car-thefts.webp" alt="Cars parked under each hour of the day move as the way of guessing the hour changes, then a map of New York shows picked squares and the thefts that landed in them" width="100%"></p>

When a car is stolen, the owner usually knows two things: when they last saw it and when they found it gone. This project uses those records from 2014 to 2017 to look for patterns in time and place.

**Download the repo and open [`carthefts/index.html`](carthefts/index.html) in a browser.** Nothing to install. Pick 25 squares on the map, play 2017, and see how many thefts land in them.

- **When?** Splitting the difference between the two times puts **39%** of thefts between midnight and 5 a.m. Sharing each theft across its whole gap makes it **30%**. Among the 11,737 thefts pinned down to within an hour, it's **27%**. The usual shortcut makes the night look worse than it is.
- **Again?** The same spot sees about **10 times** the usual number of thefts on the same day, and still 1.4 times as many two to four weeks later. A few hundred metres away, almost nothing changes.
- **Where next?** Watching last week's busiest squares caught **2.2%** of 2017's thefts. Watching the busiest since 2014 caught **5.1%**. Someone who already knew the whole year could have reached only **6.4%** by watching the same 25 squares throughout, so any map that claims to predict car theft deserves some doubt.

<details>
<summary>How it works, and what it can't tell you</summary>

- **Time of day** shares one theft across the hours in its gap, in proportion to the minutes in each. Analysts call this aoristic analysis. Gaps longer than two days are left out, which keeps 30,245 of the 35,746 thefts.
- **Repeats** counts pairs of thefts by distance and days apart, then shuffles the dates 199 times to see how many pairs luck would give (a Knox test).
- **Where next** picks squares 500 metres wide using only earlier weeks, and scores them on 51 weeks of 2017.
- `tests/test_carthefts.py` recomputes the hours, the pairs and the weekly picks in Python, without the JavaScript behind the page. It also checks that thefts scattered at random show no pattern.
- Rebuild with `node carthefts/build.mjs`.

Limits: these are reported thefts, so they show where thefts get reported. Locations are approximate, and "same spot" can mean the same block. Sharing a theft evenly across its gap is fair but still a guess. Thefts within an hour's gap may differ from the rest, so 27% is a comparison and not the true answer. Nothing here is about who took the cars.

Data: [Crime Open Database](https://osf.io/zyaqn/) by Matthew Ashby, from the sample in his [crimedata](https://github.com/mpjashby/crimedata) package (MIT), based on New York City open data. Fonts: Sofia Sans, SIL Open Font License.

</details>

## Parks and paths

<p align="center"><img src="docs/screenshots/parks.webp" alt="Bowness Park picked out in yellow on a map of parks and paths, with a note saying 3.63 km of path is inside" width="100%"></p>

How much path is inside each of Calgary’s 3,213 parks? Search for one, see it on the map and download its numbers. There’s also a [two-page report](reports/map-review.pdf), a [spreadsheet](reports/park-metrics.csv) and a [map file](reports/spatial-review.gpkg) that opens in GIS software.

- **1,773 parks** have a path inside.
- **Count each path once.** Add up every park and you get 844.24 km. Some parks overlap, so the real total is 843.73.
- **Nothing is quietly dropped.** 13 broken shapes and 2,590 records that aren’t active were left out, and every one is listed with the reason.

It needs Python 3.13.

```text
pip install -r requirements.txt
python -m spatial_review.serve
```

Then open http://127.0.0.1:8797/web/.

<details>
<summary>How it is checked, and its limits</summary>

- `python scripts/verify_reference.py` rereads the city’s files with separate code and compares every shape. It also measures 35 parks the slow way.
- `python -m spatial_review.build` rebuilds everything from the saved copies of the city’s files. Measuring is done on a flat grid in metres (UTM zone 11N), and 100 paths measured on the curved Earth differ by at most 0.02%.
- `python scripts/check_map.py` clicks through the map in a real browser.
- The exact rules are in [METRICS.md](spatial_review/METRICS.md).
- A path that crosses a park doesn’t mean there’s an entrance. A natural area is a label the city uses, not a grade for how healthy it is.
</details>

## Where the data comes from

Parks, paths and natural areas: City of Calgary, copied November 29, 2026, under its [Open Data Terms](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa). The city has nothing to do with this project. [`data/source-manifest.json`](data/source-manifest.json) lists the exact files.

Code is MIT. Fonts: Special Elite (Apache 2.0) and Zilla Slab (SIL Open Font License). The map uses [Leaflet](web/vendor/LEAFLET-LICENSE.txt).
