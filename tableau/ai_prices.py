from book import *

wb, N, DATA = open_book("ai-prices")
JOB = "What is it for?"
JOBS = ["Everything", "Coding", "Creative writing", "Maths", "Following instructions", "Hard questions", "Long chats", "Long questions", "Not in English", "Business and money", "Law and government", "Health"]
wb.param(JOB, JOBS, "Everything")
best = {"Best buy": COLOR, "Beaten": GREY}
models = wb.source(DATA / "models.csv", captions={"kind": "Model"}, formats={"price": "c$#,##0.00", "wins_vs_top": "n0", "votes": INT}, colors={"kind": best},
                   calcs={"kind": ("string", 'IF [value] = "Best at its price" THEN "Best buy" ELSE "Beaten" END')})
budget = wb.source(DATA / "budget.csv", formats={"wins_vs_top": "n0", "price": "c$#,##0.00"})
close = wb.source(DATA / "cheapest_close.csv", formats={"times_cheaper": '*0"x"', "price": "c$#,##0.00", "top_price": "c$#,##0.00"})
for s in (models, budget):
    wb.follow(s, "task", JOB)
wb.sheet("Price and votes", models, "circle", rows=["sum:wins_vs_top"], cols=["sum:price"], color="kind", follow="task", log=["sum:price"], detail=["model", "maker", "sum:votes"],
         title="Paying more stops helping quite early. Each dot is one AI model", axis={"sum:wins_vs_top": "Votes won of 100, against the top", "sum:price": "Price for a million tokens (each step is 10 times more)"},
         tooltip="<model> by <maker>\n<sum:price> for a million tokens\nWins <sum:wins_vs_top> of 100 votes against the top model (<sum:votes> votes)")
wb.sheet("The cheap one that keeps up", close, "bar", rows=["task", "model"], cols=["sum:times_cheaper"], label="sum:times_cheaper", solid=COLOR, sort=("task", "sum:task_order", "ASC"),
         title="The cheap one that keeps up, job by job", axis={"sum:times_cheaper": "Times cheaper than the top model"}, fixed={"sum:times_cheaper": (0, 105)},
         tooltip="<task>: <model> costs <sum:price>\nThe top model costs <sum:top_price>", detail=["sum:price", "sum:top_price"])
wb.sheet("What each budget buys", budget, "bar", rows=["budget", "model"], cols=["sum:wins_vs_top"], label="sum:wins_vs_top", follow="task", solid=COLOR, sort=("budget", "sum:budget_order", "ASC"),
         title="What each budget buys", axis={"sum:wins_vs_top": "Votes won, out of 100, against the top model. Equal is 50"}, fixed={"sum:wins_vs_top": (0, 60)},
         tooltip="<budget> for a million tokens: <model>\nWins <sum:wins_vs_top> of 100 votes against the top model", detail=["sum:price"])
wb.sheet("The best buy at each price", models, "bar", rows=["model"], cols=["sum:price"], label="sum:price", follow="task", keep=("value", ["Best at its price"]), solid=COLOR, sort=("model", "sum:wins_vs_top", "DESC"),
         title="No cheaper model beats these. Most liked at the top", axis={"sum:price": "Price for a million tokens"},
         tooltip="<model>: <sum:price> for a million tokens\nWins <sum:wins_vs_top> of 100 votes against the top model")
n = lambda k: N[k]["value"]
page(wb, "Which AI is worth paying for", "Which AI is worth paying for?", JOB,
     do=f"Start cheap, pay more only when it fails you. GLM-5.3-Flash costs ${n('glm_price'):.2f} for a million tokens. The ${n('top_price'):.0f} top model wins only {n('top_beats_glm'):.0f} of 100 votes against it.",
     avoid=f"Do not take a high price as a sign of quality. {n('beaten_by_cheaper'):.0f}% of these {n('models_matched')} models are beaten by a cheaper one.",
     sheets=["Price and votes", "The cheap one that keeps up", "What each budget buys", "The best buy at each price"], legends=[("Price and votes", "kind")],
     note=f"Votes: Arena leaderboard, {n('votes_date')}, CC BY 4.0. Prices: LiteLLM price list, MIT licence, (c) 2023 Berri AI. A vote is a taste, not a check that the answer was right. Price mixes three parts reading with one part writing.")
