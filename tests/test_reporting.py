"""Independent controls for reporting grain, interface geometry and snapshot evidence."""

import json, re
from pathlib import Path
import pandas as pd
import pytest
from src.metrics import Study, TOLERANCE, CRORE
from src.prepare import content, register, RAW
from src.powerbi import REPORT, MODEL, RELATIONS, TABLES
from src.validate import verify_exports


def test_exports():
    """Tie published cash legs and comparable grids back to lower-grain facts."""
    verify_exports()


def test_embedded_imports_and_relationships():
    """Reject dangling paths and enforce one-dimensional filters with unique lookup keys."""
    report = json.loads((REPORT / "definition.pbir").read_text())
    assert (
        REPORT / report["datasetReference"]["byPath"]["path"]
    ).resolve() == MODEL.resolve()
    folder = MODEL / "definition"
    relationships = (folder / "relationships.tmdl").read_text()
    assert (
        relationships.count("crossFilteringBehavior: oneDirection")
        == len(RELATIONS)
        == 11
    )
    frames = {
        name: pd.read_csv("data/" + path + ".csv") for name, path in TABLES.items()
    }
    keys = {
        "Buyer": set(frames["Audit"].state),
        "Settlement": set(frames["Audit"].week),
        "MarketMonth": set(frames["West"].month),
        "Calendar": set(frames["Dispatch"].day),
    }
    assert len({(fact, dim) for fact, field, dim in RELATIONS}) == len(RELATIONS)
    for fact, field, dim in RELATIONS:
        assert set(frames[fact][field]) <= keys[dim.split(".")[0]]
        assert f"fromColumn: {fact}.'{field}'\n\ttoColumn: {dim}" in relationships
    assert len(list((folder / "tables").glob("*.tmdl"))) == 11
    for fact, path in TABLES.items():
        text = (folder / "tables" / f"{fact}.tmdl").read_text()
        assert "Binary.FromText" in text and f'DataRoot & "/{path}.csv"' in text
        assert set(re.findall(r"sourceColumn: (\w+)", text)) == set(
            frames[fact].columns
        )


def test_layout_and_scope():
    """Check deterministic layout bounds and prevent incompatible cross-region bindings."""
    pages = REPORT / "definition/pages"
    order = json.loads((pages / "pages.json").read_text())["pageOrder"]
    assert len(set(order)) == 5
    for i, name in enumerate(order):
        page = pages / name
        config = json.loads((page / "page.json").read_text())
        boxes = []
        kinds = []
        for file in (page / "visuals").glob("*/visual.json"):
            item = json.loads(file.read_text())
            ref = item["visual"]
            kinds.append(ref["visualType"])
            entities = set(re.findall(r'"Entity": "([^"]+)"', file.read_text()))
            if i == 4:
                assert entities <= {"National", "West", "MarketMonth"}
            else:
                assert not entities.intersection({"National", "West", "MarketMonth"})
            pos = item["position"]
            x, y = pos["x"], pos["y"]
            r, b = x + pos["width"], y + pos["height"]
            assert 0 <= x < r <= config["width"] and 0 <= y < b <= config["height"]
            assert all(
                x >= right or y >= bottom or r <= left or b <= top
                for left, top, right, bottom in boxes
            )
            boxes.append((x, y, r, b))
        assert kinds.count("pageNavigator") == 1 and kinds.count("slicer") >= 2
        assert "tableEx" in kinds


def test_filtered_values():
    """Independently evaluate examples for each native filter path without a DAX engine."""
    s = Study()
    assert (s.to_credit.sum(), s.to_debit.sum()) == (7, 2)
    assert (s.flips.revision_status == "To receivable").sum() == 7
    assert s.flips.original.gt(0).sum() == 7
    assert s.flips.state.value_counts().to_dict() == {
        "Karnataka": 6,
        "Telangana": 2,
        "Tamil Nadu": 1,
    }
    focus = s.audit.query("state=='Karnataka' and week=='2026-05-18'").iloc[0]
    assert (focus.original, focus.latest, focus.change_inr) == (
        194154534,
        -43976613,
        -238131147,
    )
    assert s.western.query("month>'2026-03-01'").gross_mu.isna().all()
    assert s.passed == 180 and s.max_error <= TOLERANCE
    assert s.interval == pytest.approx(0.040015802, abs=1e-8)
    assert s.daily == pytest.approx(0.017475901, abs=1e-8)
    assert s.scenario(0.15) == pytest.approx(s.scenario(0.1) * 1.5)


def test_corrupt_source_rejected(monkeypatch, tmp_path):
    """A corrupted local file must not pass the original fingerprint gate."""
    import src.prepare as prep

    monkeypatch.setattr(prep, "RAW", tmp_path)
    key = "SRPC_blocks"
    (tmp_path / register[key]["sha256"]).write_bytes(b"")
    with pytest.raises(ValueError):
        content(key)


@pytest.mark.parametrize("fault", ["missing", "duplicate", "schema"])
def test_reject_invalid_operations(monkeypatch, tmp_path, fault):
    """Reject defective inputs even when row counts are unchanged."""
    import src.validate as checks

    d = pd.read_csv(checks.INPUT / "operations.csv")
    if fault == "missing":
        d.loc[0, "actual_mwh"] = float("nan")
    elif fault == "duplicate":
        d.iloc[1] = d.iloc[0]
    else:
        d = d.rename(columns={"actual_mwh": "mislabelled"})
    d.to_csv(tmp_path / "operations.csv", index=False)
    monkeypatch.setattr(checks, "INPUT", tmp_path)
    with pytest.raises(ValueError, match="operations"):
        checks.validate()


def test_financial_signs_in_publications():
    """Catch missing font glyphs and sign changes during export."""
    import fitz
    import openpyxl

    s = Study()
    book = openpyxl.load_workbook(
        "excel/GridFlex_Financial_Analysis.xlsx", data_only=True
    )
    sheet = book["Revision Analysis"]
    with fitz.open("reports/Analytical_Findings.pdf") as pdf:
        t = pdf[3].get_text()
        for i, r in enumerate(s.flips.itertuples(), 13):
            for col, amount in [
                ("C", r.original),
                ("D", r.latest),
                ("E", r.change_inr),
            ]:
                assert sheet[f"{col}{i}"].value == pytest.approx(amount / CRORE)
                if col != "E":
                    assert format(amount / CRORE, "+.2f").replace("-", "−") in t


def test_desktop_gallery():
    """Pin the reviewed captures to their original PNG bytes and page order."""
    from hashlib import sha256
    from PIL import Image

    captures = {
        "01-overview.png": "cba3058dc1467c09c0b1e672ddb4e0c152db0c1094fa5b812e05fe3b0aeaf77a",
        "02-scheduling.png": "cd6b24c4b44b9ef5ee176fdd89f3f4496d836baaece308a96ecbeb9723c7f0fd",
        "03-reconciliation.png": "e00ab536f9ac64f863256b21582f64d69e176760a193fdd05860abd72b8c0ec9",
        "04-revision-risk.png": "42d0719075489ee3a41680c5072644a90ce2cbd49eac84ee14ad83b775974e1c",
        "05-market-grid.png": "0f7ace0c796c4fc9d8dac53f2dfdcfea2a889360e40162eacb199ba0c5f2df1a",
    }
    paths = [Path("assets/powerbi") / name for name in captures]
    assert {f for f in Path("assets").rglob("*") if f.is_file()} == set(paths)
    readme = Path("README.md").read_text(encoding="utf-8")
    assert re.findall(r"!\[[^\]]*\]\(([^)]+)\)", readme) == [
        p.as_posix() for p in paths
    ]
    assert readme.count("<details>") == readme.count("</details>") == 4
    for file in paths:
        assert sha256(file.read_bytes()).hexdigest() == captures[file.name]
        with Image.open(file) as image:
            assert image.format == "PNG"
            image.verify()


def test_pdf_export_isolated_from_gallery(tmp_path, monkeypatch):
    """Only the two analytical PDFs should be created by publication.build()."""
    from src import publication

    snapshot = Study()
    monkeypatch.setattr(publication, "Study", lambda: snapshot)
    monkeypatch.chdir(tmp_path)
    publication.build()
    assert {
        f.relative_to(tmp_path).as_posix() for f in tmp_path.rglob("*") if f.is_file()
    } == {"reports/Analytical_Findings.pdf", "reports/Executive_Memo.pdf"}


def test_like_for_like_months():
    """Skip year-over-year comparisons across provisional or missing months."""
    west = Study().western.set_index(["state", "month"])
    for (state, month), row in west.iterrows():
        last = (state, str(int(month[:4]) - 1) + month[4:])
        if last in west.index and row.status == west.loc[last, "status"] == "revised":
            assert row.growth == pytest.approx(
                row.required_mu / west.loc[last, "required_mu"] - 1
            )
        else:
            assert pd.isna(row.growth)


def maintained_documents(root):
    """Discover Markdown in the checkout and extracted ZIP, excluding local caches."""
    import os

    for folder, dirs, files in os.walk(root):
        dirs[:] = [
            d
            for d in dirs
            if d
            not in {
                ".git",
                ".venv",
                "venv",
                "__pycache__",
                ".pytest_cache",
                ".ipynb_checkpoints",
                "node_modules",
                ".pbi",
            }
            and Path(folder) / d not in {root / "data/raw", root / "data/cache"}
        ]
        for name in files:
            if name.lower().endswith(".md"):
                yield Path(folder) / name


def validate_document_links(root):
    """Check all maintained inline and reference links, including linked images."""
    from urllib.parse import unquote, urlsplit

    docs = set(maintained_documents(root))
    assert root / "README.md" in docs
    for doc in docs:
        body = doc.read_text(encoding="utf-8")
        links = re.findall(r"\]\(<?([^\s)>]+)", body)
        links.extend(re.findall(r"^\s*\[[^\]]+\]:\s*<?([^>\s]+)", body, re.M))
        for link in links:
            url = urlsplit(link)
            if url.scheme:
                assert url.scheme == "https" and url.netloc, (doc, link)
                continue
            assert not url.netloc, (doc, link)
            target = (doc.parent / unquote(url.path)).resolve() if url.path else doc
            assert target.is_relative_to(root) and target.exists(), (doc, link)
            if url.fragment and target.suffix == ".md":
                headings = re.findall(
                    r"^#{1,6}\s+(.+)$", target.read_text(encoding="utf-8"), re.M
                )
                anchors = {
                    re.sub(r"[^\w -]", "", h.lower()).strip().replace(" ", "-")
                    for h in headings
                }
                assert unquote(url.fragment) in anchors, (doc, link)


def test_release_documents():
    """Fail CI on stale generated conclusions or disconnected local links."""
    from src.release import update

    update(check=True)
    validate_document_links(Path.cwd())


def test_nested_document_links(tmp_path):
    """Nested documents cannot silently lose images, links or section targets."""
    (tmp_path / "README.md").write_text("# Main report\n")
    sub = tmp_path / "reports" / "reference"
    sub.mkdir(parents=True)
    page = sub / "overview.md"
    page.write_text("[Home](../../README.md#main-report)")
    validate_document_links(tmp_path)
    for broken in (
        "![Missing](image.png)",
        "[Home](../../README.md#missing)",
        "[asset]: absent.pdf",
    ):
        page.write_text(broken)
        with pytest.raises(AssertionError):
            validate_document_links(tmp_path)


def test_independent_verification_table():
    """Check the guide against SQL-derived measures after independent reconstruction."""
    from src.release import evidence

    s = Study()
    text = evidence(s)
    reversal_value = s.flips.change_inr.abs().sum() / CRORE
    assert f"| Reversal movement | {reversal_value:,.2f} Cr |" in text
    intro = (
        Path("README.md")
        .read_text()
        .split("<!-- intro -->")[1]
        .split("<!-- /intro -->")[0]
    )
    assert (
        f"{len(s.changed)} revised balances** totalled **₹{s.absolute/CRORE:,.2f}"
        in intro
    )
    assert f"{len(s.flips)} reversals** accounted for **₹{reversal_value:,.2f}" in intro
    for label, value in [
        ("Latest", s.latest),
        ("Original", s.original),
        ("Absolute movement", s.absolute),
        ("Gross debit", s.debit),
        ("Gross credit", s.credit),
        ("Adjustments", s.adjustment),
    ]:
        assert f"| {label} | {value/CRORE:,.2f} Cr |" in text
    for name, value in [
        ("Daily WAPE", s.wape),
        ("Matched daily WAPE", s.daily),
        ("Interval WAPE", s.interval),
    ]:
        assert f"| {name} | {value:.2%} |" in text
    for row in s.market.itertuples():
        assert any(
            f"| DSM intensity | {row.intensity:.2%}" in line
            and line.endswith(row.state + " |")
            for line in text.splitlines()
        )
    assert f"| Scenario | {s.scenario():.2f} Cr |" in text
