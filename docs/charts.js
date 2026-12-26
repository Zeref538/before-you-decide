/* Small charts with no library. Every value drawn comes from DATA (data.js), which build.py makes from the tables in data/.
   One thing per chart wears the project colour; the rest is grey. */
const el = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined && v !== false) n.setAttribute(k, v === true ? "" : v);
  n.append(...kids.flat().filter(k => k !== null && k !== undefined));
  return n;
};
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const rows = name => DATA.tables[name].rows.map(r => Object.fromEntries(DATA.tables[name].cols.map((c, i) => [c, r[i]])));
const N = key => DATA.numbers[key];
const num = (v, d = 0) => Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (v, d = 0) => num(v, d) + "%";
const signed = (v, d = 0, unit = "%") => (v > 0 ? "+" : v < 0 ? "\u2212" : "") + num(Math.abs(v), d) + unit;
const uniq = a => [...new Set(a)];
const draw = (id, fn) => { const box = document.getElementById(id); if (box) fn(box); };

/* controls: a <select>, or a row of radio buttons; both call back with the picked value */
function fill(select, items, picked) {
  select.replaceChildren(...items.map(i => el("option", { value: i, selected: i === picked }, String(i))));
}
const picked = (box, name) => (box.querySelector(`input[name="${name}"]:checked`) || box.querySelector(`select[name="${name}"]`)).value;
function onPick(box, fn) { box.addEventListener("change", fn); box.addEventListener("input", fn); fn(); }

/* one tooltip for the whole page, for mouse and keyboard */
const tipBox = el("div", { id: "tip", role: "status", hidden: true });
document.body.append(tipBox);
function showTip(text, x, y) {
  tipBox.textContent = text;
  tipBox.hidden = false;
  const w = tipBox.offsetWidth, h = tipBox.offsetHeight;
  tipBox.style.left = Math.max(8, Math.min(x + 14, innerWidth - w - 8)) + "px";
  tipBox.style.top = (y - h - 14 < 8 ? y + 18 : y - h - 14) + "px";
}
const hideTip = () => { tipBox.hidden = true; };
addEventListener("scroll", hideTip, { passive: true });

/* the numbers behind a chart, as a table */
function table(heads, body) {
  return el("details", { class: "numbers" }, el("summary", {}, "See the numbers"),
    el("div", { class: "scroll", tabindex: 0, role: "region", "aria-label": "Numbers behind the chart" },
      el("table", {}, el("thead", {}, el("tr", {}, heads.map(h => el("th", { scope: "col" }, h)))),
        el("tbody", {}, body.map(r => el("tr", {}, r.map((c, i) => el(i ? "td" : "th", { scope: i ? null : "row" }, String(c)))))))));
}
const legend = items => el("p", { class: "legend" }, items.map(([name, on, extra]) =>
  el("span", {}, el("i", { class: on ? "on" : "" }), name, extra ? el("b", {}, extra) : null)));

/* sideways bars; values below zero grow left from a shared zero line */
function bars(box, data, o) {
  const v = data.map(o.value), lo = Math.min(0, o.min ?? 0, ...v), hi = Math.max(0, o.max ?? 0, ...v), span = hi - lo || 1;
  box.replaceChildren(el("ul", { class: "bars" + (lo < 0 ? " signed" : "") + (o.wide ? " wide" : "") }, data.map((r, i) =>
    el("li", { class: o.hi && o.hi(r) ? "on" : "" },
      el("span", {}, o.label(r), o.sub ? el("small", {}, o.sub(r)) : null),
      el("i", { style: `--zero:${(-lo / span * 100).toFixed(2)}%` },
        el("u", { class: v[i] < 0 ? "neg" : "", style: `left:${((Math.min(v[i], 0) - lo) / span * 100).toFixed(2)}%;width:${(Math.abs(v[i]) / span * 100).toFixed(2)}%` })),
      el("b", {}, o.show(r))))));
}

/* standing columns */
function cols(box, data, o) {
  const top = o.max ?? Math.max(...data.map(o.value));
  box.replaceChildren(el("ul", { class: "cols", style: `--n:${data.length}` }, data.map(r =>
    el("li", { class: o.hi && o.hi(r) ? "on" : "", style: `--h:${(o.value(r) / top * 100).toFixed(2)}` },
      el("b", {}, o.show(r)), el("i"),
      el("span", {}, o.label(r)), o.sub ? el("small", {}, o.sub(r)) : null))));
}

/* low to high, with a mark at the middle */
function ranges(box, data, o) {
  const top = o.max ?? Math.max(...data.map(o.high));
  box.replaceChildren(el("ul", { class: "bars ranges" }, data.map(r =>
    el("li", { class: o.hi && o.hi(r) ? "on" : "" },
      el("span", {}, o.label(r), o.sub ? el("small", {}, o.sub(r)) : null),
      el("i", {}, el("u", { style: `left:${(o.low(r) / top * 100).toFixed(2)}%;width:${((o.high(r) - o.low(r)) / top * 100).toFixed(2)}%` }),
        el("em", { style: `left:${(o.middle(r) / top * 100).toFixed(2)}%` })),
      el("b", {}, o.show(r))))));
}

/* a table whose cells get darker as the value grows */
function heat(box, o) {
  const top = Math.max(...o.cells.flat().map(c => c.value));
  box.replaceChildren(el("div", { class: "scroll", tabindex: 0, role: "region", "aria-label": o.name }, el("table", { class: "heat" },
    el("thead", {}, el("tr", {}, el("th", { scope: "col" }, o.corner), o.cols.map(c => el("th", { scope: "col" }, c)))),
    el("tbody", {}, o.rows.map((r, i) => el("tr", {}, el("th", { scope: "row" }, r),
      o.cells[i].map(c => el("td", { style: `--a:${(c.value / top * 60).toFixed(0)}%` },
        el("b", {}, c.show), el("small", {}, c.sub)))))))));
}

/* a grid of dots, some filled */
function dots(box, total, filled, label) {
  box.replaceChildren(el("div", { class: "dots", role: "img", "aria-label": label },
    Array.from({ length: total }, (_, i) => el("i", { class: i < filled ? "on" : "" }))));
}

/* redraw at the real width, so text never shrinks on a phone */
function fit(box, height, paint) {
  const holder = el("div", { class: "plot", style: `min-height:${height}px;max-height:${Math.round(height * 2.2)}px` });
  box.append(holder);
  new ResizeObserver(() => { const w = Math.round(holder.clientWidth); if (w && (w !== holder.w || Math.abs(holder.clientHeight - holder.h) > 1)) { holder.w = w; holder.h = holder.clientHeight; paint(holder, w, holder.clientHeight); } }).observe(holder);
}
const nice = (lo, hi, n = 4) => {
  const raw = (hi - lo) / n, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(m => m * p).find(s => s >= raw);
  const out = []; for (let t = Math.ceil(lo / step) * step; t <= hi + step * 1e-6; t += step) out.push(+t.toFixed(6));
  return out;
};

/* A run of points as one smooth curve. Each control point is clamped between its
   two ends, so the curve never rises above or dips below the real numbers. */
function curve(p) {
  const f = q => q[0].toFixed(1) + " " + q[1].toFixed(1);
  if (!p.length) return "";
  if (p.length < 3) return p.map((q, i) => (i ? "L" : "M") + f(q)).join("");
  const hold = (y, a, b) => Math.max(Math.min(a, b), Math.min(Math.max(a, b), y));
  let d = "M" + f(p[0]);
  for (let i = 0; i < p.length - 1; i++) {
    const p0 = p[i - 1] || p[i], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2] || p2;
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, hold(p1[1] + (p2[1] - p0[1]) / 6, p1[1], p2[1])];
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, hold(p2[1] - (p3[1] - p1[1]) / 6, p1[1], p2[1])];
    d += "C" + f(c1) + " " + f(c2) + " " + f(p2);
  }
  return d;
}

/* lines over time, with a hair line that follows the pointer or the arrow keys */
function lines(box, o) {
  const all = o.series.flatMap(s => s.y).filter(v => v !== null);
  const lo = o.min ?? Math.min(...all), hi = o.max ?? Math.max(...all), ticks = nice(lo, hi), n = o.x.length;
  box.replaceChildren(o.bare || o.series.length < 2 ? "" : legend(o.series.map(s => [s.name, s.hi, s.end])));
  fit(box, o.height || 260, (holder, W, H) => {
    const L = o.bare ? 2 : 44, R = 10, T = 12, B = o.bare ? 4 : 26;
    const X = i => L + (W - L - R) * i / (n - 1), Y = v => T + (H - T - B) * (1 - (v - lo) / (hi - lo));
    const path = s => {
      let d = "", run = [];
      const flush = () => { d += curve(run); run = []; };
      s.y.forEach((v, i) => { if (v === null) { flush(); return; } run.push([X(i), Y(v)]); });
      flush();
      return d;
    };
    const marks = o.bare ? [] : o.ticks.filter((t, k) => W > 520 || k % 2 === 0 || o.ticks.length < 5);
    holder.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.label)}" ${o.bare ? "" : 'tabindex="0"'}>` +
      (o.bare ? "" : ticks.map(t => `<line class="grid" x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}"/><text class="tick" x="${L - 8}" y="${Y(t) + 4}" text-anchor="end">${esc(o.fmt(t))}</text>`).join("")) +
      marks.map(i => `<text class="tick" x="${X(i)}" y="${H - 6}" text-anchor="${i === 0 ? "start" : i === n - 1 ? "end" : "middle"}">${esc(o.x[i])}</text>`).join("") +
      [...o.series].sort((a, b) => !!a.hi - !!b.hi).map(s => `<path class="line${s.hi ? " on" : ""}" d="${path(s)}"/>`).join("") +
      `<line class="hair" y1="${T}" y2="${H - B}" x1="-9" x2="-9"/>` + o.series.map(s => `<circle class="dot${s.hi ? " on" : ""}" r="4.5" cx="-9" cy="-9"/>`).join("") + "</svg>";
    if (o.bare) return;
    const svg = holder.firstChild, hair = svg.querySelector(".hair"), spots = [...svg.querySelectorAll(".dot")];
    let at = n - 1;
    const go = (i, x, y) => {
      at = Math.max(0, Math.min(n - 1, i));
      svg.classList.add("hot"); hair.setAttribute("x1", X(at)); hair.setAttribute("x2", X(at));
      o.series.forEach((s, k) => { const v = s.y[at]; spots[k].setAttribute("cx", v === null ? -9 : X(at)); spots[k].setAttribute("cy", v === null ? -9 : Y(v)); });
      const r = svg.getBoundingClientRect();
      showTip([(o.xname || String)(o.x[at]), ...o.series.filter(s => s.y[at] !== null).map(s => `${s.name}: ${(o.tip || o.fmt)(s.y[at])}`)].join("\n"), x ?? r.left + X(at), y ?? r.top + H / 2);
    };
    const off = () => { hideTip(); svg.classList.remove("hot"); hair.setAttribute("x1", -9); hair.setAttribute("x2", -9); spots.forEach(c => c.setAttribute("cx", -9)); };
    svg.addEventListener("pointermove", e => go(Math.round((e.clientX - svg.getBoundingClientRect().left - L) / (W - L - R) * (n - 1)), e.clientX, e.clientY));
    svg.addEventListener("pointerleave", off);
    svg.addEventListener("focus", () => { if (svg.matches(":focus-visible")) go(at); });
    svg.addEventListener("blur", off);
    svg.addEventListener("keydown", e => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) { e.preventDefault(); go(at + d); } });
  });
  if (!o.bare) box.append(table([o.xhead || "", ...o.series.map(s => s.name)],
    o.x.map((x, i) => [(o.xname || String)(x), ...o.series.map(s => s.y[i] === null ? "" : (o.tip || o.fmt)(s.y[i]))])));
}

/* dots on a price scale that multiplies by ten at each step */
function scatter(box, o) {
  const pts = [...o.points].sort((a, b) => a.x - b.x);
  const lx = Math.log10(Math.min(...pts.map(p => p.x))) - .08, hx = Math.log10(Math.max(...pts.map(p => p.x))) + .08;
  const ly = Math.min(...pts.map(p => p.y)), hy = Math.max(...pts.map(p => p.y)), pad = (hy - ly) * .06;
  box.replaceChildren(legend(o.legend));
  fit(box, o.height || 340, (holder, W, H) => {
    const L = 48, R = 12, T = 12, B = 44;
    const X = v => L + (W - L - R) * (Math.log10(v) - lx) / (hx - lx), Y = v => T + (H - T - B) * (1 - (v - ly + pad) / (hy - ly + 2 * pad));
    holder.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.label)}" tabindex="0">` +
      nice(ly, hy).map(t => `<line class="grid" x1="${L}" x2="${W - R}" y1="${Y(t)}" y2="${Y(t)}"/><text class="tick" x="${L - 8}" y="${Y(t) + 4}" text-anchor="end">${num(t)}</text>`).join("") +
      o.xticks.filter(t => Math.log10(t) >= lx && Math.log10(t) <= hx).map(t => `<text class="tick" x="${X(t)}" y="${H - 24}" text-anchor="middle">${esc(o.xfmt(t))}</text>`).join("") +
      `<text class="tick" x="${W - R}" y="${H - 6}" text-anchor="end">${esc(o.xname)}</text>` +
      [...pts].sort((a, b) => !!a.hi - !!b.hi).map(p => `<circle class="pt${p.hi ? " on" : ""}" cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="${p.hi ? 5.5 : 4}"/>`).join("") +
      pts.filter(p => p.text).map(p => { const right = X(p.x) > W - 170; return `<text class="name" x="${X(p.x) + (right ? -9 : 9)}" y="${Y(p.y) + (p.dy || -8)}" text-anchor="${right ? "end" : "start"}">${esc(p.text)}</text>`; }).join("") +
      `<circle class="ring" r="9" cx="-20" cy="-20"/></svg>`;
    const svg = holder.firstChild, ring = svg.querySelector(".ring");
    let at = -1;
    const go = (i, x, y) => {
      at = (i + pts.length) % pts.length; const p = pts[at], r = svg.getBoundingClientRect();
      svg.classList.add("hot"); ring.setAttribute("cx", X(p.x)); ring.setAttribute("cy", Y(p.y));
      showTip(p.tip, x ?? r.left + X(p.x), y ?? r.top + Y(p.y));
    };
    const off = () => { hideTip(); svg.classList.remove("hot"); ring.setAttribute("cx", -20); };
    svg.addEventListener("pointermove", e => {
      const r = svg.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top;
      let best = -1, near = 32 ** 2;
      pts.forEach((p, i) => { const d = (X(p.x) - mx) ** 2 + (Y(p.y) - my) ** 2; if (d < near) { near = d; best = i; } });
      best < 0 ? off() : go(best, e.clientX, e.clientY);
    });
    svg.addEventListener("pointerleave", off);
    svg.addEventListener("focus", () => { if (svg.matches(":focus-visible")) go(Math.max(at, 0)); });
    svg.addEventListener("blur", off);
    svg.addEventListener("keydown", e => { const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (d) { e.preventDefault(); go(at + d); } });
  });
  box.append(table(o.heads, o.body));
}

/* world map with the Pacific in the middle; LAND comes from land.js */
function quakeMap(box, quakes, o = {}) {
  const canvas = el("canvas", { role: "img", "aria-label": o.label }), MID = 160, TOP = 78, LOW = -58;
  box.replaceChildren(canvas);
  const state = { until: Infinity, spot: null };
  let W = 0, H = 0;
  const X = lon => (((lon - MID + 540) % 360) / 360) * W, Y = lat => (TOP - lat) / (TOP - LOW) * H;
  const paint = () => {
    if (!W) return;
    const cs = getComputedStyle(canvas), ctx = canvas.getContext("2d"), dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = W * dpr; canvas.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = cs.getPropertyValue("--land").trim();
    for (const ring of LAND) for (const turn of [-360, 0, 360]) {
      ctx.beginPath();
      for (let i = 0; i < ring.length; i += 2) ctx.lineTo((ring[i] + turn - MID + 180) / 360 * W, Y(ring[i + 1]));
      ctx.fill();
    }
    ctx.fillStyle = cs.getPropertyValue("--spot").trim();
    const size = Math.max(.7, W / 1000);
    for (const q of quakes) {
      if (q.year > state.until) continue;
      ctx.globalAlpha = q.mag >= 7 ? .8 : .42;
      ctx.beginPath(); ctx.arc(X(q.lon), Y(q.lat), size * (q.mag >= 7 ? 4 : 2), 0, 7); ctx.fill();
    }
    ctx.globalAlpha = 1;
    if (state.spot) {
      ctx.strokeStyle = cs.getPropertyValue("--ink").trim(); ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(X(state.spot.lon), Y(state.spot.lat), 11, 0, 7); ctx.stroke();
    }
  };
  new ResizeObserver(() => { const w = Math.round(box.clientWidth); if (w && w !== W) { W = w; H = Math.round(w * (o.ratio || .44)); canvas.style.height = H + "px"; paint(); } }).observe(box);
  new MutationObserver(paint).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", paint);
  if (o.onSpot) canvas.addEventListener("click", e => {
    const r = canvas.getBoundingClientRect();
    o.onSpot((e.clientX - r.left) / r.width * 360 + MID - 180, TOP - (e.clientY - r.top) / r.height * (TOP - LOW));
  });
  return { set: s => { Object.assign(state, s); paint(); } };
}
