"""Reject missing dates, unbalanced financial bridges and ambiguous comparisons."""

from pathlib import Path
import pandas as pd
import numpy as np
from src.database import OUT
from src.prepare import INPUT

# The reviewed snapshot has a fixed import contract. Reject silently renamed fields.
SCHEMA = {
    "hourly": "state,week,hour,blocks,absolute_mwh,schedule_mwh,net_inr,over_blocks,mean_hz",
    "market": "month,state,export_mu,import_mu,net_import_mu,gross_mu",
    "national": "day,volume_mu,low,high,mean_rate,source,spread",
    "operations": "day,state,week,schedule_mwh,actual_mwh,error_mwh,debit_p,credit_p,adjustment_p,net_p",
    "supply": "month,state,kind,version,need,met,gap,residual,source,page",
    "versions": "week,state,net_inr,vintage,posted,source",
}


def check(condition, label):
    """Stop publication even if Python runs with assertions disabled."""
    if not condition:
        raise ValueError(label)


def validate():
    """Compare physical coverage and financial controls to independent source calculations."""
    for name, count, keys in [
        ("operations", 1260, ["day", "state"]),
        ("versions", 215, ["week", "state", "vintage"]),
        ("hourly", 120, ["hour", "state"]),
        ("supply", 216, ["month", "state", "kind", "version"]),
        ("national", 455, ["day"]),
        ("market", 45, ["month", "state"]),
    ]:
        table = pd.read_csv(INPUT / (name + ".csv"))
        check(list(table.columns) == SCHEMA[name].split(","), f"{name} schema")
        check(
            len(table) == count
            and not table.isna().any().any()
            and not table.duplicated(keys).any(),
            name,
        )
    d = pd.read_csv(OUT / "dispatch.csv")
    check(d.groupby("state").day.nunique().eq(252).all(), "coverage")
    check(
        set(d.day)
        == set(pd.date_range("2026-03-30", "2026-12-06").strftime("%Y-%m-%d")),
        "calendar",
    )
    a = pd.read_csv(OUT / "audit.csv")
    check(
        len(a) == 180 and a.days.eq(7).all() and a.difference.abs().le(1.605).all(),
        "rollup",
    )
    h = pd.read_csv(INPUT / "versions.csv").sort_values("vintage")
    last = h.drop_duplicates(["state", "week"], keep="last")
    # Require one and only one latest amount per audited state-week.
    joined = a.merge(last, on=["state", "week"], validate="1:1")
    check(
        len(joined) == len(a) and joined.latest.eq(joined.net_inr).all(),
        "vintage ranking",
    )
    check(a.change_inr.eq(a.steps).all(), "bridge")
    w = pd.read_csv(OUT / "western.csv")
    check(
        len(w) == 69
        and w.intensity.count() == 45
        and not w.duplicated(["state", "month"]).any(),
        "join",
    )
    check(w.groupby("state").month.nunique().eq(23).all(), "CEA coverage")
    check(
        np.isclose(w.gross_mu.sum(), pd.read_csv(INPUT / "market.csv").gross_mu.sum()),
        "volume conservation",
    )
    check(
        not pd.read_csv(OUT / "exceptions.csv").disposition.eq("hold").any(),
        "publication gate",
    )


def verify_exports():
    """Independently check cash, operational and western reporting values by key."""
    from src.metrics import Study
    from src.prepare import register

    s = Study()
    a, d = s.audit, s.dispatch
    check(s.passed == len(a), "failed financial control")
    check(
        (a.revision_status.eq("To receivable") == s.to_credit).all()
        and (a.revision_status.eq("To payable") == s.to_debit).all(),
        "reversal direction",
    )
    # Recompute each daily economic leg from integer paise before weekly comparison.
    raw = pd.read_csv(INPUT / "operations.csv")
    grouped = raw.groupby(["state", "week"])[
        ["debit_p", "credit_p", "adjustment_p", "net_p"]
    ].sum()
    report = a.set_index(["state", "week"]).sort_index()
    check(grouped.index.equals(report.index), "buyer-week key drift")
    check(
        np.array_equal(
            grouped.values,
            (report[["payable", "receivable", "adjustment", "daily_inr"]] * 100)
            .round()
            .values,
        ),
        "leg variance",
    )
    check(
        np.allclose(
            d.absolute_mwh, abs(d.actual_mwh - d.schedule_mwh), rtol=0, atol=1e-8
        ),
        "absolute errors",
    )
    check(
        np.isclose(
            s.target,
            d.groupby("state").payable.nlargest(s.tail).sum(),
            rtol=0,
            atol=0.001,
        ),
        "tail ranking",
    )
    # Missing revisions must not be joined to an unrelated period.
    history = s.history.sort_values(["state", "week", "vintage"])
    check(
        history.groupby(["state", "week"])
        .posted.apply(lambda x: x.is_monotonic_increasing)
        .all(),
        "publication chronology",
    )
    check(
        s.hours.groupby(["state", "week"]).blocks.sum().eq(7 * 96).all(), "block count"
    )
    check(len(s.aligned) * 96 == s.hours.blocks.sum(), "interval coverage")
    check(s.interval >= s.daily - 1e-6, "daily cancellation")
    check(
        s.western[
            [
                "required_mu",
                "supplied_mu",
                "shortage_mu",
                "peak_mw",
                "served_mw",
                "unmet_mw",
            ]
        ]
        .notna()
        .all()
        .all(),
        "supply coverage",
    )
    matched = s.western.dropna(subset=["gross_mu"])
    check(
        np.allclose(
            matched.gross_mu / matched.supplied_mu, matched.intensity, rtol=1e-12
        ),
        "intensity",
    )
    check(
        s.grid.day.is_unique
        and len(s.grid) == len(pd.read_csv(INPUT / "national.csv")),
        "national grid grain",
    )
    for source in (
        set(s.history.source)
        | set(s.supply.source)
        | set(s.grid.source)
        | {"SRPC_blocks"}
    ):
        check(
            source in register
            and register[source]["status"] in ["parsed", "image bridge reviewed"],
            "unknown provenance " + source,
        )
