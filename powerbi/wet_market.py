import json, pathlib
from pbip import *

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data" / "wet-market"
N = json.loads((D / "numbers.json").read_text(encoding="utf-8"))
v, n = lambda k: N[k]["value"], lambda k: N[k]["n"]
r = Report(ROOT / "powerbi", "wet-market")
now = r.table(D / "this_month.csv", formats={"above_usual_pct": "+0;-0;0", "price": "0.00", "usual_price": "0.00"}, paint=("advice", {"Skip": COLOR, "Buy": GREY}))
r.table(D / "plans.csv", formats={"saved_pct": "+0.0;-0.0;0.0"}, paint=("kind", {"Swap": COLOR, "Simple rival": LIGHT, "Stock up": GREY}))
r.table(D / "bill_by_month.csv", formats={"bill": "0"})
places = sorted({row[0] for row in r.tables[now].rows})
r.picker("pick", "province", places, [now])
r.head("Which vegetables should I skip this month?",
       f"Skip the two vegetables that are furthest above their own usual price, and buy the other six. That cut the bill by {v('veg_saved')}%, and it came out cheaper in {v('veg_ahead')} of {n('veg_ahead')} places.",
       f"Stocking up on onions because they look cheap. That rule saved {v('onion_before')}% on the old prices it was picked on, then lost {-v('stock_red_onions')}% on prices it had never seen.",
       f"{v('prices_used'):,} market prices in the Philippines, up to November 2026. Source: World Food Programme price data, CC BY 3.0 IGO, worked out by me. The usual price is the middle price of the past 12 months. About 1% of the prices are filled gaps.",
       ("pick.province", places[0], "Which province?"))
r.chart(16, 194, 576, 360, "bar", "How far each price is above its usual price (%). Skip the two in colour", "this_month.vegetable", "sum:this_month.above_usual_pct", label="Above usual %", paint="this_month.color", sort=("sum:this_month.above_usual_pct", "Descending"), tips=[("sum:this_month.price", "Price per kilo")])
r.grid(608, 194, 576, 360, "Prices per kilo in that province, in pesos", [("this_month.full_name", "Vegetable", 210), ("sum:this_month.price", "Now", 80), ("sum:this_month.usual_price", "Usual", 80), ("sum:this_month.above_usual_pct", "Above usual %", 100), ("this_month.advice", "Advice", 70)], sort=("sum:this_month.above_usual_pct", "Descending"))
r.chart(16, 566, 576, 370, "bar", "Skipping beats stocking up (% saved since January 2024)", "plans.plan", "sum:plans.saved_pct", label="Saved %", paint="plans.color", sort=("sum:plans.saved_pct", "Descending"), tips=[("sum:plans.places_ahead", "Places where it was cheaper"), ("sum:plans.places", "Places tested")])
r.chart(608, 566, 576, 370, "line", "The vegetable bill, month by month (100 = usual price)", "bill_by_month.month", "sum:bill_by_month.bill", label="Bill", series="bill_by_month.plan", colors={"Skip the 2 priciest": COLOR, "Buy all 8 the same": GREY}, labels=False)
r.save()
