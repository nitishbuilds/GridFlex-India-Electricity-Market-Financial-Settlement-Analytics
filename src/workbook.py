"""Build a formula-driven, offline Excel control book for the southern panel."""

from pathlib import Path
import xlsxwriter
import pandas as pd
from src.database import OUT


def build():
    """Construct linked financial statements with Python-calculated opening caches."""
    a = pd.read_csv(OUT / "audit.csv")
    b = pd.read_csv(OUT / "comparison.csv")
    d = pd.read_csv(OUT / "dispatch.csv")
    top = d[d.cost_rank <= 51].payable.sum()
    path = Path("excel/GridFlex_Financial_Analysis.xlsx")
    path.parent.mkdir(exist_ok=True)
    with xlsxwriter.Workbook(path) as book:
        navy = "#102F49"
        teal = "#006D70"

        def style(**kwargs):
            """Use one consistent typeface and vertical alignment."""
            return book.add_format(
                dict(font_name="Calibri", font_size=11, valign="vcenter", **kwargs)
            )

        title = style(bold=True, bg_color=navy, font_color="white")
        sub = style(bg_color="#E7F4F2", font_color=teal)
        header = style(bold=True, bg_color=teal, font_color="white")
        fmt = "#,##0.00;[Red](#,##0.00);0.00"
        amount = style(num_format=fmt)
        pct = style(num_format="0.00%")
        editable = style(
            num_format="0%", font_color="#154EB2", bg_color="#FFF0CB", bold=True
        )

        def sheet(name, subtitle, cols, widths):
            """Place units and interpretation above each filterable range."""
            s = book.add_worksheet(name)
            s.hide_gridlines(2)
            s.freeze_panes(4, 1)
            s.set_tab_color(teal)
            s.set_default_row(21)
            s.set_row(0, 31)
            s.merge_range(
                0,
                0,
                0,
                len(cols) - 1,
                "GRIDFLEX INDIA     /     " + name.upper(),
                title,
            )
            s.merge_range(1, 0, 1, len(cols) - 1, subtitle, sub)
            s.write_row(3, 0, cols, header)
            for j, width in enumerate(widths):
                s.set_column(j, j, width)
            s.set_landscape()
            s.fit_to_pages(1, 0)
            s.repeat_rows(0, 3)
            return s

        s = sheet(
            "Executive Summary",
            "SRPC    /    30 Mar – 6 Dec 2026    •    Positive net is payable. All amounts in INR crore.",
            ["Account", "INR crore", "Interpretation"],
            [31, 22, 62],
        )
        t = sheet(
            "Settlement Reconciliation",
            "Original daily components in INR    /    Compare daily net with the published weekly amount before restatements.",
            [
                "State",
                "Monday",
                "Debit",
                "Credit",
                "Post-facto",
                "Daily net",
                "Original",
                "Variance",
                "Latest",
                "Change",
                "Revisions",
                "Lag days",
                "Control",
            ],
            [21, 15] + [19] * 8 + [13] * 3,
        )
        for j, x in enumerate(a.itertuples(), 4):
            n = j + 1
            t.write(j, 0, x.state)
            t.write(j, 1, x.week)
            for col, value in [
                (2, x.payable),
                (3, x.receivable),
                (4, x.adjustment),
                (6, x.original),
                (8, x.latest),
                (10, x.revisions),
                (11, x.lag_days),
            ]:
                t.write(j, col, value, amount)
            # Separate rounding from restatement for every entity-week.
            for col, formula, value in [
                (5, f"C{n}-D{n}+E{n}", x.daily_inr),
                (7, f"F{n}-G{n}", x.difference),
                (9, f"I{n}-G{n}", x.change_inr),
            ]:
                t.write_formula(j, col, "=" + formula, amount, value)
            t.write_formula(
                j,
                12,
                f'=IF(ABS(H{n})<=1.605,"OK","HOLD")',
                None,
                "OK" if abs(x.difference) <= 1.605 else "HOLD",
            )
        t.autofilter("A4:M184")
        t.conditional_format("J5:J184", dict(type="data_bar", bar_color="#58B5B0"))
        t.conditional_format(
            "M5:M184",
            dict(
                type="text",
                criteria="containing",
                value="HOLD",
                format=style(bg_color="#FFCDC6"),
            ),
        )

        def leg(col):
            """Return a fixed study range with absolute references for copying."""
            return f"'Settlement Reconciliation'!${col}$5:${col}$184"

        rows = [
            ("Gross payable", "C", a.payable.sum(), "Original overdrawal debits"),
            ("Gross receivable", "D", a.receivable.sum(), "Deduct underdrawal credits"),
            ("Net adjustment", "E", a.adjustment.sum(), "Post-facto, debit positive"),
            (
                "Original weekly net",
                "G",
                a.original.sum(),
                "Published totals before revisions",
            ),
            (
                "Revision impact",
                "J",
                a.change_inr.sum(),
                "Latest less original, counted once",
            ),
            (
                "Latest observed net",
                "I",
                a.latest.sum(),
                "Statement exposure, cash settlement unverified",
            ),
        ]
        for j, (name, col, value, note) in enumerate(rows, 4):
            s.write(j, 0, name)
            s.write_formula(j, 1, f"=SUM({leg(col)})/10000000", amount, value / 1e7)
            s.write(j, 2, note)
        c = sheet(
            "State Comparison",
            "SRPC    /    INR crore for signed weekly balances. WAPE uses original daily MWh.",
            ["State", "Original", "Latest", "Change", "WAPE", "Gross INR/MWh"],
            [24, 18, 18, 18, 16, 21],
        )
        r = sheet(
            "Revision Analysis",
            "Only observed publications count. Lag is measured from the original file posting.",
            ["State", "Changed weeks", "Share", "Mean lag days", "Mean change INR"],
            [24, 19, 17, 20, 25],
        )
        for j, x in enumerate(b.itertuples(), 4):
            n = j + 1
            subset = a[a.state == x.state]
            revised = subset[subset.revisions > 0]
            c.write(j, 0, x.state)
            r.write(j, 0, x.state)
            for i, (col, field) in enumerate(
                zip("GIJ", ["original", "latest", "change_inr"]), 1
            ):
                c.write_formula(
                    j,
                    i,
                    f'=SUMIFS({leg(col)},{leg("A")},A{n})/10000000',
                    amount,
                    subset[field].sum() / 1e7,
                )
            c.write(j, 4, x.wape, pct)
            c.write(j, 5, x.inr_mwh, amount)
            r.write_formula(
                j, 1, f'=COUNTIFS({leg("A")},A{n},{leg("K")},">0")', None, len(revised)
            )
            r.write_formula(
                j, 2, f'=B{n}/COUNTIF({leg("A")},A{n})', pct, len(revised) / len(subset)
            )
            for i, (col, field) in enumerate(zip("LJ", ["lag_days", "change_inr"]), 3):
                r.write_formula(
                    j,
                    i,
                    f'=AVERAGEIFS({leg(col)},{leg("A")},A{n},{leg("K")},">0")',
                    amount,
                    revised[field].mean(),
                )
        chart = book.add_chart({"type": "bar"})
        for col, color in [("B", navy), ("C", teal)]:
            chart.add_series(
                {
                    "name": f"='State Comparison'!${col}$4",
                    "categories": "='State Comparison'!$A$5:$A$9",
                    "values": f"='State Comparison'!${col}$5:${col}$9",
                    "fill": {"color": color},
                }
            )
        chart.set_title({"name": "Original and latest weekly net  •  INR crore"})
        chart.set_legend({"position": "bottom"})
        chart.set_size({"width": 705, "height": 288})
        s.insert_chart("A12", chart)
        m = sheet(
            "Scenario Assumptions",
            "Amber inputs are hypothetical. No change to actual statements.",
            ["Driver", "Value", "Meaning"],
            [33, 20, 66],
        )
        m.write_row(
            "A5",
            [
                "Target debit INR",
                top,
                "Top 51 payable days per state, from dispatch.csv",
            ],
            amount,
        )
        for n, desc, v, note in [
            (
                6,
                "Fraction addressable",
                0.25,
                "Share of the target debit subject to review",
            ),
            (
                7,
                "Reduction on that fraction",
                0.1,
                "Assumed debit reduction with all other legs fixed",
            ),
        ]:
            m.write("A" + str(n), desc)
            m.write("B" + str(n), v, editable)
            m.write("C" + str(n), note)
        m.data_validation(
            "B6:B7", dict(validate="decimal", criteria="between", minimum=0, maximum=1)
        )
        f = sheet(
            "Financial Sensitivity",
            "Exposure movement in INR crore    /    The selected case follows both amber inputs.",
            ["Case", "Debit reduction", "Movement", "Illustrative latest net"],
            [27, 23, 21, 29],
        )
        for j, v in enumerate([0.1, 0.05, 0.1, 0.15], 5):
            f.write(f"A{j}", "Selected" if j == 5 else f"Case {j-5}")
            if j == 5:
                f.write_formula("B5", "='Scenario Assumptions'!B7", pct, v)
            else:
                f.write(f"B{j}", v, pct)
            change = top * 0.25 * v / 1e7
            f.write_formula(
                f"C{j}",
                f"='Scenario Assumptions'!B5*'Scenario Assumptions'!B6*B{j}/10000000",
                amount,
                change,
            )
            f.write_formula(
                f"D{j}",
                f"='Executive Summary'!B10-C{j}",
                amount,
                a.latest.sum() / 1e7 - change,
            )
        q = sheet(
            "Data Quality Checks",
            "Release gates    /    All variances below should be zero.",
            ["Check", "Variance", "Basis"],
            [32, 19, 56],
        )
        for j, (label, formula, note) in enumerate(
            [
                (
                    "Failed state-weeks",
                    f'COUNTIF({leg("M")},"HOLD")',
                    "Rounding bound of INR 1.605 per key",
                ),
                (
                    "Missing weekly keys",
                    f'180-COUNT({leg("I")})',
                    "Five buyers × 36 weeks",
                ),
                (
                    "Revision bridge",
                    f'SUM({leg("G")})+SUM({leg("J")})-SUM({leg("I")})',
                    "Original + revisions − latest, INR",
                ),
            ],
            4,
        ):
            q.write(j, 0, label)
            q.write_formula(j, 1, "=" + formula, amount, 0)
            q.write(j, 2, note)
        k = sheet(
            "KPI Dictionary",
            "Source    /    Southern Regional Power Committee. See docs for the separate Western Region benchmark.",
            ["Metric", "Definition"],
            [30, 91],
        )
        for j, line in enumerate(
            [
                (
                    "Debit and credit",
                    "Absolute original overdrawal and underdrawal charges before post-facto adjustment.",
                ),
                (
                    "Gross INR/MWh",
                    "Sum of both charge legs divided by actual drawal in MWh.",
                ),
                (
                    "WAPE",
                    "Sum of absolute daily errors divided by total scheduled MWh.",
                ),
                (
                    "Change",
                    "Latest observed signed net minus original signed net, per buyer-week.",
                ),
                (
                    "Scenario",
                    "Selected original debits × addressable share × assumed reduction. No tariff model.",
                ),
                ("Crore", "10,000,000 rupees. Parentheses denote negative values."),
            ],
            4,
        ):
            k.write_row(j, 0, line)


if __name__ == "__main__":
    build()
