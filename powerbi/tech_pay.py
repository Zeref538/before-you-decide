import csv, json, pathlib
from pbip import *

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data" / "tech-pay"
N = json.loads((D / "numbers.json").read_text(encoding="utf-8"))
v, n = lambda k: N[k]["value"], lambda k: f"{N[k]['n']:,}"
r = Report(ROOT / "powerbi", "tech-pay")
years = r.table(D / "pay_by_years.csv", formats={"middle": "#,0", "low_quarter": "#,0", "high_quarter": "#,0"}, sort_by={"years_of_work": "years_order"})
firm = {x["skill"] for x in csv.DictReader(open(D / "skill_verdict.csv", encoding="utf-8")) if x["verdict"] != "Mixed"}
skills = r.table(D / "skills.csv", formats={"vs_same_years_pct": "+0;-0;0"}, keep=lambda x: x["skill"] in firm)
place = r.table(D / "work_place.csv", formats={"vs_same_years_pct": "+0;-0;0", "vs_same_years_and_job_pct": "+0;-0;0"})
jobs = r.table(D / "jobs.csv", formats={"vs_same_years_pct": "+0;-0;0", "middle": "#,0"})
r.picker("pick", "country", ["United States", "Germany", "United Kingdom"], [years, skills, place, jobs])
r.head("What pay to ask for in tech",
       f"Compare with people who have your years of work. In the US the middle pay is ${v('united_states_band1'):,} at 0 to 2 years ({n('united_states_band1')} people) and ${v('united_states_band3'):,} at 6 to 10 ({n('united_states_band3')}).",
       f"Leaning only on WordPress or PHP. At the same years of work, US WordPress users earned {-v('us_wordpress')}% less ({n('us_wordpress')} people) and PHP users {-v('us_php')}% less ({n('us_php')}).",
       f"Stack Overflow Developer Survey 2026, ODbL 1.0, {v('gave_pay'):,} people who typed their own pay. They chose to answer, so they may not match everyone. A skill can go along with higher pay without causing it. Yearly pay in each country's own money.",
       ("pick.country", "United States", "Which country?"))
r.chart(16, 194, 576, 360, "column", "Yearly pay by years of work", "pay_by_years.years_of_work", [("sum:pay_by_years.low_quarter", "1 in 4 earn less than this"), ("sum:pay_by_years.middle", "Middle"), ("sum:pay_by_years.high_quarter", "1 in 4 earn more than this")],
        colors={"sum:pay_by_years.low_quarter": GREY, "sum:pay_by_years.middle": COLOR, "sum:pay_by_years.high_quarter": LIGHT}, labels=False, units=1000, tips=[("sum:pay_by_years.people", "People")])
r.chart(608, 194, 576, 360, "bar", "Skills with the same story in all 3 countries (% against same years)", "skills.skill", "sum:skills.vs_same_years_pct", label="Pay difference %", sort=("sum:skills.vs_same_years_pct", "Descending"), tips=[("sum:skills.people", "People")])
r.chart(16, 566, 576, 370, "bar", "Office or remote: the gap shrinks once the job title matches (%)", "work_place.work_place", [("sum:work_place.vs_same_years_pct", "Same years of work"), ("sum:work_place.vs_same_years_and_job_pct", "Same years and same job title")],
        colors={"sum:work_place.vs_same_years_pct": GREY, "sum:work_place.vs_same_years_and_job_pct": COLOR}, tips=[("sum:work_place.people", "People")])
r.grid(608, 566, 576, 370, "Pay by job title", [("jobs.job", "Job", 270), ("sum:jobs.people", "People", 65), ("sum:jobs.middle", "Middle pay", 90), ("sum:jobs.vs_same_years_pct", "Same years %", 105)], sort=("sum:jobs.middle", "Descending"))
r.save()
