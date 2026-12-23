"""Get the raw files: python pipeline/fetch.py ai jobs quakes pay emails chess music

A file that is already there is left alone. The sources keep updating, so a fresh download
can give slightly newer numbers than the tables saved in data/. Run fetch_hn.py for the hiring posts.
"""
import csv, email, email.utils, io, json, os, re, sys, tarfile, time, urllib.error, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from email.header import decode_header, make_header
import duckdb
from common import RAW

HF = "https://huggingface.co/datasets/"
GH = "https://raw.githubusercontent.com/"
KAGGLE = "https://www.kaggle.com/api/v1/datasets/download/"
QUAKES = "https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime={0}-01-01&endtime={0}-12-31T23:59:59&minmagnitude=4.5&orderby=time-asc"
EARTH = GH + "nvkelso/natural-earth-vector/master/geojson/"
FILES = {
    "ai": {"ai/text_latest.parquet": HF + "lmarena-ai/leaderboard-dataset/resolve/main/text/latest-00000-of-00001.parquet",
           "ai/prices/litellm.json": GH + "BerriAI/litellm/main/model_prices_and_context_window.json"},
    "jobs": {f"jobs/{c.lower()}_sector.csv": GH + f"hiring-lab/job_postings_tracker/HEAD/{c}/job_postings_by_sector_{c}.csv" for c in ("US", "GB")},
    "quakes": {**{f"quakes/{y}.csv": QUAKES.format(y) for y in range(2000, 2026)},
               **{f"quakes_ref/{n}": EARTH + n for n in ("ne_110m_land.geojson", "ne_50m_populated_places_simple.geojson")}},
    # one of 62 files for September 2025: part of the 15th
    "chess": {"chess/s25.parquet": HF + "Lichess/standard-chess-games/resolve/main/data/year=2025/month=09/train-00029-of-00062.parquet"},
}


def ask(url, **headers):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "data-check", **headers}), timeout=120)


def save(name, write):
    """Write to a side file first, so a broken download never looks finished."""
    out = RAW / name
    if out.exists():
        return print("have", name)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    write(part)
    os.replace(part, out)
    print("got ", name, out.stat().st_size, "bytes", flush=True)


def download(name, url):
    def write(part):
        with ask(url) as r, open(part, "wb") as f:
            while block := r.read(1 << 20):
                f.write(block)
    save(name, write)


def pay():
    """The Stack Overflow survey, already split into tidy tables by a Kaggle user."""
    files = ("respondents.csv", "multi_select_answers.csv")
    if all((RAW / "pay" / f).exists() for f in files):
        return print("have pay")
    with ask(KAGGLE + "kaitoland/stack-overflow-2026-developer-trust-in-ai") as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    for f in files:
        save(f"pay/{f}", lambda part, f=f: part.write_bytes(z.read(f)))


THEMES = {
    "urgent": r"\b(urgent|immediately|within 24|24 hours|48 hours|expire|expires|suspend|suspended|final notice|last chance|act now)\b",
    "prize": r"\b(winner|won|prize|reward|congratulations|gift card|free)\b", "delivery": r"\b(package|parcel|delivery|shipment)\b",
    "account": r"\b(verify|account|password|sign.?in|login)\b", "payment": r"\b(invoice|payment|billing|refund)\b",
    "crypto": r"\b(bitcoin|btc|crypto|wallet)\b", "storage": r"\b(storage|icloud|cloud)\b"}


def plain(text):
    try:
        return str(make_header(decode_header(str(text or ""))))
    except Exception:
        return str(text or "")


def who(header):
    """Name and address. Split on the last <...> before decoding, so a comma or @ in the name cannot break it."""
    h = re.sub(r"\s+", " ", str(header or ""))
    if found := re.findall(r"<([^<>]*)>", h):
        return plain(h[:h.rfind("<")]).strip(' "'), found[-1]
    return plain(email.utils.parseaddr(h)[0]), (re.findall(r'[^\s<>"]+@[^\s<>"]+', plain(h)) or [""])[-1]


def facts(raw):
    """What one scam email shows, without keeping its text, its full links or its files."""
    msg = email.message_from_bytes(raw)
    checks = " ".join(str(x) for x in msg.get_all("Authentication-Results") or []).lower()
    result = {k: (re.search(k + r"=(\w+)", checks) or [None, ""])[1] for k in ("spf", "dkim", "dmarc")}
    domain = lambda a: a.rsplit("@", 1)[-1].strip("> ").lower() if "@" in a else ""
    (name, sender), (_, reply) = who(msg.get("From")), who(msg.get("Reply-To"))
    links, files, text = set(), [], ""
    for p in msg.walk():
        if p.get_content_type().startswith("text/") and not p.get_filename():
            body = (p.get_payload(decode=True) or b"")[:400000].decode("utf8", "replace")
            links |= {h.lower() for h in re.findall(r"https?://([A-Za-z0-9.\-]+)", body)}
            text += " " + re.sub(r"(?s)<style.*?</style>|<[^>]+>", " ", body)
        elif p.get_filename():
            files.append(plain(p.get_filename()).rsplit(".", 1)[-1].lower()[:6])
    text = text.lower()
    return {"date": str(msg.get("Date") or ""), "name": name[:80], "fd": domain(sender), "rd": domain(reply), "subj": plain(msg.get("Subject"))[:140],
            **result, "nl": len(links), "ld": sorted(links)[:8], "att": files[:5], "chars": len(text), "w": [k for k, v in THEMES.items() if re.search(v, text)]}


def emails():
    def write(part):
        with ask("https://codeload.github.com/rf-peixoto/phishing_pot/tar.gz/9bd4695f987b79e67d72c3b274aa91458b041b52") as r, tarfile.open(fileobj=r, mode="r|gz") as tar, open(part, "w", encoding="utf8") as f:
            for m in tar:
                if m.name.endswith(".eml"):
                    f.write(json.dumps({"f": m.name.rsplit("/", 1)[-1], **facts(tar.extractfile(m).read())}, ensure_ascii=False) + "\n")
    save("email/h2.jsonl", write)


def chess(seconds=240):
    """The second look: read the November 2026 file from its start and stop after a few minutes."""
    from compression import zstd   # Python 3.14 or newer
    score = lambda x: (-99.0 if x[1] == "-" else 99.0) if x[0] == "#" else float(x)

    def write(part):
        t0, tags = time.time(), {}
        r = ask("https://database.lichess.org/standard/lichess_db_standard_rated_2026-11.pgn.zst")
        with open(part, "w", encoding="utf8", newline="") as f:
            w = csv.writer(f)
            w.writerow("ev w b res we be tc term d t plies e20 e30 e40".split())
            for line in io.TextIOWrapper(zstd.ZstdFile(r), encoding="utf8", errors="replace"):
                if m := re.match(r'\[(\w+) "(.*)"\]', line):
                    tags[m[1]] = m[2]
                elif tags and line.strip():
                    e = [score(x) for x in re.findall(r"\[%eval ([^\]]+)\]", line)]
                    w.writerow([tags.get("Event", "")[:28]] + [tags.get(k) for k in ("White", "Black", "Result", "WhiteElo", "BlackElo", "TimeControl", "Termination", "UTCDate", "UTCTime")]
                               + [line.count("%clk")] + [e[k - 1] if len(e) >= k else "" for k in (40, 60, 80)])
                    tags = {}
                    if time.time() - t0 > seconds:
                        break
    save("chess/n26.csv", write)


def music(places=("global", "us", "ph"), since="2024-12-01"):
    """The chart file is 11 GB: a big part sorted by country then date, then a block with every country's newest days.
    Find where each needed part starts and fetch only that."""
    class Stay(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            return None

    def link():
        try:
            urllib.request.build_opener(Stay).open(urllib.request.Request(KAGGLE + "gonzalopezgil/spotify-charts-daily-updated/charts_songs_daily.csv", headers={"User-Agent": "data-check"}), timeout=60)
        except urllib.error.HTTPError as e:
            return e.headers["Location"]

    def write(part):
        url = link()
        size = int(ask(url, Range="bytes=0-0").headers["Content-Range"].rsplit("/", 1)[1])
        block = lambda a, b: ask(url, Range=f"bytes={a}-{b}").read()

        def line_at(o):
            m = re.search(rb"\n(\d{4}-\d\d-\d\d),([a-z]{2,6}),", block(o, o + 6000))
            return (m[2].decode(), m[1].decode()), o + m.start() + 1

        def start(reached):
            lo, hi = 100, size - 7000
            while hi - lo > 3000:
                mid = (lo + hi) // 2
                lo, hi = (lo, mid) if reached(line_at(mid)[0]) else (mid, hi)
            return line_at(lo)[1]

        side = part.with_name("parts")
        side.mkdir(exist_ok=True)
        def copy(name, a, b, step=24_000_000):
            with ThreadPoolExecutor(3) as pool, open(side / f"{name}.csv", "wb") as f:
                for d in pool.map(lambda x: block(x, min(x + step, b) - 1), range(a, b, step)):
                    f.write(d)

        for p in places:
            end = start(lambda key: key >= (p, "9999"))
            copy(p, start(lambda key: key >= (p, since)), end)
        last = block(end - 6000, end - 1).rsplit(b"\n", 2)[1][:10].decode()
        copy("newest", start(lambda key: key[1] > last), size)
        cols = "date country rank uri artist_names track_name label peak_rank previous_rank days_on_chart streams consecutive_days entry_status peak_date entry_rank entry_date release_date artist_uris".split()
        con = duckdb.connect(str(part))
        con.execute(f"""create table s as select distinct date::date date, country, rank::int rank, uri, artist_names, track_name, label,
            peak_rank::int peak, days_on_chart::int doc, streams::bigint streams, entry_status, try_cast(entry_date as date) entry_date, try_cast(release_date as date) rel
            from read_csv('{side.as_posix()}/*.csv', header=false, names={cols}, all_varchar=true, quote='"', sample_size=-1) where date >= '{since}' and country in {tuple(places) + ("",)}""")
        ends = con.execute("select country, max(date)::varchar from s group by 1").fetchall()
        con.close()
        if len(ends) != len(places) or len({day for _, day in ends}) != 1:
            raise SystemExit(f"the places do not all reach the same day: {ends}")
    save("music/s.duckdb", write)


EXTRA = {"pay": pay, "emails": emails, "chess": chess, "music": music}

if __name__ == "__main__":
    steps = sys.argv[1:]
    if not steps or set(steps) - FILES.keys() - EXTRA.keys():
        raise SystemExit(__doc__)
    for step in steps:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda x: download(*x), FILES.get(step, {}).items()))
        EXTRA.get(step, lambda: None)()
