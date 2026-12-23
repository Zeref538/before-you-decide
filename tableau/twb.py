"""Writes a Tableau workbook (.twbx) from small CSV tables, without opening Tableau.

A .twbx is a zip: one XML file that describes sheets and dashboards, plus the data in Data/.
Tableau Public only opens workbooks whose data is a .hyper file (an "extract"), so each CSV is also saved as one.
"""
import csv, datetime, hashlib, pathlib, re, tempfile, uuid, zipfile
from xml.sax.saxutils import escape, quoteattr as q

from tableauhyperapi import Connection, CreateMode, HyperProcess, Inserter, SqlType, TableDefinition, TableName, Telemetry

INK, SOFT, GRID = "#1c1917", "#6b645f", "#e7e5e4"
FONT = "Tableau Book"
# mark names in Tableau's file format
MARK = {"bar": "Bar", "line": "Line", "circle": "Circle", "square": "Square", "text": "Text", "area": "Area", "map": "Circle", "gantt": "GanttBar"}


def uid(*parts):
    return "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join(map(str, parts)))).upper() + "}"


def guess(values):
    vals = [v for v in values if v != ""]
    if vals and all(re.fullmatch(r"\d{4}-\d\d-\d\d", v) for v in vals):
        return "date"
    try:
        [int(v) for v in vals]
        return "integer"
    except ValueError:
        pass
    try:
        [float(v) for v in vals]
        return "real"
    except ValueError:
        return "string"


HYPER = {"date": SqlType.date, "integer": SqlType.big_int, "real": SqlType.double, "string": SqlType.text}
READ = {"date": datetime.date.fromisoformat, "integer": int, "real": float, "string": str}


def hypers(sources):
    """One .hyper file per source, as bytes."""
    out = {}
    with tempfile.TemporaryDirectory() as tmp, HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters={"log_config": ""}) as hp:
        for s in sources:
            f = pathlib.Path(tmp) / (s.key + ".hyper")
            with Connection(hp.endpoint, str(f), CreateMode.CREATE_AND_REPLACE) as c:
                c.catalog.create_schema("Extract")
                t = TableDefinition(TableName("Extract", "Extract"), [TableDefinition.Column(n, HYPER[k]()) for n, k in s.types.items()])
                c.catalog.create_table(t)
                with Inserter(c, t) as ins:
                    ins.add_rows([[None if v == "" else READ[k](v) for v, k in zip(r, s.types.values())] for r in s.rows])
                    ins.execute()
            out[s.key] = f.read_bytes()
    return out


def run(text, size=None, bold=False, color=None, italic=False):
    a = (f" bold='true'" if bold else "") + (f" italic='true'" if italic else "") + (f" fontcolor='{color}'" if color else "") + f" fontname='{FONT}'" + (f" fontsize='{size}'" if size else "")
    # Tableau writes a line break as a run of its own that starts with this letter
    return "<run>Æ\n</run>".join(f"<run{a}>{escape(t)}</run>" if t else "" for t in text.split("\n"))


class Source:
    def __init__(self, path, captions=None, formats=None, colors=None, geo=None, calcs=None):
        self.path, self.file = pathlib.Path(path), pathlib.Path(path).name
        self.key = self.file[:-4]
        h = hashlib.sha1(self.key.encode()).hexdigest()[:26]
        self.name, self.conn = "federated." + h, "textscan." + h
        rows = list(csv.reader(open(path, encoding="utf-8")))
        self.rows = rows[1:]
        self.types = {n: guess([r[i] for r in rows[1:]]) for i, n in enumerate(rows[0])}
        self.captions, self.formats, self.colors, self.geo = captions or {}, formats or {}, colors or {}, geo or {}
        self.calcs = calcs or {}  # name -> (type, formula)

    def column(self, n):
        t = self.calcs[n][0] if n in self.calcs else self.types[n]
        cap = f" caption={q(self.captions[n])}" if n in self.captions else ""
        fmt = f" default-format={q(self.formats[n])}" if n in self.formats else ""
        sem = f" semantic-role='[Geographical].[{self.geo[n]}]'" if n in self.geo else ""
        measure = t in ("integer", "real")
        head = f"<column{cap} datatype='{t}'{fmt} name='[{n}]' role='{'measure' if measure else 'dimension'}'{sem} type='{'quantitative' if measure else 'ordinal' if t == 'date' else 'nominal'}'"
        return head + (f"><calculation class='tableau' formula={q(self.calcs[n][1])} /></column>" if n in self.calcs else " />")

    def xml(self):
        cols = "".join(f"<column datatype='{t}' name={q(n)} ordinal='{i}' />" for i, (n, t) in enumerate(self.types.items()))
        style = "".join(
            f"<encoding attr='color' field='[none:{f}:nk]' type='palette'>"
            + "".join(f"<map to='{c}'><bucket>{escape(chr(34) + v + chr(34), {chr(34): '&quot;'})}</bucket></map>" for v, c in m.items()) + "</encoding>"
            for f, m in self.colors.items())
        inst = "".join(f"<column-instance column='[{f}]' derivation='None' name='[none:{f}:nk]' pivot='key' type='nominal' />" for f in self.colors)
        return (f"<datasource caption={q(self.key.replace('_', ' '))} inline='true' name='{self.name}' version='18.1'><connection class='federated'><named-connections>"
                f"<named-connection caption={q(self.key)} name='{self.conn}'><connection class='textscan' directory='Data' filename={q(self.file)} password='' server='' /></named-connection></named-connections>"
                f"<relation connection='{self.conn}' name={q(self.file)} table='[{self.key}#csv]' type='table'><columns character-set='UTF-8' header='yes' locale='en_US' separator=','>{cols}</columns></relation></connection>"
                "<aliases enabled='yes' />" + "".join(self.column(n) for n in [*self.types, *self.calcs]) + inst
                + (f"<extract count='-1' enabled='true' units='records'><connection access_mode='readonly' authentication='auth-none' author-locale='en_US' class='hyper' dbname={q('Data/' + self.key + '.hyper')} "
                   "default-settings='hyper' schema='Extract' sslmode='' tablename='Extract' username='tableau_internal_user'><relation name='Extract' table='[Extract].[Extract]' type='table' /></connection></extract>")
                + "<layout dim-ordering='alphabetic' dim-percentage='0.5' measure-ordering='alphabetic' measure-percentage='0.4' show-structure='true' />"
                + (f"<style><style-rule element='mark'>{style}</style-rule></style>" if style else "") + "</datasource>")


class Field:
    """'sum:x', 'avg:x', 'x' (group by it) or 'x~' (keep as a number or date line)."""

    def __init__(self, src, spec):
        self.src = src
        agg, _, n = spec.rpartition(":")
        self.cont = n.endswith("~")
        self.col = n.rstrip("~")
        t = src.calcs[self.col][0] if self.col in src.calcs else src.types[self.col]
        self.deriv = {"sum": "Sum", "avg": "Avg", "max": "Max", "min": "Min", "": "None"}[agg]
        kind = "qk" if (agg or self.cont) else ("ok" if t in ("integer", "real", "date") else "nk")
        self.type = {"qk": "quantitative", "ok": "ordinal", "nk": "nominal"}[kind]
        self.inst = f"[{agg or 'none'}:{self.col}:{kind}]"
        self.full = f"[{src.name}].{self.inst}"

    def instance(self):
        return f"<column-instance column='[{self.col}]' derivation='{self.deriv}' name='{self.inst}' pivot='key' type='{self.type}' />"


class Workbook:
    def __init__(self):
        self.sources, self.sheets, self.dash, self.params = {}, [], None, []

    def source(self, path, **kw):
        s = Source(path, **kw)
        self.sources[s.key] = s
        return s

    def param(self, name, values, value):
        """A drop-down the reader can change. Sheets follow it through a true/false field."""
        self.params.append((name, values, value))

    def follow(self, src, field, param):
        i = [p[0] for p in self.params].index(param) + 1
        src.calcs[f"follow_{field}"] = ("boolean", f"[{field}] = [Parameters].[Parameter {i}]")

    def _params_xml(self):
        if not self.params:
            return ""
        out = "<datasource hasconnection='false' inline='true' name='Parameters' version='18.1'><aliases enabled='yes' />"
        for i, (n, vals, v) in enumerate(self.params, 1):
            quoted = lambda s: q(f'"{s}"')
            out += (f"<column caption={q(n)} datatype='string' name='[Parameter {i}]' param-domain-type='list' role='measure' type='nominal' value={quoted(v)}>"
                    f"<calculation class='tableau' formula={quoted(v)} /><members>" + "".join(f"<member value={quoted(x)} />" for x in vals) + "</members></column>")
        return out + "</datasource>"

    def sheet(self, name, src, mark, rows=(), cols=(), color=None, label=None, size=None, detail=(), title=None, follow=None, solid="#1f5fa8",
              axis=None, sort=None, tooltip=None, fixed=None, mark_size=None, hide_axis=False, keep=None, log=(), ramp=None):
        f = lambda s: Field(src, s)
        R, C = [f(x) for x in rows], [f(x) for x in cols]
        enc, used = "", [*R, *C]
        for tag, spec in [("color", color), ("size", size), ("text", label), *[("lod", d) for d in detail]]:
            if spec:
                used.append(f(spec))
                enc += f"<{tag} column='{used[-1].full}' />"
        filters = ""
        if follow:
            ff = f(f"follow_{follow}")
            used.append(ff)
            filters += (f"<filter class='categorical' column='{ff.full}'><groupfilter function='member' level='{ff.inst}' member='true' /></filter>")
        if keep:
            kf = f(keep[0])
            used.append(kf)
            filters += (f"<filter class='categorical' column='{kf.full}'><groupfilter function='union'>"
                        + "".join(f"<groupfilter function='member' level='{kf.inst}' member={q(chr(34) + v + chr(34) if isinstance(v, str) else str(v))} />" for v in keep[1]) + "</groupfilter></filter>")
        slices = "".join(f"<column>{x.full}</column>" for x in used if follow and x.col.startswith("follow_") or keep and x.col == keep[0])
        sort_x = ""
        if sort:
            a, by, d = sort
            used.append(f(by))
            sort_x = f"<computed-sort column='{f(a).full}' direction='{d}' using='{f(by).full}' />"
        cols_used, inst = [], []
        for u in used:
            if u.col not in cols_used:
                cols_used.append(u.col)
            if u.instance() not in inst:
                inst.append(u.instance())
        base = [n for c in cols_used if c in src.calcs for n in re.findall(r"(?<!\.)\[(\w+)\]", src.calcs[c][1]) if n in src.types]
        colx = "".join(src.column(n) for n in dict.fromkeys(cols_used + base))
        pdep = ""
        if follow:
            i = int(re.search(r"Parameter (\d+)", src.calcs[f"follow_{follow}"][1])[1])
            n, vals, v = self.params[i - 1]
            pdep = (f"<datasource-dependencies datasource='Parameters'><column caption={q(n)} datatype='string' name='[Parameter {i}]' param-domain-type='list' role='measure' type='nominal' value={q(chr(34) + v + chr(34))}>"
                    f"<calculation class='tableau' formula={q(chr(34) + v + chr(34))} /></column></datasource-dependencies>")
        ax = ""
        for spec, text in (axis or {}).items():
            fx = f(spec)
            ax += f"<format attr='title' class='0' field='{fx.full}' scope='{'cols' if spec in cols else 'rows'}' value={q(text)} />"
            if hide_axis is True:
                ax += f"<format attr='display' class='0' field='{fx.full}' scope='{'cols' if spec in cols else 'rows'}' value='false' />"
        enc_ax = ""
        for spec, (lo, hi) in (fixed or {}).items():
            enc_ax += f"<encoding attr='space' class='0' field='{f(spec).full}' field-type='quantitative' max='{hi}' min='{lo}' range-type='fixed' scope='{'cols' if spec in cols else 'rows'}' type='space' />"
        for spec in log:
            enc_ax += f"<encoding attr='space' class='0' field='{f(spec).full}' field-type='quantitative' scale='log' scope='{'cols' if spec in cols else 'rows'}' type='space' />"
        if ramp:  # light to dark, for a colour that shows an amount
            map_ramp = "".join(f"<color>{c}</color>" for c in ramp)
            map_ramp = (f"<style-rule element='mark'><encoding attr='color' field='{f(color).full}' type='custom-interpolated'>"
                        f"<color-palette custom='true' name='' type='ordered-sequential'>{map_ramp}</color-palette></encoding></style-rule>")
        tip = ""
        if tooltip:
            parts = re.split(r"(<[^>]+>)", tooltip)
            tip = "<customized-tooltip><formatted-text>" + "".join(
                (f"<run bold='true' fontname='{FONT}'><![CDATA[<{f(p[1:-1]).full}>]]></run>" if p.startswith("<") else run(p)) for p in parts if p) + "</formatted-text></customized-tooltip>"
        maps = "<mapsources><mapsource name='Tableau' /></mapsources>" if mark == "map" else ""
        map_style = ("<style-rule element='map'><format attr='washout' value='0.0' /><format attr='map-style' value='light' /></style-rule>" if mark == "map" else "")
        shelf = lambda fs: ("(" + " / ".join(x.full for x in fs) + ")") if len(fs) > 1 else (fs[0].full if fs else "")
        lbl = "<format attr='mark-labels-show' value='true' /><format attr='mark-labels-cull' value='true' />" if label else "<format attr='mark-labels-show' value='false' />"
        title_x = f"<layout-options><title><formatted-text>{run(title or name, 12, True, INK)}</formatted-text></title></layout-options>"
        self.sheets.append((name, src, f"""<worksheet name={q(name)}>{title_x}<table><view><datasources><datasource caption={q(src.key.replace('_', ' '))} name='{src.name}' />{"<datasource caption='Parameters' name='Parameters' />" if follow else ''}</datasources>{maps}{pdep}<datasource-dependencies datasource='{src.name}'>{colx}{''.join(inst)}</datasource-dependencies>{filters}{sort_x}{f'<slices>{slices}</slices>' if slices else ''}<aggregation value='true' /></view><style><style-rule element='axis'>{enc_ax}{ax}</style-rule><style-rule element='gridline'><format attr='stroke-color' value='{GRID}' /></style-rule><style-rule element='zeroline'><format attr='stroke-color' value='{GRID}' /></style-rule><style-rule element='table-div'><format attr='line-visibility' scope='rows' value='off' /><format attr='line-visibility' scope='cols' value='off' /></style-rule><style-rule element='worksheet'><format attr='display-field-labels' scope='rows' value='false' /><format attr='display-field-labels' scope='cols' value='false' /><format attr='font-family' value='{FONT}' /><format attr='color' value='{INK}' /></style-rule>{map_style}{map_ramp if ramp else ''}</style><panes><pane selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view><mark class='{MARK[mark]}' />{f'<encodings>{enc}</encodings>' if enc else ''}{tip}<style><style-rule element='mark'>{'' if color else f"<format attr='mark-color' value='{solid}' />"}{f"<format attr='size' value='{mark_size}' />" if mark_size else ''}{lbl}</style-rule></style></pane></panes><rows>{shelf(R)}</rows><cols>{shelf(C)}</cols></table><simple-id uuid='{uid(name, 'w')}' /></worksheet>"""))

    def dashboard(self, name, w, h, zones):
        """zones: (x, y, w, h, kind, value) in pixels. kind: sheet, text, param, legend."""
        out, zid = "", 10
        for x, y, zw, zh, kind, val in zones:
            zid += 1
            box = f"h='{round(zh / h * 100000)}' id='{zid}' w='{round(zw / w * 100000)}' x='{round(x / w * 100000)}' y='{round(y / h * 100000)}'"
            st = "<zone-style><format attr='border-color' value='#000000' /><format attr='border-style' value='none' /><format attr='border-width' value='0' /><format attr='margin' value='4' />{}</zone-style>"
            if kind == "sheet":
                out += f"<zone {box} name={q(val)}>{st.format('')}</zone>"
            elif kind == "text":
                bg = ""
                if isinstance(val, tuple):
                    val, bg = val[0], f"<format attr='background-color' value='{val[1]}' /><format attr='padding' value='10' />"
                out += f"<zone forceUpdate='true' {box} type-v2='text'><formatted-text>{val}</formatted-text>{st.format(bg)}</zone>"
            elif kind == "param":
                i = [p[0] for p in self.params].index(val) + 1
                out += f"<zone {box} mode='compact' param='[Parameters].[Parameter {i}]' type-v2='paramctrl'>{st.format('')}</zone>"
            elif kind == "legend":
                sheet, spec = val
                s = next(s for n, s, _ in self.sheets if n == sheet)
                out += f"<zone {box} name={q(sheet)} pane-specification-id='0' param='{Field(s, spec).full}' type-v2='color'>{st.format('')}</zone>"
        self.dash = (name, f"<dashboard name={q(name)}><style><style-rule element='dash-container'><format attr='background-color' value='#ffffff' /></style-rule></style><size maxheight='{h}' maxwidth='{w}' minheight='{h}' minwidth='{w}' sizing-mode='fixed' /><zones><zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>{out}</zone></zones><simple-id uuid='{uid(name, 'd')}' /></dashboard>",
                     [z[5] for z in zones if z[4] == "sheet"])

    def save(self, path):
        cards = "<cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge><edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip><strip size='31'><card type='title' /></strip></edge></cards>"
        dn, dx, views = self.dash
        fit = "<zoom type='entire-view' />"
        win = f"<window class='dashboard' maximized='true' name={q(dn)}><viewpoints>" + "".join(f"<viewpoint name={q(v)}>{fit}</viewpoint>" for v in views) + f"</viewpoints><active id='-1' /><simple-id uuid='{uid(dn, 'win')}' /></window>"
        win += "".join(f"<window class='worksheet' name={q(n)}>{cards}<simple-id uuid='{uid(n, 'win')}' /></window>" for n, _, _ in self.sheets)
        xml = ("<?xml version='1.0' encoding='utf-8' ?>\n<workbook original-version='18.1' source-build='2025.1.0 (20251.25.0313.2002)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>"
               "<document-format-change-manifest><AutoCreateAndUpdateDSDPhoneLayouts ignorable='true' predowngraded='true' /><SheetIdentifierTracking ignorable='true' predowngraded='true' /><WindowsPersistSimpleIdentifiers /><SortTagCleanup /></document-format-change-manifest><preferences><preference name='ui.encoding.shelf.height' value='24' /><preference name='ui.shelf.height' value='26' /></preferences>"
               f"<datasources>{self._params_xml()}{''.join(s.xml() for s in self.sources.values())}</datasources><worksheets>{''.join(x for _, _, x in self.sheets)}</worksheets><dashboards>{dx}</dashboards><windows saved-dpi-scale-factor='1' source-height='30'>{win}</windows></workbook>")
        path = pathlib.Path(path)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            fixed_time = lambda n: zipfile.ZipInfo(n, (2026, 12, 23, 0, 0, 0))  # same bytes every run
            z.writestr(fixed_time(path.stem + ".twb"), xml, zipfile.ZIP_DEFLATED)
            hyper = hypers(self.sources.values())
            for s in self.sources.values():
                z.writestr(fixed_time(f"Data/{s.key}.hyper"), hyper[s.key], zipfile.ZIP_DEFLATED)
                z.writestr(fixed_time("Data/" + s.file), s.path.read_bytes(), zipfile.ZIP_DEFLATED)
        return xml
