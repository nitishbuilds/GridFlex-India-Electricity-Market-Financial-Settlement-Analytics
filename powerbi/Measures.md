# Explicit measures

## Dispatch

- **Scheduled MU** → `SUM(Dispatch[schedule_mwh])/1000`
- **Actual MU** → `SUM(Dispatch[actual_mwh])/1000`
- **Daily WAPE** → `DIVIDE(SUM(Dispatch[absolute_mwh]),SUM(Dispatch[schedule_mwh]))`
- **Over share** → `DIVIDE(CALCULATE(COUNTROWS(Dispatch),Dispatch[error_mwh]>0),COUNTROWS(Dispatch))`
- **Under share** → `DIVIDE(CALCULATE(COUNTROWS(Dispatch),Dispatch[error_mwh]<0),COUNTROWS(Dispatch))`
- **Debit Cr** → `SUM(Dispatch[payable])/1e7`
- **Credit Cr** → `SUM(Dispatch[receivable])/1e7`
- **Adjustment Cr** → `SUM(Dispatch[adjustment])/1e7`
- **Daily net Cr** → `SUM(Dispatch[net])/1e7`
- **Gross INR per MWh** → `DIVIDE(SUM(Dispatch[exposure]),SUM(Dispatch[actual_mwh]))`
- **Rolling seven days Cr** → `CALCULATE([Daily net Cr],DATESINPERIOD('Calendar'[Date],MAX('Calendar'[Date]),-7,DAY))`
- **Daily error SD** → `STDEV.S(Dispatch[error_mwh])`
- **Top days share** → `DIVIDE(CALCULATE([Debit Cr],Dispatch[cost_rank]<=51),[Debit Cr])`
- **Debit rank** → `RANKX(ALLSELECTED(Buyer[State]),[Debit Cr],,DESC,Dense)`
- **Scenario Cr** → `VAR Cut = SELECTEDVALUE(Sensitivity[ReductionPct],10) RETURN CALCULATE([Debit Cr],Dispatch[cost_rank]<=51)*0.25*Cut/100`

## Audit

- **Latest Cr** → `SUM(Audit[latest])/1e7`
- **Original Cr** → `SUM(Audit[original])/1e7`
- **Change Cr** → `[Latest Cr]-[Original Cr]`
- **Absolute Cr** → `SUMX(Audit,ABS(Audit[change_inr]))/1e7`
- **Changed weeks** → `COUNTROWS(FILTER(Audit,Audit[revisions]>0))`
- **Mean posting lag** → `AVERAGEX(FILTER(Audit,Audit[revisions]>0),Audit[lag_days])`
- **Holds** → `COALESCE(COUNTROWS(FILTER(Audit,ABS(Audit[difference])>1.605)),0)`
- **Max residual INR** → `MAXX(Audit,ABS(Audit[difference]))`

## West

- **Gross DSM MU** → `SUM(West[gross_mu])`
- **Shortage MU** → `SUM(West[shortage_mu])`
- **Peak MW** → `MAX(West[peak_mw])`
- **Peak served MW** → `MAX(West[served_mw])`
- **Supply MU** → `SUM(West[supplied_mu])`
- **Requirement MU** → `SUM(West[required_mu])`
- **Revision MU** → `SUM(West[revision_mu])`
- **DSM intensity** → `DIVIDE([Gross DSM MU],SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[supplied_mu]))`

## Hour

- **Block WAPE** → `DIVIDE(SUM('Hour'[absolute_mwh]),SUM('Hour'[schedule_mwh]))`

## History

- **Step Cr** → `SUM(History[step_inr])/1e7`

