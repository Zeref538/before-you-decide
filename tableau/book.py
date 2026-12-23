"""The look every Tableau dashboard shares: title, advice boxes, four charts, one note."""
import json, pathlib
from twb import Workbook, run, INK, SOFT

ROOT = pathlib.Path(__file__).resolve().parent.parent
COLOR, LIGHT, GREY = "#b906d4", "#dd8bea", "#808080"
PCT, PCT0, INT, USD = '*0.0"%"', '*0"%"', "n#,##0", "c$#,##0"


def open_book(slug):
    d = ROOT / "data" / slug
    wb = Workbook()
    wb.slug = slug
    return wb, json.loads((d / "numbers.json").read_text(encoding="utf-8")), d


def n_of(N, key):
    return f"{N[key]['n']:,}"


def page(wb, name, title, param, do, avoid, sheets, note, legends=(), w=1200, h=1000):
    z = [(16, 10, 860 if param else 1160, 50, "text", run(title, 22, True, INK))]
    if param:
        z.append((900, 10, 284, 54, "param", param))
    z += [(16, 70, 576, 112, "text", (run("Do this\n", 11, True, "#7d0490") + run(do, 11, False, INK), "#f7e1fb")),
          (608, 70, 576, 112, "text", (run("Avoid this\n", 11, True, "#9a3412") + run(avoid, 11, False, INK), "#fbeae3"))]
    y0, ch = 192, 342
    for i, s in enumerate(sheets):
        x, y = 16 + (i % 2) * 592, y0 + (i // 2) * (ch + 34)
        z.append((x, y, 576, ch, "sheet", s))
        for sheet, spec in legends:
            if sheet == s:
                z.append((x, y + ch, 576, 30, "legend", (sheet, spec)))
    z.append((16, h - 48, 1168, 42, "text", run(note, 9, False, SOFT)))
    wb.dashboard(name, w, h, z)
    out = ROOT / "tableau" / "workbooks" / f"{wb.slug}.twbx"
    out.parent.mkdir(exist_ok=True)
    wb.save(out)
    print(out.name, out.stat().st_size, "bytes")
