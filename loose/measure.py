"""Finds where Calgary's mapped pathways stop short of each other, and what each join would be worth.

python -m loose.measure
"""

import glob
import gzip
import heapq
import json
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
from shapely import STRtree, length, shortest_line
from shapely.geometry import shape

HERE = Path(__file__).parent
TOUCHING = 2  # metres: ends this close are drawn as one piece
REACH = 60  # metres: the longest gap worth looking at


def load():
    raw = glob.glob(str(HERE.parent / "data/raw/pathways-*.json.gz"))[0]
    rows = [r for r in json.loads(gzip.open(raw).read()) if r["life_cycle_status"] == "ACTIVE"]
    return gpd.GeoSeries([shape(r["the_geom"]) for r in rows], crs=4326).to_crs(32611).values


def pieces(paths):
    """Which piece every path belongs to, longest piece first, and how long each piece is in kilometres."""
    a, b = STRtree(paths).query(paths, predicate="dwithin", distance=TOUCHING)
    graph = nx.Graph()
    graph.add_nodes_from(range(len(paths)))
    graph.add_edges_from(zip(a.tolist(), b.tolist()))
    metres = length(paths)
    groups = sorted((sorted(c) for c in nx.connected_components(graph)), key=lambda c: (-metres[c].sum(), c[0]))
    label = np.zeros(len(paths), int)
    for k, group in enumerate(groups):
        label[group] = k
    return label, np.bincount(label, metres) / 1000


def gaps(paths, label):
    """The narrowest gap between each two pieces that come within reach of each other."""
    a, b = STRtree(paths).query(paths, predicate="dwithin", distance=REACH)
    keep = label[a] < label[b]
    a, b = a[keep], b[keep]
    lines = shortest_line(paths[a], paths[b])
    best = {}
    for x, y, d, line in zip(label[a].tolist(), label[b].tolist(), length(lines).tolist(), lines):
        if (x, y) not in best or d < best[x, y][0]:
            best[x, y] = (d, line)
    return [(x, y, d, line) for (x, y), (d, line) in sorted(best.items())]


def follow(sizes, links, smart):
    """Joins gaps one at a time and gives the average length of the piece you'd be standing on after each."""
    parent, size, total = list(range(len(sizes))), list(sizes), sum(sizes)
    square, out, order = sum(s * s for s in sizes), [], []

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(x, y, i):
        nonlocal square
        square += 2 * size[x] * size[y]
        parent[y] = x
        size[x] += size[y]
        out.append(square / total)
        order.append(i)

    if not smart:
        for i in sorted(range(len(links)), key=lambda i: (links[i][2], i)):
            x, y = find(links[i][0]), find(links[i][1])
            if x != y:
                join(x, y, i)
        return out, order
    touching = [set() for _ in sizes]
    for i, (x, y, *_) in enumerate(links):
        touching[x].add(i)
        touching[y].add(i)
    heap = [(-size[x] * size[y], i) for i, (x, y, *_) in enumerate(links)]
    heapq.heapify(heap)
    while heap:
        value, i = heapq.heappop(heap)
        x, y = find(links[i][0]), find(links[i][1])
        if x == y:
            continue
        if -size[x] * size[y] < value:
            continue  # it's worth more now, and a newer entry says so
        join(x, y, i)
        touching[x] |= touching[y]
        touching[x] = {j for j in touching[x] if find(links[j][0]) != find(links[j][1])}
        for j in touching[x]:
            heapq.heappush(heap, (-size[find(links[j][0])] * size[find(links[j][1])], j))
    return out, order


def main():
    paths = load()
    label, sizes = pieces(paths)
    found = gaps(paths, label)
    links = [(x, y, d) for x, y, d, _ in found]
    centre = gpd.GeoSeries([line.centroid for *_, line in found], crs=32611).to_crs(4326)
    smart, order = follow(sizes.tolist(), links, True)
    short, _ = follow(sizes.tolist(), links, False)
    start = float((sizes**2).sum() / sizes.sum())

    # The map is kept to the nearest 4 metres so the page stays small.
    west, south = (min(p.bounds[k] for p in paths) for k in (0, 1))
    grid = lambda x, y: [round((x - west) / 4), round((y - south) / 4)]  # noqa: E731
    drawing = {}
    for path, k in zip(paths, label.tolist()):
        for part in getattr(path, "geoms", [path]):
            points = [grid(*c) for c in part.simplify(6).coords]
            flat = points[0] + [v for p, q in zip(points, points[1:]) for v in (q[0] - p[0], q[1] - p[1])]
            if len(flat) > 2 and any(flat[2:]):
                drawing.setdefault(k, []).append(flat)
    top = {
        "km": round(float(sizes.sum()), 1),
        "pieces": len(sizes),
        "longest": round(float(sizes[0]), 1),
        "gaps": len(links),
        "start": round(start, 2),
        "smart": [round(v, 3) for v in smart],
        "short": [round(v, 3) for v in short],
        "order": order,
    }
    (HERE / "results.json").write_text(json.dumps(top) + "\n", encoding="utf-8", newline="\n")
    ends = [[*grid(*line.coords[0]), *grid(*line.coords[-1])] for *_, line in found]
    data = {
        "sizes": [round(float(s), 3) for s in sizes],
        "gaps": [[x, y, round(d, 1), *e, round(c.y, 5), round(c.x, 5)] for (x, y, d), e, c in zip(links, ends, centre)],
        "lines": [drawing.get(k, []) for k in range(len(sizes))],
    }
    (HERE / "map.json").write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print({k: v for k, v in top.items() if not isinstance(v, list)}, [round(smart[k - 1], 1) for k in (5, 10, 100, 1000)], [round(short[k - 1], 1) for k in (5, 100, 1000, 2000)])


if __name__ == "__main__":
    main()
