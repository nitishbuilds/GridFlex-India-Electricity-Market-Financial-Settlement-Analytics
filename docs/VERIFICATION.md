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
| PBIP/PBIR schema | Valid project/report JSON and resolved fields | 85 definitions validated with [schema test](../tests/schemas.py). Six embedded tables match source bytes. All 64 data visuals resolve across five pages. Five text blocks and five navigators bring the total to 74. | PASS | JSON structural validation only |
| Desktop DAX and interaction | Refresh, render and filter | Power BI Desktop unavailable on Linux | BLOCKED | Desktop load, M and DAX execution, visual layout, selections, navigation and export require Windows |
| Publications | Readable memo, charts and notebook | Rendered two memo pages and five illustrated pages, checked layout and labels. Six executed code cells. | PASS | Illustrations rendered outside Power BI |
| Live API | Authorized national response | Unauthenticated endpoint returned HTTP 401. Transport failure and missing-key paths tested. | BLOCKED | No key and no live readings |
| Scheduled path | Build, check indexes, stage totals | [Dispatched run](https://github.com/nitishbuilds/GridFlex-India-Electricity-Market-Financial-Settlement-Analytics/actions/runs/50468834711) reconciled INR 221,904,177 for 30 November, max INR 0.80. Artifact upload confirmed. | PASS | WRPC and CERC index warnings. Artifact download from this cloud network returned 403. No future cron tick observed. |
| Regional clearing pool | Balance all counterparties | Five buyers do not constitute the entire pool | NOT APPLICABLE | No regional balancing claim |

## Windows baseline and revised report

The report owner opened [the previous project](https://github.com/nitishbuilds/GridFlex-India-Electricity-Market-Financial-Settlement-Analytics/tree/3d5e307487903f528a2e6dced39a0218765d0a81/powerbi) in Windows Desktop and manually checked filtering, the Karnataka reversal, scheduling, financial totals, the sensitivity case, reconciliation and Madhya Pradesh intensity. The [regression tests](../tests/test_refinement.py) independently check those observations against the released data. The previous screenshots remain private.

The revised definitions use the classic card setting `labels.labelDisplayUnits = 1` (None). The previous 0 setting requested automatic scaling. Projection captions use `displayName` because `nativeQueryRef` identifies a field for visual calculations. The revised report has passed structural checks. Native rendering, card precision, interactions, refresh and DAX results still need a [fresh Desktop check](../powerbi/POWERBI_SETUP.md).

## Native report validation

- The [schema checker](../tests/schemas.py) validated the PBIP, PBIR and PBISM JSON, report metadata, page definitions and visual containers against the pinned Microsoft schemas. [Regression checks](../tests/test_reporting.py) also verify page bounds, pairwise overlap, regional bindings, relationship keys and source columns.
- Microsoft.AnalysisServices 19.120.4 under .NET 8 loaded `powerbi/GridFlex.SemanticModel/definition` with `TmdlSerializer.DeserializeDatabaseFromFolder`. The model has 11 tables, 11 import partitions, 11 one-direction relationships and 91 measures.
- Microsoft Power Query Parser 6.1.0 accepted the DataRoot expression and every partition source with `TaskUtils.tryLexParse`. This establishes syntax only. Python independently calculated the [expected filter results](../powerbi/POWERBI_SETUP.md).
- The independent previews were inspected at 2,745 × 2,016 pixels and as vector PDF pages. A missing minus glyph found in review was fixed with a fallback font and a PDF sign test. LibreOffice rendered 12 workbook print pages. Chromium rendered the README with GitHub-style CSS at 960 and 390 pixels, including the architecture SVG.
- Windows Desktop is the remaining runtime check. The [capture guide](../assets/powerbi/README.md) reserves names for genuine screenshots. No native screenshot or PBIX is claimed.

## Audit boundaries

[Automated tests](../tests/test_controls.py) cover business keys, sign, unit, month provenance, financial and workbook controls, covered API failures, workflow triggers, document links, executed notebook and PBIP bindings. [SQL controls](../sql/analysis.sql) stop publication on material mismatches. The source register distinguishes a rejected chart from accepted tables. The staged weekly review is independent of the historical model. No source documents, credentials, workstation-specific paths or live telemetry caches are required in the released ZIP.
