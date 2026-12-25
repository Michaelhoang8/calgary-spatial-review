// Does one theft make another nearby more likely? Count pairs of thefts by how far apart they are in
// distance and days, then shuffle the dates and count again. Shuffling keeps every address and every
// date, and breaks only the link between them, so any extra pairs come from thefts prompting thefts.
export const FEET = [0, 1, 100, 200, 400, 800], // metres; the first band is the same spot on the map
  DAYS = [0, 1, 2, 4, 7, 14, 28];

export function pairsWithin(points, reach = 800) {
  const box = new Map(),
    key = (x, y) => x * 100003 + y,
    out = [];
  points.forEach((p, i) => {
    const bx = Math.floor(p.x / reach),
      by = Math.floor(p.y / reach);
    for (let a = bx - 1; a <= bx + 1; a++)
      for (let b = by - 1; b <= by + 1; b++)
        for (const j of box.get(key(a, b)) ?? []) {
          const d = Math.hypot(p.x - points[j].x, p.y - points[j].y);
          if (d < reach) out.push([i, j, FEET.findLastIndex((f) => d >= f)]);
        }
    const k = key(bx, by);
    box.has(k) ? box.get(k).push(i) : box.set(k, [i]);
  });
  return out;
}
export function tally(pairs, day) {
  const t = Array.from({ length: FEET.length - 1 }, () => new Array(DAYS.length - 1).fill(0));
  for (const [i, j, f] of pairs) {
    const gap = Math.abs(day[i] - day[j]);
    if (gap >= 28) continue;
    let d = 0;
    while (gap >= DAYS[d + 1]) d++;
    t[f][d]++;
  }
  return t;
}
export function knox(points, day, rounds, random) {
  const pairs = pairsWithin(points),
    seen = tally(pairs, day),
    sum = seen.map((r) => r.map(() => 0)),
    beat = seen.map((r) => r.map(() => 0)),
    mixed = [...day];
  for (let n = 0; n < rounds; n++) {
    for (let i = mixed.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [mixed[i], mixed[j]] = [mixed[j], mixed[i]];
    }
    tally(pairs, mixed).forEach((r, a) =>
      r.forEach((v, b) => {
        sum[a][b] += v;
        if (v >= seen[a][b]) beat[a][b]++;
      }),
    );
  }
  return {
    seen,
    times: seen.map((r, a) => r.map((v, b) => v / (sum[a][b] / rounds))),
    chance: beat.map((r) => r.map((v) => (v + 1) / (rounds + 1))),
  };
}
