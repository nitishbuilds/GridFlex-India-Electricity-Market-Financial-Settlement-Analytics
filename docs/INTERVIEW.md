# Interview, demonstration and stakeholder review

## Two-minute demonstration

**0–25 seconds.** Open the May comparison in the notebook. MP's provisional zero became 27 MU of shortage. Explain the change in reported demand and supply. Name the missing western settlement evidence.

**25–55 seconds.** Switch to the southern audit. Show Kerala, 4 May. The December correction replaces one weekly balance. Filter history for Karnataka that same week. The earlier June correction is still applicable. Explain why the latest file cannot overwrite all buyers.

**55–90 seconds.** Open Revision Analysis and the memo. Nine balances reversed direction. The pooled adjustment of −32.93 crore conceals 166.49 crore of absolute movements. Recommend a controller review of every reversal.

**90–120 seconds.** Change the editable reduction input to 15%. Explain the 55.50 crore exposure movement and the assumption on the addressable share. End with the final-week daily versus interval comparison and request block-level evidence before changing schedules.

## Questions worth preparing

| Challenge | Defensible response |
|---|---|
| Why electricity settlement? | Daily operations, signed monetary claims and delayed corrections create separate, testable management decisions. |
| Which sources carry authority? | CEA for supply, CERC for reported DSM volumes and SRPC for its own settlement accounts. None verifies cash movement. |
| What assumption failed? | A link labelled energy returned a peak chart. Heading validation and an executive-summary cross-check recovered the correct measure. |
| How do you prevent a false state mapping? | Match within document scope, verify spellings and test uniqueness. No beneficiary is automatically equivalent to its state. |
| What if a revision omits an entity? | Preserve that key's prior amount. Missing base detail goes to exceptions. An explicit zero is different. |
| How do you catch a many-to-many join? | Require unique source keys, reduce both sides first, assert merge cardinality and compare totals before and after. |
| What does a negative latest amount mean? | The buyer is entitled to receive under the observed account. It says nothing about collection. |
| Why not sum every revision? | Each publication gives replacement balances. Only consecutive changes telescope to the final adjustment. |
| Why inspect small net changes? | Opposite movements cancel. Absolute impact and direction flips measure the review burden. |
| Can 0.575 establish causality? | No. Rate, load mix and timing may drive both variables. The resampling interval measures descriptive uncertainty only. |
| Why no tariff simulation? | Published daily totals do not reconstruct interval bands and eligibility. Sensitivity exposes assumptions explicitly. |
| What changes under a DAX buyer slicer? | Buyer filters southern facts only. CALCULATE adds conditions, while ALLSELECTED provides the peer set for ranks. |
| How is a stale API response handled? | A failed or old reading cannot be fresh. Retain the last valid timestamp, avoid storing the key, leave an absent comparison blank. |
| What remains manual? | Image-only revision review, acceptance of new source formats and native Desktop validation. Scheduled staging never promotes new amounts automatically. |

## Practical exercises with answers

**SQL.** After loading the session views, find amended keys and determine whether movements offset each other.

```sql
-- Count unique affected buyer-weeks, including sign reversals.
SELECT count(*) AS changed,
       count(*) FILTER (WHERE original * latest < 0) AS flips,
       sum(change_inr) AS signed_change,
       sum(abs(change_inr)) AS absolute_change
FROM audit
WHERE revisions > 0;
```

Expected result is 31 keys, 9 flips, −329,306,289 INR net and 1,664,914,343 INR absolute. Follow-up exercise: group by state, then explain why summing absolute state totals differs from summing absolute buyer-week changes.

**Python.** Derive a concentration result without using the SQL ranks.

```python
import pandas as pd
# Work from the original daily debit amounts in paise.
d = pd.read_csv('data/processed/operations.csv')
# Give each buyer the same number of high-debit review dates.
selected = d.groupby('state').debit_p.nlargest(51)
# Compare the pooled selected paise with all debits.
print(f'{selected.sum() / d.debit_p.sum():.2%}')
```

Expected result is 56.39%. Repeat with 25 days. Explain why the concentration must weakly decrease when every debit is nonnegative.

## Resume bullets

- Built a Python and PostgreSQL settlement audit reconciling 1,260 daily records to 180 weekly obligations across five southern Indian states.
- Traced 35 partial revision entries and identified nine payment-direction reversals with ₹166.49 crore in absolute buyer-week adjustments.
- Developed an Excel sensitivity model and five-page Power BI project alongside a three-state DSM volume benchmark covering 15 comparable months.

## Feedback questions

1. Which amount would finance use at close, and which evidence is still needed?
2. Can operations locate a high-debit date and identify the next meter or schedule check?
3. Can a reviewer explain the difference between a shortage, a DSM volume and a payable?
4. Which posting delay or materiality would justify escalation?
5. Can the BI owner distinguish the staged source date from the analytical snapshot?

Record role, decision, observed confusion, impact, proposed change, accountable owner, acceptance test and review date. Prioritize wrong amounts or directions first, then missing evidence, then navigation. Retest the same task after each change. No stakeholder responses have been assumed.
