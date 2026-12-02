# Detection evaluation design

**Status:** Draft

## 1. Purpose and scope

Detection evaluation measures how well detection finds mules. At each observation point it checks
a detector's alerts against the ground truth, over periods the detector was not trained or tuned on,
and reports the results by which each detector is evaluated and compared. It plays the part of the
backtesting a bank does before changes to its rules or models go live.

**In scope:**

- the temporal split: the training, validation and test periods, and the observation points and
  outcome windows within them;
- which accounts count as actual mules at an observation point, and which accounts are assessed;
- the alert budget at which detection is measured;
- the performance metrics, the measures by which a detector is evaluated;
- detection effectiveness by laundering pattern.

**Out of scope:**

- designing, building or tuning the rules or models, which belong to the rules engine and the ML
  model;
- giving detection any ground truth or evaluation result, since detection never reads the ground
  truth;
- investigating alerts or confirming mules, which belongs to a bank's case management, outside the
  project.

## 2. Context

Detection evaluation sits in the ground truth and evaluation context of the
[solution_architecture.md](solution_architecture.md) (Domain model).

- **It gives detection** the observation points of the temporal split and the assessed accounts at
  each, and nothing else.
- **It receives** each detector's score for every assessed account at each observation point (the
  rules engine's, and later the ML model's), and the ground truth: the account labels and the
  transaction labels.
- **It produces** each detector's results: its performance metrics in each period, and its
  detection effectiveness by laundering pattern.

## 3. Quality goals

- **Validity.** Detection evaluation's results are a true measure of how a detector would perform
  in operation: the detector uses only information available at each observation point, and its
  alerts are evaluated against what happens after it, beyond what the detector could see.
- **Comparability.** Detectors are measured on identical terms: the same accounts, actual mules,
  temporal split, alert budget and performance metrics, so they are compared like for like.
- **Reproducibility and traceability.** Running detection evaluation again on the same inputs with
  the same version of the code gives identical results, and each result records which inputs and
  which version of the code produced it.

## 4. Solution strategy

Detectors are evaluated by backtesting at account level, with daily observation points, as in a
bank's nightly monitoring run. At each observation point, a detector scores each assessed account,
the accounts with the highest scores, up to the alert budget, are alerted, and the alerts are
checked against the actual mules in the outcome window after that point. The approach delivers
each quality goal:

- **Validity:** a detector sees only transactions before an observation point, and the actual
  mules come from the outcome window after it. The periods follow the calendar: a detector is
  trained and tuned once, on the training and validation periods, and then fixed and run at each
  test observation point, so its reported results come from outcomes it was never trained or tuned
  on.
- **Comparability:** every detector is evaluated on the same temporal split, assessed accounts,
  actual mules, alert budget and performance metrics.
- **Reproducibility and traceability:** results are produced by a deterministic pipeline from
  version-controlled code, and each result records the code version and the content hashes of its
  inputs, so it can be reproduced and traced to them.

## 5. Building block view

![Figure 1. Building blocks of detection evaluation, with the detector and ground truth they receive from and the results they produce](../figures/detection_evaluation_building_blocks.svg)

Figure 1. Building blocks of detection evaluation for one observation point.

| Building block | Responsibility |
|---|---|
| Temporal split | Sets the periods, observation points and outcome windows, and gives a detector the observation points |
| Assessed accounts | Decides which accounts are assessed at each observation point, and gives them to a detector |
| Actual mule lookup | Finds the actual mules at each observation point from the account labels |
| Alert selection | Alerts the assessed accounts with the highest scores, up to the alert budget |
| Alert outcomes | Marks each alert a true or false positive and each actual mule not alerted a missed mule, and sets aside alerts on accounts already mules |
| Performance metrics | Computes the performance metrics for each observation point and period |
| Laundering pattern attribution | Links actual mules to the schemes and laundering patterns they take part in, for detection effectiveness by laundering pattern |
| Result record | Records each result with the code version and the content hashes of its inputs |

Table 1. Building blocks of detection evaluation, in the order they act at an observation point.

## 6. Runtime view

Detection evaluation and a detector run separately and exchange data, in three runs (Figure 2):

![Figure 2. Sequence of the three runs: the temporal split, the detection run and the evaluation run, with the data stored between them, and the repetition on the validation period](../figures/detection_evaluation_runtime.svg)

Figure 2. The three runs and the data they exchange, over time.

1. **Temporal split,** once: detection evaluation sets the periods, observation points and outcome
   windows, works out the assessed accounts at each observation point, and makes the observation
   points and assessed accounts available to detectors.
2. **Detection run,** by the detector: at each observation point in a period, it scores each
   assessed account from the transactions before that point, and stores its scores.
3. **Evaluation run,** by detection evaluation, at each observation point in the same period:
   1. **Actual mule lookup:** the assessed accounts that become mules in the outcome window, from
      the account labels.
   2. **Alert selection:** the assessed accounts with the highest scores, up to the alert budget,
      are alerted.
   3. **Alert outcomes:** each alert is marked a true or false positive and each actual mule not
      alerted a missed mule; alerts on accounts already mules are set aside.
   4. **Performance metrics:** computed for the observation point, then combined over the period
      (section 7.3).
   5. **Laundering pattern attribution:** the actual mules are linked to their laundering
      patterns; how detection effectiveness is computed from them is *Pending*.
   6. **Result record:** the results are recorded with the code version and the content hashes of
      their inputs.

While a detector is tuned, the detection and evaluation runs repeat on the validation period. Once
tuning ends, they run once on the test period, for the detector's reported results.

## 7. Detailed design

### 7.1 Temporal split

The temporal split rests on the evidence in
[temporal_data_analysis.md](../data/temporal_data_analysis.md), and the reasons for its choices are
in section 8.1.

![Figure 3. Timeline of the temporal split: the training, validation and test periods, the daily observation points, and the observation and outcome windows for the observation point at 00:00 on 8 September](../figures/temporal_split_timeline.svg)

Figure 3. The temporal split over 1 to 18 September 2022.

| Period | Days | Observation points, 00:00 | Used for | Assessed accounts | Already mules | Actual mules | Mules without history |
|---|---|---|---|---|---|---|---|
| Training | Thu 1 to Mon 5 Sep | 2 to 5 Sep | Building a detector | 1,969,386 | 290 | 213 | 3 |
| Validation | Tue 6 to Wed 7 Sep | 6 and 7 Sep | Tuning, as often as needed | 1,025,219 | 571 | 229 | 0 |
| Test | Thu 8 to Sat 10 Sep | 8 to 10 Sep | Reported results, run once | 1,542,095 | 1,739 | 334 | 1 |
| Not used | Sun 11 to Sun 18 Sep | None | Nothing: normal activity has stopped | | | | |

Table 2. The temporal split, with accounts summed over each period's observation points, from the
temporal data analysis notebook.

At each observation point:

- the **outcome window** is one day, and stays within its period;
- **assessed accounts** have at least one transaction before the observation point;
- **accounts already mules**, which became mules before the point, stay among the assessed
  accounts, since removing them would reveal the ground truth to a detector;
- **actual mules** are assessed accounts that become mules within the outcome window;
- **mules without history** become mules within the outcome window but had no transaction before
  the point, so they are not assessed and not counted as actual mules.

#### Training set

*This part describes how a model's training set is built, and moves to the ML model design once
it is written.*

Each of the training period's four observation points gives a snapshot of the assessed accounts,
and the four snapshots are stacked into one training set, on which a model is trained once. A
snapshot holds one example for each account assessed at its observation point: the account,
described only by the transactions before the point, and whether it becomes a mule in the outcome
window after it. An account active on several days appears in several snapshots, each time with a
longer history.

| Snapshot (observation point) | Transactions a detector sees | Outcome window |
|---|---|---|
| 00:00, Friday 2 Sep | 1 Sep | 2 Sep |
| 00:00, Saturday 3 Sep | 1 and 2 Sep | 3 Sep |
| 00:00, Sunday 4 Sep | 1 to 3 Sep | 4 Sep |
| 00:00, Monday 5 Sep | 1 to 4 Sep | 5 Sep |

Table 3. The training period's snapshots, stacked into one training set; their assessed accounts
are summed in Table 2.

### 7.2 Alert budget

The alert budget stands for the number of accounts a bank's investigators can review each day
([bank_detection_architecture.md](../domain/bank_detection_architecture.md), How the pipeline
works). Measuring every detector at the same budget compares detectors on the same workload,
whatever the scale of their scores. The reasons for the choices below are in section 8.2.

**Who applies it.** Detection evaluation applies the budget; a detector outputs only a score, which
may be empty, for each assessed account.

**Its value.** The budget is 115 accounts at each observation point, the same in every period and
for every detector, and does not change with the number of assessed accounts. Results are also
reported at 58 and 230 accounts. The values are set in configuration.

**Alert selection.** At each observation point, the assessed accounts are ranked by score, highest
first, and the first 115 are alerted. Accounts already mules are ranked with the rest, so an alert
on one uses a place in the budget.

**Ties at the cut-off.** Rule scores can take few distinct values, so many accounts can share the
score at the last place in the budget. Tied accounts are put in a random order with a fixed seed,
so the same scores always give the same alerts, and no account attribute, such as its bank,
decides which are alerted. The number of accounts tied at the cut-off is recorded with the results.

**Fewer flagged accounts than the budget.** A detector may leave an assessed account's score
empty, meaning it does not flag the account, e.g. when no rule fires on it. Accounts with an empty
score are not alerted, so a detector can alert fewer accounts than the budget. The unused part of
the budget is recorded with the results.

**Repeat alerts.** Each observation point is evaluated on its own, so an account can be alerted on
several days.

### 7.3 Performance metrics

The performance metrics are worked out for each period, from its observation points, at each alert
budget in section 7.2. Alert outcomes are as defined in [glossary.md](../domain/glossary.md). The
reasons for the choices below are in section 8.3.

**What is counted.**

- Each period is measured against its own actual mules.
- An alert on an actual mule counts as a true positive, even if the account has not yet finished
  its first receive-and-send.
- Alerts on accounts already mules are neither true nor false positives. They are left out of
  every metric, and their number is reported separately.
- Mules without history are not counted as missed mules; their number is reported separately.

**The metrics.**

| Metric | What it measures | Role |
|---|---|---|
| Precision at the budget | The share of alerts that are true positives | Main |
| Recall at the budget | The share of actual mules alerted | Main |
| PR-AUC | Precision across every possible budget, from the top-ranked account to all of them | Main |
| Accuracy at the budget | The share of assessed accounts correctly alerted or correctly not alerted: true positives and true negatives | Secondary |
| ROC-AUC | The chance that an actual mule is ranked above an actual non-mule | Secondary |

Table 4. Performance metrics.

Accuracy and ROC-AUC are reported with a note on why they mislead for rare events. With at most
120 actual mules among 437,073 to 512,907 assessed accounts at each training and validation
observation point (Table 8), accuracy is close to 100% whatever a detector does, and ROC-AUC can
be high for a detector whose alerts are mostly false positives
([Saito and Rehmsmeier, 2015](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432)).

**Combining a period's observation points.** Precision, recall and accuracy are pooled: true
positives, alerts, actual mules and the other counts are added up over the period's observation
points, then divided. The value at each observation point is reported beside the pooled one.
PR-AUC and ROC-AUC are worked out at each observation point, since a detector's scores are ranked
within an observation point, and averaged over the period's points. PR-AUC is worked out as average
precision, which steps between points on the curve rather than drawing straight lines between them,
since straight lines overstate the area
([Davis and Goadrich, 2006](https://dl.acm.org/doi/10.1145/1143844.1143874)). Accounts with an empty
score are ranked last, all tied.

**Reporting.** Each rate is reported with the counts behind it: true positives, alerts and actual
mules. Each period's results are reported with its weekend days.

### 7.4 Detection effectiveness by laundering pattern

*Pending.* Evidence to build on when this section is designed:

**Laundering in and outside a scheme.** Every period holds laundering both in a scheme and outside
any scheme. Laundering outside any scheme is a large share of each period's laundering
transactions, but few mules have laundering only outside a scheme. Laundering outside any scheme
mostly involves accounts that only send or only receive laundering payments. The mules counted are
all accounts becoming mules in an outcome window, with mules without history among them, so they
exceed the actual mules in Table 2 by those mules.

| Period | Laundering in a scheme | Laundering outside any scheme | Mules in the outcome window | In a scheme only | Both | Outside any scheme only |
|---|---|---|---|---|---|---|
| Training (2 to 5 Sep) | 897 | 780 | 216 | 207 | 7 | 2 |
| Validation (6 and 7 Sep) | 650 | 378 | 229 | 218 | 7 | 4 |
| Test (8 to 10 Sep) | 913 | 582 | 335 | 313 | 11 | 11 |

Table 5. Laundering transactions on each period's observation days, and each period's mules in
the outcome window by whether their laundering payments are in a scheme, outside any scheme or
both, from the temporal data analysis notebook.

## 8. Design decisions

Each decision states why it is needed, the options compared and the choice made. Each heading is
a short form of the title of the decision's entry in [decisions.md](../records/decisions.md).

### 8.1 Temporal split

The decisions are for questions in [temporal_data_analysis.md](../data/temporal_data_analysis.md),
"What the temporal split must decide".

#### Use the days after 10 September only to see outcomes

The days after 10 September hold about a fifth of the mules but almost no normal activity, so they
add mules but cannot be evaluated on as if they were normal days. This answers question 1. Leaving
them out entirely, using them only to see outcomes, and making them the test period were compared.
Testing on them would give results no bank could match, with laundering 56.5% to 72.7% of each
day's transactions. Only an outcome window may reach into them, and since no observation point
falls after 10 September and each outcome window is one day, none does.

#### Divide 1 to 10 September into training, validation and test periods

A detector must be trained and tuned on different days from those it is tested on, so that its
reported results come from days it never saw, as in a bank's backtest. This answers question 2.
Three principles set the division:

- **Time order.** The periods follow the calendar, training first and test last, so a detector is
  always tested on days after those it was trained and tuned on.
- **Whole days.** Boundaries fall between days, so each period's share of the data follows its
  days rather than a set percentage.
- **Enough mules in each period.** Mules are rare, so the number of mules a period holds, not its
  share of transactions, decides whether its performance metrics are stable. The test period,
  which gives the reported result, should hold the most, without leaving training too few.

Three divisions were compared. Option B, chosen, gives the test period the most accounts becoming
mules (335) while keeping training (231) and validation (229) close to each other. Option A follows
the 60/20/20 rule of thumb but leaves the test period the fewest (202), and option C leaves
training only 153. "Accounts becoming mules" counts mules by the day they became one, a stand-in
for each period's actual mules before the observation points were set.

| Option | Period | Days | Weekend days | Transactions | Laundering | Accounts becoming mules |
|---|---|---|---|---|---|---|
| A (6/2/2) | Training | Thu 1 to Tue 6 | 2 | 3,248,921 | 2,530 | 340 |
| | Validation | Wed 7 to Thu 8 | 0 | 965,524 | 1,036 | 253 |
| | Test | Fri 9 to Sat 10 | 1 | 862,792 | 956 | 202 |
| **B (5/2/3), chosen** | Training | Thu 1 to Mon 5 | 2 | 2,766,832 | 1,999 | 231 |
| | Validation | Tue 6 to Wed 7 | 0 | 964,840 | 1,028 | 229 |
| | Test | Thu 8 to Sat 10 | 1 | 1,345,565 | 1,495 | 335 |
| C (4/3/3) | Training | Thu 1 to Sun 4 | 2 | 2,284,182 | 1,528 | 153 |
| | Validation | Mon 5 to Wed 7 | 0 | 1,447,490 | 1,499 | 307 |
| | Test | Thu 8 to Sat 10 | 1 | 1,345,565 | 1,495 | 335 |

Table 6. Candidate divisions of 1 to 10 September, from the temporal data analysis notebook.

#### Keep the periods' mix of weekdays and weekends as it falls

Volume is lower and the laundering share higher at weekends, so periods with different days could
give different results for reasons other than the detector. This answers question 3. Rebalancing
the periods would mean interleaving days, which breaks time order. Making the rules insensitive to
the weekly pattern is a choice about how each rule is built, so it is left to the rules engine
design. Section 10 sets out the effect of the mix as a limitation.

#### Count as actual mules the accounts that become mules within the outcome window

A detector's alerts can only be checked against a rule for which accounts count as mules at each
observation point. This answers part of question 4. Counting accounts already mules before the
observation point, or either kind, would measure the test period against laundering done in
earlier periods, and count the same account in several periods.

#### Observe accounts daily with a fixed outcome window

A detector is evaluated at points in time: it scores accounts from the transactions before each
point, and its alerts are checked against what happens after it. When the points fall, and how far
ahead each looks, decide which mules each period is measured against and how much history an
account has before each point. This answers part of question 4. Three constraints set the design:

- **Outcome windows stay in their own period.** A training or validation outcome window that ran
  into a later period would let a detector be trained or tuned on outcomes from that later period.
  Validation has two days, so the outcome window is at most two days.
- **The same outcome window length for every period,** so periods are compared on equal terms.
- **Some history before every observation point,** so none falls at 1 September, 00:00.

Three designs were compared. Design B1, chosen, counts every mule from 2 to 10 September exactly
once, in the period in which it becomes a mule, and uses every day of normal activity. Design A
leaves days unused and has the fewest mules. Design B2's counts are larger only because
overlapping two-day windows count the same mule at two observation points. Under B1 the mules per
period (216, 229 and 335) are close to the stand-in counts used to divide the days (231, 229 and
335, Table 6), so the division stands. The designs were compared before assessed accounts were
set, so the counts are all accounts becoming mules in an outcome window, mules without history
among them.

| Design | Period | Observation points | Outcome window | Mules in the outcome window |
|---|---|---|---|---|
| A (one per period) | Training | 4 Sep | 2 days | 150 |
| | Validation | 6 Sep | 2 days | 229 |
| | Test | 8 Sep | 2 days | 226 |
| **B1 (daily), chosen** | Training | 2 to 5 Sep | 1 day | 216 |
| | Validation | 6 and 7 Sep | 1 day | 229 |
| | Test | 8 to 10 Sep | 1 day | 335 |
| B2 (daily) | Training | 2 to 4 Sep | 2 days | 328 |
| | Validation | 6 Sep | 2 days | 229 |
| | Test | 8 to 10 Sep | 2 days | 624 |

Table 7. Candidate observation points and outcome windows, with the mules in the outcome window
in each period summed over its observation points, from the temporal data analysis notebook.

#### Assess accounts with at least one transaction before the observation point

The accounts a detector scores at each observation point set which mules it can miss and which new
accounts it can catch. This answers the rest of question 4. No minimum history would count
accounts detection could not have seen as missed mules, and a longer minimum, e.g. a day, would
leave out the new accounts that rules aimed at early activity are meant to catch; 27 of the 1,003
mules become mules within 24 hours of first appearing. Removing accounts already mules before
ranking would mean detection reads the ground truth, and counting them as actual non-mules would
penalise detection for alerting genuine mules.

Question 5 needed no decision: every period holds laundering both in and outside a scheme
(section 7.4).

### 8.2 Alert budget

#### Apply the alert budget in evaluation, not in each detector

Scoring gives each account a value; prioritisation orders the accounts by it and cuts them at the
alert budget. Which component does the cutting decides whether every detector is cut the same way.
A detector applying the budget itself, and evaluation applying it to every detector's scores, were
compared. Evaluation applies it, so every detector is cut the same way and several budgets can be
tried on the same scores. A detector keeps its own scoring, e.g. the rules engine's rule for
turning rule hits into a score.

#### Set the alert budget from the validation period's actual mules

The alert budget sets the workload at which precision and recall are measured, so it should sit
near the number of actual mules at an observation point: a smaller budget caps recall, and a
larger one caps precision. Only the training and validation observation points are counted, so the
test period has no influence on the budget. Actual mules rise steadily from 26 on 2 September to
120 on 7 September, while assessed accounts change little after the first day.

| Observation point | Period | Assessed accounts | Already mules | Actual mules |
|---|---|---|---|---|
| Fri 2 Sep | Training | 437,073 | 15 | 26 |
| Sat 3 Sep | Training | 509,993 | 41 | 39 |
| Sun 4 Sep | Training | 510,772 | 81 | 70 |
| Mon 5 Sep | Training | 511,548 | 153 | 78 |
| Tue 6 Sep | Validation | 512,312 | 231 | 109 |
| Wed 7 Sep | Validation | 512,907 | 340 | 120 |

Table 8. Accounts at each training and validation observation point, from the alert budget
analysis notebook.

Three bases were compared:

| Basis | Value |
|---|---|
| Median over all six observation points | 74 |
| **Mean over the validation observation points, chosen** | 114.5 |
| Last observation point (7 Sep) | 120 |

Table 9. Candidate bases for the alert budget, from the actual mules in Table 8.

The mean over the validation observation points, rounded to 115, was chosen: these are the most
recent days before the test period, as a bank sizes capacity on recent volume, and two days give a
firmer basis than one. The median is pulled down by the early days. Half and double the budget, 58
and 230, are also reported, to show how results change with workload.

### 8.3 Performance metrics

#### Pool a period's observation points for precision and recall

A period has several observation points, so their results must be combined into one figure per
period. Two ways were compared. Pooling adds up the counts over the period's points before
dividing: every actual mule counts once, the rates agree with the counts reported beside them, and
no quiet day can swing the result, but busy days dominate. Averaging the daily values counts every
day equally, but a quiet day's rates are noisy, a day without actual mules has no recall, and the
average does not agree with the period's counts. Pooling was chosen, with the value at each
observation point reported beside it to show the variation pooling hides. With the same budget
every day, the two give nearly the same precision, so the choice matters mostly for recall.
Accuracy is pooled the same way.

#### Work out PR-AUC and ROC-AUC at each observation point, as average precision for PR-AUC

PR-AUC and ROC-AUC rank accounts by score, so it matters which scores are ranked together. Ranking
all of a period's account scores together and ranking them at each observation point were
compared. Ranking together would compare scores from different days, which a detector never
compares, since alerts are chosen within an observation point. The values at each observation
point are averaged over the period. PR-AUC is worked out as average precision, which steps between
points on the curve; drawing straight lines between them, the trapezoid form, overstates the area.

## 9. Data

Detection evaluation reads four datasets and writes three. The zones they sit in and the lineage
between them are in [solution_architecture.md](solution_architecture.md), Data architecture.

| Dataset | Contents | Built by |
|---|---|---|
| Prepared transactions | Used only to work out the assessed accounts | Transaction preparation |
| Account labels | Whether each account is a mule, and when it became one | Ground truth |
| Transaction labels | Each transaction's laundering flag, and its scheme and laundering pattern where known | Ground truth |
| Scores | One row per assessed account per observation point: the score, which may be empty | Each detector |

Table 10. Datasets detection evaluation reads.

| Dataset | Contents | Read by |
|---|---|---|
| Temporal split | One row per observation point: its time, its period and the end of its outcome window | Detectors, detection evaluation |
| Assessed accounts | One row per account per observation point | Detectors, detection evaluation |
| Results | For each detector, period and alert budget: the performance metrics and the counts behind them, the value at each observation point, and the code version and input hashes | Reports |

Table 11. Datasets detection evaluation writes.

**Assessed accounts are set by evaluation.** Detection evaluation works out the assessed accounts at
each observation point from the prepared transactions, the same data a detector sees, and every
detector scores exactly those accounts. They come from transactions, not the ground truth, so a
detector can read them.

**Data contracts.** Each dataset passed between detection evaluation and another bounded context
is checked against its data contract: the temporal split, the assessed accounts, the scores and the
results. The scores contract checks one row for each assessed account at each observation point,
with no account missing or added, and a score that is a number or empty.

**Lineage check.** Before scores and labels are joined, detection evaluation checks that every
input records the same raw transactions file hash, and does not run if they differ. The results
record those hashes. This needs the account labels to record the raw transactions file's hash and
the transaction labels to record the patterns file's hash, which they do not yet do.

## 10. Risks, limitations and assumptions

- **Synthetic ground truth.** The labels are complete, immediate and certain, unlike a bank's,
  which come late and partly from investigations ([data/README.md](../../data/README.md), How the
  laundering flag is set).
- **Unused mules.** The 208 accounts that become mules after 10 September are not used as actual
  mules.
- **Small numbers.** The test period has 334 actual mules over three days (Table 2), so results
  for single days or laundering patterns rest on few mules.
- **Alert budget set before the test period.** Actual mules per observation point rose steadily
  through training and validation (Table 8). The budget, set from validation, may therefore sit
  below or above the number of actual mules on a test day, which caps recall or precision on that
  day for every detector alike.
- **Repeat alerts.** Each observation point is evaluated on its own, so an account can be alerted
  on several days. A bank would usually stop repeat alerts on an account already under review;
  AMLworld has no alert history for that to act on.
- **Weekdays and weekends.** The periods are not balanced for weekdays and weekends: training
  holds two weekend days (Saturday 3 and Sunday 4 September), validation none, and test one
  (Saturday 10), while weekends have lower volume and a higher laundering share. The effect is
  smaller than the mix suggests, because the observation window covers all earlier days, not only
  its own period's. Thresholds tuned on validation are tuned on weekdays only.
- **Assumption:** a bank observes accounts once a day, and an account exists to it from its first
  transaction.
- **Assumption:** investigation capacity, and so the alert budget, is the same every day, on
  weekends as on weekdays.

## 11. Open questions

- confidence intervals for the performance metrics, given the small numbers of actual mules (7.3);
- detection effectiveness by laundering pattern (7.4), with the related items in
  [backlog.md](../records/backlog.md): a "no scheme" group, patterns the mule label cannot measure,
  fragment schemes, and measuring by scheme as well as by account;
- whether detection evaluation also covers threshold choice and stability, which the solution
  architecture lists;
- splitting by owner, in [backlog.md](../records/backlog.md).
