// Keeps track of which pieces are tied together, and how far you could go before running out of path.
export class Tangle {
  constructor(sizes) { this.sizes = [...sizes]; this.parent = sizes.map((_, i) => i); this.total = sizes.reduce((a, b) => a + b, 0); this.square = sizes.reduce((a, b) => a + b * b, 0); this.tied = []; }
  find(x) { while (this.parent[x] !== x) { this.parent[x] = this.parent[this.parent[x]]; x = this.parent[x]; } return x; }
  same(a, b) { return this.find(a) === this.find(b); }
  /** How much one tie would add to the average. */
  worth(a, b) { const x = this.find(a), y = this.find(b); return x === y ? 0 : (2 * this.sizes[x] * this.sizes[y]) / this.total; }
  tie(a, b, id) { const gain = this.worth(a, b), x = this.find(a), y = this.find(b); if (x !== y) { this.square += 2 * this.sizes[x] * this.sizes[y]; this.parent[y] = x; this.sizes[x] += this.sizes[y]; this.sizes[y] = 0; } this.tied.push(id); return gain; }
  length(x) { return this.sizes[this.find(x)]; }
  /** Drop a pin anywhere on a path: how long is the piece it lands on, on average? */
  get average() { return this.square / this.total; }
}

/** The best next tie, over and over. Ties go to the gap that comes first. */
export function best(sizes, gaps, choices, count) {
  const t = new Tangle(sizes), out = [];
  while (out.length < count) {
    let top = -1, value = 0; for (const i of choices) { const w = t.worth(gaps[i][0], gaps[i][1]); if (w > value + 1e-12) { value = w; top = i; } }
    if (top < 0) break; t.tie(gaps[top][0], gaps[top][1], top); out.push(top);
  }
  return { order: out, average: t.average };
}

/** How long both sides are when each gap's turn comes, in kilometres. */
export function lengths(sizes, gaps, order) {
  const t = new Tangle(sizes), round = (v) => Math.round(v * 1000) / 1000;
  return order.map((i) => { const [a, b] = gaps[i], out = [t.length(a), t.length(b)].map(round).sort((p, q) => q - p); t.tie(a, b, i); return out; });
}

const cell = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replaceAll('"', '""')}"` : v);
export const csv = (rows) => ['check first,gap in metres,one side in km,other side in km,latitude,longitude,what I found', ...rows.map((r) => r.map(cell).join(','))].join('\r\n');
export const gpx = (rows) => `<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Loose ends" xmlns="http://www.topografix.com/GPX/1/1">\n${rows.map((r) => `<wpt lat="${r[4]}" lon="${r[5]}"><name>${r[0]}. ${Math.round(r[1])} m gap</name></wpt>`).join('\n')}\n</gpx>\n`;
