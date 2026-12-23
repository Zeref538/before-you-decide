from book import *

wb, N, DATA = open_book("earthquakes")
FIRST = "How strong was the first quake?"
SIZES = ["5.5 to 5.9", "6.0 to 6.4", "6.5 to 6.9", "7 and up"]
wb.param(FIRST, SIZES, "7 and up")
quakes = wb.source(DATA / "strong_quakes.csv", captions={"size": "Magnitude"}, geo={"lat": "Latitude", "lon": "Longitude"}, formats={"mag": "n0.0"}, colors={"size": {"7 or more": COLOR, "6.0 to 6.9": GREY}},
                   calcs={"size": ("string", 'IF [mag] >= 7 THEN "7 or more" ELSE "6.0 to 6.9" END')})
again = wb.source(DATA / "another_quake.csv", formats={"pct": PCT0, "quakes": INT})
when = wb.source(DATA / "when_it_comes.csv", formats={"pct": PCT0, "later_quakes": INT})
big = wb.source(DATA / "as_big_or_bigger.csv", captions={"kind": "Date"}, formats={"pct": PCT, "quakes": INT}, colors={"kind": {"After a quake": COLOR, "Random date": GREY}},
                calcs={"kind": ("string", 'IF [situation] = "After a strong quake" THEN "After a quake" ELSE "Random date" END'),
                       "wait": ("string", 'IF [within_days] = 1 THEN "Within 1 day" ELSE "Within " + STR([within_days]) + " days" END')})
wb.follow(when, "first_quake", FIRST)
wb.follow(again, "first_quake", FIRST)
wb.sheet("Where strong quakes happen", quakes, "map", rows=["avg:lat"], cols=["avg:lon"], color="size", detail=["place", "day", "sum:mag"], mark_size=0.4, sort=("size", "avg:mag", "DESC"),
         title="Every quake of 6 or more, 2000 to 2025", tooltip="Magnitude <sum:mag>\n<place>\n<day>")
wb.sheet("Another one close by", again, "bar", rows=["within_days"], cols=["sum:pct"], label="sum:pct", follow="first_quake", solid=COLOR,
         title="Another quake of 5 or more close by, within this many days", axis={"sum:pct": "Out of 100 first quakes"}, fixed={"sum:pct": (0, 100)},
         tooltip="Within <within_days> days: <sum:pct>\n(<sum:quakes> first quakes)", detail=["sum:quakes"])
wb.sheet("When it comes", when, "bar", rows=["when_felt"], cols=["sum:pct"], label="sum:pct", follow="first_quake", solid=COLOR, sort=("when_felt", "sum:when_order", "ASC"),
         title="When the later quakes of the first 30 days came", axis={"sum:pct": "Share of the later quakes"}, fixed={"sum:pct": (0, 60)},
         tooltip="<when_felt>: <sum:pct> of later quakes\n(<sum:later_quakes> quakes)", detail=["sum:later_quakes"])
wb.sheet("As big or bigger", big, "bar", rows=["wait", "kind"], cols=["sum:pct"], color="kind", label="sum:pct", sort=("wait", "sum:within_days", "ASC"),
         title="Sometimes the first one is only the warning: one as big or bigger", axis={"sum:pct": "Out of 100 quakes of 5.5 or more"}, fixed={"sum:pct": (0, 12)},
         tooltip="<wait>: <sum:pct>\n<situation> (<sum:quakes> checked)", detail=["situation", "sum:quakes"])
n = lambda k: N[k]["value"]
page(wb, "After a strong quake", "What happens after a strong quake?", FIRST,
     do=f"Get ready for the next shake right away. After a quake of 7 or more, {n('another5_70_1d'):.0f}% had another quake of 5 or more close by within one day ({n_of(N, 'another5_70_1d')} quakes).",
     avoid=f"Do not think the worst is over. {n('bigger_30d'):.0f}% of strong quakes were followed by one as big or bigger within 30 days ({n_of(N, 'bigger_30d')} quakes). On a random date it was {n('bigger_random_30d'):.0f}%.",
     sheets=["Where strong quakes happen", "Another one close by", "When it comes", "As big or bigger"], legends=[("Where strong quakes happen", "size"), ("As big or bigger", "kind")],
     note="US Geological Survey, 2000 to 2025, quakes less than 70 km deep, close by means within 100 km. These are averages for the whole world and chances, not a forecast. Follow your local earthquake office first.")
