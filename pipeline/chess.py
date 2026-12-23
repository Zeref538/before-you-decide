"""How to lose fewer chess games, from public Lichess games. Player names are only used to put one player's games in order; none is saved."""
from common import Out, RAW, con

P = RAW / "chess"
CONTROLS = [("60+0", "1 min", "1 min + 0 s", 1), ("120+1", "2 min", "2 min + 1 s", 2), ("180+0", "3 min", "3 min + 0 s", 3), ("180+2", "3 min", "3 min + 2 s", 4),
            ("300+0", "5 min", "5 min + 0 s", 5), ("300+3", "5 min", "5 min + 3 s", 6), ("600+0", "10 min", "10 min + 0 s", 7), ("600+5", "10 min", "10 min + 5 s", 8)]
RATING = "case when r < 1200 then 'Under 1200' when r < 1600 then '1200 to 1599' when r < 2000 then '1600 to 1999' else '2000 and up' end"
RORDER = "case when r < 1200 then 1 when r < 1600 then 2 when r < 2000 then 3 else 4 end"
BEHIND = "case when a < 5 then '3 to 5 points' when a < 9 then '5 to 9 points' when a < 99 then '9 points or more' else 'Forced checkmate' end"
BORDER = "case when a < 5 then 1 when a < 9 then 2 when a < 99 then 3 else 4 end"

o, c = Out("chess"), con()
c.execute("create macro ev(x) as case when x = '' then null when x like '#-%' then -99 when x like '#%' then 99 else x::double end")
c.execute("create macro sec(x) as split_part(x, ':', 1)::int * 3600 + split_part(x, ':', 2)::int * 60 + split_part(x, ':', 3)::int")
c.execute("create table tc(code varchar, base varchar, label varchar, tc_order int)")
c.executemany("insert into tc values (?, ?, ?, ?)", CONTROLS)
c.execute(f"""create table g as select row_number() over () id, White w, Black b, WhiteElo we, BlackElo be,
    case Result when '1-0' then 1.0 when '0-1' then 0.0 else 0.5 end s, Termination = 'Time forfeit' late, TimeControl code, UTCDate + UTCTime::time ts,
    regexp_extract(Event, '(Bullet|Blitz|Rapid|Classical|UltraBullet)') speed,
    ev(regexp_extract(movetext, '20\\.\\.\\. \\S+ \\{{ \\[%eval (#?-?[0-9.]+)', 1)) e20,
    ev(regexp_extract(movetext, '30\\.\\.\\. \\S+ \\{{ \\[%eval (#?-?[0-9.]+)', 1)) e30,
    regexp_extract(movetext, ' 21\\. [^{{]+\\{{ (?:\\[%eval [^]]+\\] )?\\[%clk ([0-9:]+)', 1) cw,
    regexp_extract(movetext, ' 20\\.\\.\\. [^{{]+\\{{ (?:\\[%eval [^]]+\\] )?\\[%clk ([0-9:]+)', 1) cb
    from read_parquet('{P / 's25.parquet'}') where Result in ('1-0', '0-1', '1/2-1/2') and WhiteElo is not null and BlackElo is not null""")
c.execute(f"""create table g26 as select we, be, case res when '1-0' then 1.0 when '0-1' then 0.0 else 0.5 end s, term = 'Time forfeit' late, tc code,
    try_cast(e20 as double) e20 from read_csv('{P / 'n26.csv'}', header=true)""")
games, first, last = c.execute("select count(*), min(ts)::date, max(ts)::date from g").fetchall()[0]
o.number("games_2025", games)
o.number("first_day", str(first))
o.number("last_day", str(last))
o.number("games_2026", c.execute("select count(*) from g26").fetchall()[0][0])
o.number("hours_2025", c.execute("select round(date_diff('second', min(ts), max(ts)) / 3600.0, 1) from g").fetchall()[0][0])
o.number("hours_2026", c.execute(f"select round(date_diff('second', min(t), max(t)) / 3600.0, 1) from read_csv('{P / 'n26.csv'}', header=true)").fetchall()[0][0])

rows = o.query(c, "time_losses", """with a as (select code, count(*) games, round(100 * avg(late::int), 1) pct from g group by 1), b as (select code, count(*) games, round(100 * avg(late::int), 1) pct from g26 group by 1)
    select tc.base, tc.label, tc_order, a.games, a.pct lost_on_time_pct, b.games games_2026, b.pct lost_on_time_pct_2026 from tc join a using (code) join b using (code) order by tc_order""")
for (code, _, label, _), r in zip(CONTROLS, rows):
    assert r[1] == label
    key = "tc_" + code.replace("+", "_")
    o.number(key, r[4], r[3], "%")
    o.number(key + "_2026", r[6], r[5], "%")

c.execute("""create view losing as with t as (select 20 mv, e20 v, we, be, s from g where e20 is not null union all select 30, e30, we, be, s from g where e30 is not null)
    select mv, case when v > 0 then be else we end r, abs(v) a, case when v > 0 then 1 - s else s end sc from t where abs(v) >= 3""")
rows = o.query(c, "comebacks", f"""select mv move_number, {RATING} rating, {RORDER} rating_order, {BEHIND} behind, {BORDER} behind_order, count(*) games,
    round(100 * avg((sc = 1)::int), 1) won_pct, round(100 * avg((sc = 0.5)::int), 1) drew_pct from losing group by all order by 1, 3, 5""")
for mv, _, ro, _, bo, n, won, drew in rows:
    o.number(f"back_m{mv}_r{ro}_b{bo}", won, n, "%")
    o.number(f"back_or_draw_m{mv}_r{ro}_b{bo}", round(won + drew, 1), n, "%")
for name, cond in (("under1200", "r < 1200"), ("over2000", "r >= 2000")):
    n, won = c.execute(f"""with u as (select case when e20 > 0 then be else we end r, case when e20 > 0 then 1 - s else s end sc from g26 where abs(e20) >= 5 and abs(e20) < 9)
        select count(*), round(100 * avg((sc = 1)::int), 1) from u where {cond}""").fetchall()[0]
    o.number(f"back_2026_{name}", won, n, "%")

c.execute("""create view clock as select code, abs(e20) < 1 as level, abs(sec(cw) - sec(cb)) / split_part(code, '+', 1)::int lead, case when sec(cw) > sec(cb) then s else 1 - s end sc
    from g where cw <> '' and cb <> '' and sec(cw) <> sec(cb) and abs(we - be) <= 50 and code in ('180+0', '300+0', '600+0')""")
LEAD = "case when lead < .05 then 'Under 5%' when lead < .1 then '5 to 10%' when lead < .2 then '10 to 20%' else '20% or more' end clock_lead, case when lead < .05 then 1 when lead < .1 then 2 when lead < .2 then 3 else 4 end lead_order"
rows = o.query(c, "clock_lead", f"""select tc.base, tc_order, 'All games' board, {LEAD}, count(*) games, round(100 * avg(sc), 1) points_per_100 from clock join tc using (code) group by all
    union all select tc.base, tc_order, 'Even board' board, {LEAD}, count(*), round(100 * avg(sc), 1) from clock join tc using (code) where level group by all having count(*) >= 200 order by 2, 3, 5""")
for base, _, board, _, lo, n, pts in rows:
    o.number(f"clock_{base.split()[0]}_{'even' if board.startswith('Even') else 'all'}_l{lo}", pts, n, "of 100 points")

c.execute("create table p as select id, w pl, we r, be opp, s, ts, speed from g union all select id, b, be, we, 1 - s, ts, speed from g")
rows = o.query(c, "after_losses", """with h as (select speed, s - 1 / (1 + pow(10, (opp - r) / 400.0)) d, lag(s) over w s1, lag(s, 2) over w s2, date_diff('second', lag(ts) over w, ts) / 60.0 gap from p window w as (partition by pl, speed order by ts, id))
    select speed, case when s1 = 0 and s2 = 0 then 'After two losses in a row' else 'Any other time' end situation, count(*) games, round(100 * avg(d), 2) points_vs_expected_per_100, round(100 * stddev(d) / sqrt(count(*)), 2) margin_1_sd
    from h where s2 is not null and gap < 15 and speed in ('Blitz', 'Rapid') group by 1, 2 order by 1, 2""")
for sp in ("Blitz", "Rapid"):
    a, b = [r for r in rows if r[0] == sp]
    o.number(f"tilt_{sp.lower()}", round(b[3] - a[3], 1), a[2], "points per 100 games")
o.save()
