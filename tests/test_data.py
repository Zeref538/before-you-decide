"""Checks on the tables the website, Tableau and Power BI all read."""
import csv, json, pathlib
import pytest

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
PROJECTS = ["chess", "scam-emails", "ai-prices", "tech-jobs", "music", "earthquakes", "tech-pay", "wet-market"]
TABLES = sorted(DATA.glob("*/*.csv"))
CHANGES = {"change_1y", "change_3y", "above_usual_pct", "saved_pct", "worst_pct"}


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_all_eight_projects_have_tables_and_numbers():
    assert sorted(p.name for p in DATA.iterdir()) == sorted(PROJECTS)
    for slug in PROJECTS:
        assert list((DATA / slug).glob("*.csv")), slug
        assert json.loads((DATA / slug / "numbers.json").read_text(encoding="utf-8")), slug


@pytest.mark.parametrize("path", TABLES, ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_table(path):
    table = rows(path)
    assert table
    assert len({tuple(r.values()) for r in table}) == len(table), "repeated rows"
    for r in table:
        assert None not in r and None not in r.values(), "a row is longer or shorter than the header"
        for key, value in r.items():
            if key == "pct" or key.endswith("_pct") and key not in CHANGES:
                assert value == "" or -100 <= float(value) <= 100, (key, r)
            if key in ("price", "emails", "votes", "adverts", "quakes", "songs", "games"):
                assert value == "" or float(value) >= 0, (key, r)


def test_no_private_columns():
    """No player names, email addresses, web addresses of scammers, or company names."""
    banned = {"player", "username", "white", "black", "email", "address", "subject", "url", "company"}
    for path in TABLES:
        assert not banned & set(rows(path)[0]), path


def test_yearly_sender_shares_add_up():
    totals = {}
    for r in rows(DATA / "scam-emails/sender_types.csv"):
        totals[r["year"]] = totals.get(r["year"], 0) + float(r["pct"])
    assert all(abs(t - 100) < 0.3 for t in totals.values()), totals


def test_every_ai_pick_is_really_the_best_under_its_budget():
    models, limits = rows(DATA / "ai-prices/models.csv"), {"Under $0.25": .25, "Under $0.50": .5, "Under $1": 1, "Under $2": 2, "Under $5": 5, "Any price": 1e9}
    for pick in rows(DATA / "ai-prices/budget.csv"):
        fits = [m for m in models if m["task"] == pick["task"] and float(m["price"]) < limits[pick["budget"]]]
        assert float(pick["wins_vs_top"]) == max(float(m["wins_vs_top"]) for m in fits)
