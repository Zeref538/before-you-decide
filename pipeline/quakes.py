"""After a strong earthquake: how often another one follows nearby, and how often each city gets one. Source: USGS."""
import json
from common import Out, RAW, con

KM = """12742 * asin(sqrt(power(sin(radians(b.lat - a.lat) / 2), 2)
        + cos(radians(a.lat)) * cos(radians(b.lat)) * power(sin(radians(b.lon - a.lon) / 2), 2)))"""
NEAR = f"b.lat between a.lat - 1 and a.lat + 1 and {KM} < 100"   # 1 degree of latitude is 111 km
SIZES = [(5.5, 6.0, "5.5 to 5.9"), (6.0, 6.5, "6.0 to 6.4"), (6.5, 7.0, "6.5 to 6.9"), (7.0, 11, "7 and up")]
DAYS = (1, 3, 7, 30)


def bigger_after(c, table, days):
    """Percent of quakes in `table` followed within `days` by one as big or bigger within 100 km."""
    return c.execute(f"""select round(100 * avg((exists(select 1 from e b where b.t > a.t and b.t <= a.t + interval {days} day
        and b.mag >= a.mag and {NEAR}))::int), 2), count(*) from {table} a""").fetchall()[0]


def main():
    out, c = Out("earthquakes"), con()
    c.execute(f"""create table e as select row_number() over (order by time) id, time::timestamp t, latitude lat, longitude lon, mag, place
        from read_csv('{(RAW / 'quakes').as_posix()}/*.csv', union_by_name=true) where type = 'earthquake' and depth <= 70""")
    # first shocks: nothing as big within 100 km in the 30 days before
    c.execute(f"""create table first as select * from e a where mag >= 5.5 and t between '2000-02-01' and '2025-11-30' and not exists(
        select 1 from e b where b.t < a.t and b.t >= a.t - interval 30 day and b.mag >= a.mag and {NEAR})""")
    c.execute(f"""create table later as select a.id, a.mag, epoch(b.t - a.t) / 86400 as after_days, b.mag as next_mag
        from first a join e b on b.t > a.t and b.t <= a.t + interval 30 day and {NEAR}""")
    rows, timing = [], []
    for low, high, label in SIZES:
        n = c.execute("select count(*) from first where mag >= ? and mag < ?", [low, high]).fetchall()[0][0]
        for days in DAYS:
            hit = c.execute("select count(distinct id) from later where mag >= ? and mag < ? and next_mag >= 5 and after_days <= ?", [low, high, days]).fetchall()[0][0]
            rows.append([label, days, n, round(100 * hit / n, 1)])
            out.number(f"another5_{str(low).replace('.', '')}_{days}d", rows[-1][3], n, "%")
        total, *parts = c.execute("""select count(*), count(*) filter (after_days <= 1), count(*) filter (after_days > 1 and after_days <= 7), count(*) filter (after_days > 7)
            from later where mag >= ? and mag < ? and next_mag >= 5""", [low, high]).fetchall()[0]
        for order, (when, k) in enumerate(zip(("First day", "Days 2 to 7", "Days 8 to 30"), parts), 1):
            timing.append([label, when, order, k, round(100 * k / total, 1)])
            out.number(f"when_{str(low).replace('.', '')}_{order}", timing[-1][4], total, "%")
    out.table("another_quake", ["first_quake", "within_days", "quakes", "pct"], rows)
    out.table("when_it_comes", ["first_quake", "when_felt", "when_order", "later_quakes", "pct"], timing)

    c.execute("select setseed(0.4)")
    c.execute("create table dice as select f.* replace (timestamp '2000-02-01' + to_days((random() * 9430)::int) as t) from first f, range(5)")
    rows = []
    for days in DAYS:
        real, n = bigger_after(c, "first", days)
        chance, m = bigger_after(c, "dice", days)
        rows += [[days, "After a strong quake", n, real], [days, "Same place, random date", m, chance]]
        out.number(f"bigger_{days}d", real, n, "%"); out.number(f"bigger_random_{days}d", chance, m, "%")
    out.table("as_big_or_bigger", ["within_days", "situation", "quakes", "pct"], rows)

    big = out.query(c, "strong_quakes", """select strftime(t, '%Y-%m-%d') as day, year(t) as year, round(lat, 2) lat, round(lon, 2) lon, round(mag, 1) mag, place
        from e where mag >= 6 order by t""")
    out.number("strong_quakes", len(big)); out.number("quakes", c.execute("select count(*) from e").fetchall()[0][0])
    cities = [f["properties"] for f in json.load(open(RAW / "quakes_ref" / "ne_50m_populated_places_simple.geojson", encoding="utf-8"))["features"]]
    c.execute("create table city(name varchar, country varchar, lat double, lon double, people bigint)")
    c.executemany("insert into city values (?, ?, ?, ?, ?)", [[p["name"], p["adm0name"], p["latitude"], p["longitude"], p["pop_max"]] for p in cities])
    rows = out.query(c, "cities", f"""select a.name city, a.country, round(a.lat, 2) lat, round(a.lon, 2) lon, count(b.id) strong_quakes,
          count(distinct year(b.t)) years_with_one, max(b.mag) biggest, arg_max(strftime(b.t, '%Y-%m-%d'), b.mag) biggest_day
        from city a left join e b on b.mag >= 6 and b.lat between a.lat - 2 and a.lat + 2 and {KM} < 200
        group by a.name, a.country, a.lat, a.lon order by strong_quakes desc, city""")
    out.number("cities", len(rows)); out.number("cities_with_one", sum(r[4] > 0 for r in rows))
    for r in rows:
        if (r[0], r[1]) in (("Manila", "Philippines"), ("Tokyo", "Japan"), ("Davao", "Philippines")):
            out.number(f"near_{r[0].lower()}", r[4]); out.number(f"years_{r[0].lower()}", r[5])
    out.save()


if __name__ == "__main__":
    main()
