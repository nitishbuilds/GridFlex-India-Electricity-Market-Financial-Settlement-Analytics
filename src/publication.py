"""Render the release memo and independently illustrated dashboard views."""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import PercentFormatter
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from src.database import OUT

NAVY = "#15314A"
TEAL = "#00746D"
GOLD = "#B6522B"
MUTED = "#496377"
PALE = "#EBF4F3"
STATES = ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu", "Telangana"]


def memo():
    """Keep the two decisions separate, with specific controls and owners."""
    c = Canvas("reports/Executive_Memo.pdf", pagesize=(595, 842))
    c.setTitle("GridFlex India | Executive decision memo")

    def text(x, y, msg, size=11, color=NAVY, bold=False):
        """Draw one aligned line and reject overflow."""
        font = "Helvetica-Bold" if bold else "Helvetica"
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        if c.stringWidth(msg, font, size) > 554 - x:
            raise ValueError(msg)
        c.drawString(x, y, msg)

    def section(y, heading, copy):
        """Wrap a short recommendation beneath a readable section heading."""
        text(45, y, heading, 14, TEAL, True)
        lines = simpleSplit(copy, "Helvetica", 11.5, 493)
        if len(lines) > 5:
            raise ValueError(heading)
        for j, line in enumerate(lines):
            text(45, y - 22 - j * 16, line, 11.5)

    def page(num, title, sub, stats):
        """Show geography and date alongside each decision."""
        text(45, 794, "GRIDFLEX INDIA    /    COMMERCIAL FINANCE", 10, TEAL, True)
        text(436, 794, "19 DEC 2026", 10, MUTED, True)
        text(45, 735, title, 24, NAVY, True)
        text(45, 708, sub, 11, MUTED)
        c.setFillColor(HexColor(PALE))
        c.rect(45, 597, 505, 78, fill=1, stroke=0)
        for j, (number, label) in enumerate(stats):
            text(59 + j * 168, 640, number, 18, TEAL, True)
            text(59 + j * 168, 617, label, 9, NAVY)
        text(
            45,
            42,
            "DECISION MEMO    /    FINANCIAL ANALYTICS                                      "
            + str(num)
            + "   /   2",
            9,
            MUTED,
            True,
        )

    page(
        1,
        "Recheck the MP shortage before close",
        "Madhya Pradesh, Gujarat and Maharashtra    /    CERC and CEA",
        [
            ("2,339.60 MU", "MP gross DSM volume"),
            ("1.76%", "MP volume / supply"),
            ("27 MU", "May 2026 revised gap"),
        ],
    )
    section(
        550,
        "Separate market volume from financial exposure",
        "From January 2025 through March 2026, Madhya Pradesh recorded the lowest gross DSM volume of the three states. Relative to reported supply it ranked highest at 1.76%, compared with 1.71% in Gujarat and 1.15% in Maharashtra. The MP-Gujarat difference is small. Use it to prioritize a review, not to rank scheduling skill.",
    )
    section(
        418,
        "Require a second check on provisional reports",
        "For May 2026, CEA revised MP energy requirement from 9,601 to 9,670 MU and supply from 9,601 to 9,643 MU. The implied shortage moved from zero to 27 MU. Peak shortfall separately moved from zero to 27 MW. These measures have different units and cannot be added.",
    )
    section(
        286,
        "Assign ownership for the next reporting cycle",
        "The reporting lead should retain each CEA release, match by state and month, and send every change from zero to a positive shortage for review. Track the count of affected months and unresolved differences. November 2026 remains provisional.",
    )
    section(
        155,
        "Hold MP financial conclusions",
        "WRPC statements could not be retrieved. Finance should require a matched counterparty, original statement and applicable revisions before booking a Western Region amount. National average charges cannot establish the liability of a state.",
    )
    text(
        45,
        70,
        "Evidence   /   CERC monthly market reports, CEA executive summary May 2026 pp. 37-40.",
        9,
        MUTED,
    )
    c.showPage()
    page(
        2,
        "Reopen nine reversed balances",
        "Separate SRPC audit    /    Five southern buyers    /    30 March to 6 December 2026",
        [
            ("1,462.99 Cr", "Latest net payable"),
            ("32.93 Cr", "Net reduction"),
            ("166.49 Cr", "Absolute changes"),
        ],
    )
    section(
        550,
        "Route sign reversals to the controller",
        "31 of 180 buyer-weeks changed. Karnataka moved from INR 19.42 crore payable to INR 4.40 crore receivable for the week starting 18 May. Telangana moved in the opposite direction that week. Reconcile each revised key before offsetting state totals. These statements do not demonstrate cash payment.",
    )
    section(
        418,
        "Investigate the largest daily debit",
        "Tamil Nadu recorded INR 23.95 crore on 5 September, against an exploratory upper fence of INR 6.00 crore. Dispatch should inspect block schedules, rates and metering for that date. Daily netting can mask offsetting interval deviations. Across the final week, block WAPE was 4.00% versus 1.75% at daily grain.",
    )
    section(
        286,
        "Stress-test the exposure, then obtain interval evidence",
        "The largest 51 debit days per buyer account for 56.39% of debit value. If one quarter of that base were addressable and the affected debit fell 10%, the mechanical movement would be INR 37.00 crore. This hypothetical assumes unchanged credits and adjustments. It is neither a forecast nor a savings claim.",
    )
    section(
        155,
        "Preserve a version log",
        "Finance should record each replacement with its posting date and compare it with the preceding applicable balance. Four keys changed twice. All 180 original roll-ups reconcile within component rounding. The maximum absolute difference was INR 1.24.",
    )
    text(
        45,
        70,
        "Evidence   /   SRPC Commercials, weekly accounts and June and December revision releases.",
        9,
        MUTED,
    )
    c.showPage()
    c.save()


def build():
    """Create five analytical plates from exported values with no dependency on Desktop."""
    for name in ["reports", "assets"]:
        Path(name).mkdir(exist_ok=True)
    memo()
    a, d, b, w, v = [
        pd.read_csv(OUT / (name + ".csv"))
        for name in ["audit", "dispatch", "comparison", "western", "benchmark"]
    ]
    h = pd.read_csv("data/processed/hourly.csv")
    mp = w[w.state == "Madhya Pradesh"]
    plt.rcParams.update(
        {
            "font.size": 10,
            "text.color": NAVY,
            "axes.labelcolor": MUTED,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.edgecolor": "#C3D1D8",
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.titlepad": 16,
            "axes.titlecolor": NAVY,
        }
    )

    def plate(i, title, scope, metrics):
        """Position two independent charts below the headline metrics."""
        fig = plt.figure(figsize=(14, 8), facecolor="#F5F8FA")
        fig.text(
            0.05,
            0.934,
            "GRIDFLEX INDIA     /     ANALYTICAL FINDINGS                                       "
            + scope,
            weight="bold",
            fontsize=10,
            color=TEAL,
        )
        fig.text(0.05, 0.855, title, weight="bold", fontsize=23)
        for j, (label, num) in enumerate(metrics):
            fig.text(0.05 + j * 0.235, 0.78, label, color=MUTED, fontsize=11)
            fig.text(
                0.05 + j * 0.235, 0.722, num, color=TEAL, fontsize=20, weight="bold"
            )
        axes = [
            fig.add_axes([x, 0.297, 0.375, 0.305], facecolor="#F5F8FA")
            for x in [0.098, 0.584]
        ]
        for ax in axes:
            ax.grid(axis="y", color="#DFE7EA")
            ax.set_axisbelow(True)
            ax.tick_params(length=0, pad=7)
        fig.text(
            0.05,
            0.041,
            "REPORT MOCKUP   /   Independent rendering from PostgreSQL extracts     •     19 Dec 2026",
            fontsize=9,
            color=MUTED,
        )
        fig.text(0.895, 0.041, f"0{i}   /   05", weight="bold", color=TEAL)
        return fig, *axes

    def finish(i, caption, note):
        """Keep actionable interpretation and caveat visible in every preview."""
        fig.text(0.05, 0.155, caption, fontsize=13, weight="bold")
        fig.text(0.05, 0.105, note, fontsize=11, color=MUTED)
        pdf.savefig(fig)
        fig.savefig(f"assets/page{i}.png", dpi=128)
        plt.close(fig)

    labels = ["AP", "KA", "KL", "TN", "TG"]
    with PdfPages("reports/Analytical_Findings.pdf") as pdf:
        # Compare scale-adjusted western volume with the independent southern audit.
        fig, l, r = plate(
            1,
            "Electricity deviations and settlement exposure",
            "01    EXECUTIVE OVERVIEW",
            [
                ("MP  /  gross DSM", "2,339.60 MU"),
                ("MP  /  net export", "1,072.64 MU"),
                ("South  /  daily WAPE", "2.00%"),
                ("South  /  latest payable", "INR 1,462.99 Cr"),
            ],
        )
        l.set_title("West   /   DSM volume as a share of supply")
        l.bar(
            ["Gujarat", "MP", "Maharashtra"],
            v.intensity * 100,
            color=[NAVY, TEAL, NAVY],
            width=0.52,
        )
        l.yaxis.set_major_formatter(PercentFormatter(100))
        r.set_title("South   /   weekly original net, INR crore")
        series = a.groupby("week").original.sum() / 1e7
        r.plot(range(36), series, color=TEAL, lw=2.5)
        r.axhline(0, lw=0.7, color=NAVY)
        r.set_xticks(
            [0, 9, 18, 27, 35], [series.index[j][5:] for j in [0, 9, 18, 27, 35]]
        )
        finish(
            1,
            "MP had the lowest gross DSM volume but the highest volume relative to supply.",
            "West: CERC and CEA, Jan 2025–Mar 2026. South: SRPC, weeks starting 30 Mar–30 Nov 2026. No western rupee estimate.",
        )
        fig, l, r = plate(
            2,
            "Daily netting conceals interval errors",
            "02    SRPC OPERATIONS",
            [
                ("Scheduled", "153,539 MU"),
                ("Actual", "153,301 MU"),
                ("Final week  /  daily", "1.75%"),
                ("Final week  /  blocks", "4.00%"),
            ],
        )
        l.set_title("Daily WAPE   /   36 weeks")
        l.bar(labels, b.wape * 100, color=TEAL, width=0.58)
        l.yaxis.set_major_formatter(PercentFormatter(100))
        r.set_title("Block WAPE by hour   /   30 Nov–6 Dec")
        hours = h.groupby("hour").sum(numeric_only=True)
        r.plot(
            hours.index,
            hours.absolute_mwh / hours.schedule_mwh * 100,
            color=TEAL,
            lw=2.6,
        )
        r.set_ylim(bottom=0)
        r.set_xticks([0, 6, 12, 18, 23], ["00 IST", "06", "12", "18", "23"])
        r.yaxis.set_major_formatter(PercentFormatter(100))
        finish(
            2,
            "Karnataka had the largest daily error ratio. Kerala exceeded schedule on 94% of days.",
            "AP Andhra Pradesh   /   KA Karnataka   /   KL Kerala   /   TN Tamil Nadu   /   TG Telangana. Block evidence covers one week.",
        )
        fig, l, r = plate(
            3,
            "The highest debit days warrant review",
            "03    SRPC FINANCE",
            [
                ("Debit", "2,624.39 Cr"),
                ("Credit", "1,170.91 Cr"),
                ("Post-facto", "+42.43 Cr"),
                ("Top 51 per buyer", "56.39%"),
            ],
        )
        l.set_title("Gross legs   /   original INR crore")
        x = np.arange(5)
        l.bar(x - 0.17, b.payable / 1e7, 0.34, label="Debit", color=NAVY)
        l.bar(x + 0.17, b.receivable / 1e7, 0.34, label="Credit", color=TEAL)
        l.set_xticks(x, labels)
        l.legend(frameon=False)
        r.set_title("Cumulative debit by day rank   /   %")
        for state, label in zip(STATES, labels):
            g = d[d.state == state].sort_values("cost_rank")
            r.plot(g.cost_rank, g.cumulative_share * 100, label=label, lw=2)
        r.axvline(51, color=NAVY, ls=":")
        r.legend(ncol=3, frameon=False, loc="lower right")
        finish(
            3,
            "Tamil Nadu’s 5 September debit reached INR 23.95 crore. The review threshold was INR 6.00 crore.",
            "The threshold uses the upper quartile plus 1.5 times the interquartile range. Inspect interval prices and schedules before attribution.",
        )
        fig, l, r = plate(
            4,
            "Offsetting changes hide nine sign reversals",
            "04    SRPC REVISIONS",
            [
                ("Changes", "35 entries"),
                ("Affected keys", "31 of 180"),
                ("Absolute impact", "166.49 Cr"),
                ("Net change", "−32.93 Cr"),
            ],
        )
        totals = a.groupby("state").change_inr.sum() / 1e7
        l.set_title("Latest less original   /   INR crore")
        l.bar(labels, totals, color=[GOLD if n > 0 else TEAL for n in totals])
        l.axhline(0, color=NAVY, lw=0.75)
        r.set_title("Hypothetical debit movement   /   INR crore")
        r.bar(
            ["5% cut", "10% cut", "15% cut"],
            d.query("cost_rank<=51").payable.sum()
            * 0.25
            * np.array([0.05, 0.1, 0.15])
            / 1e7,
            color=NAVY,
            width=0.5,
        )
        finish(
            4,
            "Karnataka’s net fell INR 94.66 crore while Telangana’s rose INR 66.73 crore.",
            "Sensitivity applies only to 25% of the largest 51 daily debits per buyer. Other charges stay fixed. These are hypothetical amounts.",
        )
        fig, l, r = plate(
            5,
            "May’s reported MP shortage changed after review",
            "05    CEA HISTORICAL MONITOR",
            [
                ("May  /  provisional", "0 MU"),
                ("May  /  revised", "27 MU"),
                ("Nov  /  peak", "20,314 MW"),
                ("November status", "Provisional"),
            ],
        )
        l.set_title("MP monthly requirement   /   MU")
        r.set_title("MP published shortage   /   MU")
        for ax in (l, r):
            ax.set_xticks([0, 5, 11, 16, 22], ["Jan 25", "Jun", "Dec", "May 26", "Nov"])
        l.plot(range(23), mp.required_mu, color=TEAL, lw=2.5)
        l.scatter([22], [mp.required_mu.iloc[-1]], color=GOLD, zorder=5)
        r.bar(
            range(23),
            mp.shortage_mu,
            color=[GOLD if j == 16 else TEAL for j in range(23)],
        )
        finish(
            5,
            "Demand and supply rose by different amounts in the May revision. The shortage increased by 27 MU.",
            "CEA monthly supply reports, Jan 2025–Nov 2026. The May peak gap of 27 MW is a separate measure. No current readings are shown.",
        )


if __name__ == "__main__":
    build()
