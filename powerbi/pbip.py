"""Writes a Power BI project (a .pbip and two folders of text files) from small CSV tables, without opening Power BI.

The data sits inside the model itself, so the report opens on any computer with no file path to fix.
"""
import csv, json, pathlib, re, shutil, uuid
from decimal import ROUND_HALF_UP, Decimal

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/"
INK, SOFT, GRID = "#1c1917", "#6b645f", "#e7e5e4"
COLOR, LIGHT, GREY = "#b906d4", "#dd8bea", "#808080"
FONT = "Segoe UI"


def uid(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(map(str, parts))))


def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def text(v):
    return lit("'" + v.replace("'", "''") + "'")


def color(v):
    return {"solid": {"color": text(v)}}


def whole(v):
    """26.5 becomes 27, the same rounding as the website."""
    return int(Decimal(str(v)).quantize(Decimal(1), ROUND_HALF_UP))


def props(**p):
    return [{"properties": p}]


def col(table, name, source=None):
    return {"Column": {"Expression": {"SourceRef": {"Source": source} if source else {"Entity": table}}, "Property": name}}


class Table:
    def __init__(self, path, name=None, formats=None, sort_by=None, keep=None, paint=None):
        rows = list(csv.reader(open(path, encoding="utf-8")))
        if paint:  # (column, {value: colour}) adds a colour column that bars can take their colour from
            i = rows[0].index(paint[0])
            rows = [rows[0] + ["color"]] + [r + [paint[1][r[i]]] for r in rows[1:]]
        self.name, self.head = name or pathlib.Path(path).stem, rows[0]
        self.rows = [r for r in rows[1:] if not keep or keep(dict(zip(self.head, r)))]
        self.formats, self.sort_by, self.types = formats or {}, sort_by or {}, {}
        for i, n in enumerate(self.head):
            v = [r[i] for r in self.rows if r[i] != ""]
            self.types[n] = ("date" if all(re.fullmatch(r"\d{4}-\d\d-\d\d", x) for x in v) else "int" if all(re.fullmatch(r"-?\d+", x) for x in v)
                             else "number" if all(re.fullmatch(r"-?\d+(\.\d+)?", x) for x in v) else "text")

    def cell(self, v, t):
        if v == "":
            return "null"
        if t == "date":
            y, m, d = v.split("-")
            return f"#date({int(y)}, {int(m)}, {int(d)})"
        return v if t in ("int", "number") else '"' + v.replace('"', '""') + '"'

    def tmdl(self):
        kind = {"date": ("dateTime", "date"), "int": ("int64", "Int64.Type"), "number": ("double", "number"), "text": ("string", "text")}
        out = [f"table {self.name}", f"\tlineageTag: {uid(self.name)}", ""]
        for n in self.head:
            t = self.types[n]
            out += [f"\tcolumn {n}", f"\t\tdataType: {kind[t][0]}"]
            if n in self.formats or t == "date":
                out.append(f"\t\tformatString: {self.formats.get(n, 'mmm yyyy')}")
            out += [f"\t\tlineageTag: {uid(self.name, n)}", f"\t\tsummarizeBy: {'sum' if t in ('int', 'number') else 'none'}", f"\t\tsourceColumn: {n}"]
            if n in self.sort_by:
                out.append(f"\t\tsortByColumn: {self.sort_by[n]}")
            out.append("")
        heads = ", ".join(f"{n} = {kind[self.types[n]][1]}" for n in self.head)
        rows = ",\n".join("\t\t\t\t\t\t{" + ", ".join(self.cell(v, self.types[n]) for v, n in zip(r, self.head)) + "}" for r in self.rows)
        out += [f"\tpartition {self.name} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet", f"\t\t\t\t\tSource = #table(type table [{heads}], {{", rows, "\t\t\t\t\t})",
                "\t\t\t\tin", "\t\t\t\t\tSource", "", "\tannotation PBI_ResultType = Table", ""]
        return "\n".join(out)


class Report:
    def __init__(self, folder, name, w=1200, h=1000):
        self.dir, self.name, self.w, self.h = pathlib.Path(folder), name, w, h
        self.tables, self.links, self.visuals = {}, [], []

    def table(self, path, **kw):
        t = Table(path, **kw)
        self.tables[t.name] = t
        return t.name

    def picker(self, name, column, values, facts):
        """A one-column table for the drop-down, linked to every fact table so one choice filters them all."""
        t = Table.__new__(Table)
        t.name, t.head, t.rows, t.formats, t.sort_by, t.types = name, [column, "position"], [[str(v), str(i)] for i, v in enumerate(values)], {}, {column: "position"}, {column: "int" if isinstance(values[0], int) else "text", "position": "int"}
        self.tables[name] = t
        self.links += [(f, column, name, column) for f in facts]

    def field(self, spec, label=None):
        """'table.column' groups by it, 'sum:table.column' adds it up."""
        agg, _, full = spec.rpartition(":")
        table, name = full.split(".")
        f = col(table, name)
        if agg:
            f = {"Aggregation": {"Expression": f, "Function": {"sum": 0, "avg": 1}[agg]}}
        ref = f"{agg.title()}({full})" if agg else full
        return {"field": f, "queryRef": ref, "nativeQueryRef": label or name.replace("_", " "), **({"displayName": label} if label else {})}

    def add(self, x, y, w, h, body):
        i = len(self.visuals)
        self.visuals.append({"$schema": SCHEMA + "report/definition/visualContainer/2.13.0/schema.json", "name": uid(self.name, i).replace("-", "")[:20],
                             "position": {"x": x, "y": y, "z": i * 1000, "width": w, "height": h, "tabOrder": i * 1000}, "visual": body})

    def words(self, x, y, w, h, runs, back=None):
        """runs: list of paragraphs, each a list of (text, size, bold, color)."""
        paras = [{"textRuns": [{"value": t, "textStyle": {"fontFamily": FONT, "fontSize": f"{s}pt", "color": c, **({"fontWeight": "bold"} if b else {})}} for t, s, b, c in p]} for p in runs]
        box = {"background": props(show=lit("true"), color=color(back), transparency=lit("0D"))} if back else {"background": props(show=lit("false"))}
        self.add(x, y, w, h, {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]}, "visualContainerObjects": box, "drillFilterOtherVisuals": True})

    def dropdown(self, x, y, w, h, spec, chosen, title):
        table, name = spec.split(".")
        cond = {"In": {"Expressions": [col(table, name, "t")], "Values": [[{"Literal": {"Value": f"{chosen}L" if isinstance(chosen, int) else f"'{chosen}'"}}]]}}
        self.add(x, y, w, h, {"visualType": "slicer", "query": {"queryState": {"Values": {"projections": [{**self.field(spec), "active": True}]}}},
                              "objects": {"data": props(mode=text("Dropdown")), "selection": props(singleSelect=lit("true")), "header": props(show=lit("true"), text=text(title), fontColor=color(INK)),
                                          "general": [{"properties": {"filter": {"filter": {"Version": 2, "From": [{"Name": "t", "Entity": table, "Type": 0}], "Where": [{"Condition": cond}]}}}}]},
                              "drillFilterOtherVisuals": True})

    def chart(self, x, y, w, h, kind, title, cat, val, series=None, colors=None, sort=None, label=None, solid=COLOR, y_title=None, x_title=None, low=None, high=None, labels=True, tips=(), units=None, paint=None):
        """kind: bar (sideways), column or line. paint: a colour column, one colour per bar. units=1000 writes 90K for 90,000 on the axis."""
        types = {"bar": "clusteredBarChart", "column": "clusteredColumnChart", "line": "lineChart"}
        vals = val if isinstance(val, list) else [(val, label)]
        q = {"Category": {"projections": [{**self.field(cat), "active": True}]}, "Y": {"projections": [self.field(v, l) for v, l in vals]}}
        if series:
            q["Series"] = {"projections": [self.field(series)]}
        if tips:
            q["Tooltips"] = {"projections": [self.field(v, l) for v, l in tips]}
        query = {"queryState": q}
        if sort:
            query["sortDefinition"] = {"sort": [{"field": self.field(sort[0])["field"], "direction": sort[1]}], "isDefaultSort": False}
        points = [{"properties": {"fill": color(solid)}}]
        if colors and series:
            t, n = series.split(".")
            points = [{"properties": {"fill": color(c)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col(t, n), "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}} for v, c in colors.items()]
        elif colors:
            points = [{"properties": {"fill": color(c)}, "selector": {"metadata": self.field(v)["queryRef"]}} for v, c in colors.items()]
        if paint:
            points.append({"properties": {"fill": {"solid": {"color": {"expr": {"Aggregation": {"Expression": col(*paint.split(".")), "Function": 3}}}}}}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}})
        axis = dict(show=lit("true"), labelColor=color(SOFT), gridlineColor=color(GRID), showAxisTitle=lit("true" if y_title else "false"))
        if y_title:
            axis.update(axisTitle=text(y_title), titleText=text(y_title), titleColor=color(SOFT))
        if units:
            axis["labelDisplayUnits"] = lit(f"{units}D")
        if low is not None:
            axis["start"] = lit(f"{low}D")
        if high is not None:
            axis["end"] = lit(f"{high}D")
        cataxis = dict(show=lit("true"), labelColor=color(SOFT), showAxisTitle=lit("true" if x_title else "false"), concatenateLabels=lit("false"), preferredCategoryWidth=lit("14D"))
        if x_title:
            cataxis.update(titleText=text(x_title), titleColor=color(SOFT))
        obj = {"dataPoint": points, "valueAxis": props(**axis), "categoryAxis": props(**cataxis), "labels": props(show=lit("true" if labels else "false"), color=color(INK), labelDisplayUnits=lit("1D"), **({"labelPosition": text("OutsideEnd")} if kind in ("bar", "column") else {})),
               "legend": props(show=lit("true" if series or len(vals) > 1 else "false"), position=text("Bottom"), showTitle=lit("false"), labelColor=color(INK))}
        if kind == "line":
            obj["lineStyles"] = props(strokeWidth=lit("3D"), showMarker=lit("false"))
        self.add(x, y, w, h, {"visualType": types[kind], "query": query, "objects": obj, "visualContainerObjects": self.frame(title), "drillFilterOtherVisuals": True})

    def frame(self, title):
        return {"title": props(show=lit("true"), text=text(title), fontColor=color(INK), fontSize=lit("12D"), bold=lit("true"), titleWrap=lit("true")), "background": props(show=lit("true"), color=color("#ffffff"), transparency=lit("0D")),
                "border": props(show=lit("true"), color=color(GRID), radius=lit("6D"))}

    def grid(self, x, y, w, h, title, columns, sort=None):
        """A plain table. columns: [(spec, heading, width)]."""
        query = {"queryState": {"Values": {"projections": [self.field(s, l) for s, l, _ in columns]}}}
        wide = [{"properties": {"value": lit(f"{px}D")}, "selector": {"metadata": self.field(s)["queryRef"]}} for s, _, px in columns]
        if sort:
            query["sortDefinition"] = {"sort": [{"field": self.field(sort[0])["field"], "direction": sort[1]}], "isDefaultSort": False}
        self.add(x, y, w, h, {"visualType": "tableEx", "query": query, "objects": {"total": props(totals=lit("false")), "grid": props(rowPadding=lit("4D"), textSize=lit("10D")), "columnWidth": wide},
                              "visualContainerObjects": self.frame(title), "drillFilterOtherVisuals": True})

    def head(self, title, do, avoid, note, picker=None):
        """Same top and bottom as the Tableau dashboards: title, drop-down, advice boxes, one note."""
        self.words(8, 4, 860 if picker else 1184, 56, [[(title, 22, True, INK)]])
        if picker:
            self.dropdown(888, 4, 296, 74, *picker)
        self.words(16, 84, 576, 100, [[("Do this", 12, True, "#7d0490")], [(do, 11, False, INK)]], "#f7e1fb")
        self.words(608, 84, 576, 100, [[("Avoid this", 12, True, "#9a3412")], [(avoid, 11, False, INK)]], "#fbeae3")
        self.words(8, self.h - 56, 1184, 52, [[(note, 9, False, SOFT)]])

    def save(self):
        n, root = self.name, self.dir / self.name
        if root.exists():
            shutil.rmtree(root)  # only ever our own generated folder
        rep, mod = root / f"{n}.Report", root / f"{n}.SemanticModel"

        def put(path, body):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body if isinstance(body, str) else json.dumps(body, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

        put(root / f"{n}.pbip", {"$schema": SCHEMA.replace("item/", "pbip/") + "pbipProperties/1.0.0/schema.json", "version": "1.0", "artifacts": [{"report": {"path": f"{n}.Report"}}], "settings": {"enableAutoRecovery": True}})
        put(rep / "definition.pbir", {"$schema": SCHEMA + "report/definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": f"../{n}.SemanticModel"}}})
        d = rep / "definition"
        put(d / "version.json", {"$schema": SCHEMA + "report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
        theme = {"name": "Before you decide", "dataColors": [COLOR, GREY, LIGHT, "#b45309", "#57534e", "#7d0490", "#d6d3d1", "#92400e"], "background": "#ffffff", "foreground": INK, "tableAccent": COLOR}
        put(rep / "StaticResources" / "RegisteredResources" / "theme.json", theme)
        ver = {"visual": "2.13.0", "report": "3.3.0", "page": "2.1.0"}
        put(d / "report.json", {"$schema": SCHEMA + "report/definition/report/3.3.0/schema.json", "themeCollection": {"customTheme": {"name": "theme.json", "reportVersionAtImport": ver, "type": "RegisteredResources"}},
                                "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "theme.json", "path": "theme.json", "type": "CustomTheme"}]}]})
        pid = "main"
        put(d / "pages" / "pages.json", {"$schema": SCHEMA + "report/definition/pagesMetadata/1.1.0/schema.json", "pageOrder": [pid], "activePageName": pid})
        put(d / "pages" / pid / "page.json", {"$schema": SCHEMA + "report/definition/page/2.1.0/schema.json", "name": pid, "displayName": "Dashboard", "displayOption": "FitToPage", "height": self.h, "width": self.w})
        for v in self.visuals:
            put(d / "pages" / pid / "visuals" / v["name"] / "visual.json", v)
        put(mod / "definition.pbism", {"$schema": SCHEMA + "semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
        put(mod / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
        put(mod / "definition" / "model.tmdl", "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tmaxParallelismPerRefresh: 1\n\nannotation PBI_QueryOrder = " + json.dumps(list(self.tables)) + "\n\n" + "".join(f"ref table {t}\n" for t in self.tables))
        if self.links:
            put(mod / "definition" / "relationships.tmdl", "\n".join(f"relationship {uid(n, *l)}\n\tfromColumn: {l[0]}.{l[1]}\n\ttoColumn: {l[2]}.{l[3]}\n" for l in self.links))
        for t in self.tables.values():
            put(mod / "definition" / "tables" / f"{t.name}.tmdl", t.tmdl())
        print(root.name, sum(1 for _ in root.rglob("*") if _.is_file()), "files")
