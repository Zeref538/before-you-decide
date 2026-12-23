{
  const place = c => "the " + c, work = f => f.startsWith("IT") ? f : f.toLowerCase();
  const moved = v => Math.abs(v) < .5 ? "did not change" : `went ${v > 0 ? "up" : "down"} ${num(Math.abs(v))}%`;

  draw("tool", box => {
    fill(box.querySelector('[name="field"]'), uniq(rows("change").map(r => r.field)).sort(), "Software");
    onPick(box, () => {
      const here = rows("change").filter(r => r.country === picked(box, "land"));
      const r = here.find(x => x.field === picked(box, "field")), v = r.change_1y;
      const [bold, rest] = v > 5 ? ["Growing. Apply now.", "Companies are adding adverts, so more of them are looking at the same time."]
        : v < -5 ? ["Shrinking. Widen your search.", "Fewer adverts means more people for each one. Apply early, ask people you know, and look at a field next to yours."]
        : ["About flat. Stand out.", "Do not wait for a better month. Send fewer applications and fit each one to the job."];
      const best = [...here].sort((a, b) => b.change_1y - a.change_1y).slice(0, 3);
      box.querySelector(".out").replaceChildren(
        el("p", { class: "big" }, signed(v)),
        el("p", { class: "say" }, el("b", {}, bold), " " + rest),
        el("p", {}, `Adverts for ${work(r.field)} jobs in ${place(r.country)} ${moved(v)} in a year. Over three years they ${moved(r.change_3y)}.`),
        el("p", { class: "small muted" }, `Strongest there right now: ${best.map(b => `${work(b.field)} (${signed(b.change_1y)})`).join(", ")}.`));
    });
  });

  draw("c-months", box => {
    const card = box.closest(".tile"), all = rows("adverts_by_month"), months = uniq(all.map(r => r.month));
    const words = m => new Date(m + "T00:00").toLocaleDateString("en-GB", { month: "short", year: "numeric" });
    fill(card.querySelector("select"), uniq(all.map(r => r.field)).sort(), "Software");
    onPick(card, () => {
      const y = c => { const mine = new Map(all.filter(r => r.country === c && r.field === picked(card, "field")).map(r => [r.month, r.adverts])); return months.map(m => mine.get(m) ?? null); };
      lines(box, { x: months.map(words), xhead: "Month", series: [{ name: "United States", y: y("United States"), hi: true }, { name: "United Kingdom", y: y("United Kingdom") }],
        ticks: months.flatMap((m, i) => m.endsWith("-01-01") ? [i] : []), fmt: v => num(v), tip: v => num(v, 1), min: 0, height: 300, label: `Job adverts by month, ${picked(card, "field")}` });
    });
  });

  draw("c-change", box => {
    const card = box.closest(".tile");
    onPick(card, () => {
      const data = rows("change").filter(r => r.country === picked(card, "country")).sort((a, b) => b.change_1y - a.change_1y);
      bars(box, data, { value: r => r.change_1y, label: r => r.field, show: r => signed(r.change_1y), hi: r => r.change_1y > 0, min: -20, max: 46 });
      box.append(table(["Kind of work", "In one year", "In three years", "Level now (Feb 2020 = 100)"], data.map(r => [r.field, signed(r.change_1y, 1), signed(r.change_3y, 1), num(r.adverts_now, 1)])));
    });
  });

  const share = (word, year) => rows("words_in_posts").find(r => r.word === word && r.year === year), years = uniq(rows("words_in_posts").map(r => r.year));

  draw("c-ai", box => {
    const data = years.map(y => share("AI", y));
    cols(box, data, { value: r => r.pct, label: r => String(r.year), show: r => pct(r.pct), sub: r => `${num(r.posts)} posts`, hi: r => r.year === years.at(-1), max: 60 });
  });

  const words = (box, list) => {
    const data = list.map(w => ({ word: w, old: share(w, years[0]).pct, now: share(w, years.at(-1)).pct })).sort((a, b) => b.now - a.now);
    bars(box, data, { value: r => r.now, label: r => r.word, show: r => pct(r.now), sub: r => `${pct(r.old)} in ${years[0]}`, hi: r => r.now - r.old >= 1, min: 0 });
    box.append(table(["Word", ...years.map(String)], data.map(r => [r.word, ...years.map(y => pct(share(r.word, y).pct, 1))])));
  };
  draw("c-tools", box => words(box, ["Python", "TypeScript", "React", "SQL", "AWS", "Kubernetes", "Rust", "Go", "Java"]));
  draw("c-level", box => words(box, ["Senior", "Junior", "Visa"]));

  draw("c-where", box => lines(box, { x: years.map(String), ticks: years.map((_, i) => i), xhead: "Year", min: 0, max: 80, fmt: v => pct(v), tip: v => pct(v, 1), label: "Share of posts naming remote and on site work",
    series: [{ name: "Remote", y: years.map(y => share("Remote", y).pct), hi: true }, { name: "On site", y: years.map(y => share("On site", y).pct) }] }));
}
