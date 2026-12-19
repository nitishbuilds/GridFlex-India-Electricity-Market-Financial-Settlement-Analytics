"""Quantify risk concentration, robust outliers and descriptive uncertainty."""

import pandas as pd
import numpy as np
from scipy.stats import spearmanr
from src.database import OUT


def analyse():
    """Compare states using the same days and resample contiguous Monday weeks."""
    d = pd.read_csv(OUT / "dispatch.csv", parse_dates=["day"])
    result = []
    flags = []
    for state, g in d.groupby("state"):
        g = g.sort_values("day").reset_index(drop=True)
        # Compare absolute daily imbalance intensity with two-way exposure per actual MWh.
        x = g.absolute_mwh / g.schedule_mwh
        y = g.exposure / g.actual_mwh
        rho = spearmanr(x, y).statistic
        # Sample aligned weeks in pairs to retain weekday and short-range serial structure.
        rng = np.random.default_rng(519)
        pairs = np.arange(len(g)).reshape(-1, 14)
        draws = rng.choice(len(pairs), size=(1000, len(pairs)))
        ix = pairs[draws].reshape(1000, -1)
        # Rank each bootstrap sample separately, including repeated observations.
        rx = pd.DataFrame(x.values[ix]).rank(axis=1)
        ry = pd.DataFrame(y.values[ix]).rank(axis=1)
        low, high = rx.corrwith(ry, axis=1).quantile([0.025, 0.975])
        # Freeze the first 24 weeks' screen, then describe its frequency in the last 12 weeks.
        train = g.iloc[:168]
        hold = g.iloc[168:]
        limit = train.payable.quantile(0.95)
        result.append(
            [
                state,
                rho,
                low,
                high,
                y.autocorr(),
                y.median(),
                g[g.weekend == "t"].payable.mean(),
                g[g.weekend == "f"].payable.mean(),
                limit,
                (hold.payable > limit).sum(),
                hold.loc[hold.payable > limit, "payable"].sum() / hold.payable.sum(),
            ]
        )
        for metric in ["payable", "receivable"]:
            # Use an exploratory state-specific upper fence. Keep all flagged observations.
            q1, q3 = g[metric].quantile([0.25, 0.75])
            fence = q3 + 1.5 * (q3 - q1)
            for row in g[g[metric] > fence].itertuples():
                value = getattr(row, metric)
                flags.append(
                    [
                        state,
                        row.day.date(),
                        metric,
                        fence,
                        value,
                        value - fence,
                        row.error_mwh,
                        row.week,
                        "Block mix or interval price movement",
                        "Low",
                        "Review interval schedules, meter files and rates",
                    ]
                )
    pd.DataFrame(
        result,
        columns="state rho lower upper autocorrelation median_inr_mwh weekend_inr weekday_inr train_p95 test_days_above test_payable_share".split(),
    ).to_csv(OUT / "statistics.csv", index=False, float_format="%.6f")
    pd.DataFrame(
        flags,
        columns="state day metric upper_fence_inr observed_inr excess_inr error_mwh source_week hypothesis confidence follow_up".split(),
    ).sort_values("excess_inr", ascending=False).to_csv(
        OUT / "investigations.csv", index=False, float_format="%.2f"
    )
    # Weight by aggregate supplied energy, not the average of monthly ratios.
    w = pd.read_csv(OUT / "western.csv").dropna(subset=["gross_mu"])
    p = w.groupby("state")[
        ["gross_mu", "supplied_mu", "net_import_mu", "shortage_mu"]
    ].sum()
    p["intensity"] = p.gross_mu / p.supplied_mu
    p["shortage_rate"] = p.shortage_mu / (p.supplied_mu + p.shortage_mu)
    p.to_csv(OUT / "benchmark.csv", float_format="%.9f")
