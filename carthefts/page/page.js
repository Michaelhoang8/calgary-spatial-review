import { spread } from "./when.js";
import { square, SIDE, WIDE, PICKS, FIRST } from "./where.js";
const $ = (id) => document.getElementById(id),
  calm = matchMedia("(prefers-reduced-motion: reduce)").matches,
  pct = (x) => Math.round(100 * x) + "%",
  LINE = "#f3f3ec",
  TAXI = "#f5bd2f",
  PAINT = ["#f1f1ec", "#b8bfc7", "#262a30", "#c9382d", "#3568b0", "#f1f1ec", "#7d8791", "#3f7f5c", "#b8bfc7", "#262a30", "#8b2f3b", TAXI];
const clockName = (h) => (h % 24 === 0 ? "midnight" : h % 24 === 12 ? "noon" : `${h % 12} ${h % 24 < 12 ? "a.m." : "p.m."}`);

function sheet(c, ratio) {
  const w = c.clientWidth,
    h = Math.round(typeof ratio === "function" ? ratio(w) : w * ratio),
    d = Math.min(devicePixelRatio || 1, 2);
  if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) {
    c.width = Math.round(w * d);
    c.height = Math.round(h * d);
    c.style.height = h + "px";
  }
  const g = c.getContext("2d");
  g.setTransform(d, 0, 0, d, 0, 0);
  g.clearRect(0, 0, w, h);
  return { g, w, h };
}
function car(g, x, y, w, h, paint) {
  g.fillStyle = "rgba(0,0,0,.22)";
  g.beginPath();
  g.roundRect(x + 1, y + 1.5, w, h, h * 0.32);
  g.fill();
  g.fillStyle = paint;
  g.beginPath();
  g.roundRect(x, y, w, h, h * 0.32);
  g.fill();
  if (h < 6) return;
  g.fillStyle = paint === "#262a30" ? "#7c8894" : "#2b3440";
  g.fillRect(x + w * 0.2, y + h * 0.17, w * 0.1, h * 0.66);
  g.fillRect(x + w * 0.62, y + h * 0.14, w * 0.14, h * 0.72);
}

/* ---------- when ---------- */
const WHY = {
  seen: "of thefts fall between midnight and 5 a.m. if you go by when the car was last seen. That fills the evening, because that's when people park.",
  middle: "fall between midnight and 5 a.m. if you split the difference. Park at 6 p.m., find it gone at 8 a.m., and the record says 1 a.m. every time.",
  spread: `fall between midnight and 5 a.m. once each theft is shared across its whole gap. For the ${D.sure.thefts.toLocaleString()} thefts pinned down to within an hour, it's ${pct(D.sure.small)}.`,
};
// 100 thefts to a car, giving leftover cars to the hours with the largest remainders so every view parks the same number
function cars(hours, total) {
  const sum = hours.reduce((a, b) => a + b, 0),
    raw = hours.map((v) => (v / sum) * total),
    n = raw.map(Math.floor);
  raw
    .map((v, i) => [v - n[i], i])
    .sort((a, b) => b[0] - a[0])
    .slice(0, total - n.reduce((a, b) => a + b, 0))
    .forEach(([, i]) => n[i]++);
  return n;
}
const TOTAL = Math.round(D.timed / 100),
  fleet = Array.from({ length: TOTAL }, (_, i) => ({ paint: PAINT[(i * 7 + (i >> 3)) % PAINT.length] }));
function park(method, now) {
  const n = cars(D.hours[method].hours, TOTAL),
    bays = Array.from({ length: 24 }, () => []),
    spare = [];
  // cars stay put where they can; only the extra ones drive to a new bay
  for (const c of fleet) c.hour !== undefined && bays[c.hour].length < n[c.hour] ? bays[c.hour].push(c) : spare.push(c);
  bays.forEach((b, h) => {
    while (b.length < n[h]) b.push(spare.shift());
    b.forEach((c, row) => {
      c.from = now || c.at === undefined ? [h, row] : [...c.at];
      c.hour = h;
      c.row = row;
      c.wait = (h % 6) * 40 + row * 6;
    });
  });
}
let shown = "middle",
  began = 0;
function drawLot(t = Infinity) {
  const { g, w, h } = sheet($("lot"), (w) => Math.max(300, Math.min(600, w * 0.47))),
    foot = 34,
    bay = w / 24,
    row = (h - foot - 8) / 28;
  g.fillStyle = "rgba(245,189,47,.16)";
  g.fillRect(0, 0, bay * 5, h - foot);
  g.fillStyle = LINE;
  for (let i = 0; i <= 24; i++) g.fillRect(Math.min(w - 3, i * bay - 1.5 + (i ? 0 : 1.5)), h * 0.04, w < 600 ? 1 : 3, h - foot - h * 0.04);
  g.font = `650 ${w < 600 ? 12 : 17}px Sign`;
  g.textAlign = "center";
  for (let i = 0; i < 24; i += w < 600 ? 6 : 3) {
    g.textAlign = i ? "center" : "left";
    g.fillText(clockName(i), i ? i * bay + bay / 2 : 2, h - 10);
  }
  let moving = false;
  for (const c of fleet) {
    const k = Math.max(0, Math.min(1, (t - c.wait) / 650)),
      e = k < 0.5 ? 2 * k * k : 1 - 2 * (1 - k) ** 2;
    if (k < 1) moving = true;
    c.at = [c.from[0] + (c.hour - c.from[0]) * e, c.from[1] + (c.row - c.from[1]) * e];
    car(g, c.at[0] * bay + bay * 0.13, h - foot - 5 - (c.at[1] + 1) * row, bay * 0.76, row * 0.78, c.paint);
  }
  return moving;
}
function show(method, now = calm) {
  shown = method;
  park(method, now);
  document.querySelectorAll("[data-m]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.m === method));
  $("pct").textContent = pct(D.hours[method].small);
  $("why").textContent = WHY[method];
  if (now) return drawLot();
  began = performance.now();
  const id = began,
    step = (t) => began === id && drawLot(Math.max(0, t - began)) && requestAnimationFrame(step);
  requestAnimationFrame(step);
}
document.querySelectorAll("[data-m]").forEach((b) => (b.onclick = () => show(b.dataset.m)));

function single() {
  const a = +$("r1").value,
    gap = +$("r2").value,
    s = spread(a * 60, (a + gap) * 60),
    mid = a + gap / 2;
  $("o1").textContent = clockName(a);
  $("o2").textContent = gap === 24 ? `${clockName(a)}, next day` : clockName(a + gap);
  $("one").textContent = `Halfway puts the whole theft at ${clockName(Math.floor(mid))}${/\.$/.test(clockName(Math.floor(mid))) ? "" : "."} ${gap === 1 ? "With a one-hour gap, sharing says the same." : `Sharing it gives each of the ${gap} hours about ${Math.round(100 / gap)}%.`}`;
  const { g, w, h } = sheet($("single"), (w) => Math.max(150, w * 0.3)),
    bay = w / 24;
  g.font = "600 14px Sign";
  for (let i = 0; i < 24; i++) {
    g.fillStyle = "rgba(243,243,236,.35)";
    g.fillRect(i * bay, 0, 2, h - 24);
    if (s[i] > 0) {
      g.fillStyle = TAXI;
      const H = Math.max(6, Math.sqrt(s[i]) * (h - 34));
      g.fillRect(i * bay + 4, h - 26 - H, bay - 6, H);
    }
    if (i % 6 === 0) {
      g.fillStyle = LINE;
      g.fillText(clockName(i), i * bay + 2, h - 5);
    }
  }
  g.fillStyle = LINE;
  car(g, (Math.floor(mid) % 24) * bay + 3, h - 48, bay - 4, 18, "#c9382d");
}
$("r1").oninput = $("r2").oninput = single;

/* ---------- near ---------- */
{
  const far = ["Same spot", "Up to 100 m", "100 to 200 m", "200 to 400 m", "400 to 800 m"],
    when = ["Same day", "Next day", "2 to 4 days", "4 to 7 days", "1 to 2 weeks", "2 to 4 weeks"];
  $("near").innerHTML =
    `<caption style="text-align:left;padding:0 8px 8px">How many times the usual number of nearby thefts</caption><thead><tr><td></td>${when.map((w) => `<th scope="col">${w}</th>`).join("")}</tr></thead><tbody>` +
    far
      .map(
        (f, i) =>
          `<tr><th scope="row">${f}</th>${D.repeats.times[i]
            .map((v, j) => {
              const real = D.repeats.chance[i][j] <= 0.01,
                heat = Math.min(1, Math.log(v) / Math.log(2.2)),
                bg = !real || v < 1.1 ? "#5d646d" : `color-mix(in oklab, ${TAXI} ${Math.round(35 + 65 * heat)}%, #6a6a60)`;
              return `<td style="background:${bg};color:${!real || v < 1.1 ? "#e6e8ea" : "#1f2226"}">${v < 10 ? v.toFixed(1) : Math.round(v)}×</td>`;
            })
            .join("")}</tr>`,
      )
      .join("") +
    "</tbody>";
}

/* ---------- where ---------- */
const bytes = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0)),
  xy = new Uint16Array(bytes(D.xy).buffer),
  wk = bytes(D.wk),
  N = wk.length,
  sq = Array.from({ length: N }, (_, i) => square({ x: xy[2 * i], y: xy[2 * i + 1] })),
  BOX = { x: 0, y: 0, w: 48000, h: 47500 },
  mine = new Set(),
  NAMES = { you: "Your squares", week: "Chasing last week's map", month: "Chasing last month's map", record: "Busiest since 2014" };
let cursor = [56, 47],
  week = -1,
  timer = 0,
  keys = false;
const caught = () => {
  const s = { you: 0, week: 0, month: 0, record: 0, all: 0 };
  for (let i = 0; i < N; i++)
    if (wk[i] >= FIRST && wk[i] < FIRST + Math.max(0, week)) {
      s.all++;
      if (mine.has(sq[i])) s.you++;
    }
  for (const k of ["week", "month", "record"]) s[k] = D.rules[k].weeks.slice(0, Math.max(0, week)).reduce((a, b) => a + b, 0);
  return s;
};
const base = document.createElement("canvas");
function map() {
  const { g, w, h } = sheet($("map"), BOX.h / BOX.w),
    k = w / BOX.w,
    dot = Math.max(1, w / 520);
  if (base.width !== $("map").width) {
    base.width = $("map").width;
    base.height = $("map").height;
    const b = base.getContext("2d"),
      d = base.width / w;
    b.scale(d, d);
    b.fillStyle = "rgba(243,243,236,.5)";
    for (let i = 0; i < N && wk[i] < FIRST; i++) b.fillRect(xy[2 * i] * k, h - xy[2 * i + 1] * k, dot, dot);
  }
  g.globalAlpha = week >= 0 ? 0.45 : 1;
  g.drawImage(base, 0, 0, w, h);
  g.globalAlpha = 1;
  if (week >= 0)
    for (let i = 0; i < N; i++)
      if (wk[i] >= FIRST && wk[i] < FIRST + week) {
        const hit = mine.has(sq[i]),
          r = hit ? dot * 2 : dot * 1.2;
        g.fillStyle = hit ? TAXI : "#ff7d6a";
        g.fillRect(xy[2 * i] * k - r / 2, h - xy[2 * i + 1] * k - r / 2, r, r);
      }
  const s = SIDE * k,
    at = (q) => [(q % WIDE) * s, h - (Math.floor(q / WIDE) + 1) * s];
  g.lineWidth = 2.5;
  g.strokeStyle = TAXI;
  g.fillStyle = "rgba(245,189,47,.3)";
  for (const q of mine) {
    const [x, y] = at(q);
    g.fillRect(x, y, s, s);
    g.strokeRect(x, y, s, s);
  }
  if (keys) {
    g.strokeStyle = "#8fd3ff";
    g.strokeRect(cursor[0] * s - 2, h - (cursor[1] + 1) * s - 2, s + 4, s + 4);
  }
}
function lanes() {
  const s = caught(),
    top = 560;
  $("lanes").innerHTML = Object.entries(NAMES)
    .map(([k, n]) => `<div class="lane ${k}"><b>${week > 0 ? s[k] : ""}</b>${n}<div><i style="width:${(100 * s[k]) / top}%"></i></div></div>`)
    .join("");
  const all = D.rules.record.all;
  $("left").textContent = week < 0 ? `${mine.size} of ${PICKS} squares picked.` : week < 51 ? `Week ${week} of 51.` : `Yellow landed in your squares. Red didn't.`;
  $("play").disabled = !mine.size || timer;
  $("fill").disabled = $("clear").disabled = !!timer;
  $("play").textContent = week >= 51 ? "Play again" : timer ? "Playing…" : "Play 2017";
  $("verdict").textContent =
    week < 51
      ? ""
      : `You caught ${s.you} of ${all.toLocaleString()} thefts, or ${((100 * s.you) / all).toFixed(1)}%. Last week's map catches ${((100 * s.week) / all).toFixed(1)}% and the full record ${((100 * s.record) / all).toFixed(1)}%. Even someone who knew all of 2017 in advance could only reach ${((100 * D.rules.hindsight.hit) / all).toFixed(1)}% by watching the same 25 squares all year.`;
}
const all = () => (map(), lanes());
function toggle(q) {
  if (timer) return;
  week = -1;
  mine.has(q) ? mine.delete(q) : mine.size < PICKS && mine.add(q);
  all();
}
$("map").onclick = (e) => {
  const r = $("map").getBoundingClientRect(),
    k = BOX.w / r.width;
  keys = false;
  cursor = [Math.floor(((e.clientX - r.left) * k) / SIDE), Math.floor(((r.bottom - e.clientY) * k) / SIDE)];
  toggle(cursor[1] * WIDE + cursor[0]);
};
$("map").onkeydown = (e) => {
  const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key];
  if (step) cursor = [Math.max(0, Math.min(95, cursor[0] + step[0])), Math.max(0, Math.min(94, cursor[1] + step[1]))];
  else if (e.key !== "Enter" && e.key !== " ") return;
  e.preventDefault();
  keys = true;
  step ? map() : toggle(cursor[1] * WIDE + cursor[0]);
};
$("fill").onclick = () => {
  week = -1;
  mine.clear();
  D.busiest.forEach((q) => mine.add(q));
  all();
};
$("clear").onclick = () => {
  week = -1;
  mine.clear();
  all();
};
$("play").onclick = () => {
  if (calm) {
    week = 51;
    return all();
  }
  week = 0;
  timer = setInterval(() => {
    week++;
    if (week >= 51) {
      clearInterval(timer);
      timer = 0;
    }
    all();
  }, 130);
  lanes();
};
const start = () => {
  show(shown, true);
  single();
  all();
};
document.fonts.ready.then(start);
let wide = innerWidth;
addEventListener("resize", () => {
  if (innerWidth === wide) return;
  wide = innerWidth;
  base.width = 0;
  drawLot();
  single();
  map();
});
