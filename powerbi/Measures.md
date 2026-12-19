# Measure reference

The audit is payable-positive. Cr denotes INR crore. Each percentage uses its own selected denominator. Technical source columns are hidden from the field list.

## Scheduling

**Scheduled MU**

`SUM(Dispatch[schedule_mwh])/1000`

**Actual MU**

`SUM(Dispatch[actual_mwh])/1000`

**Absolute MWh**

`SUM(Dispatch[absolute_mwh])`

**Daily WAPE**

`DIVIDE([Absolute MWh],SUM(Dispatch[schedule_mwh]))`

**Over share**

`DIVIDE(COUNTROWS(FILTER(Dispatch,Dispatch[error_mwh]>0))+0,COUNTROWS(Dispatch))`

**Under share**

`DIVIDE(COUNTROWS(FILTER(Dispatch,Dispatch[error_mwh]<0))+0,COUNTROWS(Dispatch))`

**Max error MWh**

`MAX(Dispatch[absolute_mwh])`

**Daily SD MWh**

`IF(COUNTROWS(Dispatch)>1,STDEV.S(Dispatch[error_mwh]))`

**Gross INR per MWh**

`DIVIDE(SUM(Dispatch[exposure]),SUM(Dispatch[actual_mwh]))`

**Original daily net Cr**

`SUM(Dispatch[net])/10000000`

**Rolling net Cr**

`VAR WindowDays = DATESINPERIOD('Calendar'[Date],MAX('Calendar'[Date]),-7,DAY) RETURN IF(COUNTROWS(Dispatch)>0,CALCULATE(AVERAGEX(VALUES('Calendar'[Date]),[Original daily net Cr]),WindowDays))`

**Tail debit Cr**

`SUMX(FILTER(Dispatch,Dispatch[cost_rank]<=Dispatch[tail_days]),Dispatch[payable])/10000000`

**Concentration**

`DIVIDE([Tail debit Cr]*10000000,SUM(Dispatch[payable]))`

**Scenario Cr**

`VAR Cut = IF(ISFILTERED(Sensitivity[ReductionPct]), SELECTEDVALUE(Sensitivity[ReductionPct]),10) RETURN IF(NOT ISBLANK(Cut),[Tail debit Cr]*0.25*Cut/100)`

**Matched daily WAPE**

`VAR Weeks = VALUES('Hour'[week]) RETURN IF(COUNTROWS('Hour')>0,CALCULATE([Daily WAPE],KEEPFILTERS(TREATAS(Weeks,Dispatch[week]))))`

**Schedule title**

`"Schedule vs actual in MU   /   " & SELECTEDVALUE(Buyer[State], "Selected states")`

## Weekly settlement

**Balances**

`COUNTROWS(Audit)`

**Gross debit Cr**

`SUM(Audit[payable])/10000000`

**Gross credit Cr**

`SUM(Audit[receivable])/10000000`

**Adjustments Cr**

`SUM(Audit[adjustment])/10000000`

**Calculated Cr**

`SUM(Audit[daily_inr])/10000000`

**Original Cr**

`SUM(Audit[original])/10000000`

**Latest Cr**

`SUM(Audit[latest])/10000000`

**Revision Cr**

`[Latest Cr]-[Original Cr]`

**Absolute movement Cr**

`SUMX(Audit,ABS(Audit[change_inr]))/10000000`

**Payable Cr**

`SUMX(Audit,MAX(0,Audit[latest]))/10000000`

**Receivable Cr**

`SUMX(Audit,MAX(0,-Audit[latest]))/10000000`

**Revised**

`IF([Balances]>0, COALESCE(COUNTROWS(FILTER(Audit,Audit[revisions]>0)),0))`

**Revision rate**

`DIVIDE([Revised],[Balances])`

**To receivable**

`IF([Balances]>0, COALESCE(COUNTROWS(FILTER(Audit,Audit[original]>0 && Audit[latest]<0)),0))`

**To payable**

`IF([Balances]>0, COALESCE(COUNTROWS(FILTER(Audit,Audit[original]<0 && Audit[latest]>0)),0))`

**Reversals**

`[To receivable]+[To payable]`

**Posting lag days**

`AVERAGEX(FILTER(Audit,Audit[revisions]>0),Audit[lag_days])`

**Difference INR**

`SUM(Audit[difference])`

**Max error INR**

`MAXX(Audit,ABS(Audit[difference]))`

**Tolerance INR**

`1.605`

**Passed**

`IF([Balances]>0, COALESCE(COUNTROWS(FILTER(Audit,ABS(Audit[difference])<=[Tolerance INR])),0))`

**Failures**

`[Balances]-[Passed]`

**Pass rate**

`DIVIDE([Passed],[Balances])`

**Receivable endpoint**

`SUMX(FILTER(Audit,Audit[original]*Audit[latest]<0),MIN(Audit[original],Audit[latest]))/10000000`

**Payable endpoint**

`SUMX(FILTER(Audit,Audit[original]*Audit[latest]<0),MAX(Audit[original],Audit[latest]))/10000000`

**Reversal size Cr**

`SUMX(FILTER(Audit,Audit[original]*Audit[latest]<0),ABS(Audit[change_inr]))/10000000`

**Flip original Cr**

`IF([Reversals]>0,[Original Cr])`

**Flip latest Cr**

`IF([Reversals]>0,[Latest Cr])`

**Latest week**

`MAX(Audit[week])`

**Week trend title**

`"Weekly net in ₹ crore   /   " & SELECTEDVALUE(Buyer[State], "Selected states")`

**Direction title**

`VAR N = [Reversals] RETURN SWITCH(TRUE(),ISBLANK(N),"No balances in this selection",N=0,"No direction changes",FORMAT(N,"0") & " reversals   /   Receivable  ←  ₹ crore  →  Payable")`

**Buyer share**

`DIVIDE([Absolute movement Cr],CALCULATE([Absolute movement Cr],ALLSELECTED(Buyer[State])))`

## Western supply and DSM

**Gross DSM MU**

`SUM(West[gross_mu])`

**Supply MU**

`SUM(West[supplied_mu])`

**Matched supply MU**

`SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[supplied_mu])`

**DSM intensity**

`DIVIDE([Gross DSM MU],[Matched supply MU])`

**Net import MU**

`SUM(West[net_import_mu])`

**Net export MU**

`IF(NOT ISBLANK([Net import MU]),-[Net import MU])`

**Requirement MU**

`SUM(West[required_mu])`

**Shortage MU**

`SUM(West[shortage_mu])`

**Shortage rate**

`DIVIDE([Shortage MU],[Requirement MU])`

**Peak MW**

`MAX(West[peak_mw])`

**Peak served MW**

`MAX(West[served_mw])`

**Gap revision MU**

`SUM(West[revision_mu])`

**Intensity rank**

`IF(NOT ISBLANK([DSM intensity]),RANKX(ALLSELECTED(West[state]),[DSM intensity],,DESC,Dense))`

**Matched months**

`CALCULATE(DISTINCTCOUNT(West[month]),FILTER(West,NOT ISBLANK(West[gross_mu])))`

**Latest supply month**

`MAX(West[month])`

**Market title**

`VAR N=[Matched months] RETURN IF(ISBLANK(N),"No DSM publication for selected months","DSM / matched supply   ·   " & FORMAT(N,"0") & " months")`

**Demand change**

`VAR MonthKey=SELECTEDVALUE(MarketMonth[Period]) VAR Prev=CALCULATE([Requirement MU],REMOVEFILTERS(MarketMonth),MarketMonth[Period]=EDATE(MonthKey,-12),West[status]="revised") RETURN IF(NOT ISBLANK(MonthKey) && SELECTEDVALUE(West[status])="revised" && NOT ISBLANK([Requirement MU]),DIVIDE([Requirement MU]-Prev,Prev))`

## Interval sample

**Interval MWh**

`SUM('Hour'[absolute_mwh])`

**Interval WAPE**

`DIVIDE([Interval MWh],SUM('Hour'[schedule_mwh]))`

**Interval coverage**

`VAR W = MAX('Hour'[week]) RETURN IF(ISBLANK(W),"No interval data for selected weeks","Interval WAPE by IST hour   /   " & FORMAT(W,"dd MMM") & " – " & FORMAT(W+6,"dd MMM yyyy"))`

## Publication history

**Step Cr**

`SUM(History[step_inr])/10000000`

**Observed Cr**

`IF(HASONEVALUE(History[posted]),SUM(History[net_inr])/10000000)`

## All-India grid

**National daily rate**

`AVERAGE(National[mean_rate])`

**National volume MU**

`SUM(National[volume_mu])`

**Grid days**

`DISTINCTCOUNT(National[day])`
