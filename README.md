# GridFlex India
## Electricity Market & Financial Settlement Analytics

<!-- intro -->
**9 weekly balances changed direction.** Across 5 Southern Region buyers, revisions totalled ₹166.49 crore in absolute terms. The net payable fell by ₹32.93 crore. Finance needs to identify who changed from owing money to being owed before closing the books.
<!-- /intro -->

Python extracts official electricity accounts. PostgreSQL reconciles each buyer-week, and Power BI tracks the revisions. A separate western comparison measures deviation volumes against electricity supplied.

[**Windows setup**](powerbi/POWERBI_SETUP.md) · [Power BI project](powerbi/GridFlex.pbip) · [Excel workbook](excel/GridFlex_Financial_Analysis.xlsx) · [Executive memo](reports/Executive_Memo.pdf) · [Five-page PDF](reports/Analytical_Findings.pdf)

![Original and revised signed balances by buyer and settlement week. Blue arrows end at receivables and orange arrows end at payables.](assets/page4.png)

*Independent analytical exhibit from the [signed ledger](data/reporting/audit.csv). The native report pairs diverging bars with a reversals-only table. Reconciliation retains the complete ledger.*

## What to review before close

<!-- findings -->
| Evidence | Recommended action |
|---|---|
| **Settlement.** Revisions affected 31 of 180 balances. The original net was ₹1,495.92 crore and the latest was ₹1,462.99 crore. | Start with Karnataka’s 18 May reversal. The signed change was -23.81 crore. |
| **Reconciliation.** 180 of 180 originals reconcile. The largest difference was ₹1.24 against a ₹1.605 limit per buyer-week. | Check rounding separately from revisions. Retain the full [history](data/reporting/history.csv). |
| **Scheduling.** Absolute error was 4.00% of schedule across 3,360 blocks and 1.75% after daily netting for 30 Nov – 6 Dec 2026. | Request interval evidence before changing dispatch targets. |
| **Western market.** Madhya Pradesh led at 1.76% gross deviation volume relative to supply over Jan 2025 – Mar 2026. | Compare common months. Keep national rates separate from state exposure. |

**Sensitivity.** A 10% reduction on 25% of each buyer’s largest 51 daily debits would move the total by ₹37.00 crore with other components fixed. Actual savings are unknown.
<!-- /findings -->

## Explore the report

Download the complete repository with **Code → Download ZIP**, extract it, then open **powerbi/GridFlex.pbip** in current Windows Power BI Desktop. Choose **Home → Refresh** with **DataRoot** blank. The embedded snapshot needs no database, API key or Python installation. The previous report was opened and tested in Windows Desktop. The [revised report checklist](powerbi/POWERBI_SETUP.md) covers full numeric display, ranking and the new filter behaviour. These changes await Windows verification.

| Page | Question | Exhibit |
|---|---|---|
| Overview | How much did offsetting changes conceal? | [Revision bridge](assets/page1.png) |
| Scheduling | What disappears when deviations are netted daily? | [Paired errors](assets/page2.png) |
| Reconciliation | Which original balances exceed the rounding allowance? | [Residuals](assets/page3.png) |
| Revision risk | Which weeks switched from payable to receivable or back? | [Signed changes](assets/page4.png) |
| Market & grid | Which states have the greatest volume per unit supplied? | [Western ranking](assets/page5.png) |

Matplotlib generates these independent previews. [Desktop capture instructions](assets/powerbi/README.md) explain how to add verified screenshots.

## Sources and boundaries

<!-- coverage -->
| Source | Coverage | Use |
|---|---|---|
| [SRPC](https://srpc.gov.in/en/commercials/) | 30 Mar – 6 Dec 2026 · 36 weeks | Southern buyer accounts, daily schedules and a final week of 15-minute observations |
| [CEA](https://cea.nic.in/) | Jan 2025 – Nov 2026 · 69 state-months | Western energy supply, shortages and peak demand by publication status |
| [CERC](https://www.cercind.gov.in/report_MM.html) | Jan 2025 – Mar 2026 · 455 national days | Western deviation settlement mechanism (DSM) volumes and national grid rates |

The snapshot uses publications observed by **19 Dec 2026**. Statements establish obligations only. Cash transfers and legal finality were unavailable. [WRPC](https://www.wrpc.gov.in/menu/DSM_342) indexes timed out, so the western study covers volume only. The [source review](docs/FEASIBILITY.md) documents access limits and source rights.
<!-- /coverage -->

## From publication to decision

[![Historical rebuild from official publications through validated Python and PostgreSQL models to the report, with separate source monitoring](assets/architecture.svg)](assets/architecture.svg)

- [Source register](data/metadata/sources.json) and [extraction](src/prepare.py) preserve checksums, dates, original signs and revisions. The scanned June account uses a manually checked bridge.
- [PostgreSQL](sql/analysis.sql) ranks statement versions and compares daily components to the original weekly balance. [Python controls](src/validate.py) independently verify the latest version, totals and key coverage. [Statistical review](src/analysis.py) uses paired block resampling for daily associations.
- [Power Query and DAX](powerbi/Measures.md) keep monthly market volumes separate from southern obligations. The [workbook](excel/GridFlex_Financial_Analysis.xlsx) exposes two editable assumptions. The [scheduled job](.github/workflows/availability.yml) stages source checks without replacing the released snapshot.

## Reproduce and inspect

The [rebuild guide](docs/REPRODUCE.md) covers offline PostgreSQL reproduction, source replay and publication. See the [methods and data dictionary](docs/METHODS.md), [SQL questions](docs/SQL_QUESTIONS.md), [executed notebook](notebooks/Settlement_review.ipynb) and [verification record](docs/VERIFICATION.md). Technical exercises are in the [study guide](docs/PROJECT_WALKTHROUGH.md).
