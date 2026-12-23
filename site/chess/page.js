{
  const share = (rating, behind, move) => rows("comebacks").find(r => r.rating === rating && r.behind === behind && r.move_number === +move);

  draw("tool", box => {
    fill(box.querySelector('[name="rating"]'), uniq(rows("comebacks").map(r => r.rating)), "1200 to 1599");
    fill(box.querySelector('[name="behind"]'), uniq(rows("comebacks").map(r => r.behind)), "5 to 9 points");
    onPick(box, () => {
      const r = share(picked(box, "rating"), picked(box, "behind"), picked(box, "move"));
      const out = box.querySelector(".out"), saved = Math.round(r.won_pct + r.drew_pct);
      out.replaceChildren(
        el("p", { class: "big" }, saved + " of 100"),
        el("p", { class: "say" }, el("b", {}, saved >= 10 ? "Play on." : "Your chance is small."),
          ` Players like you won ${num(r.won_pct)} and drew ${num(r.drew_pct)} of every 100 games from here.` +
          (saved >= 10 ? " Resigning gives all of those away." : " Playing on costs you only a few minutes.")));
      const d = el("div", { class: "chart" });
      out.append(d);
      dots(d, 100, saved, `${saved} of 100 games won or drawn`);
      out.append(el("p", { class: "small muted" }, `From ${num(r.games)} games in the same spot.`));
    });
  });

  draw("c-time", box => {
    const data = [...rows("time_losses")].sort((a, b) => a.tc_order - b.tc_order);
    const adds = r => !r.label.includes("+ 0 s");
    const words = r => r.label.replace(" + 0 s", "").replace(/ \+ (\d+) s/, ", +$1 sec a move");
    bars(box, data, { value: r => r.lost_on_time_pct, label: words, show: r => num(r.lost_on_time_pct), sub: r => `${num(r.games)} games`, hi: adds, min: 0 });
    box.prepend(legend([["Adds seconds each move", true], ["No extra time", false]]));
    box.append(table(["Clock", "Games in 2025", "Lost on time", "Games in 2026", "Lost on time"],
      data.map(r => [words(r), num(r.games), pct(r.lost_on_time_pct, 1), num(r.games_2026), pct(r.lost_on_time_pct_2026, 1)])));
  });

  draw("c-clock", box => {
    const card = box.closest(".tile") || box.parentElement;
    onPick(card, () => {
      const board = document.getElementById("even").checked ? "Even board" : "All games";
      const data = rows("clock_lead").filter(r => r.base === picked(card, "base") && r.board === board).sort((a, b) => a.lead_order - b.lead_order);
      cols(box, data, { value: r => r.points_per_100, label: r => r.clock_lead, show: r => num(r.points_per_100), sub: r => `${num(r.games)} games`, hi: r => r.lead_order === 4, max: 80 });
      box.append(el("p", { class: "small muted" }, "Time lead, as a share of the starting time"),
        table(["Time lead", "Games", "Points of 100"], data.map(r => [r.clock_lead, num(r.games), num(r.points_per_100, 1)])));
    });
  });

  draw("c-back", box => {
    const all = rows("comebacks").filter(r => r.move_number === 20);
    const names = uniq(all.map(r => r.rating)), gaps = uniq(all.map(r => r.behind));
    heat(box, { name: "Games won from behind at move 20", corner: "Rating", rows: names, cols: gaps.map(g => g.replace("checkmate", "mate")),
      cells: names.map(n => gaps.map(g => { const r = share(n, g, 20); return { value: r.won_pct, show: num(r.won_pct), sub: `${num(r.games)} games` }; })) });
  });

  draw("c-tilt", box => {
    const data = rows("after_losses");
    const short = r => `${r.speed === "Blitz" ? "Fast games (3 to 5 min)" : "Longer games (10 min and up)"}: ${r.situation.startsWith("After") ? "after two losses" : "any other time"}`;
    bars(box, data, { value: r => r.points_vs_expected_per_100, label: short, show: r => signed(r.points_vs_expected_per_100, 1, ""), sub: r => `${num(r.games)} games`, hi: r => r.situation.startsWith("After") });
    box.append(table(["Situation", "Games", "Points per 100 vs expected", "Could be off by"], data.map(r => [short(r), num(r.games), signed(r.points_vs_expected_per_100, 2, ""), "±" + num(r.margin_1_sd, 2)])));
  });
}
