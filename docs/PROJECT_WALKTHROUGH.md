# Study GridFlex India in ten checkpoints

Start with the [memo](../reports/Executive_Memo.pdf). Keep [the executed notebook](../notebooks/Settlement_review.ipynb) open as a worked example. At each step, try the verification task before reading the next section.

## 1 · Business understanding and feasibility

**A — Technical implementation.** [Requirements](REQUIREMENTS.md) translate close and scheduling questions into acceptance checks. [Feasibility](FEASIBILITY.md) tests CEA PDFs and HTML, regulator workbooks, SRPC documents, archives and API access.

**B — Simple explanation.** A buyer needs to know both the amount originally reported and what changed later. A state can have a reported shortage and still export through some DSM intervals.

**C — Interview.** Why divide the project geographically? Western sources support a volume comparison. The southern publications provide the separate monetary evidence required for a financial audit.

**D — Verify.** Locate MP in May 2026. Explain why 27 MU and 27 MW are different. Do not use national average rates to create an MP bill.

## 2 · Data acquisition

**A — Technical implementation.** [acquire.py](../src/acquire.py) uses a requests session, retry rules, timeouts and content hashes. [catalog.py](../src/catalog.py) submits the public selector, follows page numbers and records posting dates. The register points to local cache keys.

**B — Simple explanation.** A new file may appear under an existing name. A fingerprint distinguishes the bytes that were reviewed.

**C — Interview.** Why keep separate time fields? The operating week, portal posting, retrieval and meter timestamps answer different questions.

**D — Verify.** Match a key from accounts.csv to sources.json. The 13 April replacement input is an archive. Never interpret an HTTP failure as a published zero.

## 3 · Data cleaning

**A — Technical implementation.** [prepare.py](../src/prepare.py) collapses PDF whitespace, checks table headings and parses signed values after removing Indian grouping separators. Openpyxl reads cached workbook values. BeautifulSoup handles HTML. ZIP members are read in memory.

**B — Simple explanation.** Weekly balances are names, units and directions as well as numbers. A receivable reduces the buyer's obligation.

**C — Interview.** Why use pivot instead of pivot_table? An unexpected duplicate raises an error instead of being averaged into a plausible value.

**D — Verify.** Trace Kerala on 4 May from 186,301 to 701,790 INR. Avoid reversing the post-facto sign a second time.

## 4 · SQL modelling

**A — Technical implementation.** [model.sql](../sql/model.sql) defines date and state dimensions, six typed temporary facts, referential checks and compound primary keys. [database.py](../src/database.py) streams CSV with COPY and exports ordered analytical results.

**B — Simple explanation.** Daily rows and weekly versions belong on different shelves. Summarize each to the same grain before comparing them.

**C — Interview.** Why a full join? Missing weekly originals and missing daily detail are both control failures. An inner join would conceal them.

**D — Verify.** Explain why 215 version rows reduce to 180 buyer-weeks and why a monthly supply amount cannot be attached to 31 daily rows and then summed.

## 5 · Business analysis

**A — Technical implementation.** [analysis.sql](../sql/analysis.sql) uses conditional aggregates, ordered windows, ranks and percentiles. The reporting directory holds audit, dispatch, history, comparison, western and monthly extracts.

**B — Simple explanation.** One state may owe a large amount because it is large. Normalizing by actual energy changes the comparison.

**C — Interview.** Why divide total error by total schedule? This weights each day by volume and avoids giving a small day the same weight as a large one.

**D — Verify.** Sort comparison.csv by gross INR per MWh. Andhra Pradesh leads. Compare with Tamil Nadu's gross debit. Check the complete flag before comparing months.

## 6 · Statistical analysis

**A — Technical implementation.** [analysis.py](../src/analysis.py) forms paired two-week blocks using NumPy, samples blocks, ranks each resample and computes percentile limits. Pandas quartiles define review fences.

**B — Simple explanation.** Adjacent days share conditions. Treating every day as independent would discard that information.

**C — Interview.** Why Spearman? It measures a monotone relationship without requiring linear currency changes for equal changes in daily error.

**D — Verify.** Compare Kerala and Tamil Nadu in statistics.csv. Identify which interval spans zero. A high debit outside an IQR fence is a question for operations, not proof of an error.

## 7 · Financial modelling

**A — Technical implementation.** [workbook.py](../src/workbook.py) writes cached formulas, validation, conditional formatting and a linked chart. SUMIFS groups state balances. COUNTIFS and AVERAGEIFS isolate revisions.

**B — Simple explanation.** One quarter of a selected debit base is assumed addressable. The second assumption controls the cut on that fraction.

**C — Interview.** Why avoid a savings forecast? Daily net errors lose block direction and the charge function depends on prices and settlement rules.

**D — Verify.** Change Scenario Assumptions B7 to 15%. The selected movement becomes 55.50 crore. Original statements must remain unchanged. Restore 10% in the study copy.

## 8 · Power BI and DAX

**A — Technical implementation.** [powerbi.py](../src/powerbi.py) emits PBIR visual bindings and TMDL tables. M reads embedded or file-backed CSVs. Single-direction relationships filter facts. A disconnected parameter supplies reduction percentages.

**B — Simple explanation.** Each measure recalculates for its current selection. A western number must not respond to a southern buyer filter.

**C — Interview.** Why use DIVIDE? A missing or zero denominator should return blank. SUMX over absolute adjustments preserves offsetting changes.

**D — Verify.** Inspect [the DAX reference](../powerbi/Measures.md). Compare final-week matched daily WAPE of 1.75% with interval WAPE of 4.00%. Overall daily WAPE of 2.00% covers a longer period. Native validation is still required.

## 9 · Automation and testing

**A — Technical implementation.** [Controls](../tests/test_controls.py) test published cases, timing, coverage and embedded imports. [Workflow](../.github/workflows/availability.yml) runs the build and stages source checks. [monitor.py](../src/monitor.py) requires an environment credential for live observations.

**B — Simple explanation.** A fresh runner can rebuild the study. It cannot keep a local database alive after the job.

**C — Interview.** How do you detect staleness? Compare a timezone-aware source timestamp with current time and check request success separately.

**D — Verify.** Examine the workflow artifact. A successful workflow can contain index warnings. Do not confuse a successful calculation with a successful feed.

## 10 · Executive reporting and delivery

**A — Technical implementation.** [publication.py](../src/publication.py) uses Matplotlib for the five illustrated views and two-page decision memo. [Verification](VERIFICATION.md) describes independent checks.

**B — Simple explanation.** Lead with a decision, state the affected amount, and tell the owner which evidence to inspect next.

**C — Interview.** Which exception comes first? A direction reversal can change who owes whom. Then investigate the largest unexplained gross exposures.

**D — Verify.** Rehearse the [demonstration](INTERVIEW.md) without reading code. State the region every time you switch between operating comparisons and settlement amounts.
