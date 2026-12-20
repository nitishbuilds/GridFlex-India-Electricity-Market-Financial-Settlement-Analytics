# GridFlex India technical overview

## Business scope

A finance team needs to reconcile the original deviation settlement account and measure how later statements change the obligation. Dispatch teams need to know how much scheduling error disappears when opposite deviations cancel within a day. The [decision criteria](REQUIREMENTS.md) define the evidence for each question.

The Southern Regional Power Committee (SRPC) publishes the buyer accounts used here. Western Region data support a separate comparison of deviation settlement mechanism (DSM) volumes and electricity supplied. No national rate is applied to a state balance.

## Acquisition and provenance

[Acquisition](../src/acquire.py) uses timeouts, retries for transient responses and a content-addressed cache. The [catalogue](../src/catalog.py) records publication links and posting dates. Each [source record](../data/metadata/sources.json) identifies its publisher, URL, retrieval time, processing status and SHA-256 digest. Operating dates, posting dates and retrieval timestamps have distinct meanings.

The [source review](FEASIBILITY.md) documents two important exceptions. The April archive supplies daily inputs where the PDF was unavailable. A May CEA energy link returned a peak chart, so the analysis uses the executive summary for the corresponding energy figures.

## Grain and business keys

| Processed fact | Unique key | Interpretation |
|---|---|---|
| operations | Buyer, day | Scheduled and actual MWh, daily charges in paise |
| versions | Buyer, Monday, vintage | Signed published weekly balance in rupees |
| hourly | Buyer, Monday, hour | Sums across the same IST clock hour in the sampled week |
| supply | State, month, concept, version | Energy in MU or peak demand in MW |
| market | State, month | Directional DSM volumes in MU |
| national | Day | All-India volume and grid rates |

## Cleaning and standardization

[Extraction](../src/prepare.py) checks table headings, removes digit grouping, standardizes state names and converts the pool’s signs to the buyer perspective. A positive weekly balance is payable. A negative balance is receivable. Interval energy is already in MWh. The hourly summary retains the sum of absolute block deviations so that opposite errors cannot cancel before aggregation.

## Relational model

The [PostgreSQL loader](../src/database.py) uses COPY to load six typed, session-local facts. [Key constraints](../sql/model.sql) enforce grain. The [analytical views](../sql/analysis.sql) reduce each side to its intended key before joining. A full join exposes missing weekly or daily records. A left join preserves CEA observations outside the CERC publication window.

## Settlement reconciliation

The daily calculation is debit minus credit plus signed adjustment. Summed daily charges are compared with the original published buyer-week, before replacements. The rounding allowance is ₹1.605 per key, derived from three whole-rupee components and 21 daily amounts reported to the paise. The [financial bridge](METHODS.md) shows the component totals and residuals.

## Revision history

Within each buyer-week, LAG measures the change from the prior publication, LEAD identifies the next posting and descending ROW_NUMBER selects the latest observed record. The sum of steps must equal latest less original. A partial update leaves omitted keys unchanged. For example, the December correction for Kerala in the week of 4 May does not supersede Karnataka’s June correction for that week.

A reversal requires strictly opposite signs. Absolute movement sums each key’s absolute endpoint change. Summing the absolute values of intermediate steps measures a different quantity when a key changes more than once.

## Statistical method

[Statistical analysis](../src/analysis.py) compares normalized scheduling error and exposure per MWh within each buyer. Paired two-week resampling preserves the order of adjacent days inside each sampled block. A separate retrospective threshold identifies large debit days in a held-out period. These screens support investigation without establishing causality or recoverable savings.

## Reporting and semantic model

Power Query imports the [reporting tables](../data/reporting) and the [hourly sample](../data/processed/hourly.csv). Buyer and settlement week filter southern facts. Market month is the only shared filter between western states and national rates. A disconnected sensitivity table controls hypothetical debit reductions. The [measure reference](../powerbi/Measures.md) and [Windows guide](../powerbi/POWERBI_SETUP.md) document the formulas, relationships and expected values.

## Data quality and limitations

[Validation](../src/validate.py) checks coverage, uniqueness, signed components, version selection and matched volumes. Material mismatches stop publication. The [exception log](../data/reporting/exceptions.csv) retains a one-MU source discrepancy. Posted accounts cannot verify payments, and a single interval week cannot establish a recurring seasonal pattern. The [verification record](VERIFICATION.md) separates these limitations from the checks performed.
