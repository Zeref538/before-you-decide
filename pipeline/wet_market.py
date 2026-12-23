"""Wet market: the results of the ph-data-analysis project, reshaped into small tables. Source: WFP prices via HDX."""
import json, os, pathlib
from common import ROOT, Out

SOURCE = pathlib.Path(os.environ.get("WET_MARKET_DIR", ROOT.parent / "ph-data-analysis"))


def main():
    out = Out("wet-market")
    text = (SOURCE / "docs" / "data.js").read_text(encoding="utf-8")
    d = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
    veg, meat, pct = d["vegetables"], d["protein"], lambda x: round(100 * x, 1) + 0.0
    plans = [["Skip 2 of 8 vegetables", "Swap", pct(veg["test"]), veg["test_markets_that_saved"], veg["markets"], pct(veg["test_worst_market"])],
             ["Skip 1 of 5 meats and fish", "Swap", pct(meat["test"]), meat["test_markets_that_saved"], meat["markets"], pct(meat["test_worst_market"])],
             ["Plan from last year's prices", "Simple rival", pct(veg["test_last_year_plan"]), "", "", ""]]
    names = {"Rice (regular, milled)": "Stock up on regular rice", "Rice (well milled)": "Stock up on well-milled rice", "Beans (mung)": "Stock up on mung beans",
             "Onions (red)": "Stock up on red onions", "Garlic": "Stock up on garlic"}
    plans += [[names[s["item"]], "Stock up", pct(s["test"]), s["test_markets_that_saved"], s["markets"], ""] for s in d["stock_up"]]
    out.table("plans", ["plan", "kind", "saved_pct", "places_ahead", "places", "worst_place_pct"], plans)
    out.table("onion_trap", ["years", "saved_pct"], [[label, pct(s[k])] for s in d["stock_up"] if s["item"] == "Onions (red)"
              for label, k in (("2021 to 2023, used to pick the rule", "picked_on"), ("2024 to 2026, never seen before", "test"))])
    out.table("bill_by_month", ["month", "plan", "bill"], [[m + "-01", plan, round(100 * v, 1)] for plan, key in (("Buy all 8 the same", "even_index"), ("Skip the 2 priciest", "swap_index"))
              for m, v in zip(veg["months"], veg[key])])
    now = [[place, x["item"].split(" (")[0], x["item"], x["price"], x["usual"], pct(x["above"]), i, "Skip" if i <= 2 else "Buy"]
           for place, items in sorted(veg["now"].items()) for i, x in enumerate(items, 1)]
    out.table("this_month", ["province", "vegetable", "full_name", "price", "usual_price", "above_usual_pct", "place", "advice"], now)
    for key, r in zip(("veg", "meat", "last_year"), plans):
        out.number(key + "_saved", r[2], r[4] or None, "%")
        if r[3]:
            out.number(key + "_ahead", r[3], r[4]); out.number(key + "_worst", r[5], r[4], "%")
    for r in plans[3:]:
        out.number(r[0].lower().replace("stock up on ", "stock_").replace(" ", "_").replace("-", "_"), r[2], r[4], "%")
        out.number(r[0].lower().replace("stock up on ", "ahead_").replace(" ", "_").replace("-", "_"), r[3], r[4])
    for y, v in veg["test_by_year"].items():
        out.number(f"veg_saved_{y}", pct(v), veg["markets"], "%")
    out.number("onion_before", pct(next(s["picked_on"] for s in d["stock_up"] if s["item"] == "Onions (red)")), 60, "%")
    out.number("newest_month", d["newest_month"][:7]); out.number("prices_used", d["prices_used"])
    out.save()


if __name__ == "__main__":
    main()
