# Open GridFlex on Windows

Use the **current monthly 64-bit Power BI Desktop for Windows** from [Microsoft](https://www.microsoft.com/en-us/download/details.aspx?id=58494). The project requires [PBIP projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview), [enhanced PBIR reports](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) and [TMDL semantic models](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset). Use the standard Desktop edition. Report Server builds may lag these features. The oldest compatible build has not been established.

The project contains an **embedded historical snapshot**. Local viewing needs no Python, PostgreSQL, Power BI service workspace or API credentials. The [release checks](../docs/VERIFICATION.md) cover file structure and data. The preceding release was opened and tested on Windows. Use a fresh extraction to verify the revised report. Keep the previous folder and any local changes separate.

## First opening

1. In Desktop, check **Help → About** for the build. Under **File → Options and settings → Options → Preview features**, enable Power BI Project (.pbip) save, enhanced report format (PBIR) and TMDL model storage if these options are shown. Restart Desktop after changes. Newer builds may include features by default.
2. Open the [repository](https://github.com/nitishbuilds/GridFlex-India-Electricity-Market-Financial-Settlement-Analytics). Select **Code → Download ZIP** on main. Right-click the ZIP, choose **Extract All** and use a short local folder. Rename the long outer folder to GridFlex if needed.
3. Open the extracted folder containing README.md. Keep **data** and **powerbi** together. Inside **powerbi**, keep **GridFlex.pbip**, **GridFlex.Report**, **GridFlex.SemanticModel** and **themes** beside one another. The report uses a relative link to the model.
4. Double-click [GridFlex.pbip](GridFlex.pbip), or choose **Open with → Microsoft Power BI Desktop**. A single downloaded PBIP file or GitHub's file viewer cannot open the report by itself.
5. Select **Home → Refresh** and wait for the model to load. Leave **DataRoot** empty. The import reads embedded CSV bytes. This refresh repeats the reviewed snapshot. It does not contact the publishers.
6. Choose **View → Page view → Fit to page**. Start with Overview and compare the unfiltered amounts below. Keep an unchanged copy before saving native edits.

### Optional CSV mode

Use this only for a local copy of the reporting extracts. In **Home → Transform data → Manage parameters**, set the text parameter **DataRoot** to the complete absolute path of the extracted **data** folder. Copy the path from Explorer, remove surrounding quotes, replace backslashes with forward slashes and remove the final slash. The folder must contain both **reporting** and **processed**. Choose **Close & Apply**, then **Refresh**. To revert, clear the value, apply and refresh again.

In Power Query, inspect **Dispatch**, **Audit**, **History**, **West**, **National** and **Hour**. The final step assigns dates, numeric types and text. A missing market observation stays null. The six inputs are [dispatch](../data/reporting/dispatch.csv), [audit](../data/reporting/audit.csv), [history](../data/reporting/history.csv), [western](../data/reporting/western.csv), [grid](../data/reporting/grid.csv) and [hourly](../data/processed/hourly.csv). A CSV refresh leaves the embedded copy and fixed publication captions unchanged. Rebuild the project for a new release.

## Verify the model

Open **Model view**. Check eleven active single-direction relationships. Look for a **1** on the dimension and a **\*** on the fact. No fact should filter another fact. Sensitivity is intentionally disconnected.

| Dimension | Filters | Fact grain |
|---|---|---|
| Buyer.State and Settlement.Monday | Audit, History, Dispatch, Hour | One buyer per week, per week and version, per day, or per week and IST clock hour respectively |
| Calendar.Date | Dispatch | One daily observation per buyer. Calendar spans complete years. |
| MarketMonth.Period | West and National | One western state-month or one national day mapped to its month |

Open the **Data** pane and expand Audit. Select the calculator icon for **Latest Cr** to inspect its formula in the formula bar. Compare it and **Revision Cr** with the [DAX reference](Measures.md). Audit contains one signed balance pair per buyer-week. History contains successive publications. Summing all versions would double count replaced obligations. Technical source columns are hidden in report view.

## Test the five pages

Use **Ctrl + click** on the top navigator while editing, or click a page tab. Slicers are local to each page. Click the eraser on a slicer's header when available or reopen the dropdown and deselect the item. Click empty canvas to remove chart selections. Clear page and report filters in the Filters pane as well. Reopen the original project without saving if an edit changes the starting view.

1. **Overview** · Look for 1,495.92 and 1,462.99 on the cards, with ₹ Cr in their titles. Check the top two buyers’ share against the table below. Select Karnataka alone and expect ₹381.16 crore latest. Inspect a weekly change, hover over the trend and clear selections.
2. **Scheduling** · Unfiltered, the scheduled and actual cards should show 153,539.23 and 153,300.68 MU. Choose 15% and check ₹55.50 crore hypothetical impact. Clear the cut. Select the week of 30 November and expect 1.75% daily and 4.00% interval WAPE. Add Karnataka and expect 2.21% and 5.30%. Inspect the daily variance bars. Choose an earlier week alone and check for blank interval results. Clear filters.
3. **Reconciliation** · Check 180 passed and zero failures. The largest residual of ₹1.24 is ₹0.365 below the ₹1.605 allowance. Compare a buyer-week’s original, latest and signed difference to the ledger. The residual checks the original only.
4. **Revision risk** · With all filters clear, confirm nine detail rows, ₹166.49 crore absolute movement across all balances and −₹32.93 crore net change. Select Karnataka and 18 May 2026. Expect “1 reversal” and ₹19.42 crore payable becoming ₹4.40 crore receivable. Clear both filters. Try each direction separately, then select Unrevised and check the empty state. Reconciliation provides all buyer-weeks.
5. **Market & grid** · Verify a blank total rank, Madhya Pradesh first at 1.76% and Gujarat first when Madhya Pradesh is excluded. Check 15 comparable months and 23 CEA months before filtering. Matched shortage is 71 MU against 584,270 MU requirement. All CEA months include 490 MU shortage. The chart shows requirement less supply, which differs from published shortage by 1 MU in the matched period due to a source rounding discrepancy. Select May 2026 to verify that supply remains while DSM and national data are unavailable. National observations should respond to month only.

Check the cards for unwanted K or M suffixes and the ledgers for clipping at Fit to page and Actual size. The headings carry the units. In the matched table a small positive shortage can round to 0.00%, so read the MU amount alongside the rate.

## Independent expected values

The [verification script](../src/release.py) uses [processed source tables](../data/processed) and groups the original statement history independently of the DAX model. **All** means no active selection. Matched measures restrict dates internally. Cr means ₹ crore, MU means million kWh. Positive balances are payable and negative balances receivable. Payable and receivable totals are magnitudes. Use full precision before rounding.

<!-- evidence -->
| Measure | Expected | Period | Evidence | Calculation | Selection |
|---|---:|---|---|---|---|
| Original | 1,495.92 Cr | 30 Mar – 6 Dec 2026 | versions | Sum first balances | All |
| Latest | 1,462.99 Cr | 30 Mar – 6 Dec 2026 | versions | Sum last balances | All |
| Revision | −32.93 Cr | 30 Mar – 6 Dec 2026 | versions | Latest less original | All |
| Absolute movement | 166.49 Cr | 30 Mar – 6 Dec 2026 | versions | Sum absolute changes per key | All |
| Payable | 1,586.11 Cr | 30 Mar – 6 Dec 2026 | versions | Positive latest | All |
| Receivable | 123.12 Cr | 30 Mar – 6 Dec 2026 | versions | Magnitude of negative latest | All |
| Revised | 31 / 180 · 17.22% | 30 Mar – 6 Dec 2026 | versions | Keys with replacements / all keys | All |
| Reversals | 9 (7 to receivable, 2 to payable) | 30 Mar – 6 Dec 2026 | versions | Strict sign changes | All |
| Gross debit | 2,624.39 Cr | 30 Mar – 6 Dec 2026 | operations | Sum debit_p in paise, convert to crore | All |
| Gross credit | 1,170.91 Cr | 30 Mar – 6 Dec 2026 | operations | Sum credit_p in paise, convert to crore | All |
| Adjustments | 42.43 Cr | 30 Mar – 6 Dec 2026 | operations | Sum adjustment_p in paise, convert to crore | All |
| Calculated | 1,495.92 Cr | 30 Mar – 6 Dec 2026 | operations | Sum net_p in paise, convert to crore | All |
| Difference | ₹1.49 | 30 Mar – 6 Dec 2026 | operations + versions | Daily sum less first weekly balance | All |
| Max error | ₹1.24 | 30 Mar – 6 Dec 2026 | operations + versions | Largest absolute residual | All |
| Passed | 180 · 100.00% | 30 Mar – 6 Dec 2026 | operations + versions | Absolute residual ≤ ₹1.605 | All |
| Scheduled | 153,539.23 MU | 30 Mar – 6 Dec 2026 | operations | Sum schedule_mwh / 1,000 | All |
| Actual | 153,300.68 MU | 30 Mar – 6 Dec 2026 | operations | Sum actual_mwh / 1,000 | All |
| Daily WAPE | 2.00% | 30 Mar – 6 Dec 2026 | operations | Sum absolute daily errors / total schedule | All |
| Matched daily WAPE | 1.75% | 30 Nov – 6 Dec 2026 | operations | Sum absolute daily errors / total schedule | All |
| Interval WAPE | 4.00% | 30 Nov – 6 Dec 2026 | hourly | Sum absolute block errors / total schedule | All |
| Scenario | 18.50 Cr | 30 Mar – 6 Dec 2026 | operations | Highest fifth of debit days per buyer × 25% × cut | Cut 5% |
| Scenario | 37.00 Cr | 30 Mar – 6 Dec 2026 | operations | Highest fifth of debit days per buyer × 25% × cut | Cut 10% |
| Scenario | 55.50 Cr | 30 Mar – 6 Dec 2026 | operations | Highest fifth of debit days per buyer × 25% × cut | Cut 15% |
| Largest two contributors | 96.94% | 30 Mar – 6 Dec 2026 | versions | Karnataka + Telangana / total absolute movement | All |
| Original → latest | 19.42 Cr → −4.40 Cr | 2026-05-18 | versions | Compare endpoints | Karnataka |
| Gross DSM | 8,616.16 MU | Jan 2025 – Mar 2026 | market | Sum import and export magnitudes | All |
| Matched supply | 584,200 MU | Jan 2025 – Mar 2026 | market + supply | Sum energy met for matching months | All |
| Matched shortage | 71 MU | Jan 2025 – Mar 2026 | market + supply | Published gaps in matched months | All |
| Matched shortage rate | 0.01% | Jan 2025 – Mar 2026 | market + supply | Published gaps / requirement in matched months | All |
| DSM intensity | 1.47% | Jan 2025 – Mar 2026 | market + supply | Gross DSM / matched supply | All |
| DSM intensity | 1.71% | Jan 2025 – Mar 2026 | market + supply | Gross DSM / matched supply | Gujarat |
| DSM intensity | 1.76% | Jan 2025 – Mar 2026 | market + supply | Gross DSM / matched supply | Madhya Pradesh |
| DSM intensity | 1.15% | Jan 2025 – Mar 2026 | market + supply | Gross DSM / matched supply | Maharashtra |
| Supply | 921,572 MU | Jan 2025 – Nov 2026 | supply | Sum energy met, prefer revised | All |
| Shortage | 490 MU | Jan 2025 – Nov 2026 | supply | Sum published energy gaps | All |
| Grid days | 455 | Jan 2025 – Mar 2026 | national | Distinct national dates | All |
| National daily rate | ₹4.53/kWh | Jan 2025 – Mar 2026 | national | Mean of daily rates | All |
<!-- /evidence -->

Some figures are totals or tooltip measures. To inspect a measure in isolation, add a temporary card to a copy of the project, drag the measure onto it and clear the filters. In Excel, **Scenario Assumptions** B6 and B7 control the fraction and cut. Change B7 to 15% and compare **Financial Sensitivity** C5. Restore the default 10% afterward.

## Save, export and capture

- After verifying the model, use **File → Save As** and select **Power BI files (.pbix)** if offered. Save outside the extracted project. Reopen that copy and check the totals. If conversion is unavailable, keep the working PBIP folders.
- Clear selections and use **File → Export → Export to PDF**. Inspect each page for clipping and unexpected filters. Give this native export a distinct filename to preserve the independent analytical PDF.
- Follow the [screenshot guide](../assets/powerbi/README.md) for the five file names. Include the Desktop version and date when recording results.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Unrecognized project or schema | Update standard Desktop, enable available features and restart. Extract the full ZIP to a shorter path. Check for an extra nested folder or renamed item. |
| Model opens empty | Choose Refresh, inspect Power Query for the first failed step and verify DataRoot is blank. Check the status of Close & Apply. |
| File missing, credentials or privacy prompt | Recheck the local path in CSV mode and file access in Data source settings. Use the correct privacy level. Keep privacy protections enabled. For snapshot viewing clear DataRoot and reopen a fresh copy. |
| Wrong totals or blank charts | Clear slicers and chart selections. Check period coverage and that filters use the indicated dimensions. Compare the unfiltered original project to the table before editing formulas. |
| Broken visual, navigation or formula | Try the page tabs, record the build, page and exact error details and compare the project with an untouched extraction. Check field names against Measures.md. Avoid saving a failed conversion over the source. |
