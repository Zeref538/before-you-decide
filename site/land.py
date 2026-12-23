"""Makes docs/land.js, the coastlines of the earthquake map, from Natural Earth's 1:110m land file (public domain).

Needed only once:  python site/land.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from common import RAW  # noqa: E402

shapes = json.loads((RAW / "quakes_ref" / "ne_110m_land.geojson").read_text("utf-8"))["features"]
rings = [[round(v, 1) for point in s["geometry"]["coordinates"][0] for v in point[:2]] for s in shapes]
(ROOT / "docs" / "land.js").write_text("const LAND = " + json.dumps(rings, separators=(",", ":")) + ";\n", encoding="utf-8", newline="\n")
print(len(rings), "pieces of land")
