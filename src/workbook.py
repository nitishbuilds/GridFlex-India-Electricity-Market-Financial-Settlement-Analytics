"""Build a formula-driven, offline Excel control book for the southern panel."""

from pathlib import Path
import xlsxwriter
from src.metrics import Study, ADDRESSABLE, CUTS, TOLERANCE


def build():
    """Construct linked financial statements with Python-calculated opening caches."""
    study = Study()
    a, b, d = study.audit, study.comparison, study.dispatch
    top = study.target
    end = 4 + len(a)
    last_state = 4 + len(b)
    path = Path("excel/GridFlex_Financial_Analysis.xlsx")
    path.parent.mkdir(exist_ok=True)
    with xlsxwriter.Workbook(path) as book:
        navy = "#1B2126"
        blue = "#1556A4"

        def style(**kwargs):
            """Use one consistent typeface and vertical alignment."""
            return book.add_format(
                dict(
                    font_name="Segoe UI",
                    font_size=kwargs.pop("font_size", 11),
                    valign="vcenter",
                    **kwargs,
                )
            )

        title = style(font_size=16, bold=True, bg_color=navy, font_color="white")
        sub = style(bg_color="#F4F3ED", font_color=blue)
        header = style(bold=True, bg_color=blue, font_color="white")
        fmt = "#,##0.00;(#,##0.00);0.00"
        amount = style(num_format=fmt)
        note_text = style(indent=1, font_color="#4D5860")
        integer = style(num_format="#,##0")
        pct = style(num_format="0.00%")
        editable = style(
            num_format="0%", font_color="#154EB2", bg_color="#FFF0CB", bold=True
        )

        def sheet(name, subtitle, cols, widths):
            """Place units and interpretation above each filterable range."""
            s = book.add_worksheet(name)
            s.hide_gridlines(2)
            s.freeze_panes(4, 1)
            s.set_tab_color(blue)
            s.set_default_row(21 if name == "Settlement Reconciliation" else 25)
            s.set_row(0, 40)
            s.set_row(1, 31)
            s.set_row(3, 31)
            s.set_paper(9)
            s.center_horizontally()
            s.set_margins(0.3, 0.3, 0.45, 0.5)
            s.set_footer("&LGridFlex India   /   SRPC&R&P of &N")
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
            s.fit_to_pages(1, 0 if name == "Settlement Reconciliation" else 1)
            s.repeat_rows(0, 3)
            return s

        s = sheet(
            "Executive Summary",
            f"SRPC    /    {study.south}    •    Positive net is payable. All amounts in INR crore.",
            ["Account", "INR crore", "Interpretation"],
            [33, 22, 67],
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
            [22, 15] + [19] * 8 + [14] * 3,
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
                t.write(j, col, value, integer if col >= 10 else amount)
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
                f'=IF(ABS(H{n})<={TOLERANCE},"OK","HOLD")',
                None,
                "OK" if abs(x.difference) <= TOLERANCE else "HOLD",
            )
        t.conditional_format(
            f"I5:I{end}",
            dict(
                type="formula",
                criteria="=$G5*$I5<0",
                format=style(bold=True, bg_color="#FDF0DE"),
            ),
        )
        t.autofilter(f"A4:M{end}")
        for condition, ink in [(">", "#BA451C"), ("<", blue)]:
            t.conditional_format(
                f"J5:J{end}",
                dict(
                    type="cell",
                    criteria=condition,
                    value=0,
                    format=style(font_color=ink, bold=True),
                ),
            )
        t.set_h_pagebreaks([4 + i * study.weeks for i in range(1, study.states)])
        t.conditional_format(
            f"M5:M{end}",
            dict(
                type="text",
                criteria="containing",
                value="HOLD",
                format=style(bg_color="#FFE0D3"),
            ),
        )

        def leg(col):
            """Return a dynamic ledger range with absolute references for copying."""
            return f"'Settlement Reconciliation'!${col}$5:${col}${end}"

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
            s.write(j, 2, note, note_text)
        c = sheet(
            "State Comparison",
            "SRPC    /    INR crore for signed weekly balances. WAPE uses original daily MWh.",
            ["State", "Original", "Latest", "Change", "WAPE", "Gross INR/MWh"],
            [25, 19, 19, 19, 16, 22],
        )
        r = sheet(
            "Revision Analysis",
            "Only observed publications count. Lag is measured from the original file posting.",
            ["State", "Changed weeks", "Share", "Mean lag days", "Mean change INR"],
            [25, 22, 17, 20, 27],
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
        # Expose the signed reversal ledger without duplicate stored amounts.
        r.write_row(
            "A12", ["Buyer", "Monday", "Original Cr", "Latest Cr", "Change Cr"], header
        )
        for j, item in enumerate(study.flips.itertuples(), 13):
            r.write(f"A{j}", item.state)
            r.write(f"B{j}", item.week)
            for column, source, value in [
                ("C", "G", item.original),
                ("D", "I", item.latest),
            ]:
                r.write_formula(
                    f"{column}{j}",
                    f'=SUMIFS({leg(source)},{leg("A")},A{j},{leg("B")},B{j})/10000000',
                    amount,
                    value / 1e7,
                )
            r.write_formula(f"E{j}", f"=D{j}-C{j}", amount, item.change_inr / 1e7)
        for op, color in [(">", "#BA451C"), ("<", blue)]:
            r.conditional_format(
                f"D13:D{12+len(study.flips)}",
                dict(
                    type="cell",
                    criteria=op,
                    value=0,
                    format=style(bold=True, font_color=color),
                ),
            )
        chart = book.add_chart({"type": "bar"})
        for col, color in [("B", navy), ("C", blue)]:
            chart.add_series(
                {
                    "name": f"='State Comparison'!${col}$4",
                    "categories": f"='State Comparison'!$A$5:$A${last_state}",
                    "values": f"='State Comparison'!${col}$5:${col}${last_state}",
                    "fill": {"color": color},
                }
            )
        chart.set_title({"name": "Original and latest weekly net  •  INR crore"})
        chart.set_legend({"position": "bottom"})
        chart.set_size({"width": 750, "height": 320})
        chart.set_x_axis(
            {
                "num_format": "#,##0",
                "major_gridlines": {"visible": True, "line": {"color": "#D6D8D6"}},
            }
        )
        s.insert_chart("A12", chart)
        s.print_area("A1:C24")
        # Count each strict direction change without treating zeros as receivables.
        c.write_row(
            "A12",
            [
                "Scope",
                "To receivable",
                "To payable",
                "Total flips",
                "Share",
                "Balances",
            ],
            header,
        )
        for j, state in enumerate(b.state, 13):
            part = a[a.state == state]
            c.write(f"A{j}", state)
            for col, first, second in [("B", ">0", "<0"), ("C", "<0", ">0")]:
                flip_count = int(
                    ((part.original > 0) & (part.latest < 0)).sum()
                    if col == "B"
                    else ((part.original < 0) & (part.latest > 0)).sum()
                )
                c.write_formula(
                    f"{col}{j}",
                    f'=COUNTIFS({leg("A")},A{j},{leg("G")},"{first}",{leg("I")},"{second}")',
                    None,
                    flip_count,
                )
            count = int((part.original * part.latest < 0).sum())
            c.write_formula(f"D{j}", f"=B{j}+C{j}", None, count)
            c.write_formula(f"F{j}", f'=COUNTIF({leg("A")},A{j})', None, len(part))
            c.write_formula(f"E{j}", f"=D{j}/F{j}", pct, count / len(part))
        c.conditional_format(
            f"D13:D{12+len(b)}",
            dict(
                type="cell",
                criteria=">",
                value=0,
                format=style(bold=True, bg_color="#FDF0DE"),
            ),
        )

        m = sheet(
            "Scenario Assumptions",
            "Amber inputs are hypothetical. No change to actual statements.",
            ["Driver", "Value", "Meaning"],
            [34, 24, 68],
        )
        m.write_row(
            "A5",
            [
                "Target debit INR",
                top,
                f"Top {study.tail} payable days per state, from dispatch.csv",
            ],
            amount,
        )
        # Expose the base by buyer so the editable case can be traced to the ranked days.
        m.write_row("A10", ["Buyer", "Debit INR", "Selection"], header)
        for j, (state, g) in enumerate(d.groupby("state"), 11):
            m.write(f"A{j}", state)
            m.write(f"B{j}", g.loc[g.cost_rank <= g.tail_days, "payable"].sum(), amount)
            m.write(
                f"C{j}",
                f"Highest {int(g.tail_days.iloc[0])} of {len(g)} daily debits",
                note_text,
            )
        m.write_formula("B5", f"=SUM(B11:B{10+len(b)})", amount, top)
        m.write(
            "C5", f"Top {study.tail} debit days per buyer from dispatch.csv", note_text
        )
        for n, desc, v, note in [
            (
                6,
                "Fraction addressable",
                ADDRESSABLE,
                "Share of the target debit subject to review",
            ),
            (
                7,
                "Reduction on that fraction",
                CUTS[1],
                "Assumed debit reduction with all other legs fixed",
            ),
        ]:
            m.write("A" + str(n), desc)
            m.write("B" + str(n), v, editable)
            m.write("C" + str(n), note, note_text)
        m.data_validation(
            "B6:B7", dict(validate="decimal", criteria="between", minimum=0, maximum=1)
        )
        f = sheet(
            "Financial Sensitivity",
            "Exposure movement in INR crore    /    The selected case follows both amber inputs.",
            ["Case", "Debit reduction", "Movement", "Illustrative latest net"],
            [27, 23, 21, 29],
        )
        for j, v in enumerate([CUTS[1], *CUTS], 5):
            f.write(f"A{j}", "Selected" if j == 5 else f"Case {j-5}")
            if j == 5:
                f.write_formula("B5", "='Scenario Assumptions'!B7", pct, v)
            else:
                f.write(f"B{j}", v, pct)
            change = study.scenario(v)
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
                    f"Rounding bound of INR {TOLERANCE} per key",
                ),
                (
                    "Missing weekly keys",
                    f'{study.states*study.weeks}-COUNT({leg("I")})',
                    f"{study.states} buyers × {study.weeks} weeks",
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
            expected = [
                len(a) - study.passed,
                study.states * study.weeks - len(a),
                study.original + a.change_inr.sum() - study.latest,
            ]
            q.write_formula(j, 1, "=" + formula, amount, int(expected[j - 4]))
            q.write(j, 2, note, note_text)
        q.conditional_format(
            "B5:B7",
            dict(type="cell", criteria="!=", value=0, format=style(bg_color="#FFE0D3")),
        )
        f.merge_range(
            "A11:D11",
            "Hypothetical only. Credit and adjustment amounts stay fixed.",
            sub,
        )
        f.merge_range(
            "A12:D12",
            "Change the amber cells on Scenario Assumptions. No savings are implied.",
            sub,
        )
        k = sheet(
            "KPI Dictionary",
            "Source    /    Southern Regional Power Committee. See docs for the separate Western Region benchmark.",
            ["Metric", "Definition"],
            [33, 105],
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
