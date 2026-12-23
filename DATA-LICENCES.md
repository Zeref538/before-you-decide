# Where the data comes from

The code is MIT (see `LICENSE`). The tables in `data/` are summaries of other people's data, so each folder keeps the terms of its source. All sources were downloaded on 23 December 2026 unless a line says otherwise.

| Folder | Source | Terms |
|---|---|---|
| `data/chess` | [Lichess open database](https://database.lichess.org/): part of 15 September 2025 and part of November 2026 | CC0 |
| `data/scam-emails` | [Phishing Pot](https://github.com/rf-peixoto/phishing_pot) by [rf-peixoto](https://www.linkedin.com/in/rf-peixoto), at commit `9bd4695` | [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). No commercial use |
| `data/ai-prices` (votes) | [Arena leaderboard dataset](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset), 20 December 2026 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `data/ai-prices` (prices) | [LiteLLM price file](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json) | MIT, Copyright (c) 2023 Berri AI. Same licence text as in `LICENSE` |
| `data/tech-jobs` (adverts) | Indeed Hiring Lab, [job postings tracker](https://github.com/hiring-lab/job_postings_tracker) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `data/tech-jobs` (words) | "Who is hiring?" threads on Hacker News, read through its [public API](https://github.com/HackerNews/API) | Totals only. No post is copied here |
| `data/music` | Spotify daily top 200 charts, [collected on Kaggle](https://www.kaggle.com/datasets/gonzalopezgil/spotify-charts-daily-updated) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The tables here are shared under the same licence |
| `data/earthquakes` | [US Geological Survey](https://earthquake.usgs.gov/fdsnws/event/1/), 2000 to 2025 | Public domain |
| Map outline and city list | [Natural Earth](https://www.naturalearthdata.com/) 5.1.2 | Public domain |
| `data/tech-pay` | Stack Overflow Developer Survey 2026, Stack Exchange Inc. ([survey](https://survey.stackoverflow.co/2026/), [source files](https://github.com/StackExchange/Survey)). Downloaded from a [copy on Kaggle](https://www.kaggle.com/datasets/kaitoland/stack-overflow-2026-developer-trust-in-ai) | Database [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), contents DbCL 1.0. The tables here are shared under ODbL too |
| `data/wet-market` | World Food Programme, [food prices for the Philippines](https://data.humdata.org/dataset/wfp-food-prices-for-philippines) on HDX | [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/) |

What was changed: every source was grouped, counted and averaged. No raw rows are published, apart from the public list of strong earthquakes.
