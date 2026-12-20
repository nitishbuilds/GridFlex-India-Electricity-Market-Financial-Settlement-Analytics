# Data dictionary, reconciliation and statistical review

## Identity and grain

[Register](../data/metadata/sources.json) stores source URL, publisher, SHA-256, retrieval UTC, detected type and processing status. Where present, modified is an HTTP header. It is not an issuance date. For CERC and CEA, the key suffix identifies the reporting month. Use the authority's publication status rather than guessing vintage from a download date. The register includes indexes and an excluded chart. See [the source review](FEASIBILITY.md) for rights, formats and reference checks.

| Analytical fact | Key | Definitions and validation |
|---|---|---|
| supply | month, state, kind, version | need, met and gap use MU for energy and MW for peak. residual = need − met − published gap. source / page points to the evidence. |
| market | month, state | import_mu combines overdrawal and underinjection. export_mu combines underdrawal and overinjection. gross_mu adds the magnitudes, net_import_mu subtracts exports. |
| national | day | All-India volume_mu plus low, high, mean_rate and spread in INR/kWh. No state price attribution. |
| operations | state, day | Monday week key, scheduled, actual and signed error in MWh. Suffix _p denotes paise. Daily net is the debit less credit plus signed post-facto amount. Original grain remains unchanged by later weekly replacements. |
| versions | state, week, vintage | Signed net_inr, posted and source. 0 denotes original, 1 June R2 and 2 December release. These are local sort keys. A jump from 0 to 2 is valid. |
| hourly | state, hour | IST time-of-day group in the final week. blocks, absolute deviation and schedule in MWh, signed net in INR, overdrawn blocks and mean Hz. |

**Crosswalk.** CEA names and CERC labels match MP, Gujarat and Maharashtra after trimming and one explicit alias, Maharashta. The selected SRPC state names match the uppercase daily headings and lower-case ZIP slugs without spaces. Signed weekly controls confirm all five. MPSEB_Beneficiary, MP_State, GEB_Beneficiary, GEB_State and MSEB_Beneficiary are unverified and remain unmapped. Do not collapse similarly named beneficiaries.

**Units.** 1 MU = 1,000 MWh. One lakh = 100,000 INR and one crore = 10,000,000 INR. Interval energy is already in MWh. Applying a 0.25 multiplier again would fail the daily match. Only interval-average MW requires multiplication by hours.

## Financial control report

The SRPC summary shows underdrawal as positive, overdrawal as negative and post-facto as signed from the pool perspective. Reverse the signs for the buyer. Compare the sum with the final payable-positive or receivable-negative amount. Do not add post-facto twice. Altered direction and sign errors fail extraction.

| Bridge | INR |
|---|---:|
| Gross debit | 26,243,929,402.26 |
| Less gross credit | −11,709,106,763.12 |
| Plus signed adjustment | 424,345,156.35 |
| Calculated daily total | 14,959,167,795.49 |
| Published original weekly total | 14,959,167,794 |
| June replacement steps | −313,626,676 |
| December steps relative to the preceding balance | −15,679,613 |
| Latest observed signed net | 14,629,861,505 |

The three weekly component legs are displayed in whole rupees. Three independent half-rupee rounding bounds plus 21 daily half-paise bounds give INR 1.605 per buyer-week. Largest absolute variance was 1.24. The signed total of 1.49 across 180 independent checks is descriptive. No balancing plug was applied. Latest positive weekly balances sum to INR 15,861,101,946 and negative magnitudes to 1,231,240,441. Those are netted weekly directions and differ from the original gross legs.

**Revision risk.** [Accounts](../data/metadata/accounts.csv) fixes the source inventory. June R2 is image based. The signed [June bridge](../data/metadata/june_bridge.csv) contains reviewed changes from PDF physical pages 20–24 and 26. Each selected row was read against its three components. Retain this review dependency on replay. Do not use the bridge on a changed source hash. The December bundle has extractable summaries. Site dates can reflect migrations. Median latest-minus-original posting gap on 31 amended keys was 40 days, mean 98.9, maximum 211. These are posting proxies. Neither finality nor the average provisional lifetime is observable. Newer weeks have less time to accumulate revisions.

14 of 36 weeks had changes among these buyers. The 31 affected keys averaged INR 5.37 crore of absolute movement. The largest individual shift was Karnataka on 18 May, down INR 23.81 crore. Telangana rose INR 18.79 crore that week. Four keys had two steps. Nine flipped sign. Those nine account for ₹95.99 crore of the ₹166.49 crore of absolute movement across all 31 revised balances. The net change across all buyer-weeks is −₹32.93 crore. The largest absolute pooled week change was INR 12.28 crore for 30 March. Month-end accruals could change. Report by week start if needed and avoid inventing a daily allocation.

## Operational and statistical decisions

- **Scheduling.** Daily error = actual − scheduled. WAPE divides summed absolute daily errors by summed absolute schedules. Over and under shares divide the respective day counts by observed days. Bias is mean signed MWh. Dispersion is sample standard deviation of relative daily errors. Zero deviations count in neither direction.
- **Exposure.** Gross exposure adds original debit and credit before adjustment. Divide by total actual MWh to compare sizes. Andhra Pradesh leads at INR 357.98/MWh, despite Tamil Nadu having higher debit value. Rank daily debits within each buyer, breaking ties by ascending date. The target size is the ceiling of 20% of observed days. The original debit share of the largest 51 days ranges from 48.46% in Karnataka to 62.56% in Tamil Nadu. The first six rolling averages have shorter histories.
- **Association.** Spearman ranks compare absolute error / schedule with gross exposure / actual MWh within each buyer. Lag-one exposure autocorrelation spans 0.63–0.82. Sample 18 aligned two-week blocks with replacement, preserving paired observations. Re-rank each of 1,000 resamples using seed 519. The middle 95% gives a descriptive uncertainty interval. Kerala 0.575 [0.379, 0.729], Tamil Nadu 0.027 [−0.206, 0.239]. Few blocks, persistent regimes and shared denominators limit inference. No causal estimate or multiple-testing claim.
- **Time.** Kerala weekend debit averaged INR 1.20 crore versus 1.55 on weekdays. This may reflect mix. One partial year cannot establish seasonality or an amendment effect. Use only complete adjacent months for changes. Year-on-year electricity growth uses the same month and coverage status should be checked before use.
- **Historical screen.** Freeze the first 168 days' 95th percentile per state. Kerala exceeded that level five times in the final 84 days, accounting for 33.50% of holdout debit versus 5.95% of days. This describes a retrospective control using original values. Posting delays preclude treating it as a real-time forecast. The separate full-period IQR flags identify candidates for review only.
- **Western comparison.** Compute intensity as gross DSM MU divided by supplied MU over matched months. Use reported gap / requirement for shortage percentage. Limit comparisons to the same status and reporting period. No matched western financial leg exists to test a relationship with shortage.

## Reporting fields and filter paths

[Audit](../data/reporting/audit.csv) has one row per buyer-week. The balance label combines the buyer and Monday. **control** is Exact at zero residual, Rounding within the allowance and Review beyond it. **revision_status** distinguishes strict sign changes in either direction, revised without reversal and unrevised. **steps** sums consecutive replacements. **lag_days** is the posting span in calendar days.

[Dispatch](../data/reporting/dispatch.csv) stores buyer-day **cost_rank** and the inclusive **tail_days** cutoff. Dates select the original ranked subset. The daily SQL rolling net is per buyer. The DAX rolling net averages combined daily values for selected buyers over available dates in the trailing seven calendar days, respecting the selected weeks.

[Western](../data/reporting/western.csv) records energy status after version selection. Year-over-year requirement growth needs two revised observations exactly 12 months apart. Shortage uses published energy gap divided by published requirement, avoiding reconstruction from rounded components. [Grid](../data/reporting/grid.csv) links national days by month only. The [model map](../powerbi/POWERBI_SETUP.md) documents the single-direction relationships.

### Market comparison and direction changes

Matched shortage divides the sum of published energy gaps by the sum of requirements on state-months with gross DSM volume. The full CEA shortage card includes later unmatched observations. Reported supply plus shortage can differ from requirement because these figures are published at whole-MU precision. The western ranking uses the selected peer set and is blank outside a state row. The national series retains its time-only relationship.

The reversal detail filter is local to one table. Aggregate movement includes every buyer-week in the current slicer selection. Reconciliation retains the full ledger. Weekly revision bars separate positive and negative net movements. Daily variance is actual less scheduled across selected buyers, so opposing errors may offset. The absolute error in the tooltip sums buyer-day magnitudes before netting.

## Calculation map

[Power BI measures](../powerbi/Measures.md) use filter context. Select a buyer to recalculate totals and ratios on the southern pages. The western visual has no buyer relationship. Weekly dates filter Monday keys. History records all replacements. The main financial cards aggregate Audit, which contains one latest row per buyer-week. Peak is a maximum across the selection, never a sum of non-coincident peaks.

In [Excel](../excel/GridFlex_Financial_Analysis.xlsx) use Settlement Reconciliation F = C − D + E, H = F − G, J = I − G. State Comparison uses SUMIFS divided by 10 million. Revision Analysis uses COUNTIFS and AVERAGEIFS on amended weeks. Scenario Assumptions B5 sums the per-buyer target values selected from the SQL ranks. B6 and B7 drive Financial Sensitivity C5 and D5. The target base is INR 14,799,891,214.69. Holding other legs fixed and moving 25% of this base by 5%, 10% or 15% gives INR 18.50, 37.00 or 55.50 crore of mechanical change. This is a debit sensitivity, with no claim of achievable savings or a linear scheduling-to-price response.
