# Before you decide

Eight questions people really ask, answered with real data. Each page says what to do and what to avoid first, and shows the proof underneath, for someone with no data background.

**[Open the website](https://zeref538.github.io/before-you-decide/)** · every page has a dashboard, a case study, and a Tableau or Power BI file to download. The four Tableau dashboards also open live on [Tableau Public](https://public.tableau.com/app/profile/john.andrei.martinez5114).

![The home page: a map of strong earthquakes, and what three AI models cost](docs/img/home.png)

## Result

| Question | Advice | Proof | Counted from | Made in |
|---|---|---|---|---|
| [How do I lose fewer games?](https://zeref538.github.io/before-you-decide/chess/) | Play a clock that adds seconds | 28 of 100 three-minute games end on time. With 2 extra seconds a move it is 21 | 1,403,604 chess games | Tableau |
| [Is this email a scam?](https://zeref538.github.io/before-you-decide/scam-emails/) | Read what comes after the @ | 91% of scams using a known company's name did not come from its address | 12,864 scam emails | Power BI |
| [Which AI is worth paying for?](https://zeref538.github.io/before-you-decide/ai-prices/) | Start cheap, pay more only when it fails you | 94% of models are beaten by a cheaper one | 234 AI models | Tableau |
| [What gets people hired in tech?](https://zeref538.github.io/before-you-decide/tech-jobs/) | Put one AI project you can explain on your CV | 18% of startup job posts named AI in 2023, 59% in 2026 | 15,313 job posts, plus Indeed's daily counts | Power BI |
| [What makes a song last on Spotify?](https://zeref538.github.io/before-you-decide/music/) | Keep pushing a song after release week | 44% of songs that reached the chart later stayed 30 days or more, against 16% that started there | 4,377 songs | Tableau |
| [What happens after a strong quake?](https://zeref538.github.io/before-you-decide/earthquakes/) | Get ready for the next shake right away | After a quake of 7 or more, 83% had another of 5 or more within a day | 143,585 earthquakes | Tableau |
| [What pay should I ask for?](https://zeref538.github.io/before-you-decide/tech-pay/) | Open above the middle | US, 6 to 10 years: the middle is $145,000, the top quarter starts at $190,000 | 6,864 developers | Power BI |
| [Which vegetables should I skip this month?](https://zeref538.github.io/before-you-decide/wet-market/) | Skip the two that jumped the most | It cut the bill by 6.3%, and was cheaper in 29 of 29 places | 86,251 market prices | Power BI |

Two ideas failed, and the pages say so:

- **Stocking up on onions when they look cheap** saved 2.6% on old prices, then lost 1.0% on prices it had never seen.
- **The 10% pay gap for working fully in the office** shrinks to 3 to 4% once people with the same job title are compared.

## Run it

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows. On Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q               # 84 passed
python site/build.py              # writes the website to docs/
python -m http.server -d docs     # open http://localhost:8000
```

The tables in `data/` are in the repository, so the website builds with no download. To start again from the raw files:

```bash
export RAW_DIR=~/before-you-decide-raw
python pipeline/fetch.py quakes    # or: ai jobs quakes pay emails chess music
python pipeline/quakes.py          # writes data/earthquakes/
```

No account or key is needed. The hiring posts have their own script (`pipeline/fetch_hn.py`), and the second set of chess games needs Python 3.14. Most sources keep growing, so a new download can move the numbers a little.

To open the files behind the pages: `tableau/workbooks/*.twbx` in Tableau Public (free), and `powerbi/<name>/<name>.pbip` in Power BI Desktop (free). In Power BI, press **Refresh now** on the yellow bar.

## Architecture

```mermaid
flowchart LR
  A[Raw files, kept outside the repository] -->|pipeline/, DuckDB| B[data/: small tables and numbers.json]
  B -->|tableau/| C[4 Tableau workbooks]
  B -->|powerbi/| D[4 Power BI reports]
  B -->|site/build.py| E[docs/: 8 dashboards, 8 case studies]
```

The website, Tableau and Power BI all read the same tables, so they show the same numbers. The wet market tables come from an earlier project, [ph-data-analysis](https://github.com/Zeref538/ph-data-analysis). The website is plain files with its own charts, and has no server.

## Evaluation

- **Every number on a page is traced.** Pages pull numbers from `numbers.json`, which also holds how many cases each one covers. A number typed by hand stops the tests unless it is listed with its reason in `site/typed.json`.
- **Rules were tested on prices they had never seen.** The market rules were chosen on older prices and scored once on newer ones. That is how the onion rule was caught.
- **Reports cannot fall behind.** A test rebuilds each Power BI report and compares it with the saved one.
- **The pages were opened, not only built:** all 17, at phone and desktop width, in light and dark.

## Limitations

- "Happens together" is not "causes". Songs that arrive late may last longer because they were better songs, not because someone kept pushing them.
- The chess games come from about 11 hours of one day, on one website. The same counts on 176,841 games from November 2026 gave the same clock advice, but higher comeback numbers.
- The scam emails were caught by trap inboxes. Real inboxes with a good filter see a different mix.
- AI scores are votes for the answer people liked more. Nobody checked that it was right.
- Pay is what developers typed into a survey, not payslips.
- The job words come from one startup forum. Most companies never post there.

## What I would do next

- Run the market and jobs pages on a monthly schedule, so the advice stays current.
- Add longer chess games (15 minutes and up), where a clock that adds seconds may matter less.
- Watch five people with no data background use one page, and fix what they misread.

## Card summary

Eight everyday questions answered with real data, from scam emails to pay, with advice first and the proof underneath.
Four Tableau workbooks, four Power BI reports and a website, all built from the same tested tables.

## Data and license

Code is MIT. Each folder in `data/` keeps the terms of its source: see [DATA-LICENCES.md](DATA-LICENCES.md). The scam email tables are for non-commercial use only. No email text, player names or live scam links are published here.
