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
