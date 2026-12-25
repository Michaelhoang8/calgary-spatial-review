
const $ = (id) => document.getElementById(id), GAPS = MAP.gaps, STRINGS = 5, km = (v) => (v < 1 ? `${Math.round(v * 1000)} m` : `${v.toFixed(1)} km`);
const ctx = $('map').getContext('2d'), W = 1000, H = 1140, HIGH = Math.max(...GAPS.map((g) => g[4]), ...MAP.lines.flat().map((l) => l[1])), WIDE = Math.max(...MAP.lines.flat().map((l) => l[0])), S = Math.min((W - 40) / WIDE, (H - 40) / HIGH), X = (x) => (W - WIDE * S) / 2 + x * S, Y = (y) => H - 20 - y * S;
const COLOURS = ['#0b6e4f', '#1d5fa8', '#b04a00', '#7a2f8f', '#0f7f96', '#8a6d00', '#a1235e', '#4a5a00'];

function trace(k, c = ctx) { for (const l of MAP.lines[k]) { let x = l[0], y = l[1]; c.moveTo(X(x), Y(y)); for (let i = 2; i < l.length; i += 2) { x += l[i]; y += l[i + 1]; c.lineTo(X(x), Y(y)); } } }
const paper = document.createElement('canvas'); paper.width = W; paper.height = H;
{ const c = paper.getContext('2d'); c.lineWidth = 1.7; c.lineCap = c.lineJoin = 'round'; c.strokeStyle = '#8f8982'; c.beginPath(); for (let k = 0; k < MAP.sizes.length; k++) trace(k, c); c.stroke(); }

let tangle, picked = null;
const spot = (i) => [X((GAPS[i][3] + GAPS[i][5]) / 2), Y((GAPS[i][4] + GAPS[i][6]) / 2)];
function pin(x, y, colour, r) { ctx.beginPath(); ctx.arc(x + 3, y + 5, r, 0, 7); ctx.fillStyle = '#0003'; ctx.fill(); ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = colour; ctx.fill(); ctx.lineWidth = 2.5; ctx.strokeStyle = '#fff'; ctx.stroke(); ctx.beginPath(); ctx.arc(x - r * 0.3, y - r * 0.35, r * 0.24, 0, 7); ctx.fillStyle = '#fffb'; ctx.fill(); }
function group(root, colour, width) { ctx.beginPath(); for (let k = 0; k < MAP.sizes.length; k++) if (tangle.find(k) === root) trace(k); ctx.lineWidth = width; ctx.strokeStyle = colour; ctx.stroke(); }
function draw() {
  ctx.clearRect(0, 0, W, H); ctx.drawImage(paper, 0, 0); ctx.lineCap = ctx.lineJoin = 'round';
  const roots = [...new Set(tangle.tied.map((i) => tangle.find(GAPS[i][0])))]; roots.forEach((r, i) => group(r, COLOURS[(i + 1) % COLOURS.length], 5));
  if (picked !== null) { const a = tangle.find(GAPS[picked][0]), b = tangle.find(GAPS[picked][1]); group(a, '#0b6e4f', 7); if (b !== a) group(b, '#e06a00', 7); }
  tangle.tied.forEach((i, n) => { if (!n) return; const [x0, y0] = spot(tangle.tied[n - 1]), [x1, y1] = spot(i), sag = Math.hypot(x1 - x0, y1 - y0) * 0.09; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.quadraticCurveTo((x0 + x1) / 2, (y0 + y1) / 2 + sag, x1, y1); ctx.lineWidth = 3.5; ctx.strokeStyle = '#c4161c'; ctx.stroke(); });
  const over = tangle.tied.length >= STRINGS;
  for (const i of PINS) { const [x, y] = spot(i), tied = tangle.tied.includes(i); if (i !== picked) pin(x, y, tied ? '#c4161c' : over ? '#b7b1aa' : '#1d5fa8', tied ? 15 : 13); }
  if (picked !== null) pin(...spot(picked), '#c4161c', 19);
  $('meter').textContent = `${tangle.average.toFixed(1)} km`;
}
const span = (c, t) => { const e = document.createElement(c ? 'span' : 'b'); if (c) e.className = c; e.textContent = t; return e; };
function pick(i) {
  if (tangle.tied.length >= STRINGS || tangle.tied.includes(i)) return; picked = i; const [a, b, m] = GAPS[i], say = $('say');
  if (tangle.same(a, b)) say.replaceChildren('Those two are already joined another way. Save your string.');
  else say.replaceChildren(`A ${Math.round(m)} metre gap between the `, span('a', 'green path'), ' and the ', span('b', 'orange path'), '. Worth it?');
  $('tie').disabled = tangle.same(a, b); draw();
}
function tie() {
  if (picked === null || $('tie').disabled) return; const [a, b] = GAPS[picked], la = tangle.length(a), lb = tangle.length(b), gain = tangle.tie(a, b, picked), left = STRINGS - tangle.tied.length; picked = null; $('tie').disabled = true;
  if (left) $('say').replaceChildren(`${km(la)} meets ${km(lb)}. `, span('', `That added ${gain < 0.05 ? 'almost nothing' : km(gain)}.`), ` ${left} ${left === 1 ? 'bit' : 'bits'} of string left.`);
  else { const top = best(MAP.sizes, GAPS, PINS, STRINGS).average, share = (tangle.average - START) / (top - START); $('say').replaceChildren(span('', share > 0.98 ? 'Case closed. That’s the best there is.' : share > 0.7 ? 'Good work, detective.' : share > 0.35 ? 'Not bad.' : 'The trail’s gone cold.'), ` You added ${km(tangle.average - START)}. The best five of these pins add ${km(top - START)}. Look for two long paths, not a short gap.`); }
  draw();
}
const START = new Tangle(MAP.sizes).average;
function begin() { tangle = new Tangle(MAP.sizes); picked = null; $('tie').disabled = true; $('say').textContent = 'Tap a pin.'; draw(); }
$('map').onclick = (e) => { const r = $('map').getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * W, y = ((e.clientY - r.top) / r.height) * H, near = PINS.map((i) => [Math.hypot(spot(i)[0] - x, spot(i)[1] - y), i]).sort((a, b) => a[0] - b[0])[0]; if (near[0] < Math.max(40, (26 * W) / r.width)) pick(near[1]); };
$('map').onkeydown = (e) => { const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); const open = PINS.filter((i) => !tangle.tied.includes(i)); if (open.length) pick(open[(open.indexOf(picked) + d + open.length) % open.length]); } else if (e.key === 'Enter') tie(); };
$('tie').onclick = tie; $('again').onclick = begin;

function chart() {
  const NS = 'http://www.w3.org/2000/svg', s = innerWidth < 860, w = s ? 560 : 1080, h = s ? 440 : 430, l = 54, r = s ? 16 : 28, b = 62, svg = $('chart'), top = 28, most = Math.log(LINES.smart.at(-1)[0]); svg.setAttribute('viewBox', `0 0 ${w} ${h}`); svg.replaceChildren();
  const put = (tag, a, t) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (t) e.textContent = t; svg.append(e); return e; }, x = (v) => l + (Math.log(v) / most) * (w - l - r), y = (v) => h - b - (v / 28) * (h - b - top);
  for (const v of [0, 10, 20]) { put('path', { d: `M${l} ${y(v)}H${w - r}`, stroke: '#9fc0e0', 'stroke-width': 2 }); put('text', { x: l - 10, y: y(v) + 7, 'text-anchor': 'end' }, v ? String(v) : '0'); } put('text', { x: 4, y: 20 }, 'km');
  for (const v of [1, 10, 100, 1000]) put('text', { x: x(v), y: h - b + 28, 'text-anchor': v === 1 ? 'start' : 'middle' }, v.toLocaleString('en-CA')); put('text', { x: (l + w - r) / 2, y: h - 6, 'text-anchor': 'middle' }, 'gaps joined');
  for (const [k, c] of [['short', '#1d5fa8'], ['smart', '#c4161c']]) put('path', { d: LINES[k].map(([m, v], i) => `${i ? 'L' : 'M'}${x(m).toFixed(1)} ${y(v).toFixed(1)}`).join(''), fill: 'none', stroke: c, 'stroke-width': 6, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
  put('text', { x: x(s ? 22 : 60), y: y(s ? 13 : 12), 'text-anchor': 'end', style: 'fill:#c4161c;font-size:23px' }, 'Longest pieces first'); put('text', { x: x(s ? 60 : 90), y: y(3.3) + 32, 'text-anchor': 'middle', style: 'fill:#1d5fa8;font-size:23px' }, 'Shortest gaps first');
}

const KEY = 'loose-ends', ANSWERS = ['', 'A real gap', 'Just a street to cross', 'A bridge or tunnel', 'There’s a path, it’s not drawn']; let notes = {}; try { notes = JSON.parse(localStorage.getItem(KEY)) ?? {}; } catch { /* Private windows can refuse storage. */ }
const place = (i) => GAPS[i].slice(7, 9), id = (i) => place(i).join(','), joins = lengths(MAP.sizes, GAPS, ORDER), rows = (count) => ORDER.slice(0, count).map((i, n) => [n + 1, GAPS[i][2], ...joins[n], ...place(i), notes[id(i)] ?? '']);
$('list').append(...ORDER.slice(0, 20).map((i, n) => {
  const tr = document.createElement('tr'), m = GAPS[i][2], [a, b] = joins[n], [lat, lon] = place(i), link = document.createElement('a'), choice = document.createElement('select'), td = (v) => { const e = document.createElement('td'); e.append(v); tr.append(e); };
  link.href = `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=19/${lat}/${lon}`; link.target = '_blank'; link.rel = 'noreferrer'; link.textContent = 'See it on a map'; choice.setAttribute('aria-label', `What did you find at number ${n + 1}?`); choice.append(...ANSWERS.map((t) => new Option(t || 'Not checked yet', t))); choice.value = notes[id(i)] ?? ''; choice.onchange = () => { notes[id(i)] = choice.value; try { localStorage.setItem(KEY, JSON.stringify(notes)); } catch { /* It still goes in the download. */ } };
  td(String(n + 1)); td(`${Math.round(m)} m`); td(`${km(a)} and ${km(b)}`); td(link); td(choice); return tr;
}));
const give = (name, type, body) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([body], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); };
$('csv').onclick = () => give('loose-ends.csv', 'text/csv', '\ufeff' + csv(rows(ORDER.length))); $('gpx').onclick = () => give('loose-ends.gpx', 'application/gpx+xml', gpx(rows(100)));

let slim = innerWidth < 860; addEventListener('resize', () => { if (innerWidth < 860 !== slim) { slim = !slim; chart(); } });
begin(); chart();
