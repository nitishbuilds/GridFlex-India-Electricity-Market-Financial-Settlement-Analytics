# GridFlex India
## Electricity Market and Financial Settlement Analytics

Electricity settlement revisions can turn a buyer’s payable into a receivable. For a finance team closing the books, the net change alone can hide which obligations need to be restated.

<!-- intro -->
Across **5 Southern Region buyers** and **36 weeks**, the net obligation fell by **₹32.93 crore**, from ₹1,495.92 crore to ₹1,462.99 crore.

Absolute changes across all **31 revised balances** totalled **₹166.49 crore**. The **9 reversals** accounted for **₹95.99 crore** of that movement. 7 switched to receivable and 2 to payable.
<!-- /intro -->

[Executive memo](reports/Executive_Memo.pdf) · [Analytical report](reports/Analytical_Findings.pdf) · [Excel workbook](excel/GridFlex_Financial_Analysis.xlsx) · [Power BI project](powerbi/GridFlex.pbip) · [Windows setup](powerbi/POWERBI_SETUP.md)

![Weekly balances that switched between payable and receivable, with original and latest amounts in ₹ crore](assets/page4.png)

*Independent Python exhibit from the [settlement ledger](data/reporting/audit.csv). Arrows run from the original balance to the latest observed balance. Blue indicates a receivable and orange a payable.*

## Key findings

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

## Analytical report

The [five-page report](reports/Analytical_Findings.pdf) and the figures below were produced with Python and Matplotlib. The [interactive Power BI report](powerbi) uses the same reviewed data.

[Settlement bridge](assets/page1.png) · [Scheduling errors](assets/page2.png) · [Reconciliation](assets/page3.png) · [Direction changes](assets/page4.png) · [Western market](assets/page5.png)

## Sources and coverage

<!-- coverage -->
| Source | Coverage | Use |
|---|---|---|
| [SRPC](https://srpc.gov.in/en/commercials/) | 30 Mar – 6 Dec 2026 · 36 weeks | 1,260 daily buyer records, weekly accounts and one week of 15-minute observations |
| [CEA](https://cea.nic.in/) | Jan 2025 – Nov 2026 · 69 state-months | Western energy supply, shortages and peak demand by publication status |
| [CERC](https://www.cercind.gov.in/report_MM.html) | Jan 2025 – Mar 2026 · 455 national days | Western deviation settlement mechanism (DSM) volumes and national grid rates |

The snapshot uses publications observed by **19 Dec 2026**. The accounts establish obligations. Cash transfers and legal finality could not be verified. [WRPC](https://www.wrpc.gov.in/menu/DSM_342) indexes were unavailable. Western comparisons cover energy volumes without estimating financial obligations. The [source review](docs/FEASIBILITY.md) documents access limits and source rights.
<!-- /coverage -->

## Method and controls

[![Official publications through Python extraction, PostgreSQL checks and reporting, with a separate publication watch](assets/architecture.svg)](assets/architecture.svg)

- **Data preparation.** Python validates source hashes, units and signs. PostgreSQL reconciles daily charges to original weekly accounts and orders [replacement statements](data/reporting/history.csv) by buyer and week.
- **Analysis.** pandas, NumPy and SciPy measure error, concentration and uncertainty. The [executed notebook](notebooks/Settlement_review.ipynb) traces selected results to their inputs.
- **Reporting.** Power Query and [DAX](powerbi/Measures.md) keep buyer obligations separate from western volumes. Excel exposes the sensitivity assumptions. [GitHub Actions](.github/workflows/availability.yml) tests the snapshot and stages publication checks separately.

[Technical overview](docs/TECHNICAL_OVERVIEW.md) · [Methods and data dictionary](docs/METHODS.md) · [SQL views](docs/SQL_QUESTIONS.md) · [Verification](docs/VERIFICATION.md)

## Reproduce the analysis

Download and extract the repository. Open **powerbi/GridFlex.pbip** in Windows Power BI Desktop and select **Home → Refresh** with **DataRoot** blank. The embedded snapshot requires no database or API key.

For a full rebuild, follow the [Python and PostgreSQL guide](docs/REPRODUCE.md). The [source register](data/metadata/sources.json) records the original publications and their checksums.
