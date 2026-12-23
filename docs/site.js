/* Shared by every page: theme button, Simple/Technical switch, chapter rail, border glow, dot field. */
const root = document.documentElement;
const keep = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };
const kept = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };

function setView(v) {
  root.dataset.view = v;
  document.getElementById("m-plain").setAttribute("aria-pressed", v === "plain");
  document.getElementById("m-expert").setAttribute("aria-pressed", v === "expert");
  keep("byd-view", v);
}
if (document.getElementById("m-plain")) {
  document.getElementById("m-plain").addEventListener("click", () => setView("plain"));
  document.getElementById("m-expert").addEventListener("click", () => setView("expert"));
  if (kept("byd-view")) setView(kept("byd-view"));
}

document.getElementById("theme").addEventListener("click", () => {
  const cur = root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  root.dataset.theme = cur === "dark" ? "light" : "dark";
  keep("byd-theme", root.dataset.theme);
});

// Chapter rail: built from each section's label, current one highlighted.
(() => {
  const rail = document.querySelector(".rail");
  if (!rail) return;
  const links = [...document.querySelectorAll("main section[id]")].map(sec => {
    const a = document.createElement("a");
    const no = document.createElement("span");
    no.textContent = sec.querySelector(".console-head .step-no").textContent.trim();
    a.href = "#" + sec.id;
    a.append(no, sec.querySelector(".console-head .caps").textContent.trim());
    rail.appendChild(a);
    return [sec, a];
  });
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    links.forEach(([sec, a]) => a.setAttribute("aria-current", sec === e.target));
  }), { rootMargin: "-45% 0px -50% 0px" });
  links.forEach(([sec]) => io.observe(sec));
})();

// Border glow: same maths as the portfolio's BorderGlow.jsx.
document.querySelectorAll(".console").forEach(card => {
  card.prepend(Object.assign(document.createElement("span"), { className: "edge-light" }));
  card.addEventListener("pointermove", e => {
    const r = card.getBoundingClientRect();
    const dx = e.clientX - r.left - r.width / 2, dy = e.clientY - r.top - r.height / 2;
    const edge = Math.min(Math.max(Math.abs(dx) / (r.width / 2), Math.abs(dy) / (r.height / 2)), 1);
    let angle = Math.atan2(dy, dx) * 180 / Math.PI + 90;
    if (angle < 0) angle += 360;
    card.style.setProperty("--edge", (edge * 100).toFixed(1));
    card.style.setProperty("--angle", angle.toFixed(1) + "deg");
  });
});

// Dot field: dots grow, take the project colour and lean toward the pointer. Sleeps when the pointer is still.
(() => {
  const canvas = document.querySelector(".dot-field");
  const ctx = canvas.getContext("2d");
  const dpr = Math.min(devicePixelRatio || 1, 2), GAP = 22, RADIUS = 140;
  let dots = [], mouse = { x: -9999, y: -9999 }, raf = null, idle = 0, colours;
  const readColours = () => {
    const cs = getComputedStyle(root);
    colours = { dot: cs.getPropertyValue("--dot").trim(), hot: cs.getPropertyValue("--proj").trim() };
  };
  const build = () => {
    canvas.width = innerWidth * dpr; canvas.height = innerHeight * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    dots = [];
    for (let x = GAP / 2; x < innerWidth; x += GAP)
      for (let y = GAP / 2; y < innerHeight; y += GAP) dots.push({ ox: x, oy: y, x, y });
  };
  const draw = () => {
    ctx.clearRect(0, 0, innerWidth, innerHeight);
    let moving = false;
    for (const d of dots) {
      const dx = mouse.x - d.ox, dy = mouse.y - d.oy, dist = Math.hypot(dx, dy);
      const t = dist < RADIUS ? 1 - dist / RADIUS : 0;
      const tx = d.ox + dx * 0.08 * t, ty = d.oy + dy * 0.08 * t;
      d.x += (tx - d.x) * 0.2; d.y += (ty - d.y) * 0.2;
      if (Math.abs(tx - d.x) > 0.05 || Math.abs(ty - d.y) > 0.05) moving = true;
      ctx.globalAlpha = t ? 0.35 + t * 0.65 : 1;
      ctx.fillStyle = t ? colours.hot : colours.dot;
      ctx.beginPath(); ctx.arc(d.x, d.y, 1 + t, 0, 7); ctx.fill();
    }
    ctx.globalAlpha = 1;
    idle = mouse.x === -9999 && !moving ? idle + 1 : 0;
    raf = idle > 30 ? null : requestAnimationFrame(draw);
  };
  const wake = () => { if (raf === null) raf = requestAnimationFrame(draw); };
  readColours(); build(); draw();
  addEventListener("resize", () => { build(); wake(); });
  new MutationObserver(() => { readColours(); wake(); }).observe(root, { attributes: true, attributeFilter: ["data-theme"] });
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  addEventListener("pointermove", e => { mouse.x = e.clientX; mouse.y = e.clientY; wake(); }, { passive: true });
  document.addEventListener("pointerleave", () => { mouse.x = mouse.y = -9999; });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) wake(); });
})();
