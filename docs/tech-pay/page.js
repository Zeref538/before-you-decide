{
  const pay = rows("pay_by_years"), lands = uniq(pay.map(r => r.country)).sort();
  const cash = (v, currency) => new Intl.NumberFormat("en-US", { style: "currency", currency, maximumFractionDigits: 0 }).format(v);

  draw("tool", box => {
    const land = box.querySelector('[name="land"]'), years = box.querySelector('[name="years"]');
    const refill = () => { const mine = pay.filter(r => r.country === land.value).map(r => r.years_of_work); fill(years, mine, mine.includes(years.value) ? years.value : mine[0]); };
    fill(land, lands, "United States"); fill(years, uniq(pay.filter(r => r.country === "United States").map(r => r.years_of_work)), "0 to 2 years");
    land.addEventListener("change", refill);
    onPick(box, () => {
      const r = pay.find(x => x.country === land.value && x.years_of_work === years.value); if (!r) return;
      const m = v => cash(v, r.currency);
      box.querySelector(".out").replaceChildren(
        el("p", { class: "big" }, m(r.middle)),
        el("p", { class: "say" }, el("b", {}, `Ask for ${m(r.middle)} to ${m(r.high_quarter)}.`), ` Do not go below ${m(r.low_quarter)} without a good reason. Three in four people like you earn more than that.`),
        el("p", { class: "small muted" }, `The big number is the middle person: half earn more, half earn less. Yearly pay before tax, from ${num(r.people)} people.${r.people < 50 ? " That is a small group, so read it as a rough guess." : ""}`));
    });
  });

  draw("c-years", box => {
    const card = box.closest(".tile"); fill(card.querySelector("select"), lands, "United States");
    onPick(card, () => {
      const data = pay.filter(r => r.country === picked(card, "land")), m = r => v => cash(v, r.currency);
      ranges(box, data, { low: r => r.low_quarter, high: r => r.high_quarter, middle: r => r.middle, label: r => r.years_of_work, show: r => m(r)(r.middle), sub: r => `${num(r.people)} people`, hi: () => true });
      box.append(table(["Years of work", "People", "A quarter earn less than", "Middle", "A quarter earn more than"], data.map(r => [r.years_of_work, num(r.people), ...[r.low_quarter, r.middle, r.high_quarter].map(m(r))])));
    });
  });

  draw("c-skills", box => {
    const weak = r => r.lowest_pct >= 0 ? r.lowest_pct : r.highest_pct, all = rows("skill_verdict");
    const data = all.filter(r => r.verdict !== "Mixed" || ["Python", "TypeScript"].includes(r.skill)).sort((a, b) => weak(b) - weak(a));
    bars(box, data, { value: weak, label: r => r.skill, sub: r => `${signed(r.lowest_pct)} to ${signed(r.highest_pct)}`, show: r => signed(weak(r)), hi: r => r.verdict.startsWith("Paid more"), min: -15, max: 15 });
    box.append(table(["Skill", "Lowest", "Highest", "Result", "Same with the same job title?"], all.map(r => [r.skill, signed(r.lowest_pct), signed(r.highest_pct), r.verdict, r.holds_with_same_job])));
  });

  draw("c-jobs", box => {
    const where = document.getElementById("where");
    onPick(where, () => {
      const all = rows("jobs").filter(r => r.country === picked(where, "country")).sort((a, b) => b.vs_same_years_pct - a.vs_same_years_pct);
      bars(box, all.length > 12 ? [...all.slice(0, 6), ...all.slice(-6)] : all, { value: r => r.vs_same_years_pct, label: r => r.job, sub: r => `${num(r.people)} people`, show: r => signed(r.vs_same_years_pct), hi: r => r.vs_same_years_pct > 0 });
      if (all.length > 12) box.append(el("p", { class: "small muted" }, `The six highest and the six lowest of ${all.length} jobs. All of them are in the numbers below.`));
      box.append(table(["Job", "People", "Same years of work", "Middle pay"], all.map(r => [r.job, num(r.people), signed(r.vs_same_years_pct), num(r.middle)])));
    });
  });
  draw("c-place", box => {
    const all = rows("work_place"), data = ["Fully in the office", "Remote"].flatMap(w => all.filter(r => r.work_place === w));
    bars(box, data, { value: r => r.vs_same_years_pct, label: r => r.work_place, sub: r => `${r.country}, ${num(r.people)} people`, show: r => signed(r.vs_same_years_pct), hi: r => r.vs_same_years_pct > 0, min: -12, max: 6 });
    box.append(table(["Country", "Work place", "People", "Same years of work", "Same years and job title"], all.map(r => [r.country, r.work_place, num(r.people), signed(r.vs_same_years_pct), signed(r.vs_same_years_and_job_pct)])));
  });
}
