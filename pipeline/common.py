"""Shared helpers: open DuckDB, save a small table, save the headline numbers."""
import csv, json, os, pathlib
import duckdb

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = pathlib.Path(os.environ.get("RAW_DIR", pathlib.Path.home() / "before-you-decide-raw"))


def con(path=None):
    c = duckdb.connect(str(path), read_only=True) if path else duckdb.connect()
    c.execute("set threads = 1")   # with more than one, tied rows and random dates change on every run
    return c


class Out:
    """Everything one project publishes: small CSV tables plus numbers.json."""

    def __init__(self, slug):
        self.dir = ROOT / "data" / slug
        self.dir.mkdir(parents=True, exist_ok=True)
        self.numbers = {}

    def table(self, name, header, rows):
        rows = [list(r) for r in rows]
        assert rows, f"{name}: empty table"
        assert all(len(r) == len(header) for r in rows), f"{name}: header does not match the rows"
        with open(self.dir / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)
        print(f"  {name}.csv {len(rows)} rows")
        return rows

    def query(self, c, name, sql):
        cur = c.execute(sql)
        return self.table(name, [d[0] for d in cur.description], cur.fetchall())

    def number(self, key, value, n=None, unit=""):
        self.numbers[key] = {"value": value, **({"n": n} if n is not None else {}), **({"unit": unit} if unit else {})}

    def save(self):
        text = json.dumps(self.numbers, indent=1, ensure_ascii=False, sort_keys=True)
        (self.dir / "numbers.json").write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"  numbers.json {len(self.numbers)} numbers")
