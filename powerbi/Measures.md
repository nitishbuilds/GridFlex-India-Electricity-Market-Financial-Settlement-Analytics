# Measure reference

The audit is payable-positive. Original and latest aggregate one row per buyer-week. A negative revision reduces the net payable. Blue denotes a decrease and orange an increase on the change cards. Cr denotes INR crore. Each percentage uses its own selected denominator. Technical source columns are hidden from the field list.

## Scheduling

All daily ratios use the selected totals. Match daily errors to interval weeks before comparing. Debit ranks are fixed within the release, so date filters select a subset of those days. A single cut models a hypothetical change. Multiple explicit cuts leave the scenario blank.

**Scheduled MU**

`SUM(Dispatch[schedule_mwh])/1000`

**Actual MU**

`SUM(Dispatch[actual_mwh])/1000`

**Variance MWh**

`SUM(Dispatch[error_mwh])`

**Above schedule MWh**

`IF([Variance MWh]>0,[Variance MWh])`

**Below schedule MWh**

`IF([Variance MWh]<0,[Variance MWh])`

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

`VAR Cut = IF(ISFILTERED(Sensitivity[ReductionPct]), SELECTEDVALUE(Sensitivity[ReductionPct]),10) RETURN IF(COUNTROWS(Dispatch)>0 && NOT ISBLANK(Cut),COALESCE([Tail debit Cr],0)*0.25*Cut/100)`

**Matched daily WAPE**

`VAR Weeks = VALUES('Hour'[week]) RETURN IF(COUNTROWS('Hour')>0,CALCULATE([Daily WAPE],KEEPFILTERS(TREATAS(Weeks,Dispatch[week]))))`

**Schedule title**

`"Schedule vs actual in MU   /   " & SELECTEDVALUE(Buyer[State], "Selected states")`

## Weekly settlement

A version replaces the previous balance only for the named buyer and week. Compare component sums to the original. Sum absolute movements before netting across buyers. The concentration note uses the top two contributing buyers when three or more contribute. With two it reports the leader, and with one it identifies the largest buyer-week. Sign changes require strictly opposite endpoints.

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

**Revision ink**

`SWITCH(TRUE(),[Revision Cr]<0,"#1556A4",[Revision Cr]>0,"#BA451C","#1B2126")`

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

`IF([Balances]>0,1.605)`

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

**Revision increase Cr**

`IF([Revision Cr]>0,[Revision Cr])`

**Revision decrease Cr**

`IF([Revision Cr]<0,[Revision Cr])`

**Revision focus**

`VAR GrossMove = [Absolute movement Cr] VAR Movers = FILTER(ADDCOLUMNS(VALUES(Buyer[State]),"@Move",[Absolute movement Cr]),[@Move]>0) VAR Leaders = TOPN(IF(COUNTROWS(Movers)>2,2,1),Movers,[@Move],DESC,Buyer[State],ASC) VAR BuyerNames = CONCATENATEX(Leaders,Buyer[State]," and ",[@Move],DESC,Buyer[State],ASC) VAR LeaderShare = DIVIDE(SUMX(Leaders,[@Move]),GrossMove) VAR Biggest = TOPN(1,Audit,ABS(Audit[change_inr]),DESC,Audit[week],ASC,Audit[state],ASC) RETURN SWITCH(TRUE(),ISBLANK([Balances]),"No balances in this selection", GrossMove=0,"No net changes to individual balances in this selection", COUNTROWS(Movers)=1,"Largest change   /   " & CONCATENATEX(Biggest,Audit[state] & "   ·   " & FORMAT(Audit[week],"dd MMM yyyy") & "   ·   " & FORMAT(Audit[change_inr]/10000000,"+₹#,0.00;−₹#,0.00;₹0.00") & " Cr"), BuyerNames & "   /   " & FORMAT(LeaderShare,"0.00%") & " of absolute revision movement")`

**Control note**

`VAR N = [Failures] VAR Gap = [Tolerance INR] - [Max error INR] RETURN SWITCH(TRUE(),ISBLANK([Balances]),"No buyer-weeks in this selection", N>0,FORMAT(N,"#,0") & IF(N=1," failed check"," failed checks") & "   /   Largest excess over tolerance   ₹" & FORMAT(-Gap,"0.000"), "All checks pass   /   Largest residual ₹" & FORMAT([Max error INR],"0.00") & "   ·   ₹" & FORMAT(Gap,"0.000") & " below the ₹" & FORMAT([Tolerance INR],"0.000") & " rounding limit")`

**Control ink**

`IF([Failures]>0,"#BA451C","#1556A4")`

**Reversal direction**

`IF(ISINSCOPE(Audit[balance]),SWITCH(TRUE(),[To receivable]>0,"Payable → Receivable",[To payable]>0,"Receivable → Payable"))`

**Reversal focus**

`VAR FlipsOnly = FILTER(Audit,Audit[original]*Audit[latest]<0) VAR Biggest = TOPN(1,FlipsOnly,ABS(Audit[change_inr]),DESC,Audit[week],ASC,Audit[state],ASC) RETURN SWITCH(TRUE(),ISBLANK([Balances]),"No balances in this selection", [Reversals]=0,"No reversals   /   See Reconciliation for the complete ledger", IF([Reversals]=1,"Selected reversal","Largest reversal") & "   /   " & CONCATENATEX(Biggest,Audit[state] & "   ·   " & FORMAT(Audit[week],"dd MMM yyyy") & "   ·   ₹" & FORMAT(ABS(Audit[original])/10000000,"#,0.00") & IF(Audit[original]>0," Cr payable"," Cr receivable") & "  →  ₹" & FORMAT(ABS(Audit[latest])/10000000,"#,0.00") & IF(Audit[latest]>0," Cr payable"," Cr receivable")))`

**Latest week**

`MAX(Audit[week])`

**Week trend title**

`"Weekly net (₹ Cr)   /   " & SELECTEDVALUE(Buyer[State], "Selected states")`

**Direction title**

`VAR N = [Reversals] RETURN SWITCH(TRUE(),ISBLANK(N),"No balances in this selection",N=0,"No reversals",FORMAT(N,"0") & IF(N=1," reversal"," reversals") & "   /   Receivable  ←  ₹ Cr  →  Payable")`

**Buyer share**

`DIVIDE([Absolute movement Cr],CALCULATE([Absolute movement Cr],ALLSELECTED(Buyer[State])))`

## Western supply and DSM

Restrict the intensity denominator to supplied energy with matching market data. Matched shortage uses the same state-months as DSM, summing published shortages and requirements separately. Keep total supply and shortage on full CEA coverage. Only state rows receive a rank within the selected peers. Compare demand only between revised observations a year apart.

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

**Matched shortage MU**

`SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[shortage_mu])`

**Matched requirement MU**

`SUMX(FILTER(West,NOT ISBLANK(West[gross_mu])),West[required_mu])`

**Matched shortage rate**

`DIVIDE([Matched shortage MU],[Matched requirement MU])`

**Supply gap MU**

`IF(NOT ISBLANK([Requirement MU]) && NOT ISBLANK([Supply MU]),[Requirement MU]-[Supply MU])`

**Supply months**

`DISTINCTCOUNT(West[month])`

**Market coverage**

`VAR Pairs = [Matched months] VAR SupplyCount = [Supply months] VAR StateRates = FILTER(ADDCOLUMNS(VALUES(West[state]),"@Rate",[DSM intensity]),NOT ISBLANK([@Rate])) VAR TopState = TOPN(1,StateRates,[@Rate],DESC,West[state],ASC) RETURN IF(ISBLANK(SupplyCount),"No state observations in this selection", IF(ISBLANK(Pairs),"No matched DSM observations", CONCATENATEX(TopState,West[state] & "   ·   " & FORMAT([@Rate],"0.00%") & " DSM intensity") & "   /   " & FORMAT(Pairs,"0") & IF(Pairs=1," matched month"," matched months")) & "   /   " & FORMAT(SupplyCount,"0") & IF(SupplyCount=1," CEA month"," CEA months"))`

**Peak MW**

`MAX(West[peak_mw])`

**Peak served MW**

`MAX(West[served_mw])`

**Gap revision MU**

`SUM(West[revision_mu])`

**Intensity rank**

`IF(ISINSCOPE(West[state]) && NOT ISBLANK([DSM intensity]),RANKX(FILTER(ALLSELECTED(West[state]),NOT ISBLANK([DSM intensity])),[DSM intensity],,DESC,Dense))`

**Matched months**

`CALCULATE(DISTINCTCOUNT(West[month]),FILTER(West,NOT ISBLANK(West[gross_mu])))`

**Latest supply month**

`MAX(West[month])`

**Market title**

`VAR N=[Matched months] RETURN IF(ISBLANK(N),"No DSM publication for selected months","DSM / matched supply   ·   " & FORMAT(N,"0") & IF(N=1," month"," months"))`

**Demand change**

`VAR MonthKey=SELECTEDVALUE(MarketMonth[Period]) VAR Prev=IF(NOT ISBLANK(MonthKey),CALCULATE([Requirement MU],REMOVEFILTERS(MarketMonth),MarketMonth[Period]=EDATE(MonthKey,-12),West[status]="revised")) RETURN IF(NOT ISBLANK(MonthKey) && SELECTEDVALUE(West[status])="revised" && NOT ISBLANK([Requirement MU]),DIVIDE([Requirement MU]-Prev,Prev))`

## Interval sample

Each row retains the sum of absolute 15-minute deviations for a buyer, week and clock hour. This preserves the effect of offsetting blocks.

**Scheduling focus**

`VAR GroupsByHour = FILTER(ADDCOLUMNS(VALUES('Hour'[hour]),"@Error",[Interval WAPE]),NOT ISBLANK([@Error])) VAR PeakHour = TOPN(1,GroupsByHour,[@Error],DESC,'Hour'[hour],ASC) VAR BlockRate = [Interval WAPE] VAR DayRate = [Matched daily WAPE] RETURN SWITCH(TRUE(),ISBLANK(BlockRate),"No interval observations for the selected weeks   /   Daily measures use the selected dates", "Highest interval WAPE   /   " & CONCATENATEX(PeakHour,FORMAT('Hour'[hour],"00") & ":00 IST   ·   " & FORMAT([@Error],"0.00%")) & IF(NOT ISBLANK(DayRate) && BlockRate>0,"   /   Daily netting masks " & FORMAT(1-DIVIDE(DayRate,BlockRate),"0.0%") & " of matched error",""))`

**Interval MWh**

`SUM('Hour'[absolute_mwh])`

**Interval WAPE**

`DIVIDE([Interval MWh],SUM('Hour'[schedule_mwh]))`

**Interval coverage**

`VAR W = MAX('Hour'[week]) RETURN IF(ISBLANK(W),"No interval data for selected weeks","Interval WAPE by IST hour   /   " & FORMAT(W,"dd MMM") & " – " & FORMAT(W+6,"dd MMM yyyy"))`

## Publication history

Use posting dates for tracing a revision step. Summing successive published balances would count obligations more than once.

**Step Cr**

`SUM(History[step_inr])/10000000`

**Observed Cr**

`IF(HASONEVALUE(History[posted]),SUM(History[net_inr])/10000000)`

## All-India grid

Weight each daily mean equally. State and publication status filters have no path to the national table.

**National daily rate**

`AVERAGE(National[mean_rate])`

**National volume MU**

`SUM(National[volume_mu])`

**Grid days**

`DISTINCTCOUNT(National[day])`
