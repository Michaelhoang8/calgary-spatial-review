// What hour was the car taken? The owner only knows two times: last seen, and found missing.
const HOUR = 60,
  DAY = 1440,
  wrap = (m) => ((m % DAY) + DAY) % DAY;

// Share one theft across the 24 hours of the clock in proportion to how much of the gap falls in each hour.
export function spread(start, end) {
  const out = new Array(24).fill(0);
  if (end <= start) {
    out[Math.floor(wrap(start) / HOUR)] = 1;
    return out;
  }
  for (let t = start; t < end; ) {
    const next = Math.min((Math.floor(t / HOUR) + 1) * HOUR, end);
    out[Math.floor(wrap(t) / HOUR)] += (next - t) / (end - start);
    t = next;
  }
  return out;
}
const one = (t) => {
  const out = new Array(24).fill(0);
  out[Math.floor(wrap(t) / HOUR)] = 1;
  return out;
};
export const METHODS = {
  seen: (t) => one(t.start),
  middle: (t) => one((t.start + t.end) / 2),
  spread: (t) => spread(t.start, t.end),
};

// Gaps longer than two days say nothing about the hour, so they are left out.
export const LONGEST = 2 * DAY;
export function clock(thefts, method) {
  const sum = new Array(24).fill(0);
  let used = 0;
  for (const t of thefts) {
    if (t.end - t.start > LONGEST) continue;
    used++;
    METHODS[method](t).forEach((v, h) => (sum[h] += v));
  }
  return { used, hours: sum };
}
export const between = (hours, from, to) => {
  let s = 0;
  for (let h = from; h !== to; h = (h + 1) % 24) s += hours[h];
  return s / hours.reduce((a, b) => a + b, 0);
};
