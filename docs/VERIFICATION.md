# Verification record

The analytical snapshot covers publications observed by 19 December 2026. The [source register](../data/metadata/sources.json) identifies the reviewed files. The [rebuild guide](REPRODUCE.md) describes the offline build, source replay and schema checks.

## Financial and operational checks

| Control | Result |
|---|---|
| Source integrity | All 118 cached files matched their recorded SHA-256 digests. The scanned June revision uses a separately reviewed [transcription](../data/metadata/june_bridge.csv). |
| Southern coverage | 1,260 buyer-days cover five buyers and 36 complete weeks. The original ledger has 180 unique buyer-weeks. |
| Component reconciliation | All 180 balances pass. The largest absolute residual is ₹1.24 against a ₹1.605 per-key rounding allowance. The signed residual across all keys is ₹1.49. |
| Replacement history | 35 replacement records affect 31 buyer-weeks, including four with two replacements. Per-key changes sum to the difference between the original and latest observations. |
| Financial movement | The signed net moved from ₹1,495.92 crore to ₹1,462.99 crore. All 31 revised balances account for ₹166.49 crore of absolute movement. The nine reversals account for ₹95.99 crore of that total. |
| Direction | Seven balances became receivable and two became payable. A zero endpoint is excluded from reversals. |
| Interval coverage | The 3,360 quarter-hour observations in the final week form 120 buyer and clock-hour groups. Interval WAPE is 4.00% against 1.75% on matched daily observations. |
| Western volumes | 45 of 69 state-months match CERC data. Matched shortage uses 71 MU over 584,270 MU of requirement. A one-MU [source residual](../data/reporting/exceptions.csv) remains visible. |
| Reporting outputs | The offline rebuild reproduces the reporting CSVs. Six notebook code cells execute. LibreOffice recalculation confirms the latest net and the hypothetical 10% and 15% reductions of ₹37.00 crore and ₹55.50 crore. The two-page memo and five analytical exhibits are separate PDF outputs. |

The [SQL controls](../sql/analysis.sql) detect financial mismatches before export. [Python checks](../src/validate.py) compare the exported amounts against daily paise and independently selected versions. These checks cover statement obligations, without confirming settlement payments or balancing the entire regional pool.

## Power BI

- [Structural validation](../tests/schemas.py) covers 85 project and report definitions, the theme and supported literal visual properties. All five pages contain a navigator. Layout checks cover bounds and overlap across 74 visual containers.
- The Microsoft Tabular Object Model loaded 11 tables, 11 import partitions, 11 single-direction relationships and 91 measures. Microsoft Power Query Parser accepted the 11 partition expressions and DataRoot. All six embedded CSVs match their source files.
- [Regression tests](../tests/test_refinement.py) check numeric display settings, field references, a reversals-only detail filter, rank scope, matched periods and generator reproducibility. [Reference values](../powerbi/POWERBI_SETUP.md) are calculated independently of the DAX runtime.
- Manual Windows observations apply to [revision 3d5e307](https://github.com/nitishbuilds/GridFlex-India-Electricity-Market-Financial-Settlement-Analytics/tree/3d5e307487903f528a2e6dced39a0218765d0a81/powerbi). The current report has structural and numerical checks only. Desktop refresh, DAX execution, rendering and interactions were outside the Linux validation environment.

## Publication monitoring

The [workflow](../.github/workflows/availability.yml) separates the offline build from publisher requests. The [WRPC probe](https://github.com/nitishbuilds/GridFlex-India-Electricity-Market-Financial-Settlement-Analytics/actions/runs/50463788969) timed out twice. A [manual monitoring run](https://github.com/nitishbuilds/GridFlex-India-Electricity-Market-Financial-Settlement-Analytics/actions/runs/50468834711) reconciled the five-buyer original account for the week of 30 November at ₹221,904,177 with a maximum ₹0.80 residual. WRPC and CERC index checks returned warnings. Staged checks never replace the published snapshot.

Western financial statements and authenticated live readings were unavailable. The [source assessment](FEASIBILITY.md) records coverage, rights and limitations.
