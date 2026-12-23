"""What makes a song last on Spotify. Input: daily top 200 charts for three charts (global, US, PH)."""
from common import RAW, Out, con

o = Out("music")
c = con(RAW / "music" / "s.duckdb")
NAME = "case country when 'global' then 'Whole world' when 'us' then 'United States' else 'Philippines' end"
KEEP = "country in ('global','us','ph')"

# A debut is the first day a song is ever on that chart (Spotify's own day counter says 1).
# Only debuts with 90 days of chart after them count, so every song had the same chance to last.
c.execute(f"""create temp table debut as
 with firsts as (select country, uri, min(date) d0 from s where {KEEP} group by 1,2),
 lived as (select f.country, f.uri, count(distinct s.date) lasted
           from firsts f join s on s.country=f.country and s.uri=f.uri and s.date < f.d0+90 group by 1,2)
 select {NAME} chart, f.d0, x.d0r gap, l.lasted, x.lead,
        case when x.d0r<=1 then 'First 2 days' else 'After 2 days' end grp
 from firsts f join lived l using(country,uri)
 join (select country,uri,date,doc,date-rel d0r,string_split(artist_names,'|')[1] lead from s) x
   on x.country=f.country and x.uri=f.uri and x.date=f.d0
 where x.doc=1 and f.d0 between date '2024-12-08' and date '2026-09-20' and x.d0r between -1 and 90""")

PCT = "round(100.0*avg((lasted>={0})::int),1)"
groups = o.query(c, "late_vs_early", f"""select chart, grp as group_name, count(*) songs,
  {PCT.format(30)} stayed_30_days_pct, round(100.0*avg((lasted<=7)::int),1) gone_in_a_week_pct, median(lasted)::int middle_days
  from debut group by 1,2 order by 1,2""")
o.query(c, "by_gap", f"""select chart, case when gap<=1 then '1. Day 1 or 2' when gap<=14 then '2. Week 1 or 2'
  when gap<=30 then '3. Rest of month 1' else '4. Month 2 or 3' end first_charted, count(*) songs, {PCT.format(30)} stayed_30_days_pct
  from debut group by 1,2 order by 1,2""")
o.query(c, "survival", f"""select chart, grp as group_name, d as day, count(*) songs, round(100.0*avg((lasted>=d)::int),1) still_charting_pct
  from debut, range(1,91) t(d) group by 1,2,3 order by 1,2,3""")
o.query(c, "songs_at_once", f"""with k as (select *, count(*) over(partition by chart,d0,lead) k from debut where gap<=14)
  select chart, case when k=1 then '1 song' when k<=5 then '2 to 5 songs' else '6 or more songs' end same_day_songs,
  count(*) songs, {PCT.format(30)} stayed_30_days_pct from k group by 1,2 order by 1,2""")
o.query(c, "song_age", f"""select {NAME} chart, strftime(date_trunc('month',date),'%Y-%m-01') as month,
  case when date-rel<=30 then 'First month' when date-rel<=547 then '1 to 18 months' else 'Over 18 months' end song_age,
  round(100.0*sum(streams)/sum(sum(streams)) over(partition by country,date_trunc('month',date)),1) share_of_streams_pct
  from s where {KEEP} and rel is not null and date<date '2026-12-01' group by country,date_trunc('month',date),3 order by 1,2,3""")
o.query(c, "christmas", f"""select {NAME} chart, date::varchar as date, round(100.0*coalesce(sum(streams) filter(regexp_matches(lower(track_name),
  'christmas|santa|snow|jingle|sleigh|rudolph|mistletoe|pasko|holiday|noel|reindeer|merry|drummer boy|silent night|feliz navidad|holly')),0)/sum(streams),1) christmas_share_pct
  from s where {KEEP} and date between date '2025-11-01' and date '2026-01-15' group by country,date order by 1,2""")

key = {"Whole world": "world", "United States": "us", "Philippines": "ph"}
for chart, grp, n, d30, week, mid in groups:
    k = key[chart] + ("_early" if "First" in grp else "_late")
    o.number(k + "_stay30", d30, n, "%"); o.number(k + "_gone_week", week, n, "%"); o.number(k + "_middle_days", mid, n)
for chart, share in c.execute(f"""select {NAME}, round(100.0*sum(streams) filter(date-rel>547)/sum(streams),1) from s
    where {KEEP} and date between date '2026-01-01' and date '2026-11-30' and rel is not null group by country""").fetchall():
    o.number(key[chart] + "_old_share", share, unit="%")
# Does the main finding hold in both halves of the period?
for chart, half, grp, n, v in c.execute(f"""select chart, case when d0<date '2025-11-01' then 'h1' else 'h2' end, grp, count(*), {PCT.format(30)}
    from debut group by 1,2,3""").fetchall():
    o.number(f"{key[chart]}_{'early' if 'First' in grp else 'late'}_{half}", v, n, "%")
n, songs, lo, hi = c.execute(f"select count(*),count(distinct uri),min(date)::varchar,max(date)::varchar from s where {KEEP}").fetchall()[0]
o.number("rows", n); o.number("songs", songs); o.number("from", lo); o.number("to", hi)
o.save()
