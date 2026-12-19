"""Generate a portable Import model and schema-addressable report definitions."""

from pathlib import Path
import base64, gzip, json, hashlib
import pandas as pd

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
    Bytes = if DataRoot = "" then Frozen else File.Contents(DataRoot & "/{relative}.csv"),
    Parsed = Csv.Document(Bytes, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Names = Table.PromoteHeaders(Parsed),
    Clean = Table.ReplaceValue(Names, "", null, Replacer.ReplaceValue, Table.ColumnNames(Names)),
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
        lines.extend(["", f"\tmeasure '{label}' = {expr}", "\t\tformatString: " + fmt])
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
        if typ == "dateTime":
            lines.append("\t\tformatString: yyyy-MM-dd")
        if name == "Calendar" and field == "Date":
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
            "ref table " + n for n in [*TABLES, "Buyer", "Calendar", "Sensitivity"]
        ),
    )
    # Restrict cross-filtering to single-direction dimension relationships.
    relations = []
    for fact, col in [
        ("Dispatch", "day"),
        ("Audit", "week"),
        ("History", "week"),
        ("West", "month"),
        ("Hour", None),
    ]:
        for field, target in [("state", "Buyer.State"), (col, "Calendar.Date")]:
            if not field or (fact == "West" and field == "state"):
                continue
            relations.append(
                f"relationship {fact}_{field}\n\tfromColumn: {fact}.'{field}'\n\ttoColumn: {target}\n\tcrossFilteringBehavior: oneDirection"
            )
    write(folder / "relationships.tmdl", "\n\n".join(relations))
    table(
        "Buyer",
        {"State": "string"},
        'Table.RenameColumns(Table.Distinct(Table.SelectColumns(Dispatch, {"state"})), {{"state","State"}})',
        [],
    )
    table(
        "Calendar",
        {"Date": "dateTime", "Month": "string"},
        'let\n    Dates = Table.FromColumns({List.Dates(#date(2025,1,1),730,#duration(1,0,0,0))},{"Date"}),\n    Typed = Table.TransformColumnTypes(Dates,{{"Date",type datetime}})\nin\n    Table.AddColumn(Typed,"Month", each DateTime.ToText([Date],"yyyy-MM"), type text)',
        [],
    )
    table(
        "Sensitivity",
        {"ReductionPct": "int64"},
        "#table(type table [ReductionPct=Int64.Type], {{5},{10},{15}})",
        [],
    )
    num = "#,0.00;(#,0.00);0.00"
    pct = "0.00%"
    # Signed finance measures distinguish daily originals from observed restatements.
    calculations = {
        "Dispatch": {
            "Scheduled MU": "SUM(Dispatch[schedule_mwh])/1000",
            "Actual MU": "SUM(Dispatch[actual_mwh])/1000",
            "Daily WAPE": "DIVIDE(SUM(Dispatch[absolute_mwh]),SUM(Dispatch[schedule_mwh]))",
            "Over share": "DIVIDE(CALCULATE(COUNTROWS(Dispatch),Dispatch[error_mwh]>0),COUNTROWS(Dispatch))",
            "Under share": "DIVIDE(CALCULATE(COUNTROWS(Dispatch),Dispatch[error_mwh]<0),COUNTROWS(Dispatch))",
            "Debit Cr": "SUM(Dispatch[payable])/1e7",
            "Credit Cr": "SUM(Dispatch[receivable])/1e7",
            "Adjustment Cr": "SUM(Dispatch[adjustment])/1e7",
            "Daily net Cr": "SUM(Dispatch[net])/1e7",
            "Gross INR per MWh": "DIVIDE(SUM(Dispatch[exposure]),SUM(Dispatch[actual_mwh]))",
            "Rolling seven days Cr": "CALCULATE([Daily net Cr],DATESINPERIOD('Calendar'[Date],MAX('Calendar'[Date]),-7,DAY))",
            "Daily error SD": "STDEV.S(Dispatch[error_mwh])",
            "Top days share": "DIVIDE(CALCULATE([Debit Cr],Dispatch[cost_rank]<=51),[Debit Cr])",
            "Debit rank": "RANKX(ALLSELECTED(Buyer[State]),[Debit Cr],,DESC,Dense)",
            "Scenario Cr": "VAR Cut = SELECTEDVALUE(Sensitivity[ReductionPct],10) RETURN CALCULATE([Debit Cr],Dispatch[cost_rank]<=51)*0.25*Cut/100",
        },
        "Audit": {
            "Latest Cr": "SUM(Audit[latest])/1e7",
            "Original Cr": "SUM(Audit[original])/1e7",
            "Change Cr": "[Latest Cr]-[Original Cr]",
            "Absolute Cr": "SUMX(Audit,ABS(Audit[change_inr]))/1e7",
            "Changed weeks": "COUNTROWS(FILTER(Audit,Audit[revisions]>0))",
            "Mean posting lag": "AVERAGEX(FILTER(Audit,Audit[revisions]>0),Audit[lag_days])",
            "Holds": "COALESCE(COUNTROWS(FILTER(Audit,ABS(Audit[difference])>1.605)),0)",
            "Max residual INR": "MAXX(Audit,ABS(Audit[difference]))",
        },
        "West": {
            "Gross DSM MU": "SUM(West[gross_mu])",
            "Shortage MU": "SUM(West[shortage_mu])",
            "Peak MW": "MAX(West[peak_mw])",
            "Peak served MW": "MAX(West[served_mw])",
            "Supply MU": "SUM(West[supplied_mu])",
            "Requirement MU": "SUM(West[required_mu])",
            "Revision MU": "SUM(West[revision_mu])",
            "DSM intensity": "DIVIDE([Gross DSM MU],SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[supplied_mu]))",
        },
        "Hour": {
            "Block WAPE": "DIVIDE(SUM('Hour'[absolute_mwh]),SUM('Hour'[schedule_mwh]))"
        },
        "History": {"Step Cr": "SUM(History[step_inr])/1e7"},
    }
    for name, path in TABLES.items():
        measures = [
            (k, v, pct if "share" in k or "WAPE" in k or "intensity" in k else num)
            for k, v in calculations[name].items()
        ]
        table(name, *source(name, path), measures)
    write(
        ROOT / "Measures.md",
        "# Explicit measures\n\n"
        + "\n".join(
            f"## {name}\n\n"
            + "\n".join(f"- **{k}** → `{v}`" for k, v in m.items())
            + "\n"
            for name, m in calculations.items()
        ),
    )


def binding(label):
    """Bind each role to a model column or explicit DAX measure."""
    if "." in label:
        entity, prop = label.split(".")
        kind = "Column"
    else:
        entity, prop, kind = MEASURES[label], label, "Measure"
    return {
        "field": {
            kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}
        },
        "queryRef": entity + "." + prop,
    }


def render(folder, title, x, y, width, height, kind, axis, *values):
    """Lay out aligned visuals with an accessible title and explicit data roles."""
    ident = hashlib.sha1((folder.name + title).encode()).hexdigest()[:20]
    roles = {}
    if axis:
        roles["Values" if kind == "slicer" else "Category"] = [axis]
    if values:
        roles["Values" if kind in ["tableEx", "card"] else "Y"] = values
    query = {
        key: {"projections": [binding(item) for item in items]}
        for key, items in roles.items()
    }

    def literal(value):
        """Express a PBIR literal without relying on implicit types."""
        return {"expr": {"Literal": {"Value": value}}}

    visual = {
        "visualType": kind,
        "query": {"queryState": query},
        "visualContainerObjects": {
            "title": [
                {
                    "properties": {
                        "show": literal("true"),
                        "text": literal("'" + title + "'"),
                        "fontSize": literal("12D"),
                    }
                }
            ]
        },
    }
    obj(
        folder / "visuals" / ident / "visual.json",
        D + "visualContainer/2.2.0",
        name=ident,
        position=dict(
            x=x, y=y, width=width, height=height, z=y * 100 + x, tabOrder=y * 100 + x
        ),
        visual=visual,
    )


def report():
    """Compose five question-led pages with explicit geographical and vintage scope."""
    root = REPORT / "definition"
    obj(root / "version.json", D + "versionMetadata/1.0.0", version="2.0.0")
    theme = "GridFlex.json"
    write(
        REPORT / "StaticResources/RegisteredResources" / theme,
        json.dumps(
            dict(
                name="GridFlex",
                dataColors=["#087B78", "#193B59", "#CE753B", "#4479A1", "#866B94"],
                foreground="#122F49",
                background="#FFFFFF",
                tableAccent="#087B78",
            ),
            indent=2,
        ),
    )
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
    pages = [
        (
            "Executive overview",
            ["Scheduled MU", "Actual MU", "Daily WAPE", "Latest Cr"],
            [
                (
                    "Original daily flows · INR crore",
                    "clusteredColumnChart",
                    "Calendar.Month",
                    "Debit Cr",
                    "Credit Cr",
                ),
                (
                    "Latest net by buyer · INR crore",
                    "barChart",
                    "Buyer.State",
                    "Latest Cr",
                ),
                (
                    "MP and peers · Jan 2025–Mar 2026",
                    "tableEx",
                    None,
                    "West.state",
                    "Gross DSM MU",
                    "DSM intensity",
                ),
                (
                    "Southern buyers · weekly close",
                    "tableEx",
                    None,
                    "Buyer.State",
                    "Debit Cr",
                    "Credit Cr",
                    "Latest Cr",
                    "Change Cr",
                ),
            ],
        ),
        (
            "Scheduling performance",
            ["Daily WAPE", "Over share", "Under share", "Daily error SD"],
            [
                (
                    "Scheduled and actual · MU",
                    "lineChart",
                    "Calendar.Month",
                    "Scheduled MU",
                    "Actual MU",
                ),
                (
                    "Daily cancellation risk · WAPE",
                    "barChart",
                    "Buyer.State",
                    "Daily WAPE",
                ),
                (
                    "Interval error · 30 Nov–6 Dec · IST hour",
                    "clusteredColumnChart",
                    "Hour.hour",
                    "Block WAPE",
                ),
                (
                    "Daily review · INR crore",
                    "tableEx",
                    None,
                    "Dispatch.day",
                    "Daily WAPE",
                    "Daily net Cr",
                    "Debit Cr",
                ),
            ],
        ),
        (
            "Financial settlement audit",
            ["Debit Cr", "Credit Cr", "Adjustment Cr", "Max residual INR"],
            [
                (
                    "Trailing 7-day net · INR crore",
                    "lineChart",
                    "Calendar.Date",
                    "Rolling seven days Cr",
                ),
                (
                    "51 largest debit days per buyer · share",
                    "barChart",
                    "Buyer.State",
                    "Top days share",
                ),
                (
                    "Weekly reconciliation · INR crore",
                    "tableEx",
                    None,
                    "Audit.week",
                    "Original Cr",
                    "Latest Cr",
                    "Change Cr",
                    "Max residual INR",
                ),
                (
                    "Buyer risk · normalized and ranked",
                    "tableEx",
                    None,
                    "Buyer.State",
                    "Debit rank",
                    "Gross INR per MWh",
                    "Top days share",
                    "Holds",
                ),
            ],
        ),
        (
            "Revision and risk",
            ["Original Cr", "Latest Cr", "Change Cr", "Absolute Cr"],
            [
                (
                    "Balances before and after · INR crore",
                    "clusteredColumnChart",
                    "Buyer.State",
                    "Original Cr",
                    "Latest Cr",
                ),
                (
                    "Revision steps · posting date",
                    "tableEx",
                    None,
                    "History.posted",
                    "History.week",
                    "History.state",
                    "Step Cr",
                ),
                (
                    "Changes and posting delays · days",
                    "tableEx",
                    None,
                    "Buyer.State",
                    "Changed weeks",
                    "Mean posting lag",
                    "Change Cr",
                    "Holds",
                ),
                (
                    "Sensitivity · 25% of top debits · INR crore",
                    "tableEx",
                    None,
                    "Sensitivity.ReductionPct",
                    "Scenario Cr",
                ),
            ],
        ),
        (
            "Historical grid monitor",
            ["Requirement MU", "Supply MU", "Shortage MU", "Peak MW"],
            [
                (
                    "Monthly maximum across selected states · MW",
                    "lineChart",
                    "Calendar.Month",
                    "Peak MW",
                    "Peak served MW",
                ),
                (
                    "Energy not supplied · MU",
                    "clusteredColumnChart",
                    "Calendar.Month",
                    "Shortage MU",
                ),
                (
                    "Monthly status · November provisional",
                    "tableEx",
                    None,
                    "West.month",
                    "West.status",
                    "Shortage MU",
                    "Revision MU",
                ),
                (
                    "DSM volume through March 2026 · MU",
                    "lineChart",
                    "Calendar.Month",
                    "Gross DSM MU",
                ),
            ],
        ),
    ]
    order = []
    for i, (name, cards, charts) in enumerate(pages):
        key = hashlib.sha1(name.encode()).hexdigest()[:20]
        order.append(key)
        folder = root / "pages" / key
        obj(
            folder / "page.json",
            D + "page/2.0.0",
            name=key,
            displayName=name,
            displayOption="FitToPage",
            height=780,
            width=1320,
        )
        scope = (
            "CEA · Jan 2025–Nov 2026 · historical"
            if i == 4
            else "SRPC · 30 Mar–6 Dec 2026"
        )
        render(
            folder,
            scope,
            12,
            12,
            300,
            136,
            "slicer",
            "West.state" if i == 4 else "Buyer.State",
        )
        for j, field in enumerate(cards):
            if i == 3 and j == 3:
                render(
                    folder,
                    "Reduction % · default 10",
                    324 + j * 248,
                    12,
                    238,
                    136,
                    "slicer",
                    "Sensitivity.ReductionPct",
                )
            else:
                render(folder, field, 324 + j * 248, 12, 238, 136, "card", None, field)
        for j, chart in enumerate(charts):
            render(
                folder,
                chart[0],
                12 + (j % 2) * 654,
                160 + 310 * (j // 2),
                642,
                298,
                *chart[1:],
            )
    obj(
        root / "pages/pages.json",
        D + "pagesMetadata/1.0.0",
        pageOrder=order,
        activePageName=order[0],
    )


if __name__ == "__main__":
    model()
    report()
