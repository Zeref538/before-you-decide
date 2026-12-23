from book import *

wb, N, DATA = open_book("music")
CHART = "Which chart?"
wb.param(CHART, ["Whole world", "United States", "Philippines"], "Whole world")
WHEN = {"group_name": "First charted"}
two = {"After 2 days": COLOR, "First 2 days": GREY}
late = wb.source(DATA / "late_vs_early.csv", captions=WHEN, formats={"stayed_30_days_pct": PCT, "songs": INT}, colors={"group_name": two})
life = wb.source(DATA / "survival.csv", captions=WHEN, formats={"still_charting_pct": PCT0}, colors={"group_name": two})
many = wb.source(DATA / "songs_at_once.csv", formats={"stayed_30_days_pct": PCT, "songs": INT})
age = wb.source(DATA / "song_age.csv", captions={"song_age": "Song age"}, formats={"share_of_streams_pct": PCT0}, colors={"song_age": {"First month": COLOR, "1 to 18 months": LIGHT, "Over 18 months": GREY}})
for s in (life, many, age, late):
    wb.follow(s, "chart", CHART)
wb.sheet("Stayed 30 days", late, "bar", rows=["group_name"], cols=["sum:stayed_30_days_pct"], color="group_name", label="sum:stayed_30_days_pct", follow="chart",
         title="Stayed 30 days or more, by when the song first charted", axis={"sum:stayed_30_days_pct": "Out of 100 songs"}, fixed={"sum:stayed_30_days_pct": (0, 70)},
         tooltip="<group_name>\n<sum:stayed_30_days_pct> stayed 30 days or more (<sum:songs> songs)", detail=["sum:songs"])
wb.sheet("How fast songs drop out", life, "line", rows=["sum:still_charting_pct"], cols=["day~"], color="group_name", follow="chart",
         title="How many songs reach each number of days on the chart", axis={"sum:still_charting_pct": "Got that far, out of 100", "day~": "Days on the chart"},
         tooltip="<sum:still_charting_pct> of songs got <day~> days or more\n<group_name>")
wb.sheet("Songs released together", many, "bar", rows=["same_day_songs"], cols=["sum:stayed_30_days_pct"], label="sum:stayed_30_days_pct", follow="chart", solid=COLOR,
         title="Does dropping many songs on one day help?", axis={"sum:stayed_30_days_pct": "Stayed 30 days, out of 100"}, fixed={"sum:stayed_30_days_pct": (0, 70)},
         tooltip="<same_day_songs> from the same artist on one day\n<sum:stayed_30_days_pct> stayed 30 days (<sum:songs> songs)", detail=["sum:songs"])
wb.sheet("How old the songs are", age, "area", rows=["sum:share_of_streams_pct"], cols=["month~"], color="song_age", follow="chart",
         title="How old are the songs people play?", axis={"sum:share_of_streams_pct": "Share of plays", "month~": ""}, fixed={"sum:share_of_streams_pct": (0, 100)},
         tooltip="<month~>\n<song_age>: <sum:share_of_streams_pct> of plays")
n = lambda k: N[k]["value"]
page(wb, "What makes a song last", "How to keep a song on the Spotify chart", CHART,
     do=f"Keep promoting after release week. Songs that reached the world chart later stayed 30 days {n('world_late_stay30')}% of the time ({n_of(N, 'world_late_stay30')} songs).",
     avoid=f"Do not call it a hit on day one. {n('world_early_gone_week')}% of songs that charted in the first 2 days got a week on it or less ({n_of(N, 'world_early_gone_week')} songs).",
     sheets=["Stayed 30 days", "How fast songs drop out", "Songs released together", "How old the songs are"],
     legends=[("How fast songs drop out", "group_name"), ("How old the songs are", "song_age")],
     note="Spotify daily top 200, December 2024 to December 2026. It only holds songs that already reached the top 200. A song that arrives late may simply be a better song.")
