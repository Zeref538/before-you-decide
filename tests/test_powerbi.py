"""The Power BI folders hold a copy of the numbers. Building them again must give the same files, or a report is out of date."""
import pathlib, runpy, sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = sorted(p for p in (ROOT / "powerbi").glob("*.py") if p.name != "pbip.py")


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.stem)
def test_report_matches_its_data(script, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(script.parent))
    import pbip
    start = pbip.Report.__init__
    monkeypatch.setattr(pbip.Report, "__init__", lambda self, folder, name, **kw: start(self, tmp_path, name, **kw))
    runpy.run_path(str(script))
    slug = script.stem.replace("_", "-")
    read = lambda root: {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8") for p in root.rglob("*") if p.is_file() and ".pbi" not in p.parts}
    built, saved = read(tmp_path / slug), read(ROOT / "powerbi" / slug)
    assert len(built) > 20 and built == saved
