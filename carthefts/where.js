// Where to look next: choose squares using only the past, then count what the next week brought.
export const SIDE = 500, // metres
  WIDE = 200,
  PICKS = 25,
  FIRST = 157; // week number of the first full week of 2017 (weeks count from 1 January 2014)

export const square = (p) => Math.floor(p.y / SIDE) * WIDE + Math.floor(p.x / SIDE);
export const count = (thefts, from, to) => {
  const m = new Map();
  for (const t of thefts) if (t.week >= from && t.week < to) m.set(t.square, (m.get(t.square) ?? 0) + 1);
  return m;
};
export const best = (m, n = PICKS) =>
  [...m]
    .sort((a, b) => b[1] - a[1] || a[0] - b[0])
    .slice(0, n)
    .map((r) => r[0]);

export const RULES = {
  week: (thefts, now) => best(count(thefts, now - 1, now)),
  month: (thefts, now) => best(count(thefts, now - 4, now)),
  record: (thefts, now) => best(count(thefts, 0, now)),
};
export function score(thefts, choose, from = FIRST, to = FIRST + 51) {
  const weeks = [];
  for (let w = from; w < to; w++) {
    const picks = new Set(choose(thefts, w));
    let hit = 0,
      all = 0;
    for (const t of thefts)
      if (t.week === w) {
        all++;
        if (picks.has(t.square)) hit++;
      }
    weeks.push({ hit, all });
  }
  return { hit: weeks.reduce((s, w) => s + w.hit, 0), all: weeks.reduce((s, w) => s + w.all, 0), weeks };
}
