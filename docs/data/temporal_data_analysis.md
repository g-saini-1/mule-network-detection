# Temporal data analysis

**Status:** Complete, Stage 2

How transactions, laundering and mules are spread over the 18 days of HI-Small, and the questions
this raises for the temporal split. The split itself is designed in
[detection_evaluation_design.md](../architecture/detection_evaluation_design.md). Facts about the
data as a whole, e.g. that normal activity stops after 10 September, are in
[data/README.md](../../data/README.md) (Key characteristics). The figures come from
`notebooks/temporal_data_analysis.ipynb`.

![Figure 1. Transactions, laundering transactions, the laundering share and accounts becoming mules, per day, 1 to 18 September 2022](../figures/daily_transactions_laundering_and_mules.svg)

Figure 1. Daily figures, 1 to 18 September 2022, with weekends in bold; the shaded days are after
normal activity stops.

## What the data shows

**Transactions.** Volume is uneven from day to day. 1 September has the most transactions
(1,114,921). Saturday 3, Sunday 4 and Saturday 10 September have about 207,000 to 208,000 each,
Monday 5 to Thursday 8 September about 482,000 each, and Friday 9 September 654,467.

**Laundering in a scheme.** Laundering transactions in a scheme rise from 94 on 1 September to a
peak of 329 on 7 September. They carry on after normal activity stops, falling to 8 on
18 September.

**Laundering outside any scheme.** Laundering transactions outside any scheme stay between 155
and 238 a day from 1 to 10 September, and none falls after 10 September.

**Laundering share.** From 1 to 10 September, laundering transactions are between 0.03% (1
September) and 0.21% (10 September) of a day's transactions. The share is highest on the weekend
days, 0.19% on Saturday 3, 0.20% on Sunday 4 and 0.21% on Saturday 10 September, because
laundering keeps going while other activity drops. After 10 September it is between 56.5% and
72.7% a day.

**Accounts becoming mules.** The number of accounts becoming mules each day rises from 15 on
1 September to 133 on 8 September. 795 of the 1,003 mules become mules from 1 to 10 September;
the rest do so after it ([account_labelling_guide.md](account_labelling_guide.md), Accounts by
laundering role). No account becomes a mule after 16 September.

## What the temporal split must decide

1. **Should the days after 10 September be used, and if so, for what?** They hold about a fifth
   of the mules and of the laundering in schemes, but almost no normal activity, so they cannot
   be a realistic test period on their own.
2. **How should the 10 days of normal activity be divided between the training, validation and
   test periods?** Fewer accounts become mules in the first days.
3. **Should each period have a comparable mix of weekdays and weekends?** Volume is low on
   weekends and the laundering share is higher, so periods with different days hold very
   different volumes and shares.
4. **How much history must an account have before its observation point?** Mules that become mules
   in the first days have little history before them.
5. **Does every period need laundering both in and outside a scheme?** Laundering outside any
   scheme stops after 10 September, so any period after that holds laundering in schemes only.

## Where the questions are answered

Each question is answered by a decision in [decisions.md](../records/decisions.md). Once all
questions are answered, the temporal split is written up in
[detection_evaluation_design.md](../architecture/detection_evaluation_design.md). This analysis is
not updated as the questions are answered.
