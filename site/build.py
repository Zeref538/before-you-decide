"""Builds docs/ from site/ (words and layout) and data/ (numbers).

Words never carry a result by hand: they hold {{placeholders}} that are filled from data/<slug>/numbers.json
or from one cell of a table, and the build stops if one of them does not exist.

  {{tc_180_0}}                                a number, with its unit
  {{tc_180_0:0}}                              no decimals (flags: a = no minus sign, s = always show the sign, r = no unit)
  {{tc_180_0.n}}                              how many cases are behind it
  {{chess/tc_180_0}}                          a number of another project
  {{clock_lead[base=3 min;board=All games;clock_lead=20% or more].points_per_100:0}}   one table cell

Run:  python site/build.py
"""
import csv
import html
import json
import re
import sys
import zipfile
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE, DATA, DOCS = ROOT / "site", ROOT / "data", ROOT / "docs"
SLUGS = ["chess", "scam-emails", "ai-prices", "tech-jobs", "music", "earthquakes", "tech-pay", "wet-market"]
REPO = "https://github.com/Zeref538/before-you-decide"
LIVE = "https://zeref538.github.io/before-you-decide/"
MONEY = {"$": "$", "USD": "$", "EUR": "€", "GBP": "£", "AUD": "A$", "CAD": "CA$", "INR": "₹"}


@cache
def numbers(slug):
    return json.loads((DATA / slug / "numbers.json").read_text("utf-8"))


def value(text):
    try:
        v = float(text)
    except ValueError:
        return text
    return int(v) if v.is_integer() else v


@cache
def table(slug, name):
    with (DATA / slug / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return [{k: value(v) for k, v in row.items()} for row in csv.DictReader(f)]


def select(slug, name, where):
    """Rows of a table that match 'col=value;col=value'."""
    rows = table(slug, name)
    for part in filter(None, (where or "").split(";")):
        col, want = part.split("=", 1)
        rows = [r for r in rows if str(r[col]) == want]
    return rows


def show(v, unit="", digits=None, flags=""):
    if isinstance(v, str):
        if m := re.fullmatch(r"(\d{4})-(\d\d)(?:-(\d\d))?", v):
            d = date(int(m[1]), int(m[2]), int(m[3] or 1))
            return f"{d.day} {d:%B %Y}" if m[3] else f"{d:%B %Y}"
        return v
    if digits is None:
        digits = len(str(v).split(".")[1]) if isinstance(v, float) and not v.is_integer() else 0
    v = Decimal(v).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP)  # same rounding as the browser
    text = f"{abs(v):,.{digits}f}"
    if "r" not in flags:
        text = MONEY[unit] + text if unit in MONEY else text + "%" if unit == "%" else text
    sign = "" if "a" in flags or not v else "−" if v < 0 else "+" if "s" in flags else ""
    return sign + text


HOLE = re.compile(r"\{\{(?:([a-z-]+)/)?([A-Za-z0-9_.]+?)(?:\[([^\]]*)\]\.(\w+))?(?::(\d*)([asr]*))?\}\}")


def fill(text, slug):
    def one(m):
        s, key, where, col, digits, flags = m[1] or slug, m[2], m[3], m[4], m[5], m[6] or ""
        digits = int(digits) if digits else None
        if col:
            rows = select(s, key, where)
            if len(rows) != 1:
                sys.exit(f"{slug}: {m[0]} matches {len(rows)} rows, wanted 1")
            v, unit = rows[0][col], ""
            if "pct" in col:
                unit = "%"
            elif col in ("price", "top_price"):
                unit = "$"
            elif rows[0].get("currency") and col in ("low_quarter", "middle", "high_quarter"):
                unit = rows[0]["currency"]
        else:
            known = numbers(s)
            if key.endswith(".n") and key not in known:
                v, unit = known[key[:-2]]["n"], ""
            elif key in known:
                v, unit = known[key]["value"], known[key].get("unit", "")
            else:
                sys.exit(f"{slug}: no number called {key}")
        return html.escape(show(v, unit, digits, flags))
    out = HOLE.sub(one, text)
    if "{{" in out:
        sys.exit(f"{slug}: unfilled placeholder near {out[out.index('{{'):][:80]!r}")
    return out


def read(path):
    """'key: value' lines first, then parts that start with '== name'."""
    head, *parts = re.split(r"^== *", path.read_text("utf-8"), flags=re.M)
    meta = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
    return meta, [(p.split("\n", 1)[0].strip(), p.split("\n", 1)[1].strip()) for p in parts]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def report_zip(slug):
    """The Power BI report as one download. One fixed date, so the same report gives the same bytes."""
    root = SITE.parent
    files = [p for p in (root / "powerbi" / slug).rglob("*") if p.is_file() and ".pbi" not in p.parts]
    with zipfile.ZipFile(DOCS / slug / f"{slug}-powerbi.zip", "w") as z:
        for name, p in sorted([("DATA-LICENCES.md", root / "DATA-LICENCES.md")] + [(p.relative_to(root / "powerbi").as_posix(), p) for p in files]):
            z.writestr(zipfile.ZipInfo(name, (2026, 12, 23, 0, 0, 0)), p.read_bytes(), zipfile.ZIP_DEFLATED)


def data_js(slug, tables, extra=()):
    out = {}
    for spec in tables:
        m = re.fullmatch(r"(?:([a-z-]+)/)?(\w+)(?:\[(.*)\])?", spec.strip())
        rows = select(m[1] or slug, m[2], m[3])
        if not rows:
            sys.exit(f"no rows match {spec.strip()}")
        out[spec.strip().split("[")[0]] = {"cols": list(rows[0]), "rows": [list(r.values()) for r in rows]}
    nums = {k: v["value"] for k, v in numbers(slug).items()} if slug else {}
    return "const DATA = " + json.dumps({"tables": out, "numbers": nums}, ensure_ascii=False, separators=(",", ":")) + ";\n"


SUN = '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 1.5a6.5 6.5 0 0 1 0 13z" fill="currentColor"/></svg>'
ARROW = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 8h11M9 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
ICON = """<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230a0c12'/%3E%3Crect width='63' height='63' x='0.5' y='0.5' rx='13.5' fill='none' stroke='%238b5cf6' stroke-opacity='0.45'/%3E%3Ctext x='30' y='45' font-family='ui-monospace, Consolas, monospace' font-size='38' font-weight='700' text-anchor='middle' fill='%23e6edf3'%3Ez%3C/text%3E%3Ccircle cx='47' cy='42' r='4.5' fill='%238b5cf6'/%3E%3C/svg%3E">"""


def one_group(html, where):
    """A browser treats radio buttons with the same name as one group, so two groups may never share a name."""
    groups = [n for box in re.findall(r"<fieldset.*?</fieldset>", html, re.S) for n in set(re.findall(r'type="radio" name="([^"]+)"', box))]
    twice = {n for n in groups if groups.count(n) > 1}
    if twice:
        sys.exit(f"{where}: two groups of buttons share the name {sorted(twice)}")


def share(title, about, here):
    """What a search engine or a chat app needs to show a page: its one address, a picture and who made it."""
    own = DOCS / here.split("/")[0] / "dashboard.png"
    picture = LIVE + (own if here and own.exists() else DOCS / "img" / "home.png").relative_to(DOCS).as_posix()
    facts = {"@context": "https://schema.org", "@type": "Article" if here else "WebSite", "headline" if here else "name": title,
             "description": about, "url": LIVE + here, "image": picture, "inLanguage": "en",
             "author": {"@type": "Person", "name": "John Andrei Martinez", "url": "https://johnandrei.vercel.app/"}}
    return f"""<link rel="canonical" href="{LIVE}{here}">
<meta property="og:type" content="{"article" if here else "website"}">
<meta property="og:site_name" content="Before you decide">
<meta property="og:image" content="{picture}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(facts, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>"""


def page(title, about, body, up, scripts, here, brand, switch=False, cls=""):
    one_group(body, title)
    seg = ('<div class="seg" role="group" aria-label="Reading level"><button id="m-plain" aria-pressed="true">Simple</button>'
           '<button id="m-expert" aria-pressed="false">Technical</button></div>') if switch else ""
    return f"""<!doctype html>
<html lang="en" data-view="plain">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(about)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(about)}">
<meta property="og:url" content="{LIVE}{here}">
{share(title, about, here)}
{ICON}
<link rel="stylesheet" href="{up}base.css">
<link rel="stylesheet" href="{up}dash.css">
<script>try {{ const t = localStorage.getItem("byd-theme"); if (t) document.documentElement.dataset.theme = t; }} catch (e) {{}}</script>
</head>
<body{f' class="{cls}"' if cls else ""}>
<a class="skip" href="#main">Skip to the answer</a>
<canvas class="dot-field" aria-hidden="true"></canvas>
<div class="bar"><div class="wrap">
<a class="mark" href="https://johnandrei.vercel.app" aria-label="zeref. portfolio home">zeref<span>.</span></a>
<div class="brand"><span class="sep">/</span>{brand}</div>
{seg}
<button class="iconbtn" id="theme" type="button" aria-label="Switch between light and dark">{SUN}</button>
</div></div>
{body}
{"".join(f'<script src="{s}"></script>' for s in scripts)}
</body>
</html>
"""


def footer(up, role, links, strip):
    return f"""<footer class="site-foot">
<div class="wrap foot-grid">
<div><div class="author"><img src="{up}img/john.jpg" alt="" width="56" height="56"><div><p class="author-name">John Andrei Martinez</p><p class="author-role">{role}</p><a class="author-link" href="https://johnandrei.vercel.app">Visit my portfolio</a></div></div></div>
<nav aria-label="More"><p class="foot-h">This project</p>{"".join(f'<a href="{h}">{t}</a>' for h, t in links)}</nav>
<nav aria-label="Elsewhere"><p class="foot-h">More work</p><a href="https://johnandrei.vercel.app">Portfolio</a><a href="https://github.com/Zeref538">GitHub</a></nav>
</div>
<div class="foot-strip caps">{"".join(f"<span>{s}</span>" for s in strip)}</div>
<div class="wrap foot-base small">Fonts: Schibsted Grotesk, Newsreader and Sora, SIL OFL.</div>
</footer>"""


def dashboard(slug, metas):
    meta, parts = read(SITE / slug / "page.html")
    part = dict(parts)
    tool = (SITE / slug / "tool.html").read_text("utf-8")
    app, picture = meta["app"], DOCS / slug / "dashboard.png"
    file_link = f"{REPO}/raw/main/tableau/workbooks/{slug}.twbx" if app == "Tableau" else f"{slug}-powerbi.zip"
    live = f'<a href="{meta["live"]}">Open it live on Tableau Public</a>' if "live" in meta else ""
    shot = (f'<a class="file" href="dashboard.png"><img src="dashboard.png" loading="lazy" width="1200" height="1000" alt="The same findings as a {app} dashboard"></a>'
            if picture.exists() else "")
    others = "".join(f'<li><a href="../{s}/"><span>{m["question"]}</span><small>{m["topic"]}</small></a></li>' for s, m in metas.items() if s != slug)
    body = f"""<main id="main" class="board">
<header class="console ask">
<div class="ask-text"><h1>{meta["question"]}</h1><p class="answer">{meta["answer"]}</p><p class="cases">{meta["cases"]}</p></div>
{tool}
</header>
<div class="tiles">
<section class="tile do w7"><h2>Do this</h2><ul>{part["do"]}</ul></section>
<section class="tile avoid w5"><h2>Avoid this</h2><ul>{part["avoid"]}</ul></section>
{part["charts"]}
</div>
<div class="under"><h2>How sure is this?</h2><ul>{part["sure"]}</ul></div>
<div class="under"><h2>The same thing in {app}</h2><div>{shot}<p>{part["file"]}</p><p class="links">{live}<a href="{file_link}">Download the {app} file</a><a href="case-study.html">Read how it was made</a></p></div></div>
<div class="under"><h2>Seven more questions</h2><ul class="more">{others}</ul></div>
<div class="under"><h2>Where the data is from</h2><p>{part["credit"]}</p></div>
</main>"""
    foot = footer("../", "Studies computer science and builds small data projects.",
                  [("case-study.html", "Case study"), (REPO, "Source code"), (f"{REPO}/tree/main/data/{slug}", "Data as CSV")],
                  [meta["topic"], f"Made with {app}", "Advice first, charts second"])
    text = page(meta["question"] + " | Before you decide", re.sub("<[^>]+>", "", meta["answer"]), body + foot, "../",
                ["data.js"] + (["../land.js"] if "land" in meta else []) + ["../charts.js", "page.js", "../site.js"],
                slug + "/", '<a href="../">Before you decide</a>')
    write(DOCS / slug / "index.html", fill(text, slug))
    write(DOCS / slug / "data.js", data_js(slug, meta["tables"].split(" | ")))
    write(DOCS / slug / "page.js", (SITE / slug / "page.js").read_text("utf-8"))


def figure(slug, name):
    """The dashboard card (or the picker line) that holds this id, as a figure for the case study."""
    text = (SITE / slug / "page.html").read_text("utf-8")
    blocks = re.findall(r"<article .*?</article>", text, re.S)
    found = [b for b in blocks if f'id="{name}"' in b] or [line for line in text.splitlines() if f'id="{name}"' in line]
    if len(found) != 1:
        sys.exit(f"{slug}: {len(found)} dashboard cards hold {name}, wanted 1")
    card = re.sub(r'^<article class="tile [^"]*">', '<figure class="tile fig">', found[0])
    return card.replace("</article>", "</figure>").replace("<h2>", "<h3>").replace("</h2>", "</h3>")


def both(slug, text):
    """A paragraph that starts with 'S:' is for Simple, 'T:' for Technical, '[id]' is a dashboard chart; the rest is for both."""
    out = []
    for block in re.split(r"\n\s*\n", text):
        if chart := re.fullmatch(r"\[([\w-]+)\]", block.strip()):
            out.append(figure(slug, chart[1]))
            continue
        mode = {"S:": "plain", "T:": "expert"}.get(block[:2])
        if mode:
            out.append(f'<p data-mode="{mode}">{block[2:].strip()}</p>')
        else:
            out.append(block if block.startswith("<") else f"<p>{block}</p>")
    return "\n".join(out)


def case(slug, meta):
    c, parts = read(SITE / slug / "case.html")
    tool = (SITE / slug / "tool.html").read_text("utf-8")
    specs = "".join("<div><dt>{}</dt><dd>{}</dd></div>".format(*c[f"spec{i}"].split(" | ")) for i in range(1, 5))
    steps = "".join("<li><span class=\"it\">{}</span><b>{}</b> {}</li>".format(i, *c[f"step{i}"].split(" | ")) for i in range(1, 4))
    hero = f"""<header class="hero"><div class="console"><div class="console-body"><div class="console-side">
<div class="hero-kick"><p class="caps lined">Case study: {meta["topic"]}</p></div>
<h1>{c["title"]}</h1>
<p class="spec it">{c["spec"]}</p>
<p class="lede side-lede" data-mode="plain">{c["simple"]}</p>
<p class="lede side-lede" data-mode="expert">{c["technical"]}</p>
<dl class="specs">{specs}</dl>
<div class="side-cta"><a class="pill" href="./">Open the dashboard</a><p class="small muted">Free, no account, works on a phone.</p></div>
</div><div class="console-main">
<p class="display">{c["statement"]}</p>
<ol class="steps">{steps}</ol>
<p class="caps try">Try it here</p>
{tool}
</div></div></div></header>"""
    chapters = []
    for i, (name, text) in enumerate(parts, 1):
        sid, label, plain, expert = [x.strip() for x in name.split("|")]
        chapters.append(f"""<section class="panel-sec" id="{sid}"><div class="console">
<div class="console-head"><span class="step-no">{i:02}</span><span class="caps">{label}</span></div>
<div class="console-body"><div class="console-side"><div class="side-stick"><h2 data-mode="plain">{plain}</h2><h2 data-mode="expert">{expert}</h2></div></div>
<div class="console-main">
{both(slug, text)}
</div></div></div></section>""")
    body = f"""{hero}
<div class="page-grid"><nav class="rail" aria-label="Chapters"><p class="caps rail-h">Contents</p></nav>
<main id="main">
{"".join(chapters)}
</main></div>
<section class="closing"><p class="display closing-line">{c["closing"]}</p></section>"""
    foot = footer("../", "Builds and measures small software projects. This page is one of his case studies.",
                  [("./", "Live dashboard"), (REPO, "Source code"), (f"{REPO}/tree/main/data/{slug}", "Data as CSV")],
                  [meta["topic"], f"Made with {meta['app']}", "Code is MIT"])
    text = page(f"{re.sub('<[^>]+>', '', c['title'])} | Case study", c["about"], body + foot, "../",
                ["data.js"] + (["../land.js"] if "land" in meta else []) + ["../charts.js", "page.js", "../site.js"],
                slug + "/case-study.html", '<a href="../">Before you decide</a>', switch=True)
    write(DOCS / slug / "case-study.html", fill(text, slug))


def story():
    """The one case study for the whole project, at the root of the site."""
    c, parts = read(SITE / "case.html")
    tiles = read(SITE / "home.html")[1]
    specs = "".join("<div><dt>{}</dt><dd>{}</dd></div>".format(*c[f"spec{i}"].split(" | ")) for i in range(1, 5))
    steps = "".join("<li><span class=\"it\">{}</span><b>{}</b> {}</li>".format(i, *c[f"step{i}"].split(" | ")) for i in range(1, 4))
    board = f'<div class="tiles">{dict(tiles)["tiles"].replace("%ARROW%", ARROW)}</div>'
    asked = re.findall(r'href="([\w-]+)/"[^>]*>\s*<h2>(.*?)</h2>\s*<p class="sub">(.*?)</p>', dict(tiles)["tiles"], re.S)
    if len(asked) != 8:
        sys.exit(f"case study: found {len(asked)} home tiles, wanted 8")
    asked_list = '<ul class="asked">' + "".join(
        f'<li><a href="{s}/"><b>{q.strip()}</b><span>{a.strip()}</span></a></li>' for s, q, a in asked) + "</ul>"
    hero = f"""<header class="hero"><div class="console"><div class="console-body"><div class="console-side">
<div class="hero-kick"><p class="caps lined">Case study: the whole project</p></div>
<h1>{c["title"]}</h1>
<p class="spec it">{c["spec"]}</p>
<p class="lede side-lede" data-mode="plain">{c["simple"]}</p>
<p class="lede side-lede" data-mode="expert">{c["technical"]}</p>
<dl class="specs">{specs}</dl>
<div class="side-cta"><a class="pill" href="./">Open the dashboards</a><p class="small muted">Free, no account, works on a phone.</p></div>
</div><div class="console-main">
<p class="display">{c["statement"]}</p>
<ol class="steps">{steps}</ol>
<p class="caps try">The eight questions</p>
{asked_list}
</div></div></div></header>"""
    chapters = []
    for i, (name, text) in enumerate(parts, 1):
        sid, label, plain, expert = [x.strip() for x in name.split("|")]
        body = both("", text)
        if sid == "eight":
            body += board
        chapters.append(f"""<section class="panel-sec" id="{sid}"><div class="console">
<div class="console-head"><span class="step-no">{i:02}</span><span class="caps">{label}</span></div>
<div class="console-body"><div class="console-side"><div class="side-stick"><h2 data-mode="plain">{plain}</h2><h2 data-mode="expert">{expert}</h2></div></div>
<div class="console-main">
{body}
</div></div></div></section>""")
    page_body = f"""{hero}
<div class="page-grid"><nav class="rail" aria-label="Chapters"><p class="caps rail-h">Contents</p></nav>
<main id="main">
{"".join(chapters)}
</main></div>
<section class="closing"><p class="display closing-line">{c["closing"]}</p></section>"""
    foot = footer("", "Builds and measures small software projects. This page is the case study for all eight dashboards.",
                  [("./", "Live dashboards"), (REPO, "Source code"), (f"{REPO}/tree/main/data", "Data as CSV")],
                  ["Eight questions", "Tableau and Power BI", "Code is MIT"])
    text = page(f"{c['title']} | Case study", c["about"], page_body + foot, "",
                ["data.js", "land.js", "charts.js", "page.js", "site.js"],
                "case-study.html", '<a href="./">Before you decide</a>', switch=True)
    write(DOCS / "case-study.html", fill(text, ""))


def home():
    meta, parts = read(SITE / "home.html")
    part = dict(parts)
    body = f"""<main id="main" class="board">
<header class="home-top"><h1>{meta["title"]}</h1><p>{meta["statement"]}</p></header>
<div class="tiles">{part["tiles"].replace("%ARROW%", ARROW)}</div>
<div class="under"><h2>{meta["how"]}</h2><div>{part["how"]}</div></div>
</main>"""
    foot = footer("", "Studies computer science and builds small data projects.",
                  [(REPO, "Source code"), (f"{REPO}/tree/main/data", "Data as CSV"), (f"{REPO}/blob/main/DATA-LICENCES.md", "Data licences")],
                  ["Eight questions", "Tableau and Power BI", "Advice first, charts second"])
    write(DOCS / "index.html", fill(page("Before you decide: 8 everyday questions, answered with data", meta["about"], body + foot, "",
          ["data.js", "land.js", "charts.js", "page.js", "site.js"], "", "Before you decide", cls="home"), ""))
    write(DOCS / "data.js", data_js("", meta["tables"].split(" | ")))
    write(DOCS / "page.js", fill((SITE / "home.js").read_text("utf-8"), ""))


def main():
    ready = [s for s in SLUGS if (SITE / s / "page.html").exists()]
    metas = {s: read(SITE / s / "page.html")[0] for s in ready}
    for s in ready:
        dashboard(s, metas)
        if metas[s]["app"] == "Power BI":
            report_zip(s)
        if (SITE / s / "case.html").exists():
            case(s, metas[s])
    if (SITE / "home.html").exists():
        home()
    if (SITE / "case.html").exists():
        story()
    print("built", len(ready), "of", len(SLUGS), "dashboards,", len(list(DOCS.glob("*/case-study.html"))), "case studies")


if __name__ == "__main__":
    main()
