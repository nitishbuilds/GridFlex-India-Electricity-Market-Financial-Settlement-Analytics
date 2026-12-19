"""Publish dated evidence in Markdown without overwriting editorial material."""

from pathlib import Path
from math import ceil
import pandas as pd
from src.metrics import Study, CRORE, TOLERANCE, CUTS, ADDRESSABLE
from src.prepare import INPUT


def evidence(s):
    """Independently reconstruct expected Desktop values, without evaluating DAX."""
    versions = pd.read_csv(INPUT / "versions.csv").sort_values("vintage")
    raw = pd.read_csv(INPUT / "operations.csv")
    keys = ["state", "week"]
    grouped = versions.groupby(keys)
    first = grouped.net_inr.first()
    latest = grouped.net_inr.last()
    movement = latest - first
    changes = grouped.size().gt(1)
    residual = raw.groupby(keys).net_p.sum() / 100 - first
    target = (
        sum(g.debit_p.nlargest(ceil(len(g) / 5)).sum() for _, g in raw.groupby("state"))
        / 100
    )
    sample = raw.merge(s.hours[keys].drop_duplicates(), validate="many_to_one")
    market = pd.read_csv(INPUT / "market.csv")
    supply = (
        s.supply.query("kind=='energy'")
        .sort_values("version")
        .drop_duplicates(["month", "state"], keep="last")
    )
    common = market.merge(supply, on=["month", "state"], validate="one_to_one")
    grid = pd.read_csv(INPUT / "national.csv")
    rows = [
        "| Measure | Expected | Period | Evidence | Calculation | Selection |",
        "|---|---:|---|---|---|---|",
    ]

    def add(label, value, logic, source="versions", period=s.south, selection="All"):
        rows.append(
            f"| {label} | {value} | {period} | {source} | {logic} | {selection} |"
        )

    def cr(value):
        return f"{value/CRORE:,.2f} Cr".replace("-", "−")

    for name, amount, rule in [
        ("Original", first.sum(), "Sum first balances"),
        ("Latest", latest.sum(), "Sum last balances"),
        ("Revision", movement.sum(), "Latest less original"),
        ("Absolute movement", movement.abs().sum(), "Sum absolute changes per key"),
        ("Payable", latest.clip(lower=0).sum(), "Positive latest"),
        ("Receivable", -latest.clip(upper=0).sum(), "Magnitude of negative latest"),
    ]:
        add(name, cr(amount), rule)
    add(
        "Revised",
        f"{changes.sum()} / {len(first)} · {changes.mean():.2%}",
        "Keys with replacements / all keys",
    )
    a = (first.gt(0) & latest.lt(0)).sum()
    b = (first.lt(0) & latest.gt(0)).sum()
    add(
        "Reversals", f"{a+b} ({a} to receivable, {b} to payable)", "Strict sign changes"
    )
    for name, col in [
        ("Gross debit", "debit_p"),
        ("Gross credit", "credit_p"),
        ("Adjustments", "adjustment_p"),
        ("Calculated", "net_p"),
    ]:
        add(
            name,
            cr(raw[col].sum() / 100),
            f"Sum {col} in paise, convert to crore",
            "operations",
        )
    add(
        "Difference",
        f"₹{residual.sum():.2f}",
        "Daily sum less first weekly balance",
        "operations + versions",
    )
    add(
        "Max error",
        f"₹{residual.abs().max():.2f}",
        "Largest absolute residual",
        "operations + versions",
    )
    ok = residual.abs().le(TOLERANCE)
    add(
        "Passed",
        f"{ok.sum()} · {ok.mean():.2%}",
        f"Absolute residual ≤ ₹{TOLERANCE:.3f}",
        "operations + versions",
    )
    for label, col in [("Scheduled", "schedule_mwh"), ("Actual", "actual_mwh")]:
        add(label, f"{raw[col].sum()/1000:,.2f} MU", f"Sum {col} / 1,000", "operations")
    for name, frame, period in [
        ("Daily WAPE", raw, s.south),
        ("Matched daily WAPE", sample, s.block_period),
    ]:
        add(
            name,
            f"{(frame.actual_mwh-frame.schedule_mwh).abs().sum()/frame.schedule_mwh.sum():.2%}",
            "Sum absolute daily errors / total schedule",
            "operations",
            period,
        )
    add(
        "Interval WAPE",
        f"{s.hours.absolute_mwh.sum()/s.hours.schedule_mwh.sum():.2%}",
        "Sum absolute block errors / total schedule",
        "hourly",
        s.block_period,
    )
    for cut in CUTS:
        add(
            "Scenario",
            cr(target * ADDRESSABLE * cut),
            f"Highest fifth of debit days per buyer × {ADDRESSABLE:.0%} × cut",
            "operations",
            s.south,
            f"Cut {cut:.0%}",
        )
    by_buyer = movement.abs().groupby(level="state").sum().nlargest(2)
    add(
        "Largest two contributors",
        f"{by_buyer.sum()/movement.abs().sum():.2%}",
        " + ".join(by_buyer.index) + " / total absolute movement",
    )
    i = (s.largest.state, s.largest.week)
    add(
        "Original → latest",
        f"{cr(first.loc[i])} → {cr(latest.loc[i])}",
        "Compare endpoints",
        "versions",
        i[1],
        i[0],
    )
    add(
        "Gross DSM",
        f"{common.gross_mu.sum():,.2f} MU",
        "Sum import and export magnitudes",
        "market",
        s.matched,
    )
    add(
        "Matched supply",
        f"{common.met.sum():,} MU",
        "Sum energy met for matching months",
        "market + supply",
        s.matched,
    )
    add(
        "Matched shortage",
        f"{common.gap.sum():,} MU",
        "Published gaps in matched months",
        "market + supply",
        s.matched,
    )
    add(
        "Matched shortage rate",
        f"{common.gap.sum()/common.need.sum():.2%}",
        "Published gaps / requirement in matched months",
        "market + supply",
        s.matched,
    )
    for state, part in [("All", common), *common.groupby("state")]:
        add(
            "DSM intensity",
            f"{part.gross_mu.sum()/part.met.sum():.2%}",
            "Gross DSM / matched supply",
            "market + supply",
            s.matched,
            state,
        )
    add(
        "Supply",
        f"{supply.met.sum():,} MU",
        "Sum energy met, prefer revised",
        "supply",
        s.west,
    )
    add(
        "Shortage",
        f"{supply.gap.sum():,} MU",
        "Sum published energy gaps",
        "supply",
        s.west,
    )
    add(
        "Grid days",
        str(grid.day.nunique()),
        "Distinct national dates",
        "national",
        s.matched,
    )
    add(
        "National daily rate",
        f"₹{grid.mean_rate.mean():.2f}/kWh",
        "Mean of daily rates",
        "national",
        s.matched,
    )
    return "\n".join(rows)


def findings(s):
    """Keep the decision table aligned with the current signs, periods and denominators."""
    r = s.largest
    lead = s.market.iloc[0]
    return f"""| Evidence | Recommended action |
|---|---|
| **Settlement.** Revisions affected {len(s.changed)} of {len(s.audit)} balances. The original net was ₹{s.original/CRORE:,.2f} crore and the latest was ₹{s.latest/CRORE:,.2f} crore. | Start with {r.state}’s {pd.Timestamp(r.week):%d %b} reversal. The signed change was {r.change_inr/CRORE:+,.2f} crore. |
| **Reconciliation.** {s.passed} of {len(s.audit)} originals reconcile. The largest difference was ₹{s.max_error:.2f} against a ₹{TOLERANCE:.3f} limit per buyer-week. | Check rounding separately from revisions. Retain the full [history](data/reporting/history.csv). |
| **Scheduling.** Absolute error was {s.interval:.2%} of schedule across {s.hours.blocks.sum():,} blocks and {s.daily:.2%} after daily netting for {s.block_period}. | Request interval evidence before changing dispatch targets. |
| **Western market.** {lead.state} led at {lead.intensity:.2%} gross deviation volume relative to supply over {s.matched}. | Compare common months. Keep national rates separate from state exposure. |

**Sensitivity.** A {CUTS[1]:.0%} reduction on {ADDRESSABLE:.0%} of each buyer’s largest {s.tail} daily debits would move the total by ₹{s.scenario():.2f} crore with other components fixed. Actual savings are unknown."""


def sections(s):
    """Pair each generated region with a single named anchor."""
    movement = "fell" if s.change < 0 else "rose"
    intro = f"""**{len(s.flips)} weekly balances changed direction.** Across {s.states} Southern Region buyers, revisions totalled ₹{s.absolute/CRORE:,.2f} crore in absolute terms. The net payable {movement} by ₹{abs(s.change)/CRORE:,.2f} crore. Finance needs to identify who changed from owing money to being owed before closing the books."""
    coverage = f"""| Source | Coverage | Use |
|---|---|---|
| [SRPC](https://srpc.gov.in/en/commercials/) | {s.south} · {s.weeks} weeks | Southern buyer accounts, daily schedules and a final week of 15-minute observations |
| [CEA](https://cea.nic.in/) | {s.west} · {len(s.western)} state-months | Western energy supply, shortages and peak demand by publication status |
| [CERC](https://www.cercind.gov.in/report_MM.html) | {s.matched} · {len(s.grid)} national days | Western deviation settlement mechanism (DSM) volumes and national grid rates |

The snapshot uses publications observed by **{s.asof}**. Statements establish obligations only. Cash transfers and legal finality were unavailable. [WRPC](https://www.wrpc.gov.in/menu/DSM_342) indexes timed out, so the western study covers volume only. The [source review](docs/FEASIBILITY.md) documents access limits and source rights."""
    return {
        "README.md": {"intro": intro, "findings": findings(s), "coverage": coverage},
        "powerbi/POWERBI_SETUP.md": {"evidence": evidence(s)},
    }


def update(check=False):
    """Refuse missing or duplicated markers and detect stale published commentary in CI."""
    for path, parts in sections(Study()).items():
        file = Path(path)
        original = file.read_text(encoding="utf8")
        body = original
        for name, copy in parts.items():
            start, end = f"<!-- {name} -->", f"<!-- /{name} -->"
            if (
                body.count(start) != 1
                or body.count(end) != 1
                or body.index(end) < body.index(start)
            ):
                raise ValueError(f"Invalid marker pair in {file} for {name}")
            body = (
                body.split(start)[0]
                + start
                + "\n"
                + copy
                + "\n"
                + end
                + body.split(end)[1]
            )
        if check and original != body:
            raise ValueError(f"Stale release metrics in {file}")
        if not check:
            file.write_text(body, encoding="utf8")


if __name__ == "__main__":
    update()
