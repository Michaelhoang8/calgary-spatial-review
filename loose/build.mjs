// Packs the page, the map and the lettering into one file: node loose/build.mjs
import { readFileSync, writeFileSync } from 'node:fs';

const here = (p) => new URL(p, import.meta.url), text = (p) => readFileSync(here(p), 'utf8').replaceAll('\r\n', '\n');
const font = (n) => readFileSync(here(`fonts/${n}.woff2`)).toString('base64');

/** Pins for the game: a few of the best gaps, hidden among plenty of middling ones, all well apart. */
export function pins(map, order) {
  const out = [], apart = (i) => out.every((j) => Math.hypot(map.gaps[i][3] - map.gaps[j][3], map.gaps[i][4] - map.gaps[j][4]) > 330);
  for (const [from, step, most] of [[0, 1, 7], [40, 23, 15], [900, 90, 24]]) for (let k = from; k < order.length && out.length < most; k += step) if (apart(order[k])) out.push(order[k]);
  return out.sort((a, b) => a - b);
}

export function page() {
  const r = JSON.parse(text('results.json')), map = JSON.parse(text('map.json')), one = (x) => x.toFixed(1), n = (x) => x.toLocaleString('en-CA');
  const marks = [...new Set(Array.from({ length: 90 }, (_, i) => Math.round(r.smart.length ** (i / 89))))];
  const line = (v) => marks.map((m) => [m, Math.round(v[m - 1] * 100) / 100]);
  const put = {
    TYPE: font('type'), TEXT: font('text'), BOLD: font('bold'), CODE: (text('loose.js') + text('page/page.js')).replaceAll('export ', ''),
    MAP: JSON.stringify(map), ORDER: JSON.stringify(r.order), PINS: JSON.stringify(pins(map, r.order)), LINES: JSON.stringify({ smart: line(r.smart), short: line(r.short) }),
    PIECES: n(r.pieces), KM: n(Math.round(r.km)), LONGEST: String(Math.round(r.longest)), GAPS: n(r.gaps), START: one(r.start), HUNDRED: one(r.smart[99]), THOUSANDS: one(r.short[1999]), TEN: one(r.smart[9]), SHORTTEN: one(r.short[499]),
  };
  return text('page/source.html').replace(/@@([A-Z]+)@@/g, (_, k) => { if (!(k in put)) throw new Error(k); return put[k]; });
}

if (process.argv[1]?.endsWith('build.mjs')) writeFileSync(here('index.html'), page());
