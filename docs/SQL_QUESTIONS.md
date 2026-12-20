# PostgreSQL analytical views

[Schema](../sql/model.sql) · [Queries](../sql/analysis.sql) · [COPY loader](../src/database.py)

The database uses session-local stars. Each connection loads six validated facts, creates views and exports the results in a transaction. The temporary objects disappear on disconnect. This prevents a rerun from replacing unrelated tables. A state-day key supports rolling windows and a week/state index supports reconciliation. At this scale sequential scans may still be cheaper.

| View | Question and grain | Interpretation and caution |
|---|---|---|
| history | What changed at each state-week publication? LAG compares consecutive signed amounts. LEAD identifies the next posting. | Recency 1 selects the latest observed amount per key. An absent revision leaves the original intact. Do not sum vintages. |
| audit | Can finance trace each state-week? FULL JOIN daily totals and separately reduced versions. | Daily minus original is the control. Latest minus original measures restatement. Sum of sequential changes must equal it. |
| exceptions | Which keys need review? Combine failed matches, duplicates and CEA residuals. | A hold aborts release. A one-unit display residual retains the source shortage. |
| dispatch | Which days drive gross debit? Rank descending within buyer, date breaks ties. | Cumulative share at rank 51 covers the largest 51 of 252 days. Rolling averages use available days during the first week. |
| comparison | How consistent are buyers? Ratio of sums, sample daily dispersion, P95 and normalized exposure. | Lower WAPE indicates smaller absolute daily errors relative to scheduled energy. Price and interval direction also affect gross flows. |
| monthly | How did original net change? Month-on-month rupee change follows two complete calendar months. | Avoid percentage change across negative or near-zero balances. No allocation of weekly revisions to days. |
| western | Does regional DSM scale with energy supplied? Reduce CEA vintages then pivot concepts and LEFT JOIN one CERC pair per state-month. | Missing market fields after March stay null. Growth requires consecutive monthly coverage and revised observations exactly a year apart. Intensity is contextual and cannot measure forecast accuracy. |
| grid | How do daily national rates vary by month? Link daily records to the calendar for the month key. | Average published daily means equally. The benchmark has no state key. |
