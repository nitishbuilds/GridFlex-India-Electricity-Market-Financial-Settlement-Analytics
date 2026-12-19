# GridFlex India

**Electricity Deviation Settlement, Financial Risk and Operational Performance Analytics**

Madhya Pradesh reported zero electricity shortage for May 2026 in a provisional table. CEA later reported **27 MU**. That change illustrates why a controller needs both the original and the revision. In a separate five-state settlement audit, nine weekly balances changed direction. A close process that checks only the pooled net would miss every reversal.

[Two-page decision memo](reports/Executive_Memo.pdf) · [Findings and charts](reports/Analytical_Findings.pdf) · [Excel model](excel/GridFlex_Financial_Analysis.xlsx) · [Power BI project](powerbi/GridFlex.pbip) · [Executed notebook](notebooks/Settlement_review.ipynb)

![Executive preview with Western Region volume intensity and Southern Region original weekly net](assets/page1.png)

*Illustrated report mockup from PostgreSQL exports. The five views have not been rendered in Power BI Desktop.*

## Where should management look first?

**Western Region** · CERC reports state DSM volume and CEA reports total electricity supplied. Across the 15 comparable months from January 2025 to March 2026, MP had the smallest gross DSM volume but the largest ratio to supply. The difference from Gujarat is only about 0.06 percentage points. Inspect the underlying interval mix before treating this as a performance gap.

| State | Gross DSM, MU | Supplied, MU | DSM / supply | Net import, MU |
|---|---:|---:|---:|---:|
| Madhya Pradesh | 2,339.60 | 132,655 | 1.76% | −1,072.64 |
| Gujarat | 3,326.60 | 194,768 | 1.71% | −983.49 |
| Maharashtra | 2,949.96 | 256,777 | 1.15% | −526.36 |

Negative net import means exported volume exceeded imported volume in the DSM categories. They combine drawal and injection. Statewide supply and interstate schedules have different boundaries. [Benchmark calculations](data/reporting/benchmark.csv) · [Monthly detail](data/reporting/western.csv)

**Financial scope** · The Western Regional Power Committee indexes timed out in two environments. MP, Gujarat and Maharashtra rupee obligations remain unverified. The following audit uses only Southern Regional Power Committee buyer accounts for Andhra Pradesh, Karnataka, Kerala, Tamil Nadu and Telangana from **30 March to 6 December 2026**. It does not estimate western charges.

| Finance control | Result | Decision |
|---|---:|---|
| Gross original debit less credit, plus signed adjustments | ₹2,624.39 − ₹1,170.91 + ₹42.43 crore | Tie components to original statements first |
| Published original → latest observed signed net | ₹1,495.92 → ₹1,462.99 crore | Retain both values in the close file |
| Net revision vs absolute movement | −₹32.93 vs ₹166.49 crore | Investigate opposite state movements separately |
| Revised balances | 31 of 180, including 4 revised twice | Replace only named buyer-weeks |
| Reconciliation | 180 of 180 within rounding, maximum ₹1.24 | No unexplained net variance beyond the bound |
| Largest 51 debit days per buyer | 56.39% of original debits | Review 5 September in Tamil Nadu first |

The bridge uses unrounded amounts. Weekly balances are obligations, not evidence of payment. [Audit ledger](data/reporting/audit.csv) · [Revision history](data/reporting/history.csv) · [148 review flags](data/reporting/investigations.csv)

## What would change the decision?

- **Scheduling** · For 30 November–6 December, absolute block error was 4.00% of scheduled energy. Daily netting reduced the ratio to 1.75%. Request interval evidence before assigning causes.
- **Statistical review** · Kerala's rank correlation between absolute daily error intensity and exposure per MWh was 0.575. Tamil Nadu's was 0.027. A common screen based solely on daily error would be hard to justify. [Results](data/reporting/statistics.csv)
- **Sensitivity** · A 10% cut applied to 25% of the largest 51 daily debits per buyer moves exposure by ₹37.00 crore if every other leg holds. This is a hypothetical stress case. It does not predict the effect of a scheduling improvement.

## Evidence and coverage

| Authority | Source grain | Released analysis |
|---|---|---|
| [CEA](https://cea.nic.in/) | State, month, energy or peak, publication status | 216 concept-version rows → 69 state-months, Jan 2025–Nov 2026. November provisional. |
| [CERC](https://www.cercind.gov.in/report_MM.html) | Monthly state volumes and national daily grid charges | 45 state-months and 455 national days, Jan 2025–Mar 2026 |
| [SRPC](https://srpc.gov.in/en/commercials/) | Original daily statements and weekly replacements | 1,260 buyer-days, 180 originals, 35 replacements. 3,360 final-week intervals summarized into 120 buyer-hour groups. |
| [WRPC](https://www.wrpc.gov.in/menu/DSM_342) | Western weekly settlement | Access blocked. [Source tests](docs/FEASIBILITY.md) document the boundary. |

The study uses a dated snapshot of publications checked on 19 December 2026. It makes no annual comparison. Third-party publications retain their own rights. The repository contains analytical derivatives and source references. No upstream license is granted here.

## Explore the project

1. From **Code → Download ZIP**, extract the whole folder. Start with the two PDFs in [reports](reports). Change the two amber cells on **Scenario Assumptions** in Excel.
2. Open [GridFlex.pbip](powerbi/GridFlex.pbip) in current Windows Power BI Desktop with project features enabled. Keep both sibling folders together. Refresh with the default blank DataRoot for the embedded imports. Desktop verification is pending.
3. Browse the report mockups for [overview](assets/page1.png), [scheduling](assets/page2.png), [financial audit](assets/page3.png), [revision risk](assets/page4.png) and the [historical grid monitor](assets/page5.png). No live API key was available.
4. Study [the walkthrough](docs/PROJECT_WALKTHROUGH.md), [SQL decisions](docs/SQL_QUESTIONS.md), [calculation reference](docs/METHODS.md) and [interview exercises](docs/INTERVIEW.md).

## Reproduce and verify

Python validates source hashes and prepares separate facts. PostgreSQL applies keys, signed roll-ups and revision windows. Pandas and SciPy compute the review screens. Excel and Power BI consume the validated results. The [source register](data/metadata/sources.json), [business requirements](docs/REQUIREMENTS.md), [build guide](docs/REPRODUCE.md) and [verification report](docs/VERIFICATION.md) document the release.

On Linux with Python 3.12, run the following from the extracted root in a virtual environment. No network access is needed after dependency installation for the snapshot build.

```bash
python -m pip install -r requirements.txt
python run_analysis.py --reports
python -m pytest -q
```

| Folder | Purpose |
|---|---|
| [src](src) · [sql](sql) | Collection, extraction, validation, PostgreSQL modelling, analysis, monitoring and report builders |
| [data](data) | Metadata, normalized analytical facts and reporting views |
| [tests](tests) · [workflows](.github/workflows) | Controls, daily index checks and the separate weekly statement review |
| [notebooks](notebooks) · [excel](excel) · [powerbi](powerbi) | Investigation, what-if analysis and Import model |
| [docs](docs) · [reports](reports) · [assets](assets) | Decision evidence, learning material and previews |
