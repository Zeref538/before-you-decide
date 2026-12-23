import json, pathlib
from pbip import *

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data" / "tech-jobs"
N = json.loads((D / "numbers.json").read_text(encoding="utf-8"))
v, n = lambda k: whole(N[k]["value"]), lambda k: f"{N[k]['n']:,}"
r = Report(ROOT / "powerbi", "tech-jobs")
months = r.table(D / "adverts_by_month.csv", formats={"adverts": "0"})
r.table(D / "change.csv", formats={"change_1y": "+0;-0;0", "change_3y": "+0;-0;0", "adverts_now": "0"})
TOOLS, WAYS = ["Python", "TypeScript", "React", "SQL", "AWS", "Kubernetes", "Rust", "Go", "Java", "Senior", "Junior"], ["AI", "Remote", "On site"]
r.table(D / "words_in_posts.csv", formats={"pct": "0"}, keep=lambda x: x["word"] in WAYS)
r.table(D / "words_in_posts.csv", name="words_now", formats={"pct": "0"}, keep=lambda x: x["word"] in TOOLS and x["year"] == "2026")
fields = sorted({row[1] for row in r.tables[months].rows})
r.picker("pick", "field", fields, [months])
r.head("What gets people hired in tech?",
       f"Put one AI project you can explain on your CV. {v('post_ai_2026')}% of the 2026 startup job posts named AI, up from {v('post_ai_2023')}% in 2023. Stay open to office days too: remote was named in {v('post_remote_2026')}%, down from {v('post_remote_2023')}%.",
       f"Judging your chances by another country's news. In one year, software adverts went up {v('US_software_1y')}% in the US and down {-v('GB_software_1y')}% in the UK. Waiting for the word \"junior\" also fails: {v('post_junior_2026')}% of posts used it.",
       f"Adverts: Indeed Hiring Lab, CC BY 4.0. Each kind of work starts at its own 100, so this shows direction, not size. Words: {v('posts'):,} Hacker News job posts since 2023, mostly startups. An advert is not a hire.",
       ("pick.field", "Software", "Which kind of work?"))
LANDS = {"United States": COLOR, "United Kingdom": GREY}
r.chart(16, 194, 576, 360, "line", "Job adverts for the work you picked (100 = February 2020)", "adverts_by_month.month", "sum:adverts_by_month.adverts", label="Adverts", series="adverts_by_month.country", colors=LANDS, low=0, labels=False)
r.chart(608, 194, 576, 360, "bar", "Where adverts grew in the past year (%)", "change.field", "sum:change.change_1y", label="Change in one year %", series="change.country", colors=LANDS, sort=("sum:change.change_1y", "Descending"), tips=[("sum:change.change_3y", "Change in three years %")])
r.chart(16, 566, 576, 370, "line", "AI and on site went up, remote went down (% of posts)", "words_in_posts.year", "sum:words_in_posts.pct", label="% of posts", series="words_in_posts.word", colors={"AI": COLOR, "Remote": GREY, "On site": LIGHT}, low=0, high=80, tips=[("sum:words_in_posts.posts", "Posts that year")])
r.chart(608, 566, 576, 370, "bar", "Words named in 2026 job posts (% of posts)", "words_now.word", "sum:words_now.pct", label="% of posts", sort=("sum:words_now.pct", "Descending"), low=0, tips=[("sum:words_now.posts", "Posts")])
r.save()
