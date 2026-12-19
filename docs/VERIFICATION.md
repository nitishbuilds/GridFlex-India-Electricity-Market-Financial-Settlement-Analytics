# Release verification · 19 December 2026

Tests refer to this frozen release. A source check may finish with individual warnings. Business conclusions are bounded by the documents retrieved.

| Purpose | Expected | Actual and evidence | Status | Remaining limitation |
|---|---|---|---|---|
| Source replay | Rebuild reviewed extracts | Cached original hashes verified, same normalized files after replay. [Register](../data/metadata/sources.json) | PASS | Fresh URLs may expire. June image bridge requires reviewed input. |
| Western finance | Both WRPC indexes, two reference weeks | Connection timeouts on cloud and runner. [Phase zero](FEASIBILITY.md) | BLOCKED | No MP settlement or beneficiary claim |
| Western supply check | Match published May versions | MP 9,601/9,601 and 9,670/9,643 MU. Peak and energy kept separate. [Supply](../data/processed/supply.csv) | PASS | Monthly source statuses only |
| Raw to normalized sample | 36 weekly groups of five buyers and seven days | 35 PDF weeks → 1,225 daily rows. April archive 3,360 blocks → 35 daily rows. 180 original and 35 revision balances. All expected keys present. | PASS | Other counterparties excluded |
| Final-week validation | 672 blocks per buyer, no double conversion | 3,360 blocks → 120 hourly groups. Daily energy and component net checks within display resolution. Both ZIP CRC checks completed. | PASS | Only one full week for interval comparisons |
| CEA/CERC grain | One row per state-month | 216 CEA concept-version records → 69 months across states. 45 market matches, 24 later observations left unmatched. 455 distinct contiguous national days. | PASS | CERC volumes end March 2026 |
| Quality exceptions | No unresolved financial holds | [Exception log](../data/reporting/exceptions.csv) records MP March 2025 with −1 MU residual. Source gap retained. May energy link mismatch recovered via CEA summary. | PASS | Whole-unit rounding |
| Daily versus weekly | All absolute residuals ≤ INR 1.605 | 180 of 180, maximum INR 1.24, signed sum INR 1.49. [Bridge](METHODS.md) | PASS | Does not verify cash |
| Replacement selection | No duplicates or unbalanced steps | 31 amended keys, 11 increases, 20 decreases, 4 amended twice. All 180 bridges agree with independent latest-row selection. | PASS | Observed postings only |
| PostgreSQL and Python | Matching signed net | PostgreSQL 16.2 COPY and SQL views executed. State balances matched integer-paise inputs. 1,260 unique state-days. | PASS | Temporary server |
| Rebuild | Clean clone, isolated packages | Linux Python 3.12 virtual environment installed requirements. Reports generated. No analytical CSV diff. Binary metadata varies. | PASS | Windows installation not tested |
| Statistical replay | Deterministic paired resampling | Same statistics.csv on rebuild. [Method](METHODS.md) | PASS | 18 blocks per state |
| Excel functionality | SQL tie, no formula errors, linked assumption | LibreOffice headless recalculation matched 1,462.9861505 crore. Changing B7 from 10% to 15% changed C5 from 36.999728 to 55.499592 crore. | PASS | Microsoft Excel native rendering not tested |
| PBIP/PBIR schema | Valid project/report JSON and resolved fields | 56 definitions validated with [schema test](../tests/schemas.py). Five tables match source bytes. 45 visual bindings checked across five pages. | PASS | JSON structural validation only |
| Desktop DAX and interaction | Refresh, render and filter | Power BI Desktop unavailable on Linux | BLOCKED | TMDL loading, DAX results and visuals require Desktop |
| Publications | Readable memo, charts and notebook | Rendered two memo pages and five illustrated pages, checked layout and labels. Six executed code cells. | PASS | Illustrations rendered outside Power BI |
| Live API | Authorized national response | Unauthenticated endpoint returned HTTP 401. Transport failure and missing-key paths tested. | BLOCKED | No key and no live readings |
| Scheduled path | Build, check indexes, stage totals | [Dispatched run](https://github.com/nitishbuilds/GridFlex-India-Electricity-Market-Financial-Settlement-Analytics/actions/runs/50465586950) reconciled INR 221,904,177 for 30 November, max INR 0.80. Artifact upload confirmed. | PASS | WRPC and CERC index warnings. Artifact download from this cloud network returned 403. No future cron tick observed. |
| Regional clearing pool | Balance all counterparties | Five buyers do not constitute the entire pool | NOT APPLICABLE | No regional balancing claim |

## Audit boundaries

[Automated tests](../tests/test_controls.py) cover business keys, sign, unit, month provenance, financial and workbook controls, covered API failures, workflow triggers, document links, executed notebook and PBIP bindings. [SQL controls](../sql/analysis.sql) stop publication on material mismatches. The source register distinguishes a rejected chart from accepted tables. The staged weekly review is independent of the historical model. No source documents, credentials, workstation-specific paths or live telemetry caches are required in the released ZIP.
