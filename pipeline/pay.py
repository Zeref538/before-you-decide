"""What pay to ask for, from the 2026 Stack Overflow survey. Every group compares people with the same years of work."""
from common import Out, RAW, con

P = RAW / "pay"
# country name in the survey -> short name, currency, lowest and highest yearly pay we believe
KNOWN = {"United States of America": ("United States", "USD", 20000, 1000000), "Germany": ("Germany", "EUR", 15000, 400000),
         "United Kingdom of Great Britain and Northern Ireland": ("United Kingdom", "GBP", 12000, 400000)}
MORE = {"Canada": "CAD", "France": "EUR", "India": "INR", "Netherlands": "EUR", "Spain": "EUR", "Australia": "AUD", "Italy": "EUR"}
SKILLS = {"Terraform": "Terraform", "Amazon Web Services (AWS)": "AWS", "Go": "Go", "Kubernetes": "Kubernetes", "Rust": "Rust", "Redis": "Redis", "FastAPI": "FastAPI",
          "Docker": "Docker", "Python": "Python", "TypeScript": "TypeScript", "Next.js": "Next.js", "Java": "Java", "C#": "C#", "Microsoft SQL Server": "SQL Server",
          "jQuery": "jQuery", "PHP": "PHP", "WordPress": "WordPress"}
BANDS = ["0 to 2 years", "3 to 5 years", "6 to 10 years", "11 to 20 years", "21 years or more"]
SETTING = {"Remote": "Remote", "In-person": "Fully in the office"}
THREE = "country in ('United States', 'Germany', 'United Kingdom')"

o, c = Out("tech-pay"), con()
c.execute(f"""create table r as select respondent_id id, country, currency, employment, role, work_setting,
    try_cast(compensation_local as double) pay, try_cast(years_professional as double) y
    from read_csv('{P}/respondents.csv', all_varchar=true, quote='"', sample_size=-1)""")
total, gave = c.execute("select count(*), count(*) filter (pay is not null) from r").fetchall()[0]
c.execute("create table k(long varchar, short varchar, cur varchar, lo double, hi double)")
for long, (short, cur, lo, hi) in KNOWN.items():
    c.execute("insert into k values (?, ?, ?, ?, ?)", [long, short, cur, lo, hi])
for name, cur in MORE.items():
    # no hand-picked limits: an answer 8 times above or below the middle is a typo or a monthly figure
    mid = c.execute("select median(pay) from r where country = ? and currency like ? and employment = 'Employed' and pay > 0", [name, cur + "%"]).fetchall()[0][0]
    c.execute("insert into k values (?, ?, ?, ?, ?)", [name, name, cur, mid / 8, mid * 8])
c.execute("""create table u as select id, short country, cur, role, work_setting, pay,
    case when y <= 2 then 1 when y <= 5 then 2 when y <= 10 then 3 when y <= 20 then 4 else 5 end band
    from r join k on r.country = k.long and r.currency like k.cur || '%' where employment = 'Employed' and pay between lo and hi and y is not null""")
c.execute("create table v as select *, 100 * (pay / median(pay) over (partition by country, band) - 1) diff from u")
# second yardstick: same years of work and same job title
c.execute("create table w as select *, 100 * ((1 + diff / 100) / (1 + median(diff) over (partition by country, role) / 100) - 1) diff2, count(*) over (partition by country, role) in_role from v")

band = "case band " + " ".join(f"when {i} then '{b}'" for i, b in enumerate(BANDS, 1)) + " end"
years = o.query(c, "pay_by_years", f"""select country, cur currency, band years_order, {band} years_of_work, count(*)::int people,
    quantile_cont(pay, 0.25)::bigint low_quarter, median(pay)::bigint middle, quantile_cont(pay, 0.75)::bigint high_quarter
    from u group by all having count(*) >= 15 order by country, years_order""")
for country, cur, i, _, n, lo, mid, hi in years:
    key = f"{country.lower().replace(' ', '_')}_band{i}"
    o.number(key, mid, n, cur)
    if country == "United States":
        o.number(key + "_low", lo, n, cur)
        o.number(key + "_high", hi, n, cur)

names = ", ".join("('" + a.replace("'", "''") + f"', '{b}')" for a, b in SKILLS.items())
c.execute(f"""create table m as select distinct respondent_id id, s.short skill from read_csv('{P}/multi_select_answers.csv', all_varchar=true, quote='"', sample_size=-1) a
    join (values {names}) s(long, short) on a.answer = s.long
    where question in ('languages_used', 'cloud_dev_tools_used', 'databases_used', 'web_frameworks_used')""")
skills = o.query(c, "skills", f"""select country, skill, count(*)::int people, round(median(diff))::int vs_same_years_pct,
    round(median(diff2) filter (in_role >= 20))::int vs_same_years_and_job_pct
    from w join m using (id) where {THREE} group by all having count(*) >= 30 order by country, vs_same_years_pct desc""")
short = {"United States": "us", "Germany": "de", "United Kingdom": "uk"}
for country, skill, n, a, b in skills:
    o.number(f"{short[country]}_{skill.lower().replace(' ', '_').replace('#', 'sharp').replace('.', '')}", a, n, "%")
same = {}
for country, skill, n, a, b in skills:
    same.setdefault(skill, []).append((a, b))
o.table("skill_verdict", ["skill", "verdict", "lowest_pct", "highest_pct", "holds_with_same_job"], sorted(
    ([s, "Paid more in all three" if min(x[0] for x in v) > 2 else "Paid less in all three" if max(x[0] for x in v) < -2 else "Mixed",
      min(x[0] for x in v), max(x[0] for x in v), "yes" if all(x[1] > 0 for x in v) or all(x[1] < 0 for x in v) else "no"] for s, v in same.items() if len(v) == 3), key=lambda r: -r[2]))

st = "case work_setting " + " ".join(f"when '{a}' then '{b}'" for a, b in SETTING.items()) + " else 'Mix of both' end"
for country, s, n, a, b in o.query(c, "work_place", f"""select country, {st} work_place, count(*)::int people, round(median(diff))::int vs_same_years_pct,
        round(median(diff2) filter (in_role >= 20))::int vs_same_years_and_job_pct
        from w where {THREE} and work_setting is not null group by all order by country, vs_same_years_pct desc"""):
    o.number(f"{short[country]}_{'office' if 'office' in s else 'remote' if s == 'Remote' else 'mix'}", a, n, "%")
o.query(c, "jobs", f"""select country, role job, count(*)::int people, median(pay)::bigint middle, round(median(diff))::int vs_same_years_pct
    from v where {THREE} and role is not null group by all having count(*) >= 25 order by country, vs_same_years_pct desc""")
o.number("answers", total)
o.number("gave_pay", gave)
o.number("used", c.execute("select count(*) from u").fetchall()[0][0])
o.number("ph_gave_pay", c.execute("select count(*) from r where country = 'Philippines' and pay is not null").fetchall()[0][0])
o.save()
