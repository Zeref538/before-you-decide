draw("h-quakes", box => quakeMap(box, rows("earthquakes/strong_quakes"), { label: "World map of strong earthquakes since 2000", ratio: .4 }));

draw("h-ai", box => {
  const r = rows("ai-prices/cheapest_close")[0];
  bars(box, [[r.top_model, "The best one", r.top_price], [r.model, "Nearly as good", r.price], ["GLM-5.3-Flash", "Cheapest here", {{ai-prices/glm_price:3r}}]],
    { value: x => x[2], label: x => x[0], sub: x => x[1], show: x => "$" + x[2].toFixed(2), hi: x => x[2] > 10 });
});

draw("h-scam", box => dots(box, 100, {{scam-emails/brand_fake:0r}}, "{{scam-emails/brand_fake:0r}} of 100 used a fake address"));

draw("h-pay", box => ranges(box, rows("tech-pay/pay_by_years"), { low: r => r.low_quarter, high: r => r.high_quarter, middle: r => r.middle,
  label: r => r.years_of_work, show: r => "$" + num(r.middle), hi: r => r.years_order === 3 }));

draw("h-veg", box => bars(box, rows("wet-market/this_month"), { value: r => r.above_usual_pct, label: r => r.vegetable, show: r => signed(r.above_usual_pct, 0), hi: r => r.advice === "Skip" }));

draw("h-music", box => bars(box, rows("music/by_gap"), { value: r => r.stayed_30_days_pct, label: r => r.first_charted.slice(3), show: r => pct(r.stayed_30_days_pct), max: 60, hi: (r) => !r.first_charted.startsWith("1") }));

draw("h-chess", box => bars(box, rows("chess/time_losses").filter(r => r.label.endsWith("+ 0 s")), { value: r => r.lost_on_time_pct, label: r => r.base, show: r => pct(r.lost_on_time_pct), max: 60, hi: r => r.base === "1 min" || r.base === "3 min" }));

draw("h-jobs", box => cols(box, rows("tech-jobs/words_in_posts"), { value: r => r.pct, label: r => String(r.year), show: r => pct(r.pct), hi: r => r.year === 2026 }));
