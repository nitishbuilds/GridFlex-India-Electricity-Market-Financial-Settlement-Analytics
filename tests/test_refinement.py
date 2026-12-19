"""Regression anchors observed on the preceding Windows release, plus filter edge cases."""

from pathlib import Path
import json
import re

import pytest

from src.metrics import Study, CRORE, TOLERANCE
from src.powerbi import MODEL, REPORT, PAGES


def dax(table, measure):
    """Read what Desktop receives, independently of the generator's function objects."""
    text = (MODEL / f"definition/tables/{table}.tmdl").read_text(encoding="utf8")
    return re.search(r"measure '" + re.escape(measure) + r"' = (.+)", text)[1]


def test_desktop_financial_baseline():
    s = Study()
    a = s.audit
    assert [
        round(n / CRORE, 2) for n in (s.original, s.latest, s.change, s.absolute)
    ] == [1495.92, 1462.99, -32.93, 166.49]
    assert round(a.query("state=='Karnataka'").latest.sum() / CRORE, 2) == 381.16
    key = a.query("state=='Karnataka' and week=='2026-05-18'").iloc[0]
    assert [round(n / CRORE, 2) for n in (key.original, key.latest)] == [19.42, -4.40]
    assert (len(s.flips), s.passed, len(a) - s.passed) == (9, 180, 0)
    assert round(TOLERANCE - a.difference.abs().max(), 3) == 0.365
    movement = a.change_inr.abs().groupby(a.state).sum()
    pair = movement.nlargest(2)
    assert pair.index.tolist() == ["Karnataka", "Telangana"]
    assert f"{pair.sum()/movement.sum():.2%}" == "96.94%"
    focus = dax("Audit", "Revision focus")
    assert (
        "TOPN(" in focus
        and "VALUES(Buyer[State])" in focus
        and not any(x in focus for x in [*a.state.unique(), "96.94"])
    )
    # The three Mondays are the multi-select example from Desktop.
    subset = a[a.week.isin(["2026-04-27", "2026-05-11", "2026-05-18"])]
    assert round(subset.change_inr.sum() / CRORE, 2) == -6.33
    assert (subset.original * subset.latest < 0).sum() == 4
    assert 'N=1," reversal"," reversals"' in dax("Audit", "Direction title")


def test_scheduling_selections():
    s = Study()
    assert f"{s.daily:.2%}" == "1.75%" and f"{s.interval:.2%}" == "4.00%"
    assert round(s.scenario(0.15), 2) == 55.50
    daily = s.dispatch.query("state=='Karnataka' and week=='2026-11-30'")
    hourly = s.hours.query("state=='Karnataka' and week=='2026-11-30'")
    assert f"{daily.absolute_mwh.sum()/daily.schedule_mwh.sum():.2%}" == "2.21%"
    assert f"{hourly.absolute_mwh.sum()/hourly.schedule_mwh.sum():.2%}" == "5.30%"
    target = daily.loc[daily.cost_rank <= daily.tail_days, "payable"].sum()
    assert round(target * 0.25 * 0.10 / CRORE, 2) == 0.15
    assert s.hours.week.unique().tolist() == ["2026-11-30"]
    assert "COUNTROWS('Hour')>0" in dax("Dispatch", "Matched daily WAPE")
    assert "SELECTEDVALUE(Sensitivity[ReductionPct])" in dax("Dispatch", "Scenario Cr")


def test_matched_shortage_and_rank():
    """Compare state and total contexts with an independent matched SQL benchmark."""
    s = Study()
    w = s.western
    m = w[w.gross_mu.notna()]
    assert (w.month.nunique(), m.month.nunique()) == (23, 15)
    assert (m.shortage_mu.sum(), m.required_mu.sum(), w.shortage_mu.sum()) == (
        71,
        584270,
        490,
    )
    assert m.required_mu.sum() != m.supplied_mu.sum() + m.shortage_mu.sum()
    grouped = m.groupby("state")[
        ["shortage_mu", "required_mu", "gross_mu", "supplied_mu"]
    ].sum()
    rates = grouped.shortage_mu / grouped.required_mu
    assert rates.to_dict() == pytest.approx(
        s.benchmark.set_index("state").shortage_rate.to_dict()
    )
    intensity = grouped.gross_mu / grouped.supplied_mu
    assert f'{intensity["Madhya Pradesh"]:.2%}' == "1.76%"
    assert intensity.rank(method="dense", ascending=False).to_dict() == {
        "Madhya Pradesh": 1,
        "Gujarat": 2,
        "Maharashtra": 3,
    }
    assert intensity.loc[["Gujarat", "Maharashtra"]].rank(
        method="dense", ascending=False
    ).tolist() == [1, 2]
    assert m.query("month=='2026-05-01'").empty
    rank = dax("West", "Intensity rank")
    assert rank.startswith(
        "IF(ISINSCOPE(West[state]) && NOT ISBLANK([DSM intensity]),RANKX("
    )
    assert "ALLSELECTED(West[state])" in rank and "DESC,Dense" in rank
    for measure, field in [
        ("Matched supply MU", "supplied_mu"),
        ("Matched shortage MU", "shortage_mu"),
        ("Matched requirement MU", "required_mu"),
    ]:
        assert (
            dax("West", measure)
            == f"SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[{field}])"
        )
    assert (
        dax("West", "Matched shortage rate")
        == "DIVIDE([Matched shortage MU],[Matched requirement MU])"
    )
    assert 'N=1," month"," months"' in dax("West", "Market title")


def page_visuals():
    """Read the actual page order and generated visuals including visual-level filters."""
    root = REPORT / "definition/pages"
    order = json.loads((root / "pages.json").read_text())["pageOrder"]
    result = {}
    for key in order:
        folder = root / key
        name = json.loads((folder / "page.json").read_text())["displayName"]
        result[name] = [
            json.loads(v.read_text()) for v in folder.glob("visuals/*/visual.json")
        ]
    assert list(result) == PAGES
    return result


def test_card_precision_and_display_names():
    """MS classic card labelDisplayUnits is 1 for None and 0 for Auto."""
    counts = {
        "Revised",
        "Reversals",
        "To receivable",
        "To payable",
        "Matched supply MU",
        "Supply MU",
        "Shortage MU",
        "Grid days",
    }
    seen = []
    for page, items in page_visuals().items():
        for item in items:
            v = item["visual"]
            q = v.get("query", {}).get("queryState", {})
            for role in q.values():
                for field in role["projections"]:
                    assert "_" not in field["displayName"]
                    assert re.match(r"^[A-Z0-9]", field["displayName"])
            if v["visualType"] != "card":
                continue
            field = q["Values"]["projections"][0]
            source, name = field["queryRef"].split(".")
            if name.endswith(" focus") or name in ["Control note", "Market coverage"]:
                continue
            seen.append(name)
            style = v["objects"]["labels"][0]["properties"]
            assert style["labelDisplayUnits"]["expr"]["Literal"]["Value"] == "1D"
            expected = "0D" if name in counts else "2D"
            assert style["labelPrecision"]["expr"]["Literal"]["Value"] == expected
            title = v["visualContainerObjects"]["title"][0]["properties"]
            assert title["alignment"]["expr"]["Literal"]["Value"] == "'center'"
            assert "FORMAT(" not in dax(source, name).upper()
    assert len(seen) == 28 and counts <= set(seen)
    assert "0.000" in (MODEL / "definition/tables/Audit.tmdl").read_text()


def test_investigation_scope_and_comparability():
    visuals = page_visuals()
    filtered = [
        (page, v)
        for page, items in visuals.items()
        for v in items
        if "filterConfig" in v
    ]
    assert len(filtered) == 1
    page, item = filtered[0]
    assert page == "Revision risk" and item["visual"]["visualType"] == "tableEx"
    f = item["filterConfig"]["filters"][0]
    assert f["field"]["Column"]["Property"] == "revision_status"
    values = f["filter"]["Where"][0]["Condition"]["In"]["Values"]
    statuses = {entry[0]["Literal"]["Value"].strip("'") for entry in values}
    assert statuses == {"To receivable", "To payable"}
    s = Study()
    subset = s.audit.loc[s.audit.revision_status.isin(statuses)]
    assert len(subset) == 9 and (subset.original * subset.latest < 0).all()
    assert round(subset.change_inr.abs().sum() / CRORE, 2) == 95.99
    assert round(s.absolute / CRORE, 2) == 166.49
    for page, items in visuals.items():
        for item in items:
            v = item["visual"]
            if v["visualType"] != "tableEx":
                continue
            widths = v["objects"]["columnWidth"]
            refs = {e["selector"]["metadata"] for e in widths}
            assert (
                sum(
                    float(w["properties"]["value"]["expr"]["Literal"]["Value"][:-1])
                    for w in widths
                )
                <= item["position"]["width"] - 24
            )
            assert refs == {
                p["queryRef"] for p in v["query"]["queryState"]["Values"]["projections"]
            }
            if page == "Market & grid":
                assert {
                    "West.Matched shortage rate",
                    "West.Matched shortage MU",
                    "West.Net import MU",
                } <= refs
                assert not {"West.Shortage rate", "West.Net export MU"} & refs
            if page == "Reconciliation" and "Settlement.Monday" in refs:
                assert {
                    "Audit.Original Cr",
                    "Audit.Latest Cr",
                    "Audit.revision_status",
                } <= refs


def test_dax_and_visual_dependencies():
    """Validate references in dynamic titles, formatting, sorts and model expressions."""
    tables = {}
    measures = {}
    for path in (MODEL / "definition/tables").glob("*.tmdl"):
        text = path.read_text()
        tables[path.stem] = set(re.findall(r"column '([^']+)'", text))
        for name, expr in re.findall(r"measure '([^']+)' = (.+)", text):
            assert name not in measures
            measures[name] = (path.stem, expr)
    assert len(measures) == 91
    for name, (_, expr) in measures.items():
        # Strings may contain punctuation. Virtual columns are local to ADDCOLUMNS.
        raw = re.sub(r'"[^"]*"', "", expr)
        depth = 0
        for c in raw:
            depth += (c == "(") - (c == ")")
            assert depth >= 0, name
        assert depth == 0, name
        for table, field in re.findall(r"(?:'?(\w+)'?)?\[([^\]]+)\]", raw):
            if table:
                assert field in tables[table], (name, table, field)
            elif field.startswith("@"):
                assert f'"{field}"' in expr
            else:
                assert field in measures, (name, field)

    def walk(node):
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            for k, value in node.items():
                if k in ("Measure", "Column"):
                    entity = value["Expression"]["SourceRef"].get("Entity")
                    if entity:
                        field = value["Property"]
                        if k == "Measure":
                            assert measures[field][0] == entity
                        else:
                            assert field in tables[entity]
                walk(value)

    walk(page_visuals())


def test_regeneration(tmp_path, monkeypatch):
    """A clean generation must recreate the delivered project, including the theme."""
    from src import powerbi as pb

    root = tmp_path / "powerbi"
    monkeypatch.setattr(pb, "ROOT", root)
    monkeypatch.setattr(pb, "MODEL", root / MODEL.name)
    monkeypatch.setattr(pb, "REPORT", root / REPORT.name)
    monkeypatch.setattr(pb, "MEASURES", {})
    pb.model()
    pb.report()

    def contents(base):
        return {
            p.relative_to(base): p.read_bytes()
            for p in base.rglob("*")
            if p.is_file() and ".pbi" not in p.parts and p.name != "POWERBI_SETUP.md"
        }

    assert contents(root) == contents(Path("powerbi"))
