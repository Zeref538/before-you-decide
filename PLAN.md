# Plan

**What it is.** One website with eight dashboards. Each one answers a question people really face, says what to do and what to avoid, and shows the proof underneath.

**Who it is for.** Someone with no data background who has to decide something this week.

**Working means:** a visitor can read the advice on any page in under a minute, change something on the page (pick a country, a brand, a city), and see the numbers behind the advice with how many cases they rest on.

## The eight

| Page | Question | Made in |
|---|---|---|
| `chess` | How do I lose fewer games? | Tableau |
| `scam-emails` | Is this email a scam? | Power BI |
| `ai-prices` | Which AI is worth paying for? | Tableau |
| `tech-jobs` | What gets people hired in tech? | Power BI |
| `music` | What makes a song last on Spotify? | Tableau |
| `earthquakes` | What happens after a strong quake? | Tableau |
| `tech-pay` | What pay should I ask for? | Power BI |
| `wet-market` | Which vegetables should I skip this month? | Power BI |

## How it fits together

1. `pipeline/` turns each raw file into small tables in `data/<project>/`, plus `numbers.json` with every headline number and how many cases it covers.
2. `tableau/` and `powerbi/` build the workbooks and reports from those tables.
3. `site/build.py` builds the website from the same tables, so all three show the same numbers.

Raw files stay outside the repository (`RAW_DIR`). Some are large, and some hold things that must not be published, such as scam email text and player names.

## Rules

- Advice first, charts second.
- Every number says how many cases it covers.
- A weak spot or a tie is on the page, in plain words.
- "Happens together" is never written as "causes".
- No names of players, no email addresses, no live scam links.

## Not doing

- No forecasts and no machine learning. These are questions past data can answer.
- No server. The website is plain files.
- No paid Tableau or Power BI licence.

## Options turned down

- **Only Tableau Public and Power BI pages embedded.** A live Power BI embed needs a work or school account, and both load slowly on a phone. The website draws its own charts, and the Tableau and Power BI files are there to open.
- **Eight separate repositories.** The same build steps would be copied eight times.
- **AI prices from OpenRouter.** Its terms do not allow copying them. LiteLLM's price file is open.
