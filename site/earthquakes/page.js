{
  const inDays = d => d === 1 ? "1 day" : `${d} days`, long = d => new Date(d + "T00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  const next = rows("another_quake"), sizes = uniq(next.map(r => r.first_quake)), spans = uniq(next.map(r => r.within_days));

  draw("tool", box => {
    fill(box.querySelector("select"), sizes, "6.5 to 6.9");
    onPick(box, () => {
      const r = next.find(x => x.first_quake === picked(box, "size") && String(x.within_days) === picked(box, "days")), v = Math.round(r.pct);
      const [bold, rest] = v >= 50 ? ["Act as if it is coming.", "Get outside, away from walls, wires and the shore, and sleep somewhere safe."]
        : ["Do not relax yet.", "Keep shoes, water and a torch by the door, and know your way out."];
      const d = el("div", { class: "chart" });
      box.querySelector(".out").replaceChildren(el("p", { class: "big" }, `${v} of 100`), el("p", { class: "say" }, el("b", {}, bold), " " + rest), d,
        el("p", { class: "small muted" }, `Quakes like this that had another one of 5 or more within 100 km, in ${inDays(r.within_days)}. From ${num(r.quakes)} quakes.`));
      dots(d, 100, v, `${v} of 100 had another strong quake`);
    });
  });

  draw("c-map", box => {
    const card = box.closest(".tile"), near = card.querySelector(".near"), city = card.querySelector('[name="city"]'), until = card.querySelector('[name="until"]');
    const all = rows("cities"), name = c => `${c.city}, ${c.country}`, plain = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
    card.querySelector("datalist").append(...all.map(name).sort().map(value => el("option", { value })));
    const map = quakeMap(box, rows("strong_quakes"), { label: `World map of ${num(rows("strong_quakes").length)} strong earthquakes since 2000`, onSpot: (lon, lat) => {
      const far = c => { const dx = ((c.lon - lon + 540) % 360 - 180) * Math.cos(lat * Math.PI / 180); return dx * dx + (c.lat - lat) ** 2; };
      city.value = name(all.reduce((a, b) => far(b) < far(a) ? b : a)); look();
    } });
    const look = () => {
      const typed = plain(city.value), c = all.find(x => plain(name(x)) === typed) || all.find(x => plain(x.city) === typed);
      card.querySelector("output").textContent = until.value;
      map.set({ until: +until.value, spot: c || null });
      if (!c) return near.replaceChildren(el("p", { class: "say stop" }, el("b", {}, "Not on the list yet."), " Pick a bigger city near you, or tap the map."));
      const n = c.strong_quakes, times = (k, w) => `${num(k)} ${w}${k === 1 ? "" : "s"}`;
      const [bold, rest] = n >= 13 ? ["Be ready all year.", "Keep a bag packed, fix tall furniture to the wall and practise your way out."]
        : n ? ["It does happen here.", "Know your way out and keep water, a torch and shoes where you can reach them."]
        : ["None since 2000.", "That is good news, but 26 years is too short to promise anything."];
      near.replaceChildren(el("p", { class: "say" }, el("b", {}, bold), " " + rest),
        el("p", {}, n ? `${c.city} had ${times(n, "quake")} of 6 or more within 200 km, in ${times(c.years_with_one, "different year")} out of 26. The biggest was ${num(c.biggest, 1)} on ${long(c.biggest_day)}.` : `No quake of 6 or more came within 200 km of ${c.city} from 2000 to 2025.`));
    };
    card.addEventListener("input", look); look();
  });

  draw("c-next", box => {
    const cell = (s, d) => next.find(r => r.first_quake === s && r.within_days === d);
    heat(box, { name: "Chance of another strong quake", corner: "First quake", rows: sizes, cols: spans.map(inDays),
      cells: sizes.map(s => spans.map(d => { const r = cell(s, d); return { value: r.pct, show: pct(r.pct), sub: `${num(r.quakes)} quakes` }; })) });
  });

  draw("c-when", box => {
    const card = box.closest(".tile"); fill(card.querySelector("select"), sizes, "7 and up");
    onPick(card, () => {
      const data = rows("when_it_comes").filter(r => r.first_quake === picked(card, "size")).sort((a, b) => a.when_order - b.when_order);
      cols(box, data, { value: r => r.pct, label: r => r.when_felt, show: r => pct(r.pct), sub: r => `${num(r.later_quakes)} quakes`, hi: r => r === data[0], max: 50 });
    });
  });

  draw("c-bigger", box => {
    const after = r => r.situation === "After a strong quake", data = [...rows("as_big_or_bigger")].sort((a, b) => a.within_days - b.within_days || after(b) - after(a));
    bars(box, data, { value: r => r.pct, label: r => `Within ${inDays(r.within_days)}`, sub: r => after(r) ? "After a strong quake" : "Same place, random date", show: r => pct(r.pct, 1), hi: after, min: 0 });
    box.prepend(legend([["After a strong quake", true], ["Same place, random date", false]]));
  });

  draw("c-cities", box => {
    const data = rows("cities").slice(0, 8);
    bars(box, data, { value: r => r.strong_quakes, label: r => r.city, sub: r => r.country, show: r => num(r.strong_quakes), hi: r => r.strong_quakes >= data[1].strong_quakes, min: 0 });
  });
}
