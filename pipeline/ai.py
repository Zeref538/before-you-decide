"""Which AI is worth paying for: people's blind votes (Arena) next to list prices (LiteLLM's open price file, MIT licence)."""
import json, re
from collections import defaultdict
from common import Out, RAW, con

TASKS = {
    "overall": "Everything", "coding": "Coding", "creative_writing": "Creative writing", "math": "Maths",
    "instruction_following": "Following instructions", "hard_prompts": "Hard questions", "multi_turn": "Long chats",
    "longer_query": "Long questions", "non_english": "Not in English",
    "industry_business_and_management_and_financial_operations": "Business and money",
    "industry_legal_and_government": "Law and government", "industry_medicine_and_healthcare": "Health",
}
BANDS = [("Under $0.25", 0.25), ("Under $0.50", 0.5), ("Under $1", 1), ("Under $2", 2), ("Under $5", 5), ("Any price", 1e9)]
MIN_VOTES = 500
OWN = {"openai", "anthropic", "gemini", "xai", "zai", "deepseek", "mistral", "moonshot", "dashscope", "minimax", "xiaomi_mimo", "cohere_chat"}   # sellers that made the model
MAKERS = {"openai": "OpenAI", "xai": "xAI", "zai": "Z.ai", "ibm": "IBM", "ai21": "AI21", "minimax": "MiniMax", "deepseek": "DeepSeek",
          "bytedance": "ByteDance", "stepfun": "StepFun", "moonshot": "Moonshot", "nvidia": "NVIDIA"}


def plain(name):
    """'GLM-5.3 (Max)', 'zai/glm-5.3' and 'claude-opus-4-5-20251101' style names become plain text, so the two lists can be joined."""
    name = re.sub(r"\(.*?\)", "", name.split("/")[-1].lower())
    name = re.sub(r"(?<=\d)-(?=\d(?![\da-z]))", ".", name)          # opus-4-5 is opus 4.5, but llama-3-8b stays as it is
    return re.sub(r"-20\d{6}|preview|[^a-z0-9.]", "", name)


def wins(a, b):
    """How many of 100 blind votes a gets against b (the Arena score is built so this formula holds)."""
    return 100 / (1 + 10 ** ((b - a) / 400))


def prices():
    """(read, write) in dollars per million tokens: the maker's own price, or the middle price of the companies that host it."""
    listed = json.load(open(RAW / "ai" / "prices" / "litellm.json", encoding="utf-8"))
    own, hosts = defaultdict(list), defaultdict(list)
    for key, m in listed.items():
        read, write, seller = m.get("input_cost_per_token"), m.get("output_cost_per_token"), m.get("litellm_provider")
        if isinstance(read, float) and isinstance(write, float) and read > 0 and write > 0:
            (own if seller in OWN else hosts)[plain(key)].append((read * 1e6, write * 1e6))
    middle = lambda found: sorted(found, key=lambda p: 3 * p[0] + p[1])[len(found) // 2]
    return {name: middle(own.get(name) or hosts[name]) for name in {*own, *hosts}}


def main():
    out, cost = Out("ai-prices"), prices()
    votes = con().execute(f"""select category, model_name, organization, license, rating, rating_lower, rating_upper, vote_count, leaderboard_publish_date
        from '{(RAW / 'ai' / 'text_latest.parquet').as_posix()}' where vote_count >= {MIN_VOTES} order by rating desc""").fetchall()
    out.number("votes_date", max(v[8] for v in votes))
    models, ladder, close = [], [], []
    for order, (key, task) in enumerate(TASKS.items(), 1):
        seen, group = set(), []
        for _, name, maker, licence, score, low, high, n, _ in (v for v in votes if v[0] == key):
            p = plain(name)
            if p not in cost or p in seen:   # the same model is listed once per thinking level: keep its best score
                continue
            seen.add(p)
            read, write = cost[p]
            group.append(dict(name=re.sub(r"\s*\(.*?\)", "", name), maker=MAKERS.get(maker, maker.title()), open="Yes" if licence != "Proprietary" else "No",
                              read=round(read, 3), write=round(write, 3), price=round((3 * read + write) / 4, 3), score=score, low=low, high=high, n=int(n)))
        top = group[0]
        best_so_far = 0
        for m in sorted(group, key=lambda m: (m["price"], -m["score"])):
            m["value"] = "Best at its price" if m["score"] > best_so_far else "Beaten by a cheaper one"
            best_so_far = max(best_so_far, m["score"])
        for m in group:
            models.append([task, order, m["name"], m["maker"], m["open"], m["read"], m["write"], m["price"], round(m["score"]), m["n"],
                           round(wins(m["score"], top["score"]), 1), m["value"]])
        for rank, (band, limit) in enumerate(BANDS, 1):
            fits = [m for m in group if m["price"] < limit]
            m = max(fits, key=lambda m: m["score"])
            ladder.append([task, order, band, rank, m["name"], m["maker"], m["price"], round(wins(m["score"], top["score"]), 1)])
        # "close" = the top model wins no more than 60 of 100 votes against it
        m = min((m for m in group if wins(top["score"], m["score"]) <= 60), key=lambda m: m["price"])
        close.append([task, order, m["name"], m["maker"], m["price"], top["name"], top["maker"], top["price"],
                      round(top["price"] / m["price"], 1), round(wins(top["score"], m["score"]), 1)])
        if key == "overall":
            out.number("top_name", top["name"]); out.number("top_price", top["price"], unit="$")
            out.number("models_matched", len(group))
            out.number("beaten_by_cheaper", round(100 * sum(m["value"] != "Best at its price" for m in group) / len(group), 1), len(group), "%")
            glm = next(m for m in group if m["name"] == "GLM-5.3-Flash")
            out.number("glm_price", glm["price"], unit="$"); out.number("top_beats_glm", round(wins(top["score"], glm["score"]), 1))
            out.number("top_votes", top["n"]); out.number("glm_votes", glm["n"])
            out.number("top_score_low", round(top["low"])); out.number("top_score_high", round(top["high"]))
            for m2 in group[:15]:
                out.number("beats_" + plain(m2["name"]), round(wins(top["score"], m2["score"]), 1), m2["n"])
    out.table("models", ["task", "task_order", "model", "maker", "open_model", "price_read", "price_write", "price", "score", "votes", "wins_vs_top", "value"], models)
    out.table("budget", ["task", "task_order", "budget", "budget_order", "model", "maker", "price", "wins_vs_top"], ladder)
    out.table("cheapest_close", ["task", "task_order", "model", "maker", "price", "top_model", "top_maker", "top_price", "times_cheaper", "top_wins"], close)
    out.number("cheaper_min", min(r[8] for r in close)); out.number("cheaper_max", max(r[8] for r in close))
    out.save()


if __name__ == "__main__":
    main()
