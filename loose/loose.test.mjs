import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { best, csv, gpx, lengths, Tangle } from './loose.js';
import { page, pins } from './build.mjs';

const text = (p) => readFileSync(new URL(p, import.meta.url), 'utf8').replaceAll('\r\n', '\n');
const map = JSON.parse(text('map.json')), results = JSON.parse(text('results.json'));

test('the average piece is weighted by where you could stand', () => {
  const t = new Tangle([3, 1]); assert.equal(t.average, 2.5);
  assert.equal(t.tie(0, 1, 7), 1.5); assert.equal(t.average, 4); assert.equal(t.length(1), 4);
  assert.equal(t.tie(1, 0, 8), 0); assert.equal(t.average, 4);
});

test('the best choice joins the longest pieces, not the shortest gap', () => {
  assert.deepEqual(best([10, 5, 1, 1], [[2, 3, 1], [0, 1, 50], [1, 2, 5]], [0, 1, 2], 2).order, [1, 2]);
});

test('this program and the Python one agree on every join', () => {
  const t = new Tangle(map.sizes);
  results.order.forEach((i, n) => { assert.ok(t.tie(map.gaps[i][0], map.gaps[i][1], i) > 0); assert.ok(Math.abs(t.average - results.smart[n]) < 0.02, String(n)); });
  assert.deepEqual(best(map.sizes, map.gaps, map.gaps.keys().toArray(), 12).order, results.order.slice(0, 12));
});

test('joining shortest first gives the slow line', () => {
  const t = new Tangle(map.sizes); let n = 0;
  for (const i of [...map.gaps.keys()].sort((a, b) => map.gaps[a][2] - map.gaps[b][2])) if (!t.same(map.gaps[i][0], map.gaps[i][1])) { t.tie(map.gaps[i][0], map.gaps[i][1], i); if (++n === 500) assert.ok(Math.abs(t.average - results.short[499]) < 0.1); }
  assert.equal(n, results.short.length);
  assert.ok(Math.abs(t.average - results.short.at(-1)) < 0.05);
});

test('what the page says is true', () => {
  assert.ok(results.smart[99] > results.short[1999]);
  assert.ok(results.short[499] - results.start < 0.3);
  assert.ok(map.gaps.every((g) => g[2] > 2 && g[2] <= 60));
});

test('the pins are spread out and include real finds', () => {
  const p = pins(map, results.order), top = new Set(results.order.slice(0, 10));
  assert.equal(p.length, 24); assert.ok(p.filter((i) => top.has(i)).length >= 4);
});

test('the lists open where they should', () => {
  assert.deepEqual(lengths([3, 2, 1], [[0, 1], [1, 2]], [0, 1]), [[3, 2], [5, 1]]);
  const rows = [[1, 25.6, 39.6, 3.2, 50.92942, -114.07313, 'A bridge, or tunnel']];
  assert.equal(csv(rows).split('\r\n')[1], '1,25.6,39.6,3.2,50.92942,-114.07313,"A bridge, or tunnel"');
  assert.match(gpx(rows), /<wpt lat="50.92942" lon="-114.07313"><name>1\. 26 m gap<\/name><\/wpt>/);
});

test('the committed page is current', () => assert.equal(text('index.html'), page()));
