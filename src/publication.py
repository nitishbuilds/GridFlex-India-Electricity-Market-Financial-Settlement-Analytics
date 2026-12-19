"""Editorial figures and memo driven by the same validated facts as the native report."""

import textwrap
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from matplotlib import font_manager
import numpy as np
import pandas as pd
from src.metrics import span as span_days, Study, CRORE, TOLERANCE, CUTS, ADDRESSABLE

BG = "#FCFBF7"
INK = "#1B2126"
GREY = "#4D5860"
BLUE = "#1556A4"
ORANGE = "#BA451C"
RULE = "#D6D8D6"
FAINT = "#E6E6E2"
FONTS = {f.name for f in font_manager.fontManager.ttflist}
SANS = "Noto Sans" if "Noto Sans" in FONTS else "DejaVu Sans"
SERIF = "Noto Serif" if "Noto Serif" in FONTS else "DejaVu Serif"
plt.rcParams.update(
    {"pdf.fonttype": 42, "font.family": SANS, "axes.unicode_minus": True}
)


def cr(n, signed=False):
    """Use crore only for presentation. Show a true minus sign."""
    return format(n / CRORE, "+,.2f" if signed else ",.2f").replace("-", "−")


def short(date):
    """Use a compact week label for dated exhibits."""
    return pd.Timestamp(date).strftime("%d %b").lstrip("0")


def direction(value):
    """Read signs from the buyer's perspective."""
    return "payable" if value > 0 else "receivable" if value < 0 else "flat"


class Page:
    """Draw at a fixed editorial grid with vector text and bounds-aware labels."""

    def __init__(self, section, period, title, summary, height=1344):
        self.height = height
        self.fig = plt.figure(figsize=(1830 / 144, height / 144), dpi=144, facecolor=BG)
        self.ax = self.fig.add_axes((0, 0, 1, 1), xlim=(0, 1830), ylim=(height, 0))
        self.ax.set_axis_off()
        self.label(76, 60, "GRIDFLEX INDIA", 29, bold=True)
        self.label(344, 60, section, 29, GREY, limit=655)
        self.label(1754, 60, period, 28, align="right", bold=True, limit=746)
        self.line(76, 103, 1754, 103, INK, 3)
        self.label(74, 175, title, 73, bold=True, serif=True, limit=1678)
        self.label(76, 266, summary, 31, limit=1678)

    def label(
        self,
        x,
        y,
        text,
        size=29,
        color=INK,
        align="left",
        bold=False,
        serif=False,
        limit=None,
    ):
        """Estimate final glyph width with the actual rendering font before export."""
        txt = self.ax.text(
            x,
            y,
            str(text),
            fontsize=size / 2,
            fontfamily=[SERIF if serif else SANS, "DejaVu Sans"],
            fontweight="bold" if bold else "normal",
            ha=align,
            va="center",
            color=color,
            zorder=6,
        )
        if limit:
            width = txt.get_window_extent(self.fig.canvas.get_renderer()).width
            if width > limit:
                txt.set_fontsize(size / 2 * limit / width)
        return txt

    def line(self, x, y, u, v, color=RULE, width=1.6):
        """Draw a rule with uniform stroke widths across PNG and PDF."""
        self.ax.plot([x, u], [y, v], color=color, lw=width / 2, solid_capstyle="butt")

    def bar(self, x, y, width, height, color):
        """Keep rectangular widths proportional to the represented value."""
        self.ax.add_patch(Rectangle((x, y), width, height, fc=color, ec="none"))

    def dot(self, x, y, c, open_dot=False, r=7):
        """Differentiate prior and observed values using shape as well as color."""
        self.ax.scatter(
            x,
            y,
            s=r * r,
            linewidths=1.8,
            facecolors=BG if open_dot else c,
            edgecolors=c,
            zorder=5,
        )

    def foot(self, action, evidence):
        """Pair one implication with the period and source boundary."""
        self.label(76, 1215, action, 31, bold=True, limit=1678)
        self.label(76, 1285, "Source   " + evidence, 25, GREY, limit=1250)
        self.label(
            1754, 1285, "Independent Analytical Exhibit", 21, GREY, "right", True
        )

    def save(self, pdf, index=None):
        """Export the same geometry to a vector page and an independent high-resolution preview."""
        self.fig.canvas.draw()
        for item in self.ax.texts:
            extent = item.get_window_extent()
            if (
                extent.x0 < 18
                or extent.x1 > 1812
                or extent.y0 < 5
                or extent.y1 > self.height
            ):
                raise ValueError(f"Outside page: {item.get_text()}")
        if index:
            self.fig.savefig(f"assets/page{index}.png", dpi=216)
        pdf.savefig(self.fig)
        plt.close(self.fig)


def overview(s):
    """Separate changes that increase obligations from changes that reduce them."""
    a = s.audit
    up = a.change_inr.clip(lower=0).sum()
    down = a.change_inr.clip(upper=0).sum()
    action = "fell" if s.change < 0 else "rose"
    p = Page(
        "Settlement exposure",
        "Southern Region   /   " + s.south,
        f"Net obligations {action} by ₹{cr(abs(s.change))} crore",
        f"Across {len(s.changed)} revised balances, increases and reductions totalled ₹{cr(s.absolute)} crore in absolute terms.",
    )
    p.label(76, 370, "Revision bridge", 35, bold=True)
    p.label(1754, 370, "₹ crore    /    buyer perspective", 27, GREY, "right")
    p.line(76, 412, 1754, 412, INK, 2)
    # Floating steps show a close-to-close change without truncating total bars.
    p.label(76, 491, "Original net payable", 28, GREY)
    p.label(76, 574, cr(s.original), 62, bold=True)
    p.label(1754, 491, "Latest net payable", 28, GREY, "right")
    p.label(1754, 574, cr(s.latest), 62, INK, "right", True)
    width = 760 / max(up, abs(down))
    left = 578
    peak = left + up * width
    stop = peak + down * width
    p.bar(left, 485, peak - left, 55, ORANGE)
    p.bar(peak, 601, stop - peak, 55, BLUE)
    p.line(peak, 540, peak, 601, GREY, 2)
    p.line(left, 454, left, 692, GREY)
    p.label(
        (peak + left) / 2,
        512,
        f"Increases  {cr(up,True)}",
        26,
        "white",
        "center",
        True,
        limit=peak - left - 20,
    )
    p.label(
        (peak + stop) / 2,
        628,
        f"Reductions  {cr(down,True)}",
        26,
        "white",
        "center",
        True,
    )
    p.label(76, 745, "Buyer", 28, bold=True)
    for x, label in zip(
        [800, 1110, 1440, 1754], ["Original", "Net change", "Latest", "Reversals"]
    ):
        p.label(x, 745, label, 28, align="right", bold=True)
    p.line(76, 783, 1754, 783, INK, 2)
    by = (
        a.groupby("state")[["original", "latest", "change_inr"]]
        .sum()
        .sort_values("latest", ascending=False)
    )
    for j, (state, r) in enumerate(by.iterrows()):
        y = 819 + j * 69
        p.label(76, y, state, 29, bold=j == 0)
        p.label(800, y, cr(r.original), 29, align="right")
        p.label(
            1110,
            y,
            cr(r.change_inr, True),
            29,
            ORANGE if r.change_inr > 0 else BLUE,
            "right",
            True,
        )
        p.label(1440, y, cr(r.latest), 29, align="right", bold=True)
        p.label(1754, y, (s.flips.state == state).sum(), 29, align="right")
        p.line(76, y + 34, 1754, y + 34)
    p.foot(
        f"Review the {len(s.flips)} balance reversals before offsetting changes across buyers.",
        f"SRPC weekly accounts through {s.asof}. Amounts show obligations. Cash settlement was not observed.",
    )
    return p


def scheduling(s):
    """Compare exactly matched daily and interval denominator populations."""
    daily = (
        s.aligned.groupby("state").absolute_mwh.sum()
        / s.aligned.groupby("state").schedule_mwh.sum()
    )
    blocks = (
        s.hours.groupby("state").absolute_mwh.sum()
        / s.hours.groupby("state").schedule_mwh.sum()
    ).sort_values(ascending=False)
    p = Page(
        "Scheduling accuracy",
        "Southern Region   /   " + s.block_period,
        f"Daily netting hides {1-s.daily/s.interval:.0%} of interval error",
        f"Absolute error equalled {s.interval:.2%} of scheduled energy across {s.hours.blocks.sum():,} intervals. Netting within each day reduced it to {s.daily:.2%}.",
    )
    p.label(76, 369, "Buyer", 29, bold=True)
    p.label(470, 369, "Absolute error / scheduled MWh", 28, GREY)
    p.label(1534, 369, "Daily", 28, GREY, "right", True)
    p.label(1754, 369, "15 min", 28, INK, "right", True)
    p.line(76, 409, 1754, 409, INK, 2)
    x = lambda v: 465 + 900 * v / (np.ceil(blocks.max() * 100) / 100)
    for i in range(int(np.ceil(blocks.max() * 100)) + 1):
        u = x(i / 100)
        p.line(u, 410, u, 831, FAINT)
        p.label(u, 866, f"{i}%", 24, GREY, "center")
    for j, (state, rate) in enumerate(blocks.items()):
        y = 454 + 84 * j
        p.label(76, y, state, 30, bold=j == 0)
        p.line(x(daily[state]), y, x(rate), y, GREY, 5)
        p.dot(x(daily[state]), y, GREY, True, 9)
        p.dot(x(rate), y, INK, False, 9)
        p.label(1534, y, f"{daily[state]:.2%}", 30, GREY, "right")
        p.label(1754, y, f"{rate:.2%}", 30, INK, "right", True)
        p.line(76, y + 42, 1754, y + 42)
    # Show a separate 24-hour profile for the one available interval sample.
    hourly = (
        s.hours.groupby("hour").absolute_mwh.sum()
        / s.hours.groupby("hour").schedule_mwh.sum()
    )
    p.label(76, 960, "Hourly error", 32, bold=True)
    p.label(76, 1010, "IST  /  same week", 25, GREY)
    p.label(76, 1074, f"Peak  {hourly.max():.2%}", 30, bold=True)
    for h, v in hourly.items():
        size = 158 * v / hourly.max()
        p.bar(
            454 + h * 54,
            1092 - size,
            40,
            size,
            INK if h == hourly.idxmax() else "#89969D",
        )
        if h % 3 == 0 or h == 23:
            p.label(474 + h * 54, 1128, f"{h:02d}", 23, GREY, "center")
    p.line(454, 1093, 1736, 1093, GREY)
    p.foot(
        f"Check the {hourly.idxmax():02d}:00 hour first. One observed week cannot establish a recurring pattern.",
        "SRPC 15-minute archive and daily statements. Opposite errors can cancel within a day.",
    )
    return p


def control(s):
    """Show signed residuals individually, including any outside the contractual rounding bound."""
    a = s.audit
    p = Page(
        "Financial reconciliation",
        "Southern Region   /   " + s.south,
        f"{s.passed} of {len(a)} weekly balances reconcile",
        f"The largest absolute difference was ₹{s.max_error:.2f}. Each buyer-week has a rounding allowance of ₹{TOLERANCE:.3f}.",
    )
    for x, head, value, c in [
        (76, "Debit", s.debit, ORANGE),
        (522, "Less credit", s.credit, BLUE),
        (966, "Adjustment", s.adjustment, INK),
        (1405, "Calculated net", a.daily_inr.sum(), INK),
    ]:
        p.label(x, 383, head + "   /   ₹ Cr", 27, GREY)
        p.label(x, 451, cr(value, head == "Adjustment"), 49, c, bold=True)
    p.line(76, 510, 1754, 510, INK, 2)
    p.label(76, 585, "Daily sum less published original", 35, bold=True)
    p.label(1754, 585, "One mark per buyer-week   /   ₹", 26, GREY, "right")
    scale = max(TOLERANCE, s.max_error)
    x = lambda v: 1030 + 578 * v / scale
    for tick in [-TOLERANCE, -1, 0, 1, TOLERANCE]:
        u = x(tick)
        p.line(u, 686, u, 1104, GREY if tick == 0 else RULE, 2)
        p.label(
            u,
            650,
            f"{tick:+g}".replace("-", "−") if tick else "0",
            25,
            GREY,
            "center",
            abs(tick) == TOLERANCE,
        )
    p.label(1754, 650, "Pass", 25, GREY, "right", True)
    for j, (name, g) in enumerate(a.groupby("state")):
        y = 731 + j * 82
        p.label(76, y, name, 28)
        for n, v in enumerate(g.difference):
            p.dot(
                x(v),
                y + (n % 5 - 2) * 8,
                GREY if abs(v) <= TOLERANCE else ORANGE,
                False,
                4,
            )
        p.label(
            1754,
            y,
            f"{g.difference.abs().le(TOLERANCE).sum()}/{len(g)}",
            28,
            INK,
            "right",
            True,
        )
        p.line(76, y + 41, 1754, y + 41)
    p.foot(
        f"The signed total difference was ₹{a.difference.sum():.2f}. Test each balance separately to catch offsets.",
        "SRPC original components and published weekly totals. Horizontal position shows residual, vertical spacing separates marks.",
    )
    return p


def reversals(s):
    """Use the reference's open origin and directional endpoint with one common zero scale."""
    data = s.flips
    words = "Zero One Two Three Four Five Six Seven Eight Nine Ten".split()
    count = len(data)

    def spell(n):
        """Spell small counts in editorial sentences."""
        return words[n] if n < len(words) else str(n)

    noun = spell(count)
    p = Page(
        "Electricity settlement audit",
        "Southern Region   /   " + s.south,
        f"{noun} weekly balances changed direction",
        f"Of {len(s.audit)} balances, {len(s.changed)} were revised. {spell(s.to_credit.sum())} switched from payable to receivable. {spell(s.to_debit.sum())} switched the other way.",
    )
    lo = np.floor(data[["original", "latest"]].min().min() / CRORE)
    hi = np.ceil(data[["original", "latest"]].max().max() / CRORE)
    x = lambda v: 615 + (v - lo) * 730 / (hi - lo)
    zero = x(0)
    for pos, t, align, c in [
        (76, "State", "left", INK),
        (366, "Week of", "left", INK),
        (zero - 22, "Receivable", "right", BLUE),
        (zero + 22, "Payable", "left", ORANGE),
        (1540, "Original", "right", INK),
        (1754, "Revised", "right", INK),
    ]:
        p.label(pos, 363, t, 28, c, align, True)
    for tick in range(int(np.ceil(lo / 5)) * 5, int(hi) + 1, 5):
        p.line(
            x(tick),
            398,
            x(tick),
            1095,
            FAINT if tick else "#788187",
            1.3 if tick else 2,
        )
        p.label(x(tick), 1126, str(tick).replace("-", "−"), 25, GREY, "center")
    step = 697 / count
    for j, row in enumerate(data.itertuples()):
        y = 398 + step * (j + 0.5)
        c = BLUE if row.latest < 0 else ORANGE
        p.line(
            76,
            y - step / 2,
            1754,
            y - step / 2,
            "#87908C" if j == s.to_credit.sum() else RULE,
        )
        p.label(76, y, row.state, 30, bold=j == 0, limit=280)
        p.label(366, y, short(row.week), 30, GREY)
        origin = x(row.original / CRORE)
        revised = x(row.latest / CRORE)
        p.line(origin, y, revised, y, c, 5)
        p.dot(origin, y, c, True, 7.5)
        sign = np.sign(row.latest)
        p.ax.fill(
            [revised, revised - 19 * sign, revised - 19 * sign],
            [y, y - 11, y + 11],
            color=c,
            zorder=4,
        )
        p.label(1540, y, cr(row.original, True), 32, INK, "right")
        p.label(1754, y, cr(row.latest, True), 32, c, "right", True)
    for y in (398, 1095):
        p.line(76, y, 1754, y, INK, 2)
    p.label(76, 1134, "Amounts in ₹ crore", 27, bold=True)
    p.label(1754, 1134, "− receivable      + payable", 25, GREY, "right")
    r = s.largest
    p.foot(
        f"{r.state}, week of {short(r.week)}. A ₹{cr(abs(r.original))} crore {direction(r.original)} became a ₹{cr(abs(r.latest))} crore {direction(r.latest)}.",
        f"SRPC weekly electricity deviation accounts, original and latest balances observed by {s.asof}.",
    )
    return p


def market(s):
    """Compare volume intensity on the CERC intersection only."""
    lead = s.market.iloc[0]
    p = Page(
        "Electricity market and grid",
        "Western Region   /   " + s.matched,
        f"{lead.state} leads on DSM intensity",
        f"Gross deviation volume equalled {lead.intensity:.2%} of reported supply. The margin over {s.market.iloc[1].state} was {(lead.intensity-s.market.iloc[1].intensity)*100:.2f} percentage points.",
    )
    p.label(76, 373, "State", 28, bold=True)
    p.label(457, 373, "DSM volume / supply", 28, bold=True)
    for x, t in [(1250, "Gross MU"), (1500, "Supply MU"), (1754, "Net export MU")]:
        p.label(x, 373, t, 27, INK, "right", True)
    p.line(76, 418, 1754, 418, INK, 2)
    for i, r in enumerate(s.market.itertuples()):
        y = 485 + 124 * i
        p.label(76, y, r.state, 31, bold=i == 0, limit=358)
        length = 485 * r.intensity / lead.intensity
        p.bar(457, y - 19, length, 38, INK if i == 0 else "#8C989D")
        p.label(477 + length, y, f"{r.intensity:.2%}", 28, bold=True)
        for x, v in [
            (1250, f"{r.gross_mu:,.2f}"),
            (1500, f"{r.supplied_mu:,.0f}"),
            (1754, f"{-r.net_import_mu:,.2f}"),
        ]:
            p.label(x, y, v, 28, align="right")
        p.line(76, y + 62, 1754, y + 62)
    p.label(76, 881, "A separate supply check", 35, bold=True)
    mp = s.mp_case
    month = pd.Timestamp(mp.month).strftime("%B %Y")
    p.label(76, 948, "Madhya Pradesh   /   " + month, 30, GREY)
    p.label(
        76,
        1020,
        f"{mp.shortage_mu-mp.revision_mu:,.0f} MU   →   {mp.shortage_mu:,.0f} MU",
        53,
        bold=True,
    )
    p.label(76, 1094, "Provisional to revised shortage", 27, GREY)
    p.line(828, 865, 828, 1120)
    p.label(904, 895, "National grid charges", 32, bold=True)
    p.label(904, 953, span_days(s.grid.day), 27, GREY)
    p.label(904, 1020, f"₹{s.grid.mean_rate.mean():.2f} / kWh", 47, bold=True)
    p.label(
        904, 1094, f"Unweighted mean of {len(s.grid):,} published daily rates", 27, GREY
    )
    p.foot(
        "Use the volume ratio to prioritize review. National rates cannot establish a state liability.",
        f"CERC monthly market workbooks and CEA supply reports. Supply series covers {s.west}.",
    )
    return p


def memo(s):
    """Create a two-page decision note with release-specific exceptions and next actions."""

    def section(page, y, title, copy):
        """Keep each evidence paragraph and its recommendation together."""
        page.line(76, y - 49, 1754, y - 49)
        page.label(76, y + 4, title, 37, bold=True, serif=True)
        lines = textwrap.wrap(copy, 98, break_long_words=False)
        if len(lines) > 5:
            raise ValueError(title)
        for i, line in enumerate(lines):
            page.label(76, y + 83 + 48 * i, line, 32, GREY, limit=1660)

    def close(page, index, source):
        """Identify the source and decision scope on every printed page."""
        page.line(76, 2120, 1754, 2120, INK, 2)
        page.label(76, 2183, source, 26, GREY, limit=1440)
        page.label(1754, 2183, f"{index}   /   2", 28, INK, "right", True)

    with PdfPages("reports/Executive_Memo.pdf") as pdf:
        a = s.audit
        r = s.largest
        p = Page(
            "Decision memo   /   Finance",
            s.south,
            "Review every change of direction",
            f"Southern Region   /   {s.states} buyers   /   {s.weeks} settlement weeks   /   Observed by {s.asof}",
            2270,
        )
        for x, label, value in [
            (76, "Latest net  ·  ₹ crore", cr(s.latest)),
            (666, "Net revision  ·  ₹ crore", cr(s.change, True)),
            (1250, "Absolute change  ·  ₹ crore", cr(s.absolute)),
        ]:
            p.label(x, 387, label, 29, GREY)
            p.label(x, 480, value, 68, bold=True)
        section(
            p,
            642,
            "Require controller review before offsetting state balances",
            f"Of {len(a)} buyer-weeks, {len(s.changed)} changed after publication. {s.to_credit.sum()} moved to receivable and {s.to_debit.sum()} to payable. The original net obligation was ₹{cr(s.original)} crore. Review each changed key before using the pooled total. These statements establish obligations only.",
        )
        section(
            p,
            1014,
            f"Start with {r.state} for the week of {short(r.week)}",
            f"The largest reversal moved from ₹{cr(abs(r.original))} crore {direction(r.original)} to ₹{cr(abs(r.latest))} crore {direction(r.latest)}. Trace both signs to the dated statements. {(a.revisions>1).sum()} balances changed more than once. Keep the previous value for buyers omitted from a partial revision.",
        )
        section(
            p,
            1386,
            "Reconcile the original first",
            f"{s.passed} of {len(a)} original balances agree within ₹{TOLERANCE:.3f} per buyer-week. The maximum difference was ₹{s.max_error:.2f}. Keep this control separate from the revision adjustment. The median gap between first and last posting on revised keys was {s.changed.lag_days.median():g} days. Posting dates do not establish legal finality.",
        )
        section(
            p,
            1758,
            "Test sensitivity without booking savings",
            f"The largest {s.tail} debit days per buyer accounted for {s.target/s.debit:.2%} of debit value. If {ADDRESSABLE:.0%} of that base were addressable and the affected debit fell {CUTS[1]:.0%}, the mechanical movement would be ₹{s.scenario():.2f} crore. This assumes unchanged credits and adjustments. Actual recoverability is unknown.",
        )
        close(
            p,
            1,
            "Source   Southern Regional Power Committee weekly accounts and subsequent partial revisions.",
        )
        p.save(pdf)
        event = (
            s.investigations.query("metric=='payable'")
            .sort_values("observed_inr")
            .iloc[-1]
        )
        mp = s.mp_case
        month = pd.Timestamp(mp.month).strftime("%B %Y")
        lead, second = s.market.iloc[0], s.market.iloc[1]
        p = Page(
            "Decision memo   /   Operations",
            s.asof,
            "Verify the interval evidence",
            f"Latest Southern Region obligation   /   ₹{cr(s.latest)} crore   ·   Review high-debit days and preserve both supply vintages.",
            2270,
        )
        p.label(76, 392, "Southern Region   /   " + s.south, 36, bold=True)
        section(
            p,
            524,
            f"Inspect {event.state} on {short(event.day)}",
            f"The largest daily debit reached ₹{cr(event.observed_inr)} crore. The upper review fence was ₹{cr(event.upper_fence_inr)} crore. Request the schedule, meter file and block prices. A flag establishes an unusual value. It cannot identify a pricing error or assign responsibility.",
        )
        section(
            p,
            876,
            "Keep the daily and interval measures together",
            f"Across {s.hours.blocks.sum():,} intervals in {s.block_period}, absolute errors represented {s.interval:.2%} of schedule. Netting within each day reduced the ratio to {s.daily:.2%}. Require a longer interval history before changing operating targets.",
        )
        p.label(76, 1219, "Western Region   /   " + s.matched, 36, bold=True)
        section(
            p,
            1340,
            "Compare volume on common dates",
            f"{lead.state} recorded {lead.intensity:.2%} gross DSM volume relative to supply, versus {second.intensity:.2%} in {second.state}. This ratio combines drawal and injection effects. It cannot rank scheduling skill. No Western Region accounts were available to verify the financial exposure.",
        )
        section(
            p,
            1718,
            f"Reopen the {month} supply comparison",
            f"In Madhya Pradesh the reported shortage changed from {mp.shortage_mu-mp.revision_mu:,.0f} to {mp.shortage_mu:,.0f} MU. Store provisional and revised figures separately. Flag every move from zero to positive shortage and review it before releasing a monthly report. The CEA supply series covers {s.west}.",
        )
        close(
            p,
            2,
            "Sources   SRPC weekly statements and interval archive, CERC market workbooks, CEA supply publications.",
        )
        p.save(pdf)


def build():
    """Regenerate dated management outputs, failing on missing signs or unrenderable labels."""
    import warnings

    for name in ["reports", "assets"]:
        Path(name).mkdir(exist_ok=True)
    s = Study()
    with warnings.catch_warnings():
        warnings.filterwarnings("error", message="Glyph .* missing from font.*")
        with PdfPages(
            "reports/Analytical_Findings.pdf",
            metadata={"Title": "GridFlex India | Analytical findings"},
        ) as pdf:
            for index, view in enumerate(
                [overview, scheduling, control, reversals, market], 1
            ):
                view(s).save(pdf, index)
        memo(s)


if __name__ == "__main__":
    build()
