"""Count words in the monthly Hacker News "Who is hiring?" threads. Only counts are saved, never the posts."""
import json, re, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from common import RAW

API = "https://hn.algolia.com/api/v1/"
WORDS = {
    "AI": r"\b(ai|llm|llms|agents?|genai)\b", "Python": r"\bpython\b", "TypeScript": r"\btypescript\b",
    "React": r"\breact\b", "Rust": r"\brust\b", "Go": r"\bgolang\b|\bGo\b", "Java": r"\bjava\b",
    "SQL": r"\b(sql|postgres\w*)\b", "AWS": r"\baws\b", "Kubernetes": r"\b(kubernetes|k8s)\b",
    "Remote": r"\bremote\b", "On site": r"\bon.?site\b", "Visa": r"\bvisa\b",
    "Junior": r"\b(junior|new grad|entry.level|intern|interns|internship|graduate)\b",
    "Senior": r"\b(senior|staff|principal|lead)\b",
}


def get(path):
    for wait in (2, 5, 10):
        try:
            req = urllib.request.Request(API + path, headers={"User-Agent": "data-check"})
            return json.load(urllib.request.urlopen(req, timeout=30))
        except OSError:
            time.sleep(wait)
    raise SystemExit(f"could not read {path}")


def has(word, text):
    # "Go" is also a normal word, so only the capital letter counts
    return bool(re.search(WORDS[word], text, 0 if word == "Go" else re.I))


def month(story):
    found = get(f"search?tags=comment,story_{story['objectID']}&hitsPerPage=1000")["hits"]
    posts = [re.sub("<[^>]+>", " ", c.get("comment_text") or "") for c in found if str(c.get("parent_id")) == story["objectID"]]
    posts = [p for p in posts if len(p) > 80]
    return story["created_at"][:7], {"posts": len(posts), **{w: sum(has(w, p) for p in posts) for w in WORDS}}


if __name__ == "__main__":
    stories = [h for p in range(3) for h in get(f"search_by_date?tags=story,author_whoishiring&hitsPerPage=60&page={p}")["hits"]]
    stories = [s for s in stories if "who is hiring" in s["title"].lower() and s["created_at"] >= "2023"]
    with ThreadPoolExecutor(4) as pool:
        months = dict(pool.map(month, stories))
    (RAW / "jobs" / "hn_words.json").write_text(json.dumps(months, indent=1, sort_keys=True), encoding="utf-8")
    print(len(months), "months", sum(m["posts"] for m in months.values()), "posts")
