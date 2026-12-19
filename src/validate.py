"""Reject missing dates, unbalanced financial bridges and ambiguous comparisons."""

from pathlib import Path
import pandas as pd
import numpy as np
from src.database import OUT
from src.prepare import INPUT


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
