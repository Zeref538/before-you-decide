{
  const where = document.getElementById("where"), chart = () => picked(where, "chart");
  const mine = name => rows(name).filter(r => r.chart === chart());
  const day = d => new Date(d + "T00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
  const month = d => new Date(d + "-01T00:00").toLocaleDateString("en-GB", { month: "short", year: "numeric" });
  const when = r => r.first_charted.slice(3);

  draw("tool", box => {
    fill(box.querySelector('[name="chart"]'), ["Whole world", "United States", "Philippines"], "Whole world");
    onPick(box, () => {
      const all = rows("by_gap").filter(r => r.chart === picked(box, "chart")), r = all.find(x => x.first_charted[0] === picked(box, "gap")), v = Math.round(r.stayed_30_days_pct);
      const [bold, rest] = r.first_charted[0] === "1" ? ["Do not relax yet.", "Most songs that start this fast are gone in a month. Spend your effort on weeks two to four."] : ["It is worth more of your time.", "People found this song and came back to it. Keep it in front of them."];
      const d = el("div", { class: "chart" });
      box.querySelector(".out").replaceChildren(el("p", { class: "big" }, `${v} of 100`), el("p", { class: "say" }, el("b", {}, bold), " " + rest), d,
        el("p", { class: "small muted" }, `Songs that spent 30 days or more on the chart, from ${num(r.songs)} songs like this.${r.songs < 50 ? " That is a small group, so read it as a rough guess." : ""}`));
      dots(d, 100, v, `${v} of 100 songs spent 30 days or more on the chart`);
    });
  });

  draw("c-stay", box => onPick(where, () => {
    const data = mine("survival"), days = uniq(data.map(r => r.day)), y = g => days.map(d => data.find(r => r.day === d && r.group_name === g).still_charting_pct);
    lines(box, { x: days.map(String), ticks: [0, 6, 29, 59, 89], xname: d => d + (d === "1" ? " day or more" : " days or more"), xhead: "Days", min: 0, max: 100, height: 300, fmt: v => pct(v), tip: v => pct(v, 1), label: `Songs that reached each number of days, ${chart()}`,
      series: [{ name: "Charted later", y: y("After 2 days"), hi: true }, { name: "Charted in the first 2 days", y: y("First 2 days") }] });
  }));

  const stay = (box, name, label, head) => onPick(where, () => {
    const data = mine(name);
    cols(box, data, { value: r => r.stayed_30_days_pct, label, show: r => pct(r.stayed_30_days_pct), sub: r => `${num(r.songs)} songs`, hi: r => r.stayed_30_days_pct === Math.max(...data.map(x => x.stayed_30_days_pct)), max: name === "by_gap" ? 85 : 50 });
    box.append(table([head, "Songs", "30 days or more"], data.map(r => [label(r), num(r.songs), pct(r.stayed_30_days_pct, 1)])));
  });
  draw("c-gap", box => stay(box, "by_gap", when, "First charted"));
  draw("c-once", box => stay(box, "songs_at_once", r => r.same_day_songs, "Songs that day"));

  draw("c-age", box => onPick(where, () => {
    const data = mine("song_age"), months = uniq(data.map(r => r.month)), y = a => months.map(m => data.find(r => r.month === m && r.song_age === a)?.share_of_streams_pct ?? null);
    lines(box, { x: months.map(m => month(m.slice(0, 7))), ticks: months.flatMap((_, i) => i % 6 === 1 ? [i] : []), xhead: "Month", min: 0, max: 80, fmt: v => pct(v), tip: v => pct(v, 1), label: `Share of plays by song age, ${chart()}`,
      series: [{ name: "Older than 18 months", y: y("Over 18 months"), hi: true }, { name: "First month", y: y("First month") }] });
  }));

  draw("c-xmas", box => onPick(where, () => {
    const data = mine("christmas");
    lines(box, { x: data.map(r => day(r.date)), ticks: data.flatMap((r, i) => /-(01|15)$/.test(r.date) ? [i] : []), xhead: "Day", min: 0, max: 80, height: 240, fmt: v => pct(v), tip: v => pct(v, 1), label: `Christmas share of plays, ${chart()}`,
      series: [{ name: "Christmas songs", y: data.map(r => r.christmas_share_pct), hi: true }] });
  }));
}
