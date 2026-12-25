// Measure everything once, save the results, and pack the page: node carthefts/build.mjs
import { readFileSync, writeFileSync } from "node:fs";
import { parse, middle, DAY, WEEK } from "./read.js";
import { clock, between, LONGEST } from "./when.js";
import { knox } from "./near.js";
import { RULES, FIRST, best, count, score, square } from "./where.js";

const here = (p) => new URL(p, import.meta.url),
  read = (p) => readFileSync(here(p), "utf8"),
  to = (x, n) => +x.toFixed(n);

export function seeded(s) {
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export function load() {
  const thefts = parse(read("thefts.csv"));
  for (const t of thefts) {
    t.week = Math.floor(middle(t) / WEEK);
    t.square = square(t);
  }
  return thefts;
}
export function repeats(thefts, rounds) {
  const p = thefts.filter((t) => t.end - t.start <= LONGEST);
  return knox(
    p,
    p.map((t) => middle(t) / DAY),
    rounds,
    seeded(2017),
  );
}
export function measure(thefts, rounds = 199) {
  const hours = {};
  for (const m of ["seen", "middle", "spread"]) {
    const c = clock(thefts, m);
    hours[m] = { hours: c.hours.map((v) => to(v, 1)), small: to(between(c.hours, 0, 5), 4), evening: to(between(c.hours, 18, 0), 4) };
  }
  const sure = thefts.filter((t) => t.end - t.start <= 60),
    s = clock(sure, "spread").hours,
    k = repeats(thefts, rounds),
    busiest = best(count(thefts, 0, FIRST)),
    rules = Object.fromEntries(
      Object.entries({ ...RULES, fixed: () => busiest, hindsight: () => best(count(thefts, FIRST, FIRST + 51)) }).map(([name, f]) => {
        const r = score(thefts, f);
        return [name, { hit: r.hit, all: r.all, weeks: r.weeks.map((w) => w.hit) }];
      }),
    ),
    spots = new Map();
  for (const t of thefts) spots.set(`${t.x},${t.y}`, (spots.get(`${t.x},${t.y}`) ?? 0) + 1);
  return {
    thefts: thefts.length,
    timed: thefts.filter((t) => t.end - t.start <= LONGEST).length,
    hours,
    sure: { thefts: sure.length, small: to(between(s, 0, 5), 4), evening: to(between(s, 18, 0), 4) },
    repeats: { rounds, seen: k.seen, times: k.times.map((r) => r.map((v) => to(v, 2))), chance: k.chance.map((r) => r.map((v) => to(v, 3))) },
    squares: new Set(thefts.map((t) => t.square)).size,
    busiest,
    rules,
    spot: Math.max(...spots.values()),
  };
}
export function page(thefts, results) {
  const sorted = [...thefts].sort((a, b) => a.week - b.week || a.x - b.x || a.y - b.y),
    xy = Buffer.alloc(sorted.length * 4),
    wk = Buffer.from(sorted.map((t) => t.week));
  sorted.forEach((t, i) => (xy.writeUInt16LE(t.x, i * 4), xy.writeUInt16LE(t.y, i * 4 + 2)));
  const code = [read("when.js"), read("where.js"), read("page/page.js")]
      .join("\n")
      .replace(/^import .*\n/gm, "")
      .replace(/^export /gm, ""),
    font = (f) => readFileSync(here(`page/${f}.woff2`)).toString("base64");
  return read("page/source.html")
    .replace("@@DISPLAY@@", () => font("display"))
    .replace("@@TEXT@@", () => font("text"))
    .replace("@@DATA@@", () => JSON.stringify({ ...results, xy: xy.toString("base64"), wk: wk.toString("base64") }))
    .replace("@@CODE@@", () => code);
}
if (process.argv[1]?.endsWith("build.mjs")) {
  const thefts = load(),
    results = process.argv.includes("--page") ? JSON.parse(read("results.json")) : measure(thefts);
  writeFileSync(here("results.json"), JSON.stringify(results) + "\n");
  writeFileSync(here("index.html"), page(thefts, results));
  console.log(results.hours.middle.small, results.hours.spread.small, results.sure, results.repeats.times, results.repeats.chance, Object.entries(results.rules).map(([k, r]) => [k, r.hit, r.all]));
}
