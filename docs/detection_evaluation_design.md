# Detection evaluation design

**Status:** Draft, Stage 2

The internal design of detection evaluation, the component that measures detection against
the ground truth. Where it sits in the system, its inputs and its outputs are in
[solution_architecture.md](solution_architecture.md).

Detection evaluation plays the part of the backtesting environment a bank uses to test rule
changes on past data before they go live.

- **Point-in-time correctness.** Each period of the temporal split has an observation point. Rules
  and features see only transactions before it, the same cut-off the labels use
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
choices, e.g. one observation point rule for every account and splitting by owner, are in
[backlog.md](backlog.md) (Later stages).

### The days after 10 September only show outcomes

No observation point falls after 10 September, and detection never sees transactions from those
days. Only an outcome window could reach into them, and with the one-day outcome window chosen
below, none does, so in practice those days are not used at all (decisions.md, 2026-11-30, "use the
days after 10 September only to see outcomes").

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
observation points and outcome window are set; if those change the counts much, the division is
revisited (decisions.md, 2026-11-30, "divide 1 to 10 September into training, validation and test
periods of 5, 2 and 3 days").

### Mix of weekdays and weekends

The periods are not balanced for weekdays and weekends, and are not made to be. Training holds two
weekend days (Saturday 3 and Sunday 4 September), validation none, and test one (Saturday 10), while
weekends have lower volume and a higher laundering share (temporal_data_analysis.md). With only
three weekend days in the 10 and each period kept to consecutive days, balancing them would mean
interleaving days, which breaks time order. The effect is smaller than the mix suggests, because at
an observation point detection looks back over all earlier days, not only its own period's. Each
period's results are reported with its weekend days. Whether the rules are made insensitive to the
weekly pattern, e.g. with ratios or thresholds relative to each day, is left to the rules engine
design (decisions.md, 2026-11-30, "keep the periods' mix of weekdays and weekends as it falls").

### Actual mules at an observation point

At an observation point, an account counts as an actual mule if it becomes a mule after the
observation point, within the outcome window. Detection's alerts at that point are checked against
these accounts, so each period's precision and recall are measured against that period's own
mules, and alerting a mule before it finishes its first receive-and-send counts as a true positive.
An account that is already a mule at the observation point is not an actual mule there; how such
accounts are treated is settled with the history each account needs (decisions.md, 2026-11-30,
"count as actual mules the accounts that become mules within the outcome window").

### Observation points and the outcome window

Accounts are observed every day at 00:00 from 2 to 10 September, each observation point with a
one-day outcome window: training on 2 to 5 September, validation on 6 and 7, and test on 8 to 10.
This mirrors a bank's nightly monitoring run. Each day, detection alerts accounts from everything
before that day, and its alerts are checked against the accounts that become mules that day, so
the alert budget applies to each day's run.

Three constraints set the design:

- **Outcome windows stay in their own period.** A training or validation outcome window that ran
  into a later period would let tuning be judged on outcomes from test days. Validation has two
  days, so the outcome window is at most two days.
- **The same outcome window length for every period,** so periods are compared on equal terms.
- **Some history before every observation point,** so none falls at 1 September, 00:00.

| Design | Period | Observation points | Outcome window | Actual mules |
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

Table 2. Candidate observation points and outcome windows, with the actual mules in each period
summed over its observation points, from `notebooks/temporal_data_analysis.ipynb`.

Design B1 counts every mule from 2 to 10 September exactly once, in the period in which it becomes
a mule, and uses every day of normal activity. Design A leaves days unused and has the fewest actual
mules. Design B2's counts are larger only because overlapping two-day windows count the same mule at
two observation points. Under B1 the actual mules per period (216, 229 and 335) are close to the
stand-in counts used to divide the days (231, 229 and 335, Table 1), so the division stands
(decisions.md, 2026-11-30, "observe accounts each day at 00:00 with a one-day outcome window").

### Accounts assessed at an observation point

An account is assessed at an observation point if it has at least one transaction before it. An
account not yet seen does not exist to a bank, while new accounts are still assessed, so a rule
aimed at new accounts can still catch them. Accounts that are already mules at the observation
point stay in detection's ranking, since detection never sees the ground truth, but are left out
of precision and recall: an alert on one is neither a true nor a false positive, and the number of
such alerts is reported separately. The actual mules without any history are also reported
separately.

| Period | Accounts seen before the point | Already mules | Actual mules with history | Actual mules without history |
|---|---|---|---|---|
| Training (2 to 5 Sep) | 1,969,386 | 290 | 213 | 3 |
| Validation (6 and 7 Sep) | 1,025,219 | 571 | 229 | 0 |
| Test (8 to 10 Sep) | 1,542,095 | 1,739 | 334 | 1 |

Table 3. Accounts at the daily observation points, summed over each period's points, from
`notebooks/temporal_data_analysis.ipynb`.

Requiring more history, e.g. a day, would leave out the new accounts that rules such as high
pass-through soon after first activity are meant to catch; 27 of the 1,003 mules become mules
within 24 hours of first appearing (decisions.md, 2026-11-30, "assess accounts with at least one
transaction before the observation point").

### Laundering in and outside a scheme

Every period holds laundering both in a scheme and outside any scheme, so no further constraint is
needed. Laundering outside any scheme stops after 10 September, but no outcome window reaches past
it.

| Period | Laundering in a scheme | Laundering outside any scheme | Actual mules | In a scheme only | Both | Outside any scheme only |
|---|---|---|---|---|---|---|
| Training (2 to 5 Sep) | 897 | 780 | 216 | 207 | 7 | 2 |
| Validation (6 and 7 Sep) | 650 | 378 | 229 | 218 | 7 | 4 |
| Test (8 to 10 Sep) | 913 | 582 | 335 | 313 | 11 | 11 |

Table 4. Laundering transactions on each period's observation days, and its actual mules by
whether their laundering payments are in a scheme, outside any scheme or both, from
`notebooks/temporal_data_analysis.ipynb`.

Laundering outside any scheme is a large share of each period's laundering transactions, but few
actual mules have laundering only outside a scheme; it mostly involves accounts that only send or
only receive laundering payments.
