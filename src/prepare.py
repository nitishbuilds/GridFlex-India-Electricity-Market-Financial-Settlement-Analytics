"""Extract dated and signed observations without distributing source tables."""

import re, io, zipfile
import fitz
import numpy as np
import pandas as pd
import openpyxl
from bs4 import BeautifulSoup
from src.acquire import RAW, register, save
from pathlib import Path

INPUT = Path("data/processed")
WEST = ["Madhya Pradesh", "Gujarat", "Maharashtra"]
SOUTH = ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu", "Telangana"]
FIRST = "2026-03-30"
LAST = "2026-11-30"


def content(key):
    """Verify cached bytes against their registered fingerprint."""
    import hashlib

    digest = register[key]["sha256"]
    body = (RAW / digest).read_bytes()
    if hashlib.sha256(body).hexdigest() != digest:
        raise ValueError(key)
    return body


def pages(key):
    """Unwrap split PDF lines and collapse repeating whitespace."""
    # A broken April PDF has an official companion archive containing the statement and blocks.
    if register[key]["format"] == "zip":
        with zipfile.ZipFile(io.BytesIO(content(key))) as z:
            if z.testzip():
                raise ValueError("CRC failure")
            summary = BeautifulSoup(
                z.read("Zip_Data/dsm2022_2026-04-19.html"), "html.parser"
            )
            lines = [" ".join(summary.stripped_strings)]
            for state in SOUTH:
                slug = state.lower().replace(" ", "")
                b = pd.read_csv(z.open(f"Zip_Data/commercial_dev2022_{slug}.csv"))
                if len(b) != 672 or b.record_id.nunique() != 672:
                    raise ValueError(slug)
                # Transform the 96 energy blocks into each equivalent day.
                for day, g in b.groupby("date"):
                    if len(g) != 96:
                        raise ValueError(day)
                    totals = g[
                        [
                            "sch_total",
                            "act_total",
                            "dev",
                            "Underdrawl_Charges",
                            "Overdrawl_Charges",
                            "Postfacto_Charges",
                        ]
                    ].sum()
                    lines.append(
                        state.upper()
                        + " "
                        + day
                        + " "
                        + " ".join(f"{n:.2f}" for n in totals)
                    )
            return lines
    with fitz.open(stream=content(key), filetype="pdf") as doc:
        return [" ".join(p.get_text().split()) for p in doc]


def west():
    """Read monthly comparison columns only, excluding cumulative fiscal columns."""
    rows = []
    market = []
    rates = []
    for key in sorted(register):
        if not re.search(r"\d{4}-\d\d$", key):
            continue
        month = key[-7:] + "-01"
        if key.startswith("CEA_"):
            kind = key.split("_")[1]
            # The May energy link actually opens a peak chart.
            if key == "CEA_energy_2026-05":
                register[key]["status"] = "wrong chart, recovered from CEA summary p39"
                continue
            texts = (
                pages(key)
                if register[key]["format"] == "pdf"
                else [
                    " ".join(
                        BeautifulSoup(content(key), "html.parser").stripped_strings
                    )
                ]
            )
            for i, t in enumerate(texts):
                label = kind
                if kind == "summary":
                    # Determine concept from headings rather than a fixed page offset.
                    if key == "CEA_summary_2026-05" and i == 38:
                        label = "energy"
                    elif (
                        re.search(
                            "Monthly Comparison of Power Supply Position", t, re.I
                        )
                        and "Provisional" in t
                    ):
                        label = (
                            "energy"
                            if "Energy Requirement" in t
                            else "peak" if "Peak Demand" in t else None
                        )
                    else:
                        continue
                if not label:
                    continue
                version = (
                    "revised"
                    if "revised" in t.lower()
                    else "provisional" if "provisional" in t.lower() else None
                )
                if not version or ("MU" if label == "energy" else "MW") not in t:
                    raise ValueError((key, i))
                for state in WEST:
                    match = re.search(
                        state + r"\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+", t, re.I
                    )
                    if not match:
                        raise ValueError((key, i, state))
                    need, met, gap = map(
                        lambda v: int(v.replace(",", "")), match.groups()
                    )
                    rows.append(
                        [
                            month,
                            state,
                            label,
                            version,
                            need,
                            met,
                            gap,
                            need - met - gap,
                            key,
                            i + 1,
                        ]
                    )
            register[key]["status"] = (
                "parsed"
                if any(r[-2] == key for r in rows)
                else "comparison unavailable"
            )
        if key.startswith("CERC"):
            # Title matching survives the change in table numbers in April 2025.
            book = openpyxl.load_workbook(
                io.BytesIO(content(key)), read_only=True, data_only=True
            )
            for sheet in book:
                title = str(sheet["A1"].value).upper()
                if "DSM" not in title:
                    continue
                if "VOLUME AND CHARGES" in title:
                    for row in sheet.values:
                        if hasattr(row[0], "date"):
                            rates.append([row[0].date(), *row[1:5], key])
                if "VOLUME OF ELECTRICITY" not in title:
                    continue
                direction = (
                    "export_mu"
                    if "EXPORTED" in title
                    else "import_mu" if "IMPORTED" in title else None
                )
                if not direction:
                    continue
                for row in sheet.values:
                    # Normalize one documented recurrent misspelling only.
                    state = str(row[0]).strip().replace("Maharashta", "Maharashtra")
                    if state in WEST:
                        market.append([month, state, direction, float(row[1])])
            register[key]["status"] = "parsed"
    # Use pivot, not pivot_table, to reject ambiguous business keys.
    panel = (
        pd.DataFrame(market, columns=["month", "state", "direction", "volume"])
        .pivot(index=["month", "state"], columns="direction", values="volume")
        .reset_index()
    )
    panel["net_import_mu"] = panel.import_mu - panel.export_mu
    panel["gross_mu"] = panel.import_mu + panel.export_mu
    panel.to_csv(INPUT / "market.csv", index=False)
    cea = pd.DataFrame(
        rows,
        columns="month state kind version need met gap residual source page".split(),
    )
    cea.to_csv(INPUT / "supply.csv", index=False)
    daily = pd.DataFrame(
        rates, columns="day volume_mu low high mean_rate source".split()
    )
    # Keep national price context separate from state charges.
    daily["spread"] = daily.high - daily.low
    daily.to_csv(INPUT / "national.csv", index=False)
    print("Supply, market and national rows:", len(cea), len(panel), len(daily))


def headers(text, week=None):
    """Read only drawee states with explicit payment direction and three signed legs."""
    for part in re.split(r"Deviation Sett(?:le|el)ment Account", text, flags=re.I)[1:]:
        if "Under drawl" not in part[:230]:
            continue
        start = (
            pd.to_datetime(re.search(r"From (\d+-\w+-\d{4})", part)[1], dayfirst=True)
            .date()
            .isoformat()
        )
        if week and start != week:
            raise ValueError((start, week))
        for state in SOUTH:
            match = re.search(
                state
                + r" +(-?[\d,]+) +(-?[\d,]+) +(-?[\d,]+) +([\d,]+) +(Payable|Receivable)",
                part,
            )
            if match:
                credit, debit, adjustment, final = [
                    int(n.replace(",", "")) for n in match.groups()[:4]
                ]
                # Reverse pool signs to express a positive obligation from the buyer perspective.
                net = final if match[5] == "Payable" else -final
                if net != -(credit + debit + adjustment):
                    raise ValueError((state, start, match[0]))
                yield start, state, net


def southern():
    """Retain original daily economics and whole-week replacements separately."""
    accounts = pd.read_csv("data/metadata/accounts.csv")
    details = []
    versions = []
    for row in accounts.itertuples():
        key = row.key
        if not re.fullmatch("SRPC_2026-..-..", key) or key[5:] < FIRST:
            continue
        text = " ".join(pages(key))
        week = key[5:]
        original = list(headers(text, week))
        if len(original) != 5:
            raise ValueError((key, original))
        versions.extend([*r, 0, row.posted, key] for r in original)
        for state in SOUTH:
            pattern = state.upper() + r" (\d{4}-\d\d-\d\d)" + r" (-?[\d,.]+)" * 6
            found = re.findall(pattern, text)
            if len(found) != 7:
                raise ValueError((key, state, len(found)))
            for day, *values in found:
                schedule, actual, deviation, credit, debit, adjustment = [
                    float(n.replace(",", "")) for n in values
                ]
                if abs(actual - schedule - deviation) > 0.011:
                    raise ValueError((state, day, values))
                # Use integer paise for aggregation and store debit-positive charges.
                details.append(
                    [
                        day,
                        state,
                        week,
                        schedule,
                        actual,
                        round(actual - schedule, 2),
                        round(-100 * debit),
                        round(100 * credit),
                        round(-100 * adjustment),
                    ]
                )
        register[key]["status"] = "parsed"
    # Reapply reviewed signed differences from the image-only June annex.
    original_map = {(w, s): net for w, s, net, *_ in versions}
    for x in pd.read_csv("data/metadata/june_bridge.csv").itertuples():
        versions.append(
            [
                x.week,
                x.state,
                original_map[x.week, x.state] + x.change_inr,
                1,
                "2026-06-23",
                "SRPC_revision_2026-06-23",
            ]
        )
    # December's partial revision applies only to explicitly named state-weeks.
    key = "SRPC_revision_2026-12-11"
    versions.extend([*r, 2, "2026-12-11", key] for r in headers(" ".join(pages(key))))
    daily = pd.DataFrame(
        details,
        columns="day state week schedule_mwh actual_mwh error_mwh debit_p credit_p adjustment_p".split(),
    )
    daily["net_p"] = daily.debit_p - daily.credit_p + daily.adjustment_p
    daily.sort_values(["day", "state"]).to_csv(INPUT / "operations.csv", index=False)
    pd.DataFrame(
        versions, columns="week state net_inr vintage posted source".split()
    ).sort_values(["week", "state", "vintage"]).to_csv(
        INPUT / "versions.csv", index=False
    )
    blocks(daily)


def blocks(daily):
    """Check one full ZIP against published daily figures before deriving time-of-day metrics."""
    result = []
    with zipfile.ZipFile(io.BytesIO(content("SRPC_blocks"))) as archive:
        if archive.testzip() is not None:
            raise ValueError("CRC error")
        for state in SOUTH:
            name = "commercial_dev2022_" + state.lower().replace(" ", "") + ".csv"
            d = pd.read_csv(archive.open(name))
            stamps = pd.to_datetime(d.date + " " + d.time).dt.tz_localize(
                "Asia/Kolkata"
            )
            if not pd.DatetimeIndex(stamps).equals(
                pd.date_range(LAST, periods=672, freq="15min", tz="Asia/Kolkata")
            ):
                raise ValueError(name)
            fields = d[
                [
                    "sch_total",
                    "act_total",
                    "dev",
                    "freq",
                    "Overdrawl_Charges",
                    "Underdrawl_Charges",
                    "Postfacto_Charges",
                ]
            ]
            if not np.isfinite(fields.to_numpy()).all() or not np.allclose(
                d.act_total - d.sch_total, d.dev, atol=0.001
            ):
                raise ValueError(f"Incomplete or inconsistent blocks: {state}")
            # These columns are interval energy already, as confirmed by the daily match.
            d["net"] = -(
                d.Overdrawl_Charges + d.Underdrawl_Charges + d.Postfacto_Charges
            )
            totals = d.groupby("date")[["sch_total", "act_total", "net"]].sum()
            official = (
                daily.query("state==@state and week==@LAST")
                .set_index("day")
                .sort_index()
            )
            delta = totals.to_numpy() - official[
                ["schedule_mwh", "actual_mwh", "net_p"]
            ].to_numpy() / [1, 1, 100]
            if (
                not np.isfinite(delta).all()
                or (np.abs(delta) > [0.006, 0.006, 0.016]).any()
            ):
                raise ValueError((state, delta))
            for hour, g in d.groupby(stamps.dt.hour):
                result.append(
                    [
                        state,
                        LAST,
                        hour,
                        len(g),
                        g.dev.abs().sum(),
                        g.sch_total.sum(),
                        g.net.sum(),
                        (g.dev > 0).sum(),
                        g.freq.mean(),
                    ]
                )
    pd.DataFrame(
        result,
        columns="state week hour blocks absolute_mwh schedule_mwh net_inr over_blocks mean_hz".split(),
    ).to_csv(INPUT / "hourly.csv", index=False)


def prepare():
    """Rebuild normalized extracts from the registered public documents."""
    INPUT.mkdir(exist_ok=True)
    west()
    southern()
    save()
