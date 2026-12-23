"""A result is never typed by hand: any number written straight into a page must be listed, with its source, in site/typed.json."""
import json
import re
from pathlib import Path

import pytest

SITE = Path(__file__).parents[1] / "site"
TYPED = json.loads((SITE / "typed.json").read_text(encoding="utf-8"))
FILES = sorted(p for p in SITE.glob("**/*") if p.name in {"home.html", "page.html", "case.html", "tool.html", "page.js"})


def words(path):
    """What a reader sees that did not come from a table."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".js":  # quoted text with a space in it; code and ${values} are left out
        text = "\n".join(s for s in re.findall(r'"(?:\\.|[^"\\\n])*"|`[^`]*`', re.sub(r"\$\{[^{}]*\}", "", text)) if " " in s and re.search("[A-Za-z]{2}", s))
    text = re.sub(r"<!--.*?-->|<(script|style|svg)\b.*?</\1>", "", text, flags=re.S)
    text = re.sub(r"^live: https://\S+$", "", text, flags=re.M)  # a link address, not a result
    text = re.sub(r"\{\{.*?\}\}", "", text)
    text = re.sub(r"<[^>]*>|&#?\w+;", " ", text)
    text = re.sub(r"^\s*(spec|step)\d(?=:)|\[c-[\w-]+\]", "", text, flags=re.M)
    return re.sub(r"[ \t]+", " ", text)


def untraced(text, slug):
    known = [p for s in ("all", slug) for group in TYPED.get(s, {}).values() for p in group]
    for p in sorted(known, key=len, reverse=True):
        text = text.replace(p, " ")
    return [line.strip()[:120] for line in text.splitlines() if re.search(r"\d", line)]


@pytest.mark.parametrize("path", FILES, ids=lambda p: "/".join(p.parts[-2:]))
def test_every_typed_number_has_a_source(path):
    assert untraced(words(path), path.parent.name) == []


def test_a_typed_result_is_caught():
    assert untraced("Late songs last 44% of the time.", "music")
    assert untraced("16 of 100 songs", "music")


def test_nothing_in_the_list_is_unused():
    for slug, groups in TYPED.items():
        text = "\n".join(words(p) for p in FILES if slug in ("all", p.parent.name))
        assert [p for g in groups.values() for p in g if p not in text] == []
