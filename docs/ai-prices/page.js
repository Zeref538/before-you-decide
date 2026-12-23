{
  const money = v => "$" + (v % 1 && v < 10 ? num(v, 2) : num(v, v % 1 ? 1 : 0));
  const tasks = rows("cheapest_close").slice().sort((a, b) => a.task_order - b.task_order).map(r => r.task);

  draw("tool", box => {
    const budgets = uniq(rows("budget").slice().sort((a, b) => a.budget_order - b.budget_order).map(r => r.budget));
    fill(box.querySelector('[name="task"]'), tasks, "Everything");
    fill(box.querySelector('[name="budget"]'), budgets, "Under $1");
    onPick(box, () => {
      const out = box.querySelector(".out"), task = picked(box, "task"), budget = picked(box, "budget");
      const r = rows("budget").find(x => x.task === task && x.budget === budget);
      if (!r) return out.replaceChildren(el("p", { class: "big" }, "None yet"), el("p", { class: "say" }, el("b", {}, "Try a higher budget."), " No model with enough votes is this cheap for this job."));
      const wins = Math.round(r.wins_vs_top), close = rows("cheapest_close").find(x => x.task === task);
      const top = r.model === close.top_model;
      out.replaceChildren(el("p", { class: "big name" }, r.model),
        el("p", { class: "say" }, el("b", {}, top ? "The top model for this job." : wins >= 40 ? "Good enough to start with." : "Cheap, but you will notice."),
          ` It is made by ${r.maker} and costs ${money(r.price)}.` + (top ? ` ${close.model} costs ${money(close.price)} and still wins ${num(100 - close.top_wins)} of 100 votes against it.` : ` Against the top model it wins ${wins} of 100 votes. 50 would be a tie.`)));
      const d = el("div", { class: "chart" });
      out.append(d);
      dots(d, 100, wins, `${wins} of 100 votes won against the top model`);
    });
  });

  draw("c-map", box => {
    const card = box.closest(".tile") || box.parentElement, menu = card.querySelector('[name="task"]');
    if (menu) fill(menu, tasks, "Everything");
    onPick(card, () => {
      const task = menu ? menu.value : "Everything", close = rows("cheapest_close").find(r => r.task === task);
      const data = rows("models").filter(r => r.task === task).sort((a, b) => b.score - a.score);
      scatter(box, { points: data.map(r => ({ x: r.price, y: r.score, hi: r.value === "Best at its price", text: r.model === close.top_model || r.model === close.model ? r.model : "", dy: r.model === close.model ? 24 : -10, tip: `${r.model}: ${money(r.price)}, score ${num(r.score)}` })),
        legend: [["No cheaper model is liked more", true], ["Beaten by a cheaper one", false]], label: `Price and score of ${data.length} AI models for ${task}`,
        xticks: [0.05, 0.2, 1, 5, 20, 100], xfmt: v => "$" + v, xname: "Price for a million tokens",
        heads: ["Model", "Made by", "Price", "Score", "Votes"], body: data.filter(r => r.value === "Best at its price").map(r => [r.model, r.maker, money(r.price), num(r.score), num(r.votes)]) });
    });
  });

  draw("c-close", box => {
    const data = rows("cheapest_close").slice().sort((a, b) => b.times_cheaper - a.times_cheaper);
    bars(box, data, { value: r => r.times_cheaper, label: r => r.task, show: r => num(r.times_cheaper) + "x", sub: r => `${r.model}, ${money(r.price)}`, hi: () => true, min: 0 });
    box.append(table(["Job", "Cheaper model", "Price", "Top model", "Price", "Votes it wins of 100"], data.map(r => [r.task, r.model, money(r.price), r.top_model, money(r.top_price), num(100 - r.top_wins)])));
  });

  draw("c-budget", box => {
    const data = rows("budget").filter(r => r.task === "Everything").sort((a, b) => a.budget_order - b.budget_order);
    cols(box, data, { value: r => r.wins_vs_top, label: r => r.budget, show: r => num(r.wins_vs_top), sub: r => r.model, hi: r => r.budget === "Under $0.25", max: 60 });
    box.append(table(["Budget", "Best model", "Made by", "Price", "Votes won of 100"], data.map(r => [r.budget, r.model, r.maker, money(r.price), num(r.wins_vs_top, 1)])));
  });

  draw("c-top", box => {
    const data = rows("models").filter(r => r.task === "Everything").sort((a, b) => b.score - a.score).slice(0, 10);
    bars(box, data, { value: r => r.wins_vs_top, label: r => r.model, show: r => num(r.wins_vs_top), sub: r => money(r.price), hi: (r, i) => false, min: 0, max: 60 });
    box.append(table(["Model", "Made by", "Price", "Votes won of 100"], data.map(r => [r.model, r.maker, money(r.price), num(r.wins_vs_top, 1)])));
  });
}
