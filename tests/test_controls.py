"""Regression tests based on released observations and independent calculations."""

from pathlib import Path
import re, json, base64, gzip
import pandas as pd
import pytest, openpyxl, requests, yaml
from src import validate, monitor
from src.database import OUT
from src.prepare import INPUT


def test_keys():
    """Check all expected grains and independently match the latest population."""
    validate.validate()


def test_may():
    """Use CEA summary pages 37 and 39 as independent acceptance references."""
    s = pd.read_csv(INPUT / "supply.csv")
    rows = s.query("month=='2026-05-01' and state=='Madhya Pradesh' and kind=='energy'")
    assert rows.sort_values("version")[["need", "met", "gap"]].values.tolist() == [
        [9601, 9601, 0],
        [9670, 9643, 27],
    ]


def test_partial():
    """The December release changes Kerala but leaves Karnataka's June revision in place."""
    a = pd.read_csv(OUT / "audit.csv").query("week=='2026-05-04'").set_index("state")
    assert a.loc["Kerala", ["original", "latest"]].tolist() == [186301, 701790]
    assert a.loc["Karnataka", "latest"] == -1348352
    assert a.loc["Tamil Nadu", "revisions"] == 0
    assert a.loc["Tamil Nadu", "latest"] == a.loc["Tamil Nadu", "original"]


def test_bridge():
    """Check sequential changes, sign flips and rounding limits."""
    a = pd.read_csv(OUT / "audit.csv")
    assert a.latest.sum() == 14629861505
    assert (a.revisions == 2).sum() == 4
    assert (a.original * a.latest < 0).sum() == 9
    assert a.change_inr.abs().sum() == 1664914343
    assert a.difference.abs().max() == pytest.approx(1.24)


def test_block_energy():
    """Reject a second quarter-hour conversion and test the triangle inequality."""
    h = pd.read_csv(INPUT / "hourly.csv")
    d = pd.read_csv(OUT / "dispatch.csv").query("week=='2026-11-30'")
    assert h.blocks.sum() == 3360
    assert h.schedule_mwh.sum() == pytest.approx(d.schedule_mwh.sum(), abs=0.18)
    assert h.absolute_mwh.sum() > d.absolute_mwh.sum()


def test_workbook():
    """Check linked formulas and persisted amounts against SQL."""
    path = "excel/GridFlex_Financial_Analysis.xlsx"
    book = openpyxl.load_workbook(path, data_only=True)
    assert len(book.sheetnames) == 8
    assert not any(c.data_type == "e" for s in book for row in s for c in row)
    assert book.worksheets[0]["B10"].value == pytest.approx(
        pd.read_csv(OUT / "audit.csv").latest.sum() / 1e7
    )
    scenario = book["Financial Sensitivity"]["C5"].value
    assert scenario == pytest.approx(
        pd.read_csv(OUT / "dispatch.csv").query("cost_rank<=51").payable.sum()
        * 0.25
        * 0.10
        / 1e7
    )
    assert "B7" in openpyxl.load_workbook(path)["Financial Sensitivity"]["B5"].value


def test_model():
    """Resolve every visual field and compare embedded bytes to its actual import source."""
    root = Path("powerbi")
    tables = {
        f.stem: f.read_text()
        for f in root.glob("*.SemanticModel/definition/tables/*.tmdl")
    }
    for body in tables.values():
        raw = re.search('Binary.FromText\\("([^"]+)"', body)
        if raw:
            path = re.search('DataRoot & "/([^"]+)"', body)[1]
            assert (
                gzip.decompress(base64.b64decode(raw[1]))
                == (Path("data") / path).read_bytes()
            )
    visuals = list(root.rglob("visual.json"))
    assert len(visuals) == 74 and len(list(root.rglob("page.json"))) == 5
    for file in visuals:
        visual = json.loads(file.read_text())["visual"]
        if visual["visualType"] in {"pageNavigator", "textbox"}:
            assert visual.get("objects") or visual["visualType"] == "pageNavigator"
            continue
        query = visual["query"]["queryState"]
        for role in query.values():
            for binding in role["projections"]:
                entity, field = binding["queryRef"].split(".")
                assert "'" + field + "'" in tables[entity]


def test_failure(tmp_path, monkeypatch):
    """Check an unavailable endpoint never creates a fresh observation."""
    monkeypatch.delenv("ATLAS_API_KEY", raising=False)
    assert monitor.poll(tmp_path)["status"] == "missing key"
    monkeypatch.setenv("ATLAS_API_KEY", "test-only")

    def unavailable(*args, **kwargs):
        """Represent a transport failure without inventing a demand reading."""
        raise requests.Timeout()

    assert not monitor.poll(tmp_path, unavailable)["fresh"]
    assert not (tmp_path / "readings.json").exists()


def test_schedule():
    """Check the workflow trigger and least-privilege token."""
    workflow = yaml.load(
        Path(".github/workflows/availability.yml").read_text(), Loader=yaml.BaseLoader
    )
    assert workflow["permissions"] == {"contents": "read"}
    assert workflow["on"]["schedule"][0]["cron"] == "23 4 * * *"


def test_document_links():
    """Check local Markdown links when the release guide is present."""
    for doc in [Path("README.md"), *Path("docs").glob("*.md")]:
        if doc.exists():
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
                if not link.startswith(("https:", "#")):
                    assert (doc.parent / link).exists(), link


def test_publications():
    """Verify page counts, executive figures and successful notebook execution."""
    import fitz

    with fitz.open("reports/Executive_Memo.pdf") as doc:
        assert len(doc) == 2
        amount = pd.read_csv(OUT / "audit.csv").latest.sum() / 1e7
        assert f"{amount:,.2f}" in doc[1].get_text()
    with fitz.open("reports/Analytical_Findings.pdf") as doc:
        assert len(doc) == 5 and all(
            "Independent Analytical Exhibit" in page.get_text()
            and "REPORT MOCKUP" not in page.get_text()
            for page in doc
        )
    cells = json.loads(Path("notebooks/Settlement_review.ipynb").read_text())["cells"]
    code = [c for c in cells if c["cell_type"] == "code"]
    assert len(code) == 6 and all(c["outputs"] and c["execution_count"] for c in code)
    assert not any(o["output_type"] == "error" for c in code for o in c["outputs"])


def test_dates_and_units():
    """Check calendar continuity, vintage mapping and sign conventions."""
    rates = pd.read_csv(INPUT / "national.csv")
    assert (
        rates.day.tolist()
        == pd.date_range("2025-01-01", "2026-03-31").strftime("%Y-%m-%d").tolist()
    )
    assert ("CERC_" + rates.day.str[:7]).eq(rates.source).all()
    supply = pd.read_csv(INPUT / "supply.csv")
    assert supply.source.str[-7:].eq(supply.month.str[:7]).all()
    assert (supply.need - supply.met - supply.gap).abs().le(1).all()
    market = pd.read_csv(INPUT / "market.csv")
    assert (market.gross_mu - market.export_mu - market.import_mu).abs().lt(1e-7).all()
    assert market.import_mu.ge(0).all() and market.export_mu.ge(0).all()


def test_provenance():
    """Resolve every version and prevent a hidden source change."""
    register = json.loads(Path("data/metadata/sources.json").read_text())
    accounts = pd.read_csv("data/metadata/accounts.csv")
    assert accounts.key.is_unique
    assert all(register[r.key]["url"] == r.url for r in accounts.itertuples())
    assert set(pd.read_csv(INPUT / "versions.csv").source) <= set(register)
    assert all(re.fullmatch("[a-f0-9]{64}", r["sha256"]) for r in register.values())
