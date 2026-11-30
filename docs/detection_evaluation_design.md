# Detection evaluation design

**Status:** Draft, Stage 2

The internal design of detection evaluation, the component that measures detection against
the ground truth. Where it sits in the system, its inputs and its outputs are in
[solution_architecture.md](solution_architecture.md).

Detection evaluation plays the part of the backtesting environment a bank uses to test rule
changes on past data before they go live.

- **Point-in-time correctness.** Each period of the temporal split has a scoring time. Rules and
  features see only transactions before it, the same cut-off the labels use
  ([account_labelling_guide.md](account_labelling_guide.md), R6), and the label for that period
  comes from an outcome window after it.
- **Tuning and testing kept apart.** Rule thresholds and model settings are chosen on the train
  and validation periods. The test period is scored once, for the stage's reported result.
- **Champion and challenger.** Every detector writes scores in the same shape, so each stage's
  challenger is compared with the previous stage's champion on the same unit, label, split and
  alert budget ([scope_and_rationale.md](../scope_and_rationale.md) Section 5).

## Temporal split

The split rests on the evidence in [temporal_data_analysis.md](temporal_data_analysis.md), which
raises five questions. This section is built up as each is answered; each answer is recorded in
[decisions.md](decisions.md) in an entry headed "Detection evaluation:". The remaining open
choices, e.g. one scoring time rule for every account and splitting by owner, are in
[backlog.md](backlog.md) (Later stages).

### The days after 10 September only show outcomes

No scoring time falls after 10 September, and detection never sees transactions from those days.
The label for an account scored earlier may come from them, within its outcome window. This keeps
the accounts that become mules after 10 September as positives, while detection sees only days of
normal activity (decisions.md, 2026-11-30, "use the days after 10 September only to see
outcomes").

### Training, validation and test periods

The 10 days of normal activity, 1 to 10 September, are divided into three periods:

- **Training,** Thursday 1 to Monday 5 September: where a model learns. The Stage 2 rules do not
  learn, but the Stage 3 model does.
- **Validation,** Tuesday 6 to Wednesday 7 September: where rule thresholds and model settings
  are tuned and compared.
- **Test,** Thursday 8 to Saturday 10 September: scored once, for each stage's reported result.

Three principles set the division, rather than a fixed ratio such as 80/20:

- **Time order.** The periods follow the calendar, training first and test last, so detection is
  always tested on days after those it was built and tuned on.
- **Whole days.** Boundaries fall between days, so each period's share of the data follows its
  days rather than a set percentage. Fixed ratios such as 80/20 or 60/20/20 are rules of thumb,
  not requirements.
- **Enough mules in each period.** Mules are rare, so the number of mules a period holds, not its
  share of transactions, decides whether its precision and recall are stable. The test period,
  which gives the reported result, should hold the most, without leaving training too few.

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

Table 1. Candidate divisions of 1 to 10 September, from `notebooks/temporal_data_analysis.ipynb`.

Option B gives the test period the most accounts becoming mules (335) while keeping training
(231) and validation (229) close to each other. Option A follows the 60/20/20 rule of thumb but
leaves the test period the fewest (202), and option C leaves training only 153. "Accounts becoming
mules" counts mules by the day of `mule_at`, a stand-in for each period's positives until the
scoring times and outcome window are set; if those change the counts much, the division is
revisited (decisions.md, 2026-11-30, "divide 1 to 10 September into training, validation and test
periods of 5, 2 and 3 days").

### Mix of weekdays and weekends

The periods are not balanced for weekdays and weekends, and are not made to be. Training holds
two weekend days (Saturday 3 and Sunday 4 September), validation none, and test one (Saturday 10),
while weekends have lower volume and a higher laundering share (temporal_data_analysis.md). With
only three weekend days in the 10 and each period kept to consecutive days, balancing them would
mean interleaving days, which breaks time order. The effect is smaller than the mix suggests,
because at a scoring time detection looks back over all earlier days, not only its own period's.
Each period's results are reported with its weekend days. Whether the rules are made insensitive
to the weekly pattern, e.g. with ratios or thresholds relative to each day, is left to the rules
engine design (decisions.md, 2026-11-30, "keep the periods' mix of weekdays and weekends as it
falls").
