{
  const now = rows("this_month"), peso = v => "₱" + num(v, 2), low = s => s[0].toLowerCase() + s.slice(1);
  const monthName = d => new Date(d + "T00:00").toLocaleDateString("en-GB", { month: "short", year: "numeric" });
  const and = list => list.length < 2 ? list.join("") : list.slice(0, -1).join(", ") + " and " + list.at(-1);

  draw("tool", box => {
    const places = uniq(now.map(r => r.province)).sort();
    fill(box.querySelector("select"), places, places[0]);
    onPick(box, () => {
      const mine = now.filter(r => r.province === picked(box, "province")).sort((a, b) => b.above_usual_pct - a.above_usual_pct);
      const skip = mine.filter(r => r.advice === "Skip"), buy = mine.filter(r => r.advice !== "Skip");
      const gap = v => Math.abs(v) < .5 ? "at the usual price" : `${num(Math.abs(v))}% ${v > 0 ? "above" : "below"} usual`;
      box.querySelector(".out").replaceChildren(
        el("p", { class: "big name" }, "Skip " + and(skip.map(r => low(r.vegetable)))),
        el("ul", { class: "plain" }, skip.map(r => el("li", {}, el("b", {}, r.full_name), ` ${peso(r.price)} a kilo, usually ${peso(r.usual_price)}. That is ${gap(r.above_usual_pct)}.`))),
        el("p", { class: "say" }, el("b", {}, "Buy the rest."), ` ${and(buy.map(r => low(r.vegetable)))}.`.replace(/^ ./, s => s.toUpperCase())),
        el("p", { class: "small muted" }, `Best deal there: ${low(buy.at(-1).vegetable)}, ${gap(buy.at(-1).above_usual_pct)}. The usual price is the middle price of the past 12 months.`));
    });
  });

  draw("c-plans", box => {
    const data = [...rows("plans")].sort((a, b) => b.saved_pct - a.saved_pct);
    bars(box, data, { value: r => r.saved_pct, label: r => r.plan, sub: r => r.places ? `cheaper in ${r.places_ahead} of ${r.places} places` : "same vegetables, older prices", show: r => signed(r.saved_pct, 1), hi: r => r.kind === "Swap", min: -1.5, max: 7 });
    box.prepend(legend([["Skip what jumped in price", true], ["Other plans", false]]));
  });

  draw("c-onion", box => bars(box, rows("onion_trap"), { value: r => r.saved_pct, label: r => r.years.split(",")[0], sub: r => r.years.split(", ")[1], show: r => signed(r.saved_pct, 1), hi: r => r.saved_pct > 0, min: -3, max: 3 }));

  draw("c-bill", box => {
    const all = rows("bill_by_month"), months = uniq(all.map(r => r.month)), y = p => months.map(m => all.find(r => r.month === m && r.plan === p)?.bill ?? null);
    lines(box, { x: months.map(monthName), ticks: months.flatMap((m, i) => /-(01|07)-01$/.test(m) ? [i] : []), xhead: "Month", fmt: v => num(v), tip: v => num(v, 1), label: "Vegetable bill by month",
      series: [{ name: "Skip the 2 priciest", y: y("Skip the 2 priciest"), hi: true }, { name: "Buy all 8 the same", y: y("Buy all 8 the same") }] });
  });

  draw("c-skip", box => {
    const data = uniq(now.map(r => r.vegetable)).map(v => { const mine = now.filter(r => r.vegetable === v); return { v, n: mine.filter(r => r.advice === "Skip").length, of: mine.length }; }).sort((a, b) => b.n - a.n);
    bars(box, data, { value: r => r.n, label: r => r.v, sub: r => `listed in ${r.of} provinces`, show: r => num(r.n), hi: r => r.n >= data[1].n, min: 0 });
  });
}
