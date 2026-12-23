from book import *

wb, N, DATA = open_book("chess")
BASE = "Starting time"
wb.param(BASE, ["3 min", "5 min", "10 min"], "3 min")
late = wb.source(DATA / "time_losses.csv", captions={"extra": "Clock"}, formats={"lost_on_time_pct": PCT, "games": INT}, colors={"extra": {"Adds seconds": COLOR, "No extra time": GREY}},
                 calcs={"extra": ("string", 'IF CONTAINS([label], "+ 0 s") THEN "No extra time" ELSE "Adds seconds" END')})
clock = wb.source(DATA / "clock_lead.csv", formats={"points_per_100": "n0.0", "games": INT})
back = wb.source(DATA / "comebacks.csv", formats={"won_pct": PCT0, "drew_pct": PCT0, "games": INT})
tilt = wb.source(DATA / "after_losses.csv", formats={"points_vs_expected_per_100": "*+0.0;-0.0;0", "games": INT}, colors={"situation": {"After two losses in a row": COLOR, "Any other time": GREY}})
wb.follow(clock, "base", BASE)
wb.sheet("Lost on time", late, "bar", rows=["label"], cols=["sum:lost_on_time_pct"], color="extra", label="sum:lost_on_time_pct", sort=("label", "sum:tc_order", "ASC"),
         title="Two extra seconds per move save many games", axis={"sum:lost_on_time_pct": "Ended because a player ran out of time, out of 100 games"}, fixed={"sum:lost_on_time_pct": (0, 65)},
         tooltip="<label>\n<sum:lost_on_time_pct> of games ended on time (<sum:games> games)", detail=["sum:games"])
wb.sheet("Ahead on the clock", clock, "bar", rows=["clock_lead"], cols=["sum:points_per_100"], label="sum:points_per_100", follow="base", keep=("board", ["All games"]), solid=COLOR, sort=("clock_lead", "sum:lead_order", "ASC"),
         title="More time left at move 20 brings more points", axis={"sum:points_per_100": "Points out of 100 (even is 50), by how much of the clock you are ahead"}, fixed={"sum:points_per_100": (0, 80)},
         tooltip="Ahead by <clock_lead> of the starting time\n<sum:points_per_100> of 100 points (<sum:games> games)", detail=["sum:games"])
wb.sheet("Comebacks", back, "square", rows=["rating"], cols=["behind"], color="sum:won_pct", label="sum:won_pct", keep=("move_number", [20]), sort=("rating", "sum:rating_order", "ASC"), ramp=["#f7e1fb", "#d667e8"],
         title="Losing at move 20 is not lost yet: how often the player behind still won",
         tooltip="<rating>, <behind> behind at move 20\nStill won <sum:won_pct>, drew <sum:drew_pct> (<sum:games> games)", detail=["sum:drew_pct", "sum:games"])
wb.sheet("After two losses", tilt, "bar", rows=["speed", "situation"], cols=["sum:points_vs_expected_per_100"], color="situation", label="sum:points_vs_expected_per_100",
         title="After two losses, the next game goes a bit worse", axis={"sum:points_vs_expected_per_100": "Points per 100 games, against what the ratings predict"}, fixed={"sum:points_vs_expected_per_100": (-2.5, 2)},
         tooltip="<speed>: <situation>\n<sum:points_vs_expected_per_100> points per 100 games (<sum:games> games)", detail=["sum:games"])
n = lambda k: N[k]["value"]
page(wb, "Lose fewer chess games", "How to lose fewer games of chess", BASE,
     do=f"Pick a clock that adds seconds. In 3-minute games {n('tc_180_0'):.0f}% end because someone ran out of time. With 2 extra seconds per move it is {n('tc_180_2'):.0f}% ({n_of(N, 'tc_180_2')} games).",
     avoid=f"Do not resign because you lost a piece. Players rated 1200 to 1599 who were 3 to 5 points behind still won {n('back_m20_r2_b1'):.0f}% ({n_of(N, 'back_m20_r2_b1')} games).",
     sheets=["Lost on time", "Ahead on the clock", "Comebacks", "After two losses"], legends=[("Lost on time", "extra")],
     note=f"{n('games_2025'):,} rated games on Lichess, about {n('hours_2025'):.0f} hours of {n('first_day')}. Comebacks only cover games where a computer check was asked for. These things happen together; that does not prove one causes the other.")
