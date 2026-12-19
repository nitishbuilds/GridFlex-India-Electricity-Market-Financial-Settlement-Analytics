"""Generate a portable Import model and schema-addressable report definitions."""

from pathlib import Path
import base64, gzip, json, hashlib
import pandas as pd
from src.metrics import Study, TOLERANCE, ADDRESSABLE, CUTS

ROOT = Path("powerbi")
MODEL = ROOT / "GridFlex.SemanticModel"
REPORT = ROOT / "GridFlex.Report"
BASE = "https://developer.microsoft.com/json-schemas/fabric/"
D = "item/report/definition/"
TABLES = {
    "Dispatch": "reporting/dispatch",
    "Audit": "reporting/audit",
    "West": "reporting/western",
    "Hour": "processed/hourly",
    "History": "reporting/history",
    "National": "reporting/grid",
}
MEASURES = {}


def write(path, body):
    """Create parent directories and keep project files readable in Git."""
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(body + "\n", encoding="utf-8")


def obj(path, schema, **content):
    """Attach the Microsoft schema URI for independent validation."""
    write(
        path,
        json.dumps({"$schema": BASE + schema + "/schema.json", **content}, indent=2),
    )


def source(name, relative):
    """Embed a compressed snapshot and optionally switch to the same CSV under DataRoot."""
    path = Path("data/" + relative + ".csv")
    data = pd.read_csv(path)
    columns = {}
    for col in data:
        # Enforce date parsing and invariant decimal culture on Windows.
        columns[col] = (
            "dateTime"
            if col in ["day", "month", "week", "posted", "next_posted"]
            else (
                "string"
                if data[col].dtype == "object"
                else "int64" if data[col].dtype.kind == "i" else "double"
            )
        )
    raw = base64.b64encode(gzip.compress(path.read_bytes(), mtime=0)).decode()
    mtype = {
        "dateTime": "type datetime",
        "double": "type number",
        "string": "type text",
        "int64": "Int64.Type",
    }
    conversions = ", ".join(
        '{"' + c + '", ' + mtype[t] + "}" for c, t in columns.items()
    )
    query = f"""let
    // Use the embedded release when the optional data folder is blank.
    Frozen = Binary.Decompress(Binary.FromText("{raw}", BinaryEncoding.Base64), Compression.GZip),
    Bytes = if DataRoot = null or Text.Trim(DataRoot) = "" then Frozen else File.Contents(DataRoot & "/{relative}.csv"),
    Parsed = Csv.Document(Bytes, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    // Honor CSV headers and preserve unavailable values as nulls.
    Names = Table.PromoteHeaders(Parsed),
    Clean = Table.ReplaceValue(Names, "", null, Replacer.ReplaceValue, Table.ColumnNames(Names)),
    // Parse ISO dates and decimal points independently of the Windows locale.
    Typed = Table.TransformColumnTypes(Clean, {{{conversions}}}, "en-US")
in
    Typed"""
    return columns, query


def table(name, columns, query, measures):
    """Expose explicit measures and disable default numerical aggregation."""
    lines = ["table " + name]
    if name == "Calendar":
        lines.append("\tdataCategory: Time")
    for label, expr, fmt in measures:
        MEASURES[label] = name
        lines.extend(
            ["", f"\tmeasure '{label}' = {expr}", "\t\tdisplayFolder: " + FOLDERS[name]]
        )
        if fmt:
            lines.append("\t\tformatString: " + fmt)
    for field, typ in columns.items():
        lines.extend(
            [
                "",
                f"\tcolumn '{field}'",
                "\t\tdataType: " + typ,
                "\t\tsummarizeBy: none",
                "\t\tsourceColumn: " + field,
            ]
        )
        if name == "Hour" and field == "hour":
            lines.append('\t\tformatString: 00":00"')
        if name in TABLES and field not in VISIBLE[name]:
            lines.append("\t\tisHidden")
        if typ == "dateTime":
            lines.append("\t\tformatString: dd MMM yyyy")
        if name in ["Calendar", "Buyer", "Settlement", "MarketMonth"] and field in [
            "Date",
            "State",
            "Monday",
            "Period",
        ]:
            lines.append("\t\tisKey")
    lines.extend(
        ["", f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource ="]
        + ["\t\t\t" + line for line in query.splitlines()]
    )
    write(MODEL / "definition/tables" / f"{name}.tmdl", "\n".join(lines))


def model():
    """Use separate regional dimensions to avoid falsely matching western volumes to southern charges."""
    obj(
        ROOT / "GridFlex.pbip",
        "pbip/pbipProperties/1.0.0",
        version="1.0",
        artifacts=[{"report": {"path": "GridFlex.Report"}}],
        settings={"enableAutoRecovery": True},
    )
    obj(
        MODEL / "definition.pbism",
        "item/semanticModel/definitionProperties/1.0.0",
        version="4.0",
        settings={},
    )
    obj(
        REPORT / "definition.pbir",
        "item/report/definitionProperties/2.0.0",
        version="4.0",
        datasetReference={"byPath": {"path": "../GridFlex.SemanticModel"}},
    )
    folder = MODEL / "definition"
    write(folder / "database.tmdl", "database\n\tcompatibilityLevel: 1601")
    write(
        folder / "expressions.tmdl",
        'expression DataRoot = "" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=false]\n\tkind: m',
    )
    write(
        folder / "model.tmdl",
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\n"
        + "\n".join(
            "ref table " + n
            for n in [
                *TABLES,
                "Buyer",
                "Calendar",
                "Settlement",
                "MarketMonth",
                "Sensitivity",
            ]
        ),
    )
    # Weekly and daily axes are independent. Western months filter national rates only by time.
    relations = []
    for fact, field, target in RELATIONS:
        relations.append(
            f"relationship {fact}_{field}\n\tfromColumn: {fact}.'{field}'\n\ttoColumn: {target}\n\tcrossFilteringBehavior: oneDirection\n\tfromCardinality: many\n\ttoCardinality: one"
        )
    write(folder / "relationships.tmdl", "\n\n".join(relations))
    # Build keys from the refreshed facts instead of listing buyers or fixing dates in M.
    for name, fact, field, target in [
        ("Buyer", "Audit", "state", "State"),
        ("Settlement", "Audit", "week", "Monday"),
        ("MarketMonth", "West", "month", "Period"),
    ]:
        query = f'Table.RenameColumns(Table.Distinct(Table.SelectColumns({fact}, {{"{field}"}})), {{{{"{field}", "{target}"}}}})'
        table(name, {target: "string" if name == "Buyer" else "dateTime"}, query, [])
    table(
        "Calendar",
        {"Date": "dateTime", "Month": "string"},
        """let
    First = Date.StartOfYear(Date.From(List.Min(Dispatch[day]))),
    Last = Date.EndOfYear(Date.From(List.Max(Dispatch[day]))),
    Dates = Table.FromColumns({List.Dates(First,Duration.Days(Last-First)+1,#duration(1,0,0,0))},{"Date"}),
    Typed = Table.TransformColumnTypes(Dates,{{"Date",type datetime}})
in
    Table.AddColumn(Typed,"Month", each DateTime.ToText([Date],"yyyy-MM"), type text)""",
        [],
    )
    table(
        "Sensitivity",
        {"ReductionPct": "int64"},
        "#table(type table [ReductionPct=Int64.Type], {"
        + ", ".join("{" + str(round(c * 100)) + "}" for c in CUTS)
        + "})",
        [],
    )
    docs = [
        "# Measure reference",
        "The audit is payable-positive. Original and latest aggregate one row per buyer-week. A negative revision reduces the net payable. Blue denotes a decrease and orange an increase on the change cards. Cr denotes INR crore. Each percentage uses its own selected denominator. Technical source columns are hidden from the field list.",
    ]
    notes = {
        "Audit": "A version replaces the previous balance only for the named buyer and week. Compare component sums to the original. Sum absolute movements before netting across buyers. The concentration note uses the top two contributing buyers when three or more contribute. With two it reports the leader, and with one it identifies the largest buyer-week. Sign changes require strictly opposite endpoints.",
        "Dispatch": "All daily ratios use the selected totals. Match daily errors to interval weeks before comparing. Debit ranks are fixed within the release, so date filters select a subset of those days. A single cut models a hypothetical change. Multiple explicit cuts leave the scenario blank.",
        "History": "Use posting dates for tracing a revision step. Summing successive published balances would count obligations more than once.",
        "Hour": "Each row retains the sum of absolute 15-minute deviations for a buyer, week and clock hour. This preserves the effect of offsetting blocks.",
        "West": "Restrict the intensity denominator to supplied energy with matching market data. Matched shortage uses the same state-months as DSM, summing published shortages and requirements separately. Keep total supply and shortage on full CEA coverage. Only state rows receive a rank within the selected peers. Compare demand only between revised observations a year apart.",
        "National": "Weight each daily mean equally. State and publication status filters have no path to the national table.",
    }
    for name, relative in TABLES.items():
        # Collapse the indented source into one expression in TMDL and the reference.
        formulas = [
            (label, " ".join(line.strip() for line in expr.strip().splitlines()), fmt)
            for label, expr, fmt in metrics()[name]
        ]
        table(name, *source(name, relative), formulas)
        docs.extend(["## " + FOLDERS[name], notes[name]])
        docs.extend(
            f"**{label}**\n\n`{expression}`" for label, expression, _ in formulas
        )
    write(ROOT / "Measures.md", "\n\n".join(docs))


FOLDERS = {
    "Audit": "Weekly settlement",
    "History": "Publication history",
    "Dispatch": "Scheduling",
    "West": "Western supply and DSM",
    "Hour": "Interval sample",
    "National": "All-India grid",
}
VISIBLE = {
    "Audit": {"revision_status", "balance", "control"},
    "History": {"posted", "vintage"},
    "Dispatch": set(),
    "West": {"state", "status"},
    "Hour": {"hour"},
    "National": {"day"},
}
RELATIONS = (
    [(t, "state", "Buyer.State") for t in ["Audit", "Dispatch", "History", "Hour"]]
    + [
        (t, "week", "Settlement.Monday")
        for t in ["Audit", "Dispatch", "History", "Hour"]
    ]
    + [
        ("Dispatch", "day", "Calendar.Date"),
        ("West", "month", "MarketMonth.Period"),
        ("National", "month", "MarketMonth.Period"),
    ]
)


def metrics():
    """Group DAX by fact. Treat missing rows separately from an observed count of zero."""
    money = "#,0.00;−#,0.00;0.00"
    num = "#,0"
    pct = "0.00%"
    signed = "+#,0.00;−#,0.00;0.00"

    def count(condition):
        """Keep an empty slice blank but show zero when a supported subset has no hits."""
        return f"IF([Balances]>0, COALESCE(COUNTROWS(FILTER(Audit,{condition})),0))"

    def caption(dimension, field, scope):
        """Use the chosen geography, including multi-select, in chart titles."""
        return (
            f'"{scope}   /   " & SELECTEDVALUE({dimension}[{field}], "Selected states")'
        )

    return {
        "Audit": [
            ("Balances", "COUNTROWS(Audit)", num),
            ("Gross debit Cr", "SUM(Audit[payable])/10000000", money),
            ("Gross credit Cr", "SUM(Audit[receivable])/10000000", money),
            ("Adjustments Cr", "SUM(Audit[adjustment])/10000000", signed),
            ("Calculated Cr", "SUM(Audit[daily_inr])/10000000", money),
            ("Original Cr", "SUM(Audit[original])/10000000", money),
            ("Latest Cr", "SUM(Audit[latest])/10000000", money),
            ("Revision Cr", "[Latest Cr]-[Original Cr]", signed),
            (
                "Absolute movement Cr",
                "SUMX(Audit,ABS(Audit[change_inr]))/10000000",
                money,
            ),
            ("Payable Cr", "SUMX(Audit,MAX(0,Audit[latest]))/10000000", money),
            ("Receivable Cr", "SUMX(Audit,MAX(0,-Audit[latest]))/10000000", money),
            # A signed change in net payable is distinct from the latest balance direction.
            (
                "Revision ink",
                f'SWITCH(TRUE(),[Revision Cr]<0,"{BLUE}",[Revision Cr]>0,"{RUST}","{INK}")',
                None,
            ),
            ("Revised", count("Audit[revisions]>0"), num),
            ("Revision rate", "DIVIDE([Revised],[Balances])", pct),
            ("To receivable", count("Audit[original]>0 && Audit[latest]<0"), num),
            ("To payable", count("Audit[original]<0 && Audit[latest]>0"), num),
            ("Reversals", "[To receivable]+[To payable]", num),
            (
                "Posting lag days",
                "AVERAGEX(FILTER(Audit,Audit[revisions]>0),Audit[lag_days])",
                money,
            ),
            ("Difference INR", "SUM(Audit[difference])", signed),
            ("Max error INR", "MAXX(Audit,ABS(Audit[difference]))", money),
            ("Tolerance INR", f"IF([Balances]>0,{TOLERANCE})", "0.000"),
            ("Passed", count("ABS(Audit[difference])<=[Tolerance INR]"), num),
            ("Failures", "[Balances]-[Passed]", num),
            ("Pass rate", "DIVIDE([Passed],[Balances])", pct),
            # Render negative and positive endpoints separately on a shared native bar axis.
            (
                "Receivable endpoint",
                "SUMX(FILTER(Audit,Audit[original]*Audit[latest]<0),MIN(Audit[original],Audit[latest]))/10000000",
                signed,
            ),
            (
                "Payable endpoint",
                "SUMX(FILTER(Audit,Audit[original]*Audit[latest]<0),MAX(Audit[original],Audit[latest]))/10000000",
                signed,
            ),
            (
                "Reversal size Cr",
                "SUMX(FILTER(Audit,Audit[original]*Audit[latest]<0),ABS(Audit[change_inr]))/10000000",
                money,
            ),
            ("Flip original Cr", "IF([Reversals]>0,[Original Cr])", signed),
            ("Flip latest Cr", "IF([Reversals]>0,[Latest Cr])", signed),
            # Keep the type numeric on every chart and KPI. Text is confined to captions.
            ("Revision increase Cr", "IF([Revision Cr]>0,[Revision Cr])", signed),
            ("Revision decrease Cr", "IF([Revision Cr]<0,[Revision Cr])", signed),
            (
                "Revision focus",
                """
                VAR GrossMove = [Absolute movement Cr]
                VAR Movers = FILTER(ADDCOLUMNS(VALUES(Buyer[State]),"@Move",[Absolute movement Cr]),[@Move]>0)
                VAR Leaders = TOPN(IF(COUNTROWS(Movers)>2,2,1),Movers,[@Move],DESC,Buyer[State],ASC)
                VAR BuyerNames = CONCATENATEX(Leaders,Buyer[State]," and ",[@Move],DESC,Buyer[State],ASC)
                VAR LeaderShare = DIVIDE(SUMX(Leaders,[@Move]),GrossMove)
                VAR Biggest = TOPN(1,Audit,ABS(Audit[change_inr]),DESC,Audit[week],ASC,Audit[state],ASC)
                RETURN SWITCH(TRUE(),ISBLANK([Balances]),"No balances in this selection",
                    GrossMove=0,"No net changes to individual balances in this selection",
                    COUNTROWS(Movers)=1,"Largest change   /   " & CONCATENATEX(Biggest,Audit[state] & "   ·   " & FORMAT(Audit[week],"dd MMM yyyy") & "   ·   " & FORMAT(Audit[change_inr]/10000000,"+₹#,0.00;−₹#,0.00;₹0.00") & " Cr"),
                    BuyerNames & "   /   " & FORMAT(LeaderShare,"0.00%") & " of absolute revision movement")
            """,
                None,
            ),
            (
                "Control note",
                """
                VAR N = [Failures]
                VAR Gap = [Tolerance INR] - [Max error INR]
                RETURN SWITCH(TRUE(),ISBLANK([Balances]),"No buyer-weeks in this selection",
                    N>0,FORMAT(N,"#,0") & IF(N=1," failed check"," failed checks") & "   /   Largest excess over tolerance   ₹" & FORMAT(-Gap,"0.000"),
                    "All checks pass   /   Largest residual ₹" & FORMAT([Max error INR],"0.00") & "   ·   ₹" & FORMAT(Gap,"0.000") & " below the ₹" & FORMAT([Tolerance INR],"0.000") & " rounding limit")
            """,
                None,
            ),
            ("Control ink", f'IF([Failures]>0,"{RUST}","{BLUE}")', None),
            (
                "Reversal direction",
                'IF(ISINSCOPE(Audit[balance]),SWITCH(TRUE(),[To receivable]>0,"Payable → Receivable",[To payable]>0,"Receivable → Payable"))',
                None,
            ),
            (
                "Reversal focus",
                """
                VAR FlipsOnly = FILTER(Audit,Audit[original]*Audit[latest]<0)
                VAR Biggest = TOPN(1,FlipsOnly,ABS(Audit[change_inr]),DESC,Audit[week],ASC,Audit[state],ASC)
                RETURN SWITCH(TRUE(),ISBLANK([Balances]),"No balances in this selection",
                    [Reversals]=0,"No reversals   /   See Reconciliation for the complete ledger",
                    IF([Reversals]=1,"Selected reversal","Largest reversal") & "   /   " &
                    CONCATENATEX(Biggest,Audit[state] & "   ·   " & FORMAT(Audit[week],"dd MMM yyyy") &
                    "   ·   ₹" & FORMAT(ABS(Audit[original])/10000000,"#,0.00") & IF(Audit[original]>0," Cr payable"," Cr receivable") &
                    "  →  ₹" & FORMAT(ABS(Audit[latest])/10000000,"#,0.00") & IF(Audit[latest]>0," Cr payable"," Cr receivable")))
            """,
                None,
            ),
            ("Latest week", "MAX(Audit[week])", "dd MMM yyyy"),
            (
                "Week trend title",
                caption("Buyer", "State", "Weekly net (₹ Cr)"),
                None,
            ),
            (
                "Direction title",
                'VAR N = [Reversals] RETURN SWITCH(TRUE(),ISBLANK(N),"No balances in this selection",N=0,"No reversals",FORMAT(N,"0") & IF(N=1," reversal"," reversals") & "   /   Receivable  ←  ₹ Cr  →  Payable")',
                None,
            ),
            (
                "Buyer share",
                "DIVIDE([Absolute movement Cr],CALCULATE([Absolute movement Cr],ALLSELECTED(Buyer[State])))",
                pct,
            ),
        ],
        "History": [
            ("Step Cr", "SUM(History[step_inr])/10000000", signed),
            (
                "Observed Cr",
                "IF(HASONEVALUE(History[posted]),SUM(History[net_inr])/10000000)",
                money,
            ),
        ],
        "Dispatch": [
            ("Scheduled MU", "SUM(Dispatch[schedule_mwh])/1000", money),
            ("Actual MU", "SUM(Dispatch[actual_mwh])/1000", money),
            ("Variance MWh", "SUM(Dispatch[error_mwh])", signed),
            ("Above schedule MWh", "IF([Variance MWh]>0,[Variance MWh])", signed),
            ("Below schedule MWh", "IF([Variance MWh]<0,[Variance MWh])", signed),
            ("Absolute MWh", "SUM(Dispatch[absolute_mwh])", money),
            ("Daily WAPE", "DIVIDE([Absolute MWh],SUM(Dispatch[schedule_mwh]))", pct),
            (
                "Over share",
                "DIVIDE(COUNTROWS(FILTER(Dispatch,Dispatch[error_mwh]>0))+0,COUNTROWS(Dispatch))",
                pct,
            ),
            (
                "Under share",
                "DIVIDE(COUNTROWS(FILTER(Dispatch,Dispatch[error_mwh]<0))+0,COUNTROWS(Dispatch))",
                pct,
            ),
            ("Max error MWh", "MAX(Dispatch[absolute_mwh])", money),
            (
                "Daily SD MWh",
                "IF(COUNTROWS(Dispatch)>1,STDEV.S(Dispatch[error_mwh]))",
                money,
            ),
            (
                "Gross INR per MWh",
                "DIVIDE(SUM(Dispatch[exposure]),SUM(Dispatch[actual_mwh]))",
                money,
            ),
            ("Original daily net Cr", "SUM(Dispatch[net])/10000000", money),
            (
                "Rolling net Cr",
                """VAR WindowDays = DATESINPERIOD('Calendar'[Date],MAX('Calendar'[Date]),-7,DAY) RETURN IF(COUNTROWS(Dispatch)>0,CALCULATE(AVERAGEX(VALUES('Calendar'[Date]),[Original daily net Cr]),WindowDays))""",
                money,
            ),
            (
                "Tail debit Cr",
                "SUMX(FILTER(Dispatch,Dispatch[cost_rank]<=Dispatch[tail_days]),Dispatch[payable])/10000000",
                money,
            ),
            (
                "Concentration",
                "DIVIDE([Tail debit Cr]*10000000,SUM(Dispatch[payable]))",
                pct,
            ),
            (
                "Scenario Cr",
                f"VAR Cut = IF(ISFILTERED(Sensitivity[ReductionPct]), SELECTEDVALUE(Sensitivity[ReductionPct]),{round(CUTS[1]*100)}) RETURN IF(COUNTROWS(Dispatch)>0 && NOT ISBLANK(Cut),COALESCE([Tail debit Cr],0)*{ADDRESSABLE}*Cut/100)",
                money,
            ),
            (
                "Matched daily WAPE",
                """VAR Weeks = VALUES('Hour'[week]) RETURN IF(COUNTROWS('Hour')>0,CALCULATE([Daily WAPE],KEEPFILTERS(TREATAS(Weeks,Dispatch[week]))))""",
                pct,
            ),
            (
                "Schedule title",
                caption("Buyer", "State", "Schedule vs actual in MU"),
                None,
            ),
        ],
        "Hour": [
            (
                "Scheduling focus",
                """
                VAR GroupsByHour = FILTER(ADDCOLUMNS(VALUES('Hour'[hour]),"@Error",[Interval WAPE]),NOT ISBLANK([@Error]))
                VAR PeakHour = TOPN(1,GroupsByHour,[@Error],DESC,'Hour'[hour],ASC)
                VAR BlockRate = [Interval WAPE]
                VAR DayRate = [Matched daily WAPE]
                RETURN SWITCH(TRUE(),ISBLANK(BlockRate),"No interval observations for the selected weeks   /   Daily measures use the selected dates",
                    "Highest interval WAPE   /   " & CONCATENATEX(PeakHour,FORMAT('Hour'[hour],"00") & ":00 IST   ·   " & FORMAT([@Error],"0.00%")) &
                    IF(NOT ISBLANK(DayRate) && BlockRate>0,"   /   Daily netting masks " & FORMAT(1-DIVIDE(DayRate,BlockRate),"0.0%") & " of matched error",""))
            """,
                None,
            ),
            ("Interval MWh", "SUM('Hour'[absolute_mwh])", money),
            ("Interval WAPE", "DIVIDE([Interval MWh],SUM('Hour'[schedule_mwh]))", pct),
            (
                "Interval coverage",
                """VAR W = MAX('Hour'[week]) RETURN IF(ISBLANK(W),"No interval data for selected weeks","Interval WAPE by IST hour   /   " & FORMAT(W,"dd MMM") & " – " & FORMAT(W+6,"dd MMM yyyy"))""",
                None,
            ),
        ],
        "West": [
            ("Gross DSM MU", "SUM(West[gross_mu])", money),
            ("Supply MU", "SUM(West[supplied_mu])", num),
            (
                "Matched supply MU",
                "SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[supplied_mu])",
                num,
            ),
            ("DSM intensity", "DIVIDE([Gross DSM MU],[Matched supply MU])", pct),
            ("Net import MU", "SUM(West[net_import_mu])", signed),
            (
                "Net export MU",
                "IF(NOT ISBLANK([Net import MU]),-[Net import MU])",
                signed,
            ),
            ("Requirement MU", "SUM(West[required_mu])", num),
            ("Shortage MU", "SUM(West[shortage_mu])", num),
            ("Shortage rate", "DIVIDE([Shortage MU],[Requirement MU])", pct),
            # Use the identical availability predicate for each matched sum.
            (
                "Matched shortage MU",
                "SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[shortage_mu])",
                num,
            ),
            (
                "Matched requirement MU",
                "SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[required_mu])",
                num,
            ),
            (
                "Matched shortage rate",
                "DIVIDE([Matched shortage MU],[Matched requirement MU])",
                pct,
            ),
            (
                "Supply gap MU",
                "IF(NOT ISBLANK([Requirement MU]) && NOT ISBLANK([Supply MU]),[Requirement MU]-[Supply MU])",
                num,
            ),
            ("Supply months", "DISTINCTCOUNT(West[month])", num),
            (
                "Market coverage",
                """
                VAR Pairs = [Matched months]
                VAR SupplyCount = [Supply months]
                VAR StateRates = FILTER(ADDCOLUMNS(VALUES(West[state]),"@Rate",[DSM intensity]),NOT ISBLANK([@Rate]))
                VAR TopState = TOPN(1,StateRates,[@Rate],DESC,West[state],ASC)
                RETURN IF(ISBLANK(SupplyCount),"No state observations in this selection",
                    IF(ISBLANK(Pairs),"No matched DSM observations",
                    CONCATENATEX(TopState,West[state] & "   ·   " & FORMAT([@Rate],"0.00%") & " DSM intensity") &
                    "   /   " & FORMAT(Pairs,"0") & IF(Pairs=1," matched month"," matched months")) &
                    "   /   " & FORMAT(SupplyCount,"0") & IF(SupplyCount=1," CEA month"," CEA months"))
            """,
                None,
            ),
            ("Peak MW", "MAX(West[peak_mw])", num),
            ("Peak served MW", "MAX(West[served_mw])", num),
            ("Gap revision MU", "SUM(West[revision_mu])", num),
            (
                "Intensity rank",
                "IF(ISINSCOPE(West[state]) && NOT ISBLANK([DSM intensity]),RANKX(FILTER(ALLSELECTED(West[state]),NOT ISBLANK([DSM intensity])),[DSM intensity],,DESC,Dense))",
                num,
            ),
            (
                "Matched months",
                "CALCULATE(DISTINCTCOUNT(West[month]),FILTER(West,NOT ISBLANK(West[gross_mu])))",
                num,
            ),
            ("Latest supply month", "MAX(West[month])", "MMM yyyy"),
            (
                "Market title",
                'VAR N=[Matched months] RETURN IF(ISBLANK(N),"No DSM publication for selected months","DSM / matched supply   ·   " & FORMAT(N,"0") & IF(N=1," month"," months"))',
                None,
            ),
            (
                "Demand change",
                'VAR MonthKey=SELECTEDVALUE(MarketMonth[Period]) VAR Prev=IF(NOT ISBLANK(MonthKey),CALCULATE([Requirement MU],REMOVEFILTERS(MarketMonth),MarketMonth[Period]=EDATE(MonthKey,-12),West[status]="revised")) RETURN IF(NOT ISBLANK(MonthKey) && SELECTEDVALUE(West[status])="revised" && NOT ISBLANK([Requirement MU]),DIVIDE([Requirement MU]-Prev,Prev))',
                pct,
            ),
        ],
        "National": [
            ("National daily rate", "AVERAGE(National[mean_rate])", money),
            ("National volume MU", "SUM(National[volume_mu])", money),
            ("Grid days", "DISTINCTCOUNT(National[day])", num),
        ],
    }


INK = "#1B2126"
SLATE = "#4D5860"
PAPER = "#FCFBF7"
BLUE = "#1556A4"
RUST = "#BA451C"
LINE = "#D6D8D6"
PAGES = ["Overview", "Scheduling", "Reconciliation", "Revision risk", "Market & grid"]


def literal(value):
    """Encode report formatting as PBIR semantic literals."""
    if isinstance(value, str):
        value = "'" + value.replace("'", "''") + "'"
    elif isinstance(value, bool):
        value = str(value).lower()
    else:
        value = f"{value}D"
    return {"expr": {"Literal": {"Value": value}}}


def colour(value):
    """Use explicit colors for financial direction instead of palette order."""
    return {"solid": {"color": literal(value)}}


def props(**items):
    """Wrap unscoped native visual object properties."""
    return [{"properties": items}]


# PBIR uses displayName for visible captions. nativeQueryRef identifies a calculation.
CAPTIONS = {
    "Audit.balance": "Buyer and Settlement Week",
    "Audit.revision_status": "Revision Status",
    "Audit.control": "Reconciliation Status",
    "Settlement.Monday": "Week of",
    "MarketMonth.Period": "Report Month",
    "Sensitivity.ReductionPct": "Reduction (%)",
    "Hour.hour": "Hour (IST)",
    "Buyer.State": "Buyer",
    "West.state": "State",
    "West.status": "Supply Status",
    "Gross debit Cr": "Debit (₹ Cr)",
    "Gross credit Cr": "Credit (₹ Cr)",
    "Adjustments Cr": "Adjustment (₹ Cr)",
    "Calculated Cr": "Calculated (₹ Cr)",
    "Original Cr": "Original (₹ Cr)",
    "Latest Cr": "Latest (₹ Cr)",
    "Revision Cr": "Change (₹ Cr)",
    "Absolute movement Cr": "Absolute Change (₹ Cr)",
    "Payable Cr": "Payable (₹ Cr)",
    "Receivable Cr": "Receivable (₹ Cr)",
    "Buyer share": "Absolute Share",
    "Revision rate": "Revision Rate",
    "Max error INR": "Maximum Residual (₹)",
    "Difference INR": "Residual (₹)",
    "Tolerance INR": "Limit (₹)",
    "Pass rate": "Pass Rate",
    "Flip original Cr": "Original (₹ Cr)",
    "Flip latest Cr": "Latest (₹ Cr)",
    "Reversal direction": "Direction",
    "Reversal size Cr": "Size (₹ Cr)",
    "Receivable endpoint": "Receivable",
    "Payable endpoint": "Payable",
    "Revision increase Cr": "Increase",
    "Revision decrease Cr": "Decrease",
    "Scheduled MU": "Scheduled (MU)",
    "Actual MU": "Actual (MU)",
    "Variance MWh": "Variance (MWh)",
    "Absolute MWh": "Absolute Error (MWh)",
    "Above schedule MWh": "Above Schedule",
    "Below schedule MWh": "Below Schedule",
    "Over share": "Above Schedule",
    "Under share": "Below Schedule",
    "Max error MWh": "Largest Error (MWh)",
    "Daily SD MWh": "Daily SD (MWh)",
    "Interval MWh": "Interval Error (MWh)",
    "Original daily net Cr": "Daily Net (₹ Cr)",
    "Rolling net Cr": "7-Day Mean (₹ Cr)",
    "Gross INR per MWh": "Gross (₹/MWh)",
    "Intensity rank": "Rank",
    "Gross DSM MU": "Gross DSM (MU)",
    "Matched supply MU": "Supply (MU)",
    "DSM intensity": "DSM Intensity",
    "Net import MU": "Net Import (MU)",
    "Matched shortage MU": "Shortage (MU)",
    "Matched shortage rate": "Shortage Rate",
    "Matched requirement MU": "Requirement (MU)",
    "Supply MU": "Supply (MU)",
    "Requirement MU": "Requirement (MU)",
    "Shortage MU": "Published Shortage (MU)",
    "Supply gap MU": "Requirement Less Supply (MU)",
    "Demand change": "Annual Demand Change",
    "Shortage rate": "Shortage Rate",
    "National daily rate": "Mean Daily Rate (₹/kWh)",
    "National volume MU": "National Volume (MU)",
}


def binding(label):
    """Preserve technical references and give the visual a separate business label."""
    if "." in label:
        entity, field = label.split(".")
        kind = "Column"
    else:
        entity, field, kind = MEASURES[label], label, "Measure"
    ref = {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": field}}
    return {
        "field": ref,
        "queryRef": entity + "." + field,
        "nativeQueryRef": field,
        "displayName": CAPTIONS.get(label, field[0].upper() + field[1:]),
    }


def ink(measure):
    """Use the measure in the active row or selection, including table totals."""
    return {"solid": {"color": {"expr": binding(measure)["field"]}}}


def navigation():
    """Keep active, inactive and hover positions distinguishable without outlines."""
    result = {"layout": props(orientation=literal(2), cellPadding=literal(4))}
    for state, bg, fg in [
        ("default", "#F0F1EF", SLATE),
        ("hover", "#E0EAF6", BLUE),
        ("selected", INK, "#FFFFFF"),
    ]:
        for group, values in [
            (
                "text",
                dict(
                    fontFamily=literal("Segoe UI Semibold"),
                    fontSize=literal(12),
                    fontColor=colour(fg),
                ),
            ),
            (
                "fill",
                dict(show=literal(True), fillColor=colour(bg), transparency=literal(0)),
            ),
            ("outline", dict(show=literal(False))),
        ]:
            result.setdefault(group, []).append(
                {"selector": {"id": state}, "properties": values}
            )
    return result


def reversal_filter():
    """Constrain just the investigation table. Page cards retain the entire selection."""
    column = {
        "Column": {
            "Expression": {"SourceRef": {"Source": "a"}},
            "Property": "revision_status",
        }
    }
    condition = {
        "In": {
            "Expressions": [column],
            "Values": [
                [literal(status)["expr"]] for status in ["To receivable", "To payable"]
            ],
        }
    }
    return {
        "filters": [
            {
                "name": "b7d08b02b63d46fba00a",
                "displayName": "Reversal directions",
                "field": binding("Audit.revision_status")["field"],
                "type": "Categorical",
                "howCreated": "User",
                "filter": {
                    "Version": 2,
                    "From": [{"Name": "a", "Entity": "Audit", "Type": 0}],
                    "Where": [{"Condition": condition}],
                },
            }
        ]
    }


class Page:
    """Compose native report elements on a 16:9 canvas with a persistent page navigator."""

    def __init__(self, index, name, subtitle, filters):
        self.key = hashlib.sha1(PAGES[index].encode()).hexdigest()[:20]
        self.folder = REPORT / "definition/pages" / self.key
        self.order = 0
        obj(
            self.folder / "page.json",
            D + "page/2.0.0",
            name=self.key,
            displayName=PAGES[index],
            displayOption="FitToPage",
            height=900,
            width=1600,
            objects={"background": props(color=colour(PAPER), transparency=literal(0))},
        )
        self.draw((24, 12, 1552, 44), "pageNavigator", "", objects=navigation())
        # Text remains native and editable. The scope line identifies the source snapshot.
        paragraphs = [
            {
                "textRuns": [
                    {
                        "value": t,
                        "textStyle": {
                            "fontFamily": "Segoe UI",
                            "fontSize": f"{pt}pt",
                            "fontWeight": weight,
                            "color": color,
                        },
                    }
                ]
            }
            for t, pt, weight, color in [
                (name, 21, "bold", INK),
                (subtitle, 12, "normal", SLATE),
            ]
        ]
        self.draw(
            (24, 66, 775, 86),
            "textbox",
            "",
            objects={"general": props(paragraphs=paragraphs)},
        )
        width = 780 // len(filters)
        for j, (label, field) in enumerate(filters):
            self.draw(
                (806 + j * width, 66, width - 10, 82),
                "slicer",
                label,
                {"Values": [field]},
                objects={
                    "data": props(mode=literal("Dropdown")),
                    "header": props(show=literal(False)),
                    "items": props(textSize=literal(11), fontColor=colour(INK)),
                    "selection": props(
                        singleSelect=literal(False),
                        selectAllCheckboxEnabled=literal(True),
                    ),
                },
            )

    def draw(
        self, box, kind, title, roles=None, objects=None, sort=None, filter_config=None
    ):
        """Write a bounded visual and keep tab order in reading order."""
        x, y, w, h = box
        self.order += 1
        ident = hashlib.sha1(f"{self.key}/{self.order}".encode()).hexdigest()[:20]
        container = {
            "background": props(show=literal(False)),
            "border": props(show=literal(False)),
        }
        if kind == "card" and not title:
            container["background"] = props(
                show=literal(True), color=colour("#EAF0F5"), transparency=literal(0)
            )
        if title:
            expr = (
                {"expr": binding(title[1:])["field"]}
                if title.startswith("@")
                else literal(title)
            )
            container["title"] = props(
                show=literal(True),
                text=expr,
                fontSize=literal(12),
                fontFamily=literal("Segoe UI Semibold"),
                fontColor=colour(INK),
                alignment=literal("center" if kind == "card" else "left"),
            )
        visual = {"visualType": kind, "visualContainerObjects": container}
        if objects:
            visual["objects"] = objects
        if roles:
            visual["query"] = {
                "queryState": {
                    role: {"projections": [binding(f) for f in fields]}
                    for role, fields in roles.items()
                    if fields
                }
            }
            if sort:
                visual["query"]["sortDefinition"] = {
                    "sort": [{"field": binding(sort[0])["field"], "direction": sort[1]}]
                }
            visual["drillFilterOtherVisuals"] = True
        obj(
            self.folder / "visuals" / ident / "visual.json",
            D + "visualContainer/2.2.0",
            name=ident,
            position=dict(
                x=x, y=y, width=w, height=h, z=self.order, tabOrder=self.order
            ),
            visual=visual,
            **({"filterConfig": filter_config} if filter_config else {}),
        )

    def summary(self, *items):
        """The classic card defines 0 as Auto and 1 as None. Preserve numeric measures."""
        counts = {
            "Revised",
            "Reversals",
            "To receivable",
            "To payable",
            "Matched supply MU",
            "Supply MU",
            "Shortage MU",
            "Grid days",
            "Passed",
            "Failures",
        }
        step = 1560 // len(items)
        for j, (label, field) in enumerate(items):
            color = {
                "Revision Cr": ink("Revision ink"),
                "To receivable": colour(BLUE),
                "To payable": colour(RUST),
                "Failures": ink("Control ink"),
            }.get(field, colour(INK))
            self.draw(
                (24 + j * step, 154, step - 8, 94),
                "card",
                label,
                {"Values": [field]},
                objects={
                    "labels": props(
                        fontSize=literal(22),
                        fontFamily=literal("Segoe UI Semibold"),
                        labelDisplayUnits=literal(1),
                        labelPrecision=literal(0 if field in counts else 2),
                        color=color,
                    ),
                    "categoryLabels": props(show=literal(False)),
                },
            )

    def insight(self, field):
        """A single filter-aware sentence gets its own row below the KPIs."""
        self.draw(
            (24, 256, 1552, 54),
            "card",
            "",
            {"Values": [field]},
            objects={
                "labels": props(
                    fontSize=literal(14),
                    fontFamily=literal("Segoe UI Semibold"),
                    color=(
                        ink("Control ink") if field == "Control note" else colour(INK)
                    ),
                ),
                "wordWrap": props(show=literal(True)),
                "categoryLabels": props(show=literal(False)),
            },
        )

    def chart(
        self,
        box,
        title,
        axis,
        values,
        kind="lineChart",
        tips=(),
        colors=(BLUE, SLATE),
        sort=None,
    ):
        """Use a common scale per plot and scope series styling by measure identity."""
        series = [
            {
                "properties": {"fill": colour(c)},
                "selector": {"metadata": binding(f)["queryRef"]},
            }
            for f, c in zip(values, colors)
        ]
        axis_style = dict(
            showAxisTitle=literal(False),
            fontFamily=literal("Segoe UI"),
            fontSize=literal(11),
            labelColor=colour(SLATE),
        )
        category = axis_style.copy()
        if kind != "lineChart":
            category.update(innerPadding=literal(45 if axis == "Audit.balance" else 32))
            if axis == "Audit.balance":
                category.update(maxMarginFactor=literal(42))
        objects = {
            "dataPoint": series,
            "legend": props(
                show=literal(len(values) > 1),
                position=literal("Top"),
                showTitle=literal(False),
                fontSize=literal(10),
                labelColor=colour(SLATE),
            ),
            "categoryAxis": props(**category),
            "valueAxis": props(
                **axis_style,
                gridlineColor=colour("#E1E4E2"),
                labelDisplayUnits=literal(1),
            ),
        }
        if kind == "lineChart":
            # Give an isolated date a visible marker even if there are no adjacent points.
            objects["lineStyles"] = [
                {
                    "selector": {"metadata": binding(f)["queryRef"]},
                    "properties": dict(
                        strokeWidth=literal(2),
                        lineStyle=literal(
                            "dashed" if i == 0 and len(values) > 1 else "solid"
                        ),
                        showMarker=literal(True),
                        markerSize=literal(4),
                    ),
                }
                for i, f in enumerate(values)
            ]
        self.draw(
            box,
            kind,
            title,
            {"Category": [axis], "Y": values, "Tooltips": tips},
            objects,
            sort or (axis, "Ascending"),
        )

    def ledger(self, box, title, columns, sort=None, *, reversals=False, totals=True):
        """Reserve room for scrollbars, wrap long labels and align amounts by column."""
        fields = list(columns)
        if sum(columns.values()) > box[2] - 24:
            raise ValueError(f"Column widths exceed the viewport: {title}")
        options = {
            "grid": props(
                gridVertical=literal(False),
                gridHorizontal=literal(True),
                gridHorizontalColor=colour(LINE),
                rowPadding=literal(4),
            ),
            "columnHeaders": props(
                fontFamily=literal("Segoe UI Semibold"),
                fontSize=literal(11),
                fontColor=colour(INK),
                backColor=colour("#E9ECEA"),
                wordWrap=literal(True),
                autoSizeColumnWidth=literal(False),
            ),
            "values": props(
                fontFamily=literal("Segoe UI"),
                fontSize=literal(11),
                fontColorPrimary=colour(INK),
                fontColorSecondary=colour(INK),
                backColorPrimary=colour("#FFFFFF"),
                backColorSecondary=colour("#F6F7F5"),
                wordWrap=literal(True),
            ),
            "total": props(
                totals=literal(totals),
                bold=literal(True),
                fontColor=colour(INK),
                backColor=colour("#E9EFF6"),
                fontSize=literal(11),
            ),
            "columnWidth": [],
            "columnFormatting": [],
        }
        for field, width in columns.items():
            selector = {"metadata": binding(field)["queryRef"]}
            options["columnWidth"].append(
                {"selector": selector, "properties": {"value": literal(width)}}
            )
            numeric = "." not in field and field != "Reversal direction"
            style = dict(
                alignment=literal("Right" if numeric else "Left"),
                styleHeader=literal(True),
                styleValues=literal(True),
                styleTotal=literal(True),
            )
            if numeric:
                style["labelDisplayUnits"] = literal(1)
            if field == "Revision Cr":
                style["fontColor"] = ink("Revision ink")
            if field in ["Failures", "Max error INR"]:
                style["fontColor"] = ink("Control ink")
            options["columnFormatting"].append(
                {"selector": selector, "properties": style}
            )
        self.draw(
            box,
            "tableEx",
            title,
            {"Values": fields},
            options,
            sort,
            filter_config=reversal_filter() if reversals else None,
        )


def report():
    """Keep separate geographical questions and expose the time coverage in each header."""
    s = Study()
    root = REPORT / "definition"
    obj(root / "version.json", D + "versionMetadata/1.0.0", version="2.0.0")
    theme = "GridFlex.json"
    content = json.dumps(
        dict(
            name="GridFlex",
            dataColors=[BLUE, RUST, SLATE, "#708DAA", "#825744"],
            foreground=INK,
            background=PAPER,
            tableAccent=BLUE,
            good=BLUE,
            bad=RUST,
            neutral=SLATE,
            visualStyles={
                "card": {
                    "*": {
                        "labels": [{"labelDisplayUnits": 1}],
                        "categoryLabels": [{"show": False}],
                    }
                }
            },
            textClasses={
                "title": {
                    "fontFace": "Segoe UI Semibold",
                    "color": INK,
                    "fontSize": 13,
                },
                "label": {"fontFace": "Segoe UI", "color": SLATE, "fontSize": 11},
            },
        ),
        indent=2,
    )
    write(REPORT / "StaticResources/RegisteredResources" / theme, content)
    write(ROOT / "themes" / theme, content)
    obj(
        root / "report.json",
        D + "report/2.0.0",
        themeCollection={
            "customTheme": dict(
                name=theme, reportVersionAtImport="5.55", type="RegisteredResources"
            )
        },
        resourcePackages=[
            dict(
                name="RegisteredResources",
                type="RegisteredResources",
                items=[dict(name=theme, path=theme, type="CustomTheme")],
            )
        ],
    )
    scope = f"SRPC   /   Southern buyers   /   {s.south}   /   Snapshot {s.asof}"
    filters = [("Buyer", "Buyer.State"), ("Week beginning", "Settlement.Monday")]
    pages = []

    def new(heading, caption=scope, slicers=filters):
        """Register each page once and keep the navigator aligned with the page list."""
        page = Page(len(pages), heading, caption, slicers)
        pages.append(page.key)
        return page

    p = new("01    Settlement exposure")
    p.summary(
        ("Original (₹ Cr)", "Original Cr"),
        ("Latest (₹ Cr)", "Latest Cr"),
        ("Net change (₹ Cr)", "Revision Cr"),
        ("Absolute change (₹ Cr)", "Absolute movement Cr"),
        ("Revised balances", "Revised"),
        ("Reversals", "Reversals"),
    )
    p.insight("Revision focus")
    # A dedicated change axis reveals revisions even when the level lines coincide.
    p.chart(
        (24, 324, 572, 252),
        "@Week trend title",
        "Settlement.Monday",
        ["Original Cr", "Latest Cr"],
        tips=["Revision Cr", "Absolute movement Cr", "Reversals"],
        colors=[SLATE, BLUE],
    )
    p.chart(
        (612, 324, 451, 252),
        "Weekly change (₹ Cr)",
        "Settlement.Monday",
        ["Revision decrease Cr", "Revision increase Cr"],
        "columnChart",
        ["Original Cr", "Latest Cr"],
        [BLUE, RUST],
    )
    p.chart(
        (1079, 324, 497, 252),
        "Absolute change by buyer (₹ Cr)",
        "Buyer.State",
        ["Absolute movement Cr"],
        "clusteredBarChart",
        ["Buyer share", "Revision Cr"],
        sort=("Absolute movement Cr", "Descending"),
    )
    p.ledger(
        (24, 588, 1552, 295),
        "Buyer exposure   /   Positive net is payable. Payable and receivable columns show magnitudes.",
        {
            "Buyer.State": 164,
            "Original Cr": 127,
            "Revision Cr": 118,
            "Latest Cr": 120,
            "Payable Cr": 119,
            "Receivable Cr": 132,
            "Absolute movement Cr": 163,
            "Buyer share": 139,
            "Revised": 99,
            "Revision rate": 123,
            "Reversals": 105,
        },
        ("Absolute movement Cr", "Descending"),
    )

    p = new(
        "02    Scheduling and daily netting",
        f"SRPC   /   {s.south}   /   Interval sample only {s.block_period}",
        filters
        + [
            (f"Assumed cut (%) · default {CUTS[1]*100:.0f}", "Sensitivity.ReductionPct")
        ],
    )
    p.summary(
        ("Scheduled (MU)", "Scheduled MU"),
        ("Actual (MU)", "Actual MU"),
        ("Daily WAPE · selection", "Daily WAPE"),
        ("Daily WAPE · matched", "Matched daily WAPE"),
        ("Interval WAPE", "Interval WAPE"),
        ("Hypothetical cut (₹ Cr)", "Scenario Cr"),
    )
    p.insight("Scheduling focus")
    p.chart(
        (24, 324, 813, 255),
        "@Schedule title",
        "Calendar.Date",
        ["Scheduled MU", "Actual MU"],
        tips=[
            "Variance MWh",
            "Absolute MWh",
            "Daily WAPE",
            "Gross INR per MWh",
            "Concentration",
        ],
        colors=[SLATE, BLUE],
    )
    p.chart(
        (853, 324, 723, 255),
        "@Interval coverage",
        "Hour.hour",
        ["Interval WAPE"],
        "clusteredColumnChart",
        ["Interval MWh"],
    )
    p.chart(
        (24, 598, 708, 285),
        "Actual less scheduled (MWh)",
        "Calendar.Date",
        ["Below schedule MWh", "Above schedule MWh"],
        "columnChart",
        [
            "Absolute MWh",
            "Original daily net Cr",
            "Rolling net Cr",
            "Scheduled MU",
            "Actual MU",
        ],
        [BLUE, RUST],
    )
    p.ledger(
        (748, 598, 828, 285),
        f"Buyer errors   /   Hypothetical cut applies to {ADDRESSABLE:.0%} of debits on the top fifth of days",
        {
            "Buyer.State": 144,
            "Daily WAPE": 109,
            "Over share": 118,
            "Under share": 118,
            "Max error MWh": 150,
            "Daily SD MWh": 146,
        },
        ("Daily WAPE", "Descending"),
    )

    p = new(
        "03    Weekly reconciliation", scope, filters + [("Result", "Audit.control")]
    )
    p.summary(
        ("Debit (₹ Cr)", "Gross debit Cr"),
        ("Less credit (₹ Cr)", "Gross credit Cr"),
        ("Plus adjustment (₹ Cr)", "Adjustments Cr"),
        ("Calculated (₹ Cr)", "Calculated Cr"),
        ("Published (₹ Cr)", "Original Cr"),
    )
    p.insight("Control note")
    p.chart(
        (24, 324, 660, 262),
        "Largest absolute residual against the limit (₹)",
        "Buyer.State",
        ["Max error INR", "Tolerance INR"],
        "clusteredBarChart",
        ["Passed", "Failures"],
        [BLUE, "#A7B2B7"],
        ("Max error INR", "Descending"),
    )
    p.ledger(
        (700, 324, 876, 262),
        "Checks by buyer   /   Each week is tested separately",
        {
            "Buyer.State": 147,
            "Balances": 94,
            "Passed": 83,
            "Failures": 90,
            "Pass rate": 104,
            "Max error INR": 166,
            "Tolerance INR": 107,
        },
        ("Max error INR", "Descending"),
    )
    p.ledger(
        (24, 602, 1552, 281),
        "Complete ledger   /   Residual = debit − credit + adjustment − original, in rupees. Revisions are separate.",
        {
            "Buyer.State": 143,
            "Settlement.Monday": 113,
            "Gross debit Cr": 94,
            "Gross credit Cr": 94,
            "Adjustments Cr": 108,
            "Calculated Cr": 112,
            "Original Cr": 100,
            "Difference INR": 95,
            "Max error INR": 120,
            "Audit.control": 133,
            "Latest Cr": 97,
            "Revision Cr": 99,
            "Audit.revision_status": 119,
        },
        ("Max error INR", "Descending"),
    )

    p = new(
        "04    Reversals and revision risk",
        scope,
        filters + [("Revision status", "Audit.revision_status")],
    )
    p.summary(
        ("To receivable", "To receivable"),
        ("To payable", "To payable"),
        ("Revision rate", "Revision rate"),
        ("Absolute change (₹ Cr)", "Absolute movement Cr"),
        ("Net change (₹ Cr)", "Revision Cr"),
    )
    p.insight("Reversal focus")
    p.chart(
        (24, 330, 672, 549),
        "@Direction title",
        "Audit.balance",
        ["Receivable endpoint", "Payable endpoint"],
        "barChart",
        ["Flip original Cr", "Flip latest Cr", "Reversal size Cr"],
        [BLUE, RUST],
        ("Reversal size Cr", "Descending"),
    )
    p.ledger(
        (716, 330, 860, 549),
        "Reversals only   /   Largest first   ·   All balances appear in Reconciliation",
        {
            "Audit.balance": 217,
            "Flip original Cr": 112,
            "Flip latest Cr": 104,
            "Revision Cr": 106,
            "Reversal size Cr": 99,
            "Reversal direction": 193,
        },
        ("Reversal size Cr", "Descending"),
        reversals=True,
        totals=False,
    )

    p = new(
        "05    Deviation intensity and supply",
        f"West   /   CEA {s.west}   /   CERC {s.matched}",
        [
            ("Western state", "West.state"),
            ("Report month", "MarketMonth.Period"),
            ("Supply status", "West.status"),
        ],
    )
    p.summary(
        ("Gross DSM (MU)", "Gross DSM MU"),
        ("Matched supply (MU)", "Matched supply MU"),
        ("DSM intensity", "DSM intensity"),
        ("CEA supply (MU)", "Supply MU"),
        ("CEA shortage (MU)", "Shortage MU"),
        ("National grid days", "Grid days"),
    )
    p.insight("Market coverage")
    p.chart(
        (24, 324, 614, 265),
        "@Market title",
        "West.state",
        ["DSM intensity"],
        "clusteredBarChart",
        ["Gross DSM MU", "Matched supply MU", "Matched shortage rate"],
        sort=("DSM intensity", "Descending"),
    )
    p.chart(
        (654, 324, 922, 265),
        "CEA   /   Monthly requirement less supply (MU)",
        "MarketMonth.Period",
        ["Supply gap MU"],
        "clusteredColumnChart",
        [
            "Supply MU",
            "Requirement MU",
            "Shortage MU",
            "Shortage rate",
            "Demand change",
        ],
        [SLATE],
    )
    p.ledger(
        (24, 609, 940, 270),
        "Matched months only   /   Negative net import indicates export",
        {
            "West.state": 146,
            "Intensity rank": 68,
            "Gross DSM MU": 119,
            "Matched supply MU": 110,
            "DSM intensity": 102,
            "Net import MU": 125,
            "Matched shortage MU": 112,
            "Matched shortage rate": 106,
        },
        ("Intensity rank", "Ascending"),
    )
    p.chart(
        (980, 609, 596, 270),
        "All India   /   Monthly mean of daily rates (₹/kWh)",
        "MarketMonth.Period",
        ["National daily rate"],
        tips=["National volume MU", "Grid days"],
        colors=[SLATE],
    )
    obj(
        root / "pages/pages.json",
        D + "pagesMetadata/1.0.0",
        pageOrder=pages,
        activePageName=pages[0],
    )


if __name__ == "__main__":
    model()
    report()
