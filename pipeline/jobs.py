"""Get hired in tech: job adverts on Indeed, and what startup job posts on Hacker News ask for."""
import json
from common import Out, RAW, con

FIELDS = {
    "Software Development": "Software", "Data & Analytics": "Data", "IT Infrastructure, Operations & Support": "IT support and servers",
    "IT Systems & Solutions": "IT systems", "Electrical Engineering": "Electrical engineering", "Mechanical Engineering": "Mechanical engineering",
    "Project Management": "Project management", "Marketing": "Marketing", "Nursing": "Nursing", "Accounting": "Accounting",
}
COUNTRIES = {"US": "United States", "GB": "United Kingdom"}


def main():
    out, c = Out("tech-jobs"), con()
    c.execute("create table names(raw varchar, field varchar)")
    c.executemany("insert into names values (?, ?)", list(FIELDS.items()))
    c.execute(f"""create table p as
      select s.date, s.jobcountry code, n.field, s.indeed_job_postings_index v
      from read_csv(['{(RAW / 'jobs' / 'us_sector.csv').as_posix()}', '{(RAW / 'jobs' / 'gb_sector.csv').as_posix()}'], quote='"', sample_size=-1) s
      join names n on n.raw = s.display_name where s.variable = 'total postings'""")
    c.execute("create table country(code varchar, name varchar)")
    c.executemany("insert into country values (?, ?)", list(COUNTRIES.items()))
    out.query(c, "adverts_by_month", """select y.name country, field, strftime(date_trunc('month', date), '%Y-%m-%d') as month, round(avg(v), 1) adverts
        from p join country y using (code) group by all order by all""")
    rows = out.query(c, "change", """
      with last as (select code, max(date) d from p group by 1)
      select y.name country, field, round(max(v) filter (date = d), 1) adverts_now,
             round(100 * max(v) filter (date = d) / max(v) filter (date = d - interval 1 year) - 100, 1) change_1y,
             round(100 * max(v) filter (date = d) / max(v) filter (date = d - interval 3 year) - 100, 1) change_3y
      from p join last using (code) join country y using (code) group by all order by 1, 4 desc""")
    short = {v: k for k, v in COUNTRIES.items()}
    for country, field, now, y1, y3 in rows:
        key = f"{short[country]}_{field.lower().replace(' ', '_')}"
        out.number(key + "_now", now); out.number(key + "_1y", y1, unit="%"); out.number(key + "_3y", y3, unit="%")
    out.number("last_day", str(c.execute("select min(d) from (select max(date) d from p group by code)").fetchall()[0][0]))

    months = json.load(open(RAW / "jobs" / "hn_words.json", encoding="utf-8"))
    words = [w for w in next(iter(months.values())) if w != "posts"]
    rows = []
    for y in ("2023", "2024", "2025", "2026"):
        group = [m for k, m in months.items() if k.startswith(y)]
        posts = sum(m["posts"] for m in group)
        for w in words:
            rows.append([int(y), w, posts, round(100 * sum(m[w] for m in group) / posts, 1)])
            out.number(f"post_{w.lower().replace(' ', '_')}_{y}", rows[-1][3], posts, "%")
    out.table("words_in_posts", ["year", "word", "posts", "pct"], rows)
    out.number("posts", sum(m["posts"] for m in months.values()))
    out.save()


if __name__ == "__main__":
    main()
