import json, pathlib
from pbip import *

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data" / "scam-emails"
N = json.loads((D / "numbers.json").read_text(encoding="utf-8"))
v, n = lambda k: whole(N[k]["value"]), lambda k: f"{N[k]['n']:,}"
r = Report(ROOT / "powerbi", "scam-emails")
r.table(D / "brands.csv", formats={"fake_address_pct": "0"})
r.table(D / "checks_by_year.csv", formats={"pct": "0"})
r.table(D / "sender_types.csv", formats={"pct": "0"}, keep=lambda x: x["sender"] == "Microsoft starter address")
words = r.table(D / "themes.csv", formats={"pct": "0"})
r.picker("pick", "year", [2023, 2024, 2025, 2026], [words])
r.head("Is this email a scam?",
       f"Read what comes after the @. When a scam used the name of a known company, {v('brand_fake')}% did not come from that company's address ({n('brand_fake')} emails). Open the app or type the website yourself.",
       f"Trusting the name you see, or a message that says it passed a security check. {v('one_pass_2026')}% of the 2026 scams passed at least one check ({n('one_pass_2026')} emails).",
       f"{v('emails'):,} real scam emails caught by trap inboxes, 2023 to 2026. Source: Phishing Pot, CC BY-NC 4.0, counted by me. A careful scam written for one person is probably missing here, and there was no pile of ordinary emails to compare with.",
       ("pick.year", 2026, "Which year for the words chart?"))
r.chart(16, 194, 576, 360, "bar", "The name is a known company. The address is not (% of scams)", "brands.brand", "sum:brands.fake_address_pct", label="From another address %", sort=("sum:brands.fake_address_pct", "Descending"), low=0, high=110, tips=[("sum:brands.emails", "Scam emails with this name")])
r.chart(608, 194, 576, 360, "line", "Two in three scams pass a security check (% of scams)", "checks_by_year.year", "sum:checks_by_year.pct", label="% of scams", series="checks_by_year.result", colors={"Passed at least one": COLOR, "Passed all three": GREY}, low=0, high=80, tips=[("sum:checks_by_year.emails", "Emails")])
r.chart(16, 566, 576, 370, "column", "A new trick: free starter addresses from Microsoft (% of scams)", "sender_types.year", "sum:sender_types.pct", label="From onmicrosoft.com %", low=0, tips=[("sum:sender_types.emails", "Emails")])
r.chart(608, 566, 576, 370, "bar", "What the scams talk about in the year you picked (% of scams)", "themes.theme", "sum:themes.pct", label="% of scams", sort=("sum:themes.pct", "Descending"), low=0, tips=[("sum:themes.emails", "Emails that year")])
r.save()
