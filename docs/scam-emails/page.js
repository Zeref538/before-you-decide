{
  // The part after the last @, without the ">" that mail apps add at the end.
  const host = text => text.slice(text.lastIndexOf("@") + 1).trim().toLowerCase().replace(/[>\s.]+$/, "");
  // mail.paypal.com is PayPal. paypal.com.something.example is not.
  const belongs = (address, list) => list.some(real => address === real || address.endsWith("." + real));

  draw("tool", box => {
    const from = box.querySelector('[name="from"]');
    fill(box.querySelector('[name="brand"]'), rows("brands").map(r => r.brand).sort((a, b) => a.localeCompare(b)), "PayPal");
    from.addEventListener("focus", () => from.select());
    onPick(box, () => {
      const r = rows("brands").find(x => x.brand === picked(box, "brand"));
      const list = r.real_addresses.split(", "), text = from.value.trim(), where = host(text);
      const say = (big, bold, rest) => [el("p", { class: "big" }, big), el("p", { class: "say" }, el("b", {}, bold), " " + rest)];
      const known = `${r.brand}'s own addresses end in ${list.join(" or ")}.`;
      let parts;
      if (!text.includes("@") || !where.includes(".")) parts = say("Not yet", "Type the whole address.", "It has an @ in the middle and a dot near the end.");
      else if (belongs(where, list)) parts = say("It matches", "Still do not use the link.", `The address ends in ${r.brand}'s own name, but an address can be forged. Open the ${r.brand} app or type the website yourself.`);
      else parts = say("No match", "Do not click anything.", `This came from ${where}. ${known}`);
      box.querySelector(".out").replaceChildren(...parts,
        el("p", { class: "small muted" }, `Of ${num(r.emails)} scams that used the name ${r.brand}, ${num(r.fake_address)} came from another address. My list is short, and some companies have one address per country. If you are not sure, open the app.`));
    });
  });

  draw("c-brands", box => {
    const data = rows("brands");
    bars(box, data, { value: r => r.fake_address_pct, label: r => r.brand, show: r => pct(r.fake_address_pct), sub: r => `${num(r.fake_address)} of ${num(r.emails)} emails`, hi: () => true, min: 0, max: 100 });
    box.append(table(["Company", "Scam emails", "From another address", "The company's own addresses"], data.map(r => [r.brand, num(r.emails), num(r.fake_address), r.real_addresses])));
  });

  draw("c-checks", box => {
    const all = rows("checks_by_year"), years = uniq(all.map(r => r.year)), of = name => years.map(y => all.find(r => r.year === y && r.result === name).pct);
    lines(box, { x: years.map(String), ticks: years.map((_, i) => i), series: [{ name: "Passed at least one", y: of("Passed at least one"), hi: true }, { name: "Passed all three", y: of("Passed all three") }], fmt: v => pct(v), xhead: "Year", min: 0, max: 80, label: "Share of scam emails that passed security checks, by year" });
  });

  draw("c-starter", box => {
    const data = rows("sender_types").filter(r => r.sender === "Microsoft starter address");
    cols(box, data, { value: r => r.pct, label: r => String(r.year), show: r => pct(r.pct), sub: r => `${num(r.emails)} emails`, hi: r => r.year === 2026, max: 50 });
    box.append(table(["Year", "Emails", "From a starter address"], data.map(r => [r.year, num(r.emails), pct(r.pct, 1)])));
  });

  draw("c-themes", box => {
    const data = rows("themes").filter(r => r.year === 2026).sort((a, b) => b.pct - a.pct);
    bars(box, data, { value: r => r.pct, label: r => r.theme, show: r => pct(r.pct), hi: (r, i) => ["Prize or reward", "Act now"].includes(r.theme), min: 0 });
    box.append(table(["Words about", "Share of 2026 scams"], data.map(r => [r.theme, pct(r.pct, 1)])));
  });
}
