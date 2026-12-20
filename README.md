# GridFlex India
## Electricity Market and Financial Settlement Analytics

A revised electricity account can turn a payable into a receivable. This analysis reconciles daily charges with weekly statements and identifies which buyers’ obligations changed before the financial close.

![Power BI overview showing weekly balances and revision movements by buyer](assets/powerbi/01-overview.png)

*Overview · With all southern buyers and weeks selected, the trend and buyer breakdown show where offsetting revisions conceal changes in exposure.*

## Key financial and operational findings

<!-- intro -->
Across **5 Southern Region buyers** and **36 weeks**, the net obligation fell by **₹32.93 crore**, from ₹1,495.92 crore to ₹1,462.99 crore.

Absolute changes across all **31 revised balances** totalled **₹166.49 crore**. The **9 reversals** accounted for **₹95.99 crore** of that movement. 7 switched to receivable and 2 to payable.
<!-- /intro -->

<!-- findings -->
| Question | Result |
|---|---|
| How often did accounts change? | 35 replacement entries affected 31 buyer-weeks. 4 balances changed more than once. |
| Which reversal was largest? | Karnataka, week of 18 May 2026. A ₹19.42 crore payable became a ₹4.40 crore receivable. |
| Did the original accounts reconcile? | 180 of 180 balances passed. The maximum absolute difference was ₹1.24 against a ₹1.605 allowance per buyer-week. |
| How much error does daily netting hide? | For 30 Nov – 6 Dec 2026, absolute error was 4.00% of scheduled energy across 3,360 intervals and 1.75% after daily netting. |
| Which western state had the highest deviation intensity? | Madhya Pradesh recorded gross deviation volume equal to 1.76% of supplied energy over Jan 2025 – Mar 2026. |

**Hypothetical sensitivity.** Reducing 25% of the debit value on each buyer’s 51 highest-debit days by 10% would reduce exposure by ₹37.00 crore if credits and adjustments stayed fixed. Realized savings are unknown.
<!-- /findings -->

[Executive memo](reports/Executive_Memo.pdf) · [Analytical report](reports/Analytical_Findings.pdf) · [Excel workbook](excel/GridFlex_Financial_Analysis.xlsx)

## Power BI dashboard gallery

The overview and four captures below show the [Windows-tested Desktop version](https://github.com/nitishbuilds/GridFlex-India-Electricity-Market-Financial-Settlement-Analytics/tree/3d5e307487903f528a2e6dced39a0218765d0a81/powerbi). The [current project](powerbi/GridFlex.pbip) revises the layout, ranking totals and shortage comparison. Its [verification record](docs/VERIFICATION.md) covers structural and numerical checks.

<details>
<summary><strong>Scheduling and Deviation Analysis</strong></summary>

For Karnataka in the week beginning 30 November 2026, daily netting reduces the measured scheduling error from 5.30% at 15-minute intervals to 2.21% by day.

![Karnataka scheduled and actual energy with hourly interval errors](assets/powerbi/02-scheduling.png)

</details>

<details>
<summary><strong>Financial Settlement Reconciliation</strong></summary>

Across all buyers, weeks and control results, the largest residual of ₹1.24 stays within the ₹1.605 rounding allowance per buyer-week.

![Weekly reconciliation of debit, credit and adjustments to published balances](assets/powerbi/03-reconciliation.png)

</details>

<details>
<summary><strong>Revision and Reversal Risk</strong></summary>

With all buyers, weeks and revision statuses selected, the chart isolates nine changes of direction alongside the broader settlement ledger.

![Receivable and payable endpoints for weekly reversals and the signed ledger](assets/powerbi/04-revision-risk.png)

</details>

<details>
<summary><strong>Electricity Market and Grid Performance</strong></summary>

With all three western states, months and supply statuses selected, Madhya Pradesh leads on deviation volume relative to supply over the 15 matched months.

![Western state intensity rankings with the state selector open and national grid rates by month](assets/powerbi/05-market-grid.png)

</details>

## Data sources and coverage

<!-- coverage -->
| Source | Coverage | Use |
|---|---|---|
| [SRPC](https://srpc.gov.in/en/commercials/) | 30 Mar – 6 Dec 2026 · 36 weeks | 1,260 daily buyer records, weekly accounts and one week of 15-minute observations |
| [CEA](https://cea.nic.in/) | Jan 2025 – Nov 2026 · 69 state-months | Western energy supply, shortages and peak demand by publication status |
| [CERC](https://www.cercind.gov.in/report_MM.html) | Jan 2025 – Mar 2026 · 455 national days | Western deviation settlement mechanism (DSM) volumes and national grid rates |

The snapshot uses publications observed by **19 Dec 2026**. The accounts establish obligations. Cash transfers and legal finality could not be verified. [WRPC](https://www.wrpc.gov.in/menu/DSM_342) indexes were unavailable. Western comparisons cover energy volumes without estimating financial obligations. The [source review](docs/FEASIBILITY.md) documents access limits and source rights.
<!-- /coverage -->

## Analytical methodology

Daily debits less credits plus signed adjustments are reconciled to each original buyer-week. Replacements apply only to the buyers named in each statement. The [version history](data/reporting/history.csv) preserves each step, while [the ledger](data/reporting/audit.csv) compares the original and latest obligations.

Scheduling error divides absolute deviations by scheduled energy over the same dates. Western deviation intensity uses gross DSM volume and supplied energy from common state-months. The [methods](docs/METHODS.md) and [executed notebook](notebooks/Settlement_review.ipynb) detail these calculations.

## Technology stack

Python validates and standardizes the publications. PostgreSQL [views](docs/SQL_QUESTIONS.md) reconcile balances and rank revisions. pandas, NumPy and SciPy support statistical analysis. Power Query imports the reviewed extracts, [DAX](powerbi/Measures.md) evaluates selections and Excel models sensitivity.

## Data quality and validation

[Automated checks](.github/workflows/availability.yml) verify source keys, coverage, financial signs, reconciliation and embedded report data. Scheduled publication checks stage new evidence separately from the historical snapshot. See the [technical overview](docs/TECHNICAL_OVERVIEW.md) and [source register](data/metadata/sources.json).

## Reproducibility and limitations

Extract the complete repository, open **powerbi/GridFlex.pbip** in Windows Power BI Desktop and select **Home → Refresh** with **DataRoot** blank. The snapshot requires no database or API key. See [Windows setup](powerbi/POWERBI_SETUP.md) and the [Python and PostgreSQL rebuild guide](docs/REPRODUCE.md).

Interval comparisons cover one week. The captured market table uses broader CEA coverage for shortage than for DSM intensity. The current report aligns both calculations to matched months and leaves the total rank blank. Its Desktop rendering and interactions have not been independently verified.
