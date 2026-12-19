"""One reporting layer for finance, operations, market coverage and review controls."""

from pathlib import Path
import json
import pandas as pd
from src.database import OUT
from src.prepare import INPUT

CRORE = 10_000_000
TOLERANCE = 3 * 0.5 + 21 * 0.005
ADDRESSABLE = 0.25
CUTS = (0.05, 0.1, 0.15)


def span(values, monthly=False):
    """Use observed boundaries, with a single year when both endpoints share it."""
    dates = pd.to_datetime(values)
    a, b = dates.min(), dates.max()
    fmt = "%b" if monthly else "%d %b"
    return (
        a.strftime(fmt + (" %Y" if a.year != b.year else "")).lstrip("0")
        + " – "
        + b.strftime(fmt + " %Y").lstrip("0")
    )


def ratio(n, d):
    """Leave an absent denominator undefined."""
    return n / d if d else None


class Study:
    """Load validated extracts without rounding, retaining each fact's original grain."""

    def __init__(self, folder=OUT, inputs=INPUT):
        for key in [
            "audit",
            "comparison",
            "dispatch",
            "western",
            "benchmark",
            "history",
            "grid",
            "statistics",
            "investigations",
        ]:
            setattr(
                self,
                key,
                pd.read_csv(folder / f"{key}.csv", float_precision="round_trip"),
            )
        self.hours = pd.read_csv(inputs / "hourly.csv")
        self.supply = pd.read_csv(inputs / "supply.csv")
        a, d = self.audit, self.dispatch
        self.south = span(d.day)
        self.west = span(self.western.month, True)
        self.matched = span(self.western.dropna(subset=["gross_mu"]).month, True)
        self.market = self.benchmark.sort_values(
            "intensity", ascending=False
        ).reset_index(drop=True)
        self.asof = (
            pd.Timestamp(
                max(
                    x["retrieved"]
                    for x in json.loads(
                        Path("data/metadata/sources.json").read_text()
                    ).values()
                )
            )
            .strftime("%d %b %Y")
            .lstrip("0")
        )
        self.states = a.state.nunique()
        self.weeks = a.week.nunique()
        self.changed = a[a.revisions > 0]
        self.original = int(a.original.sum())
        self.latest = int(a.latest.sum())
        self.change = self.latest - self.original
        self.absolute = int(a.change_inr.abs().sum())
        # Classify the two directions independently of the SQL view for the control table.
        self.to_credit = a.original.gt(0) & a.latest.lt(0)
        self.to_debit = a.original.lt(0) & a.latest.gt(0)
        self.flips = (
            a[self.to_credit | self.to_debit]
            .assign(move=lambda t: t.change_inr.abs())
            .sort_values(["revision_status", "move"], ascending=[False, False])
        )
        self.largest = self.flips.loc[self.flips.move.idxmax()]
        self.max_error = a.difference.abs().max()
        self.passed = int(a.difference.abs().le(TOLERANCE).sum())
        self.debit = a.payable.sum()
        self.credit = a.receivable.sum()
        self.adjustment = a.adjustment.sum()
        # Convert daily cash legs back to paise for exact aggregation.
        self.tail = int(d.tail_days.max())
        self.target = (
            round(d.loc[d.cost_rank <= d.tail_days, "payable"].mul(100).round().sum())
            / 100
        )
        self.wape = d.absolute_mwh.sum() / d.schedule_mwh.sum()
        # Only compare daily errors from the same buyer-week keys as the interval extract.
        keys = self.hours[["week", "state"]].drop_duplicates()
        self.aligned = d.merge(keys, validate="many_to_one")
        self.block_period = span(self.aligned.day)
        self.daily = self.aligned.absolute_mwh.sum() / self.aligned.schedule_mwh.sum()
        self.interval = self.hours.absolute_mwh.sum() / self.hours.schedule_mwh.sum()
        self.mp = self.western.query("state=='Madhya Pradesh'")
        self.mp_case = self.mp.loc[self.mp.revision_mu.abs().idxmax()]

    def scenario(self, cut=CUTS[1], fraction=ADDRESSABLE):
        """Illustrate a debit-only sensitivity in crore, holding other components fixed."""
        return self.target * fraction * cut / CRORE
