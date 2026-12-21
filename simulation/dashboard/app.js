/* Live dashboard for the gateway simulation. No dependencies: SVG for the network and charts, one canvas
   for the moving packets, Server-Sent Events from simulation/server.py. */
"use strict";

const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
const el = (tag, attrs = {}, text) => {
  const n = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (text !== undefined) n.textContent = text;
  return n;
};
const css = (name) => getComputedStyle(document.body).getPropertyValue(name).trim();
const fmt = (x, d = 1) => (x === null || x === undefined || Number.isNaN(x)) ? "-" : Number(x).toFixed(d);
const fmtInt = (x) => Number(x).toLocaleString("en-US");

const CLASS_LABEL = {
  Normal: "Normal", DDoS_UDP: "UDP flood", DDoS_ICMP: "ICMP flood", DDoS_TCP: "TCP SYN flood",
  DDoS_HTTP: "HTTP flood", Port_Scanning: "Port scan", OS_Fingerprinting: "OS fingerprinting",
  Vulnerability_scanner: "Vulnerability scan", SQL_injection: "SQL injection", XSS: "Cross-site scripting",
  Uploading: "Malicious upload", Password: "Password brute force", Backdoor: "Backdoor", Ransomware: "Ransomware",
};
const SHORT = {
  temp: "Temp & humidity", distance: "Distance", flame: "Flame", heart: "Heart rate", ir: "IR receiver",
  ph: "pH", soil: "Soil moisture", sound: "Sound", water: "Water level", modbus: "Modbus PLC",
  edge: "Edge server", router: "Router / DNS", internet: "Internet", lan: "Other LAN hosts",
  attacker0: "Attacker A", attacker1: "Attacker B", attacker2: "Attacker C", attacker3: "Attacker D",
};

let catalogue = null;
let classNames = [];
let run = null;                 // state of the current run
const nodes = {};               // device id -> {x, y, g, state text}
const GW = { x: 450, y: 250, w: 82, h: 34 };    // centre and half size of the gateway box

/* ---------- tooltip ---------- */
const tip = $("tip");
function showTip(html, ev) {
  tip.innerHTML = html;
  tip.hidden = false;
  const r = tip.getBoundingClientRect();
  tip.style.left = Math.min(window.innerWidth - r.width - 8, ev.clientX + 12) + "px";
  tip.style.top = Math.max(8, ev.clientY - r.height - 10) + "px";
}
const hideTip = () => { tip.hidden = true; };

/* ---------- topology ---------- */
function layout(devices) {
  const pos = { edge: [770, 250], router: [640, 62], internet: [815, 62], lan: [450, 62] };
  const sensors = devices.filter((d) => d.kind === "sensor");
  sensors.forEach((d, i) => { pos[d.id] = [i % 2 ? 228 : 82, 56 + Math.floor(i / 2) * 97]; });
  devices.filter((d) => d.kind === "attacker").forEach((d, i) => { pos[d.id] = [352 + i * 126, 446]; });
  return pos;
}

function drawNetwork(devices) {
  const svg = $("net");
  svg.replaceChildren();
  const pos = layout(devices);
  const links = el("g");
  svg.append(links);
  for (const d of devices) {
    const [x, y] = pos[d.id];
    const to = d.id === "internet" ? pos.router : [GW.x, GW.y];
    const line = el("line", { x1: x, y1: y, x2: to[0], y2: to[1], class: "link" });
    links.append(line);
    const g = el("g", { class: "node off", tabindex: "0" });
    const w = 118, h = 40;
    g.append(el("rect", { x: x - w / 2, y: y - h / 2, width: w, height: h, rx: d.kind === "cloud" ? 20 : 7 }));
    g.append(el("text", { x, y: y - 2 }, SHORT[d.id] || d.name));
    g.append(el("text", { x, y: y + 13, class: "small" }, d.ip || (d.id === "internet" ? "public addresses" : "multicast, broadcast")));
    const state = el("text", { x, y: y + h / 2 + 13, class: "state" }, "");
    g.append(state);
    g.addEventListener("mousemove", (ev) => showTip(`<b>${d.name}</b><br>${d.ip || "several addresses"}`, ev));
    g.addEventListener("mouseleave", hideTip);
    svg.append(g);
    nodes[d.id] = { x, y, g, state, line, hitUntil: 0, d };
  }
  const g = el("g", { class: "node gw" });
  g.append(el("rect", { x: GW.x - GW.w, y: GW.y - GW.h, width: 2 * GW.w, height: 2 * GW.h, rx: 9 }));
  g.append(el("text", { x: GW.x, y: GW.y - 9, style: "font-weight:650;font-size:14px" }, "Gateway"));
  g.append(el("text", { x: GW.x, y: GW.y + 8, class: "small", id: "gw-det" }, "intrusion detector"));
  g.append(el("text", { x: GW.x, y: GW.y + 23, class: "gwstate", id: "gw-state" }, "idle"));
  svg.append(g);
}

function route(src, dst, dropped) {
  const p = (id) => [nodes[id].x, nodes[id].y];
  const pts = [p(src)];
  if (src === "internet") pts.push(p("router"));
  if (dropped) {                          // a dropped packet stops at the edge of the gateway box
    const [px, py] = pts[pts.length - 1];
    const dx = px - GW.x, dy = py - GW.y;
    const t = Math.min((GW.w + 7) / Math.abs(dx || 1e-9), (GW.h + 7) / Math.abs(dy || 1e-9));
    pts.push([GW.x + dx * t, GW.y + dy * t]);
    return pts;
  }
  pts.push([GW.x, GW.y]);
  if (dst !== src) {
    if (dst === "internet") pts.push(p("router"));
    pts.push(p(dst));
  }
  return pts;
}

/* ---------- moving packets (canvas) ---------- */
const canvas = $("dots");
const ctx = canvas.getContext("2d");
let particles = [];
let scale = 1;
function sizeCanvas() {
  const r = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.round(r.width * dpr);
  canvas.height = Math.round(r.height * dpr);
  scale = (r.width / 900) * dpr;
}
new ResizeObserver(sizeCanvas).observe($("stage"));

function spawn(src, dst, attack, dropped, count) {
  if (!nodes[src] || !nodes[dst]) return;
  const pts = route(src, dst, dropped);
  const seg = [];
  let total = 0;
  for (let i = 1; i < pts.length; i++) {
    const len = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    seg.push(len);
    total += len;
  }
  const k = Math.min(4, Math.ceil(Math.log2(count + 1)));
  const now = performance.now();
  for (let i = 0; i < k; i++) {
    particles.push({ pts, seg, total, t0: now + (i * 90) / k, dur: 380 + total * 1.1, attack, dropped,
                     r: 2.6 + Math.min(3, Math.log10(count + 1) * 1.4) });
  }
  if (particles.length > 900) particles = particles.slice(-900);
}

function frame(now) {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const benign = css("--series-1"), attack = css("--critical");
  const keep = [];
  for (const p of particles) {
    const f = (now - p.t0) / p.dur;
    if (f < 0) { keep.push(p); continue; }
    if (f > 1.25) continue;
    let d = Math.min(f, 1) * p.total, i = 0;
    while (i < p.seg.length - 1 && d > p.seg[i]) { d -= p.seg[i]; i++; }
    const a = p.pts[i], b = p.pts[i + 1], u = p.seg[i] ? d / p.seg[i] : 0;
    const ux = a[0] + (b[0] - a[0]) * u, uy = a[1] + (b[1] - a[1]) * u;
    const x = ux * scale, y = uy * scale;
    const color = p.attack ? attack : benign;
    const inside = !p.dropped && Math.abs(ux - GW.x) < GW.w && Math.abs(uy - GW.y) < GW.h;
    if (inside) {
      // passing through the gateway: not drawn, so its label stays readable
    } else if (f <= 1) {
      ctx.beginPath();
      ctx.arc(x, y, p.r * scale, 0, 6.2832);
      ctx.fillStyle = color;
      ctx.globalAlpha = 0.9;
      ctx.fill();
    } else if (p.dropped) {               // stopped at the gateway: a ring that fades out
      ctx.beginPath();
      ctx.arc(x, y, (p.r + 2 + (f - 1) * 26) * scale, 0, 6.2832);
      ctx.strokeStyle = color;
      ctx.lineWidth = 2 * scale;
      ctx.globalAlpha = Math.max(0, 1 - (f - 1) * 4);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    keep.push(p);
  }
  particles = keep;
  for (const n of Object.values(nodes)) {
    const hit = n.hitUntil > now;
    if (hit !== n.hit) {
      n.hit = hit;
      n.g.classList.toggle("hit", hit);
      if (!n.blocked) n.state.textContent = hit ? "attack traffic arriving" : "";
    }
  }
  requestAnimationFrame(frame);
}

/* ---------- line chart with crosshair ---------- */
class LineChart {
  constructor(host, { unit = "", digits = 1, xLabel = (x) => `${fmt(x, 1)} s`, series = 1, yMax = null, valueEl = null } = {}) {
    this.host = host; this.unit = unit; this.digits = digits; this.xLabel = xLabel; this.yMaxFixed = yMax;
    this.valueEl = valueEl; this.data = Array.from({ length: series }, () => []); this.x0 = 0; this.x1 = 1;
    this.marks = []; this.threshold = null; this.points = false; this.names = [];
    this.svg = el("svg", { preserveAspectRatio: "none" });
    host.replaceChildren(this.svg);
    host.addEventListener("mousemove", (ev) => this.hover(ev));
    host.addEventListener("mouseleave", () => { this.cross = null; hideTip(); this.draw(); });
    new ResizeObserver(() => this.draw()).observe(host);
  }
  reset(x0, x1) { this.data.forEach((d) => { d.length = 0; }); this.x0 = x0; this.x1 = x1; this.marks = []; this.draw(); }
  push(x, y, s = 0) { if (y !== null && y !== undefined) this.data[s].push([x, y]); }
  box() { const r = this.host.getBoundingClientRect(); return { w: Math.max(r.width, 60), h: Math.max(r.height, 40), l: 34, r: 6, t: 6, b: 16 }; }
  yMax() {
    if (this.yMaxFixed) return this.yMaxFixed;
    let m = 0;
    for (const d of this.data) for (const [, y] of d) if (y > m) m = y;
    if (m <= 0) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(m)));
    return Math.ceil(m / p) * p;
  }
  draw() {
    const b = this.box(), ym = this.yMax();
    const sx = (x) => b.l + ((x - this.x0) / (this.x1 - this.x0 || 1)) * (b.w - b.l - b.r);
    const sy = (y) => b.t + (1 - Math.min(y, ym) / ym) * (b.h - b.t - b.b);
    this.sx = sx; this.b = b;
    const svg = this.svg;
    svg.setAttribute("viewBox", `0 0 ${b.w} ${b.h}`);
    svg.replaceChildren();
    for (const y of [0, ym]) {
      svg.append(el("line", { x1: b.l, x2: b.w - b.r, y1: sy(y), y2: sy(y), class: "grid" }));
      svg.append(el("text", { x: b.l - 4, y: sy(y) + 3.5, "text-anchor": "end", class: "axis" }, this.tick(y)));
    }
    svg.append(el("text", { x: b.l, y: b.h - 3, class: "axis" }, this.xLabel(this.x0)));
    svg.append(el("text", { x: b.w - b.r, y: b.h - 3, "text-anchor": "end", class: "axis" }, this.xLabel(this.x1)));
    for (const m of this.marks) svg.append(el("line", { x1: sx(m), x2: sx(m), y1: b.t, y2: b.h - b.b, class: "mark" }));
    if (this.threshold !== null) {
      svg.append(el("line", { x1: b.l, x2: b.w - b.r, y1: sy(this.threshold), y2: sy(this.threshold), class: "tauline" }));
      svg.append(el("text", { x: b.w - b.r, y: sy(this.threshold) - 4, "text-anchor": "end", class: "axis" }, `τ = ${this.threshold}`));
    }
    this.data.forEach((d, s) => {
      if (!d.length) return;
      const path = d.map(([x, y], i) => `${i ? "L" : "M"}${sx(x).toFixed(1)},${sy(y).toFixed(1)}`).join("");
      svg.append(el("path", { d: path, class: "line" + (s ? " s2" : "") }));
      if (this.points) for (const [x, y] of d) svg.append(el("circle", { cx: sx(x), cy: sy(y), r: 4, class: "pt" + (s ? " s2" : "") }));
    });
    if (this.cross) svg.append(el("line", { x1: sx(this.cross), x2: sx(this.cross), y1: b.t, y2: b.h - b.b, class: "cross" }));
    if (this.valueEl && this.data[0].length) {
      const last = this.data[0][this.data[0].length - 1][1];
      this.valueEl.textContent = `${fmt(last, this.digits)} ${this.unit}`;
    }
  }
  tick(y) { return y >= 1000 ? `${(y / 1000).toFixed(y % 1000 ? 1 : 0)}k` : (y < 1 && y > 0 ? y.toFixed(2) : String(Math.round(y * 10) / 10)); }
  hover(ev) {
    const d = this.data[0];
    if (!d.length || !this.sx) return;
    const r = this.host.getBoundingClientRect(), px = ev.clientX - r.left;
    let best = 0, dist = Infinity;
    d.forEach(([x], i) => { const dd = Math.abs(this.sx(x) - px); if (dd < dist) { dist = dd; best = i; } });
    this.cross = d[best][0];
    this.draw();
    const rows = this.data.map((s, k) => {
      const hit = s.find(([x]) => x === d[best][0]);
      return hit ? `${this.names[k] ? this.names[k] + ": " : ""}<b>${fmt(hit[1], this.digits)} ${this.unit}</b>` : "";
    }).filter(Boolean).join("<br>");
    showTip(`${this.xLabel(d[best][0])}<br>${rows}`, ev);
  }
}

const charts = {};
function makeCharts() {
  charts.lat = new LineChart($("c-lat"), { unit: "ms", digits: 2, valueEl: $("c-lat-v") });
  charts.lag = new LineChart($("c-lag"), { unit: "ms", digits: 0, valueEl: $("c-lag-v") });
  charts.pps = new LineChart($("c-pps"), { unit: "packets/s", digits: 0, valueEl: $("c-pps-v") });
  charts.flows = new LineChart($("c-flows"), { unit: "flows", digits: 0, valueEl: $("c-flows-v") });
  charts.nj = new LineChart($("c-nj"), { unit: "nJ", digits: 1, valueEl: $("c-nj-v") });
  charts.spk = new LineChart($("c-spk"), { unit: "% of neurons", digits: 1, valueEl: $("c-spk-v") });
  charts.insp = new LineChart($("insp-chart"), { series: 2, yMax: 1, digits: 2, xLabel: (x) => `packet ${Math.round(x)}` });
  charts.insp.points = true;
  charts.insp.names = ["class confidence", "halting probability"];
}

/* ---------- run state ---------- */
function resetRun(start) {
  run = { start, lastT: 0, alerts: 0, blocks: 0, lastDraw: 0, ended: false, selected: null, skipping: false };
  $("scenario-title").textContent = `${start.scenario}: ${start.title}`;
  $("scenario-desc").textContent = start.description;
  const det = { spiky: "Spiking Mamba", rules: "rule-based detector", both: "rules, then Spiking Mamba" }[start.detector];
  $("gw-det").textContent = det;
  $("gw-state").textContent = start.ips ? "blocking on alert" : "alert only";
  const present = new Set(start.devices.map((d) => d.id));
  for (const [id, n] of Object.entries(nodes)) {
    n.g.classList.toggle("off", !present.has(id));
    n.g.classList.remove("hit", "blocked");
    n.line.classList.remove("blocked");
    n.state.textContent = "";
    n.blocked = false; n.hit = false; n.hitUntil = 0;
  }
  particles = [];
  $("alerts").replaceChildren();
  $("feed-count").textContent = "Nothing yet";
  for (const k of ["lat", "lag", "pps", "flows", "nj", "spk"]) charts[k].reset(0, start.duration);
  for (const id of ["c-lat-v", "c-lag-v", "c-pps-v", "c-flows-v", "c-nj-v", "c-spk-v"]) $(id).textContent = "";
  for (const id of ["t-stopped", "t-leak", "t-collateral", "t-fa", "t-energy"]) $(id).textContent = "-";
  // timeline
  const ph = $("tl-phases");
  ph.replaceChildren();
  $("tl-marks").replaceChildren();
  const trackWidth = $("tl-track").clientWidth;
  start.phases.forEach((p, k) => {
    const d = document.createElement("div");
    d.style.left = `${(100 * p.t0) / start.duration}%`;
    d.style.width = `${Math.max(0.6, (100 * (p.t1 - p.t0)) / start.duration)}%`;
    const label = document.createElement("span");      // the label may run past a short band, not into the next
    const next = k + 1 < start.phases.length ? start.phases[k + 1].t0 : start.duration;
    label.style.maxWidth = `${Math.max(12, (trackWidth * (next - p.t0)) / start.duration - 12)}px`;
    label.textContent = p.name;
    d.append(label);
    ph.append(d);
  });
  $("tl-end").textContent = `${fmt(start.duration, 0)} s`;
  $("tl-now").style.left = "0%";
  $("tl-time").textContent = "";
  $("tl-track").classList.add("live");
  $("tl-track").setAttribute("aria-valuemax", Math.round(start.duration));
  showSeek(start.seek);
  // phases table
  const tb = document.querySelector("#phase-table tbody");
  tb.replaceChildren();
  if (!start.phases.length) {
    const tr = tb.insertRow();
    const td = tr.insertCell();
    td.colSpan = 6;
    td.textContent = "No attack in this scenario: any alert is a false alarm.";
  }
  for (const p of start.phases) {
    const tr = tb.insertRow();
    tr.insertCell().textContent = p.name;
    tr.insertCell().textContent = `${fmt(p.t0)} s`;
    for (let i = 0; i < 3; i++) { const c = tr.insertCell(); c.className = "num"; c.textContent = "-"; }
    tr.insertCell().textContent = "waiting";
  }
  $("insp-sub").textContent = "Click a Spiky alert to see how the decision formed, packet by packet";
  $("insp-legend").hidden = true;
  $("insp-steps").textContent = "";
  charts.insp.threshold = null;
  charts.insp.reset(1, 2);
  $("start").disabled = false;
  $("stop").disabled = false;
}

function deviceOfBlock(target) {
  for (const n of Object.values(nodes)) {
    if (!n.d.ip) continue;
    const mac = "02:00:" + n.d.ip.split(".").map((b) => Number(b).toString(16).padStart(2, "0")).join(":");
    if (n.d.ip === target || mac === target) return n;
  }
  return null;
}

function onTick(t) {
  if (!run) return;
  const s = run.start, now = performance.now();
  for (const [src, dst, attack, dropped, count] of t.moves) {
    spawn(src, dst, attack, dropped, count);
    if (attack && !dropped && nodes[dst]) nodes[dst].hitUntil = now + 900;
  }
  $("tl-now").style.left = `${Math.min(100, (100 * t.t) / s.duration)}%`;
  $("tl-time").textContent = t.seek === null ? `now at ${fmt(t.t)} s` : `skipping ahead: ${fmt(t.t)} of ${fmt(t.seek)} s`;
  $("tl-track").setAttribute("aria-valuenow", Math.round(t.t));
  showSeek(t.seek);
  const dt = t.t - run.lastT;
  const g = t.gw;
  charts.lat.push(t.t, g.lat);
  charts.lag.push(t.t, g.lag);
  if (dt > 0.02) charts.pps.push(t.t, t.n / dt);
  charts.flows.push(t.t, g.flows);
  charts.nj.push(t.t, g.nj);
  charts.spk.push(t.t, g.spk === null ? null : g.spk * 100);
  run.lastT = t.t;
  // blocks shown on the topology
  const blocked = new Set(g.blocked);
  for (const n of Object.values(nodes)) n._b = false;
  for (const target of blocked) { const n = deviceOfBlock(target); if (n) n._b = true; }
  for (const n of Object.values(nodes)) {
    if (n._b !== n.blocked) {
      n.blocked = n._b;
      n.g.classList.toggle("blocked", n.blocked);
      n.line.classList.toggle("blocked", n.blocked);
      n.state.textContent = n.blocked ? "blocked by the gateway" : "";
    }
  }
  for (const a of t.alerts) addAlert(a);
  for (const b of t.blocks) addBlock(b);
  // tiles
  const sc = t.score;
  if (sc.a_pk) {
    $("t-stopped").textContent = `${fmt(100 * (1 - sc.a_fwd / sc.a_pk), 1)}%`;
    $("t-stopped-sub").textContent = `${fmtInt(sc.a_pk - sc.a_fwd)} of ${fmtInt(sc.a_pk)} attack packets`;
    $("t-leak").textContent = fmtInt(sc.a_fwd);
    $("t-leak-sub").textContent = s.ips ? "reached their target" : "alert only: nothing is blocked";
  }
  $("t-collateral").textContent = fmtInt(sc.b_drop);
  $("t-collateral-sub").textContent = `of ${fmtInt(sc.b_pk)} benign packets`;
  $("t-fa").textContent = fmtInt(sc.b_fl_flag);
  $("t-fa-sub").textContent = `of ${fmtInt(sc.b_fl)} benign flows`;
  $("t-energy").textContent = sc.read ? `${fmt(sc.energy_nj / sc.read, 1)} nJ` : "-";
  // phases
  const rows = document.querySelectorAll("#phase-table tbody tr");
  t.phases.forEach((p, i) => {
    const c = rows[i] && rows[i].cells;
    if (!c || c.length < 6) return;
    const ph = s.phases[i];
    if (p.t_first === null) {
      if (t.t > ph.t1 && c[5].textContent === "waiting") c[5].textContent = "jumped over";
      return;
    }
    c[4].textContent = `${fmtInt(p.forwarded)} of ${fmtInt(p.packets)}`;
    if (p.t_alert !== null) {
      const ms = Math.max(0, (p.t_alert - p.t_first) * 1000);
      c[2].textContent = ms < 1000 ? `${fmt(ms, ms < 10 ? 1 : 0)} ms` : `${fmt(ms / 1000, 2)} s`;
      c[3].textContent = fmtInt(p.before);
      c[5].innerHTML = '<span class="ok">detected</span>';
    } else {
      c[3].textContent = fmtInt(p.before);
      c[5].innerHTML = t.t > ph.t1 + 1 ? '<span class="bad">missed</span>' : '<span class="warn">in progress, not detected</span>';
    }
  });
  if (now - run.lastDraw > 350) {
    run.lastDraw = now;
    for (const k of ["lat", "lag", "pps", "flows", "nj", "spk"]) charts[k].draw();
  }
}

function truthLine(a) {
  const truth = classNames[a.truth];
  if (a.truth === 0) return '<span class="bad">Ground truth: benign traffic (false alarm)</span>';
  if (a.det === "spiky" && a.class !== a.truth) return `<span class="warn">Ground truth: ${CLASS_LABEL[truth] || truth} (an attack, another class)</span>`;
  return `<span class="ok">Ground truth: ${CLASS_LABEL[truth] || truth}</span>`;
}

function addAlert(a) {
  run.alerts++;
  const li = document.createElement("li");
  const title = a.det === "spiky" ? (CLASS_LABEL[a.title] || a.title) : a.title;
  li.innerHTML = `<div class="top"><span class="badge">${a.det === "spiky" ? "SPIKY" : "RULES " + a.rule}</span>` +
    `<span class="title"></span><span class="time">${fmt(a.ts, 2)} s</span></div>` +
    `<div class="meta"></div><div class="truth">${truthLine(a)}</div>`;
  li.querySelector(".title").textContent = title;
  li.querySelector(".meta").textContent = `${a.src} → ${a.dst} · ${a.detail}`;
  if (a.det === "spiky" && a.history) {
    li.classList.add("pick");
    li.tabIndex = 0;
    const pick = () => inspect(a, li);
    li.addEventListener("click", pick);
    li.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); pick(); } });
    if (!run.selected) pick();
  }
  const list = $("alerts");
  list.prepend(li);
  while (list.children.length > 250) list.lastChild.remove();
  const m = document.createElement("i");
  m.style.left = `${(100 * a.ts) / run.start.duration}%`;
  $("tl-marks").append(m);
  feedCount();
}

function addBlock(b) {
  run.blocks++;
  const li = document.createElement("li");
  li.className = "block";
  li.innerHTML = `<div class="top"><span class="badge">BLOCK</span><span class="title"></span><span class="time">${fmt(b.ts, 2)} s</span></div><div class="meta"></div>`;
  li.querySelector(".title").textContent = b.kind === "host quarantine" ? `Host ${b.target} quarantined` : `Anti-spoofing filter on ${b.target}`;
  li.querySelector(".meta").textContent = `Installed by ${b.det === "spiky" ? "Spiky" : "the rules"}; later packets are dropped before inspection`;
  $("alerts").prepend(li);
  feedCount();
}
const feedCount = () => { $("feed-count").textContent = `${run.alerts} alert${run.alerts === 1 ? "" : "s"}, ${run.blocks} block${run.blocks === 1 ? "" : "s"}`; };

function inspect(a, li) {
  run.selected = a;
  document.querySelectorAll("#alerts li.sel").forEach((n) => n.classList.remove("sel"));
  li.classList.add("sel");
  const h = a.history, c = charts.insp;
  c.threshold = run.start.tau;
  c.reset(1, Math.max(2, h.length));
  h.forEach(([, conf, halt], i) => { c.push(i + 1, conf, 0); c.push(i + 1, halt, 1); });
  c.draw();
  $("insp-legend").hidden = false;
  $("insp-sub").textContent = `${CLASS_LABEL[a.title] || a.title} from ${a.src}, alert at ${fmt(a.ts, 2)} s after ${h.length} packet${h.length === 1 ? "" : "s"}`;
  $("insp-steps").innerHTML = h.map(([pred, conf, halt], i) =>
    `packet ${i + 1}: <b>${CLASS_LABEL[classNames[pred]] || classNames[pred]}</b> (confidence ${fmt(conf, 2)}, halting ${fmt(halt, 2)})`).join(" → ") +
    ` → alert, because the halting probability passed τ = ${run.start.tau} on an attack class.`;
}

function onEnd(e) {
  if (!run) return;
  run.ended = true;
  for (const k of ["lat", "lag", "pps", "flows", "nj", "spk"]) charts[k].draw();
  $("stop").disabled = true;
  const s = e.summary;
  $("gw-state").textContent = e.stopped ? "stopped" : "scenario finished";
  $("tl-target").hidden = true;
  $("feed-count").textContent += e.stopped ? " · stopped" : ` · finished: ${fmtInt(s.packets)} packets in ${fmt(s.wall_s, 0)} s`;
}

/* ---------- timeline: click to jump ---------- */
function showSeek(target) {
  const skipping = target !== null && target !== undefined;
  if (run && skipping !== run.skipping) {
    run.skipping = skipping;
    $("gw-state").textContent = skipping ? "skipping ahead" : (run.start.ips ? "blocking on alert" : "alert only");
    if (!skipping) particles = [];
  }
  $("tl-target").hidden = !skipping;
  if (skipping) $("tl-target").style.left = `${(100 * target) / run.start.duration}%`;
}
function phaseAt(t) {
  const p = run.start.phases.find((q) => t >= q.t0 && t <= q.t1);
  return p ? p.name : "no attack running";
}
async function seekTo(t) {
  if (!run) return;
  t = Math.min(Math.max(t, 0), run.start.duration);
  showSeek(t);
  try {
    await post("/api/seek", { t });
  } catch (e) {
    $("tl-time").textContent = `Could not jump: ${e.message}`;
  }
}
function initTimeline() {
  const track = $("tl-track"), hover = $("tl-hover");
  const timeAt = (ev) => {
    const r = track.getBoundingClientRect();
    return Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)) * run.start.duration;
  };
  track.addEventListener("mousemove", (ev) => {
    if (!run) return;
    const t = timeAt(ev);
    hover.hidden = false;
    hover.style.left = `${(100 * t) / run.start.duration}%`;
    const back = t < run.lastT ? "<br>earlier than now: a fresh run begins there" : "";
    showTip(`Jump to <b>${fmt(t)} s</b><br>${phaseAt(t)}${back}`, ev);
  });
  track.addEventListener("mouseleave", () => { hover.hidden = true; hideTip(); });
  track.addEventListener("click", (ev) => { if (run) seekTo(timeAt(ev)); });
  track.addEventListener("keydown", (ev) => {
    if (!run || (ev.key !== "ArrowLeft" && ev.key !== "ArrowRight")) return;
    ev.preventDefault();
    seekTo(run.lastT + (ev.key === "ArrowRight" ? 5 : -5));
  });
}

/* ---------- controls and boot ---------- */
async function post(path, body) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
const radio = (name) => document.querySelector(`input[name="${name}"]:checked`).value;

async function startRun() {
  $("start").disabled = true;
  try {
    await post("/api/start", { scenario: $("scenario").value, detector: radio("detector"), ips: radio("ips") === "1", speed: Number($("speed").value) });
  } catch (e) {
    $("scenario-title").textContent = `Could not start: ${e.message}`;
    $("start").disabled = false;
  }
}

async function boot() {
  makeCharts();
  catalogue = await (await fetch("/api/scenarios")).json();
  classNames = catalogue.class_names;
  drawNetwork(catalogue.devices);
  sizeCanvas();
  requestAnimationFrame(frame);
  const sel = $("scenario");
  const groups = [["Demo scenarios", (s) => !s.name.startsWith("E_")], ["Evaluation sets", (s) => s.name.startsWith("E_")]];
  for (const [label, keep] of groups) {
    const og = document.createElement("optgroup");
    og.label = label;
    for (const s of catalogue.scenarios.filter(keep)) {
      const o = document.createElement("option");
      o.value = s.name;
      o.textContent = `${s.name} · ${s.title || ""}`.replace(/Evaluation: /, "");
      og.append(o);
    }
    if (og.children.length) sel.append(og);
  }
  initTimeline();
  $("start").addEventListener("click", startRun);
  $("stop").addEventListener("click", () => post("/api/stop").catch(() => {}));
  $("speed").addEventListener("change", () => post("/api/speed", { speed: Number($("speed").value) }).catch(() => {}));
  const es = new EventSource("/api/events");
  es.onmessage = (m) => {
    const e = JSON.parse(m.data);
    if (e.type === "start") resetRun(e);
    else if (e.type === "tick") onTick(e);
    else if (e.type === "end") onEnd(e);
  };
  const q = new URLSearchParams(location.search);
  if (q.get("scenario")) {
    sel.value = q.get("scenario");
    for (const [name, key] of [["detector", "detector"], ["ips", "ips"]]) {
      const v = q.get(key);
      const input = v && document.querySelector(`input[name="${name}"][value="${v}"]`);
      if (input) input.checked = true;
    }
    if (q.get("speed")) $("speed").value = q.get("speed");
    if (q.get("autostart")) startRun();
  }
}
boot();
