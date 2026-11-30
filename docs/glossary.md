# Glossary

Terms with one meaning across the project. They are grouped by subject, from the business
problem to how detection is measured, and within each group each term builds on those before it.

## Money laundering and mules

**Laundering payment.** A payment whose transaction has a laundering flag of 1.

**Mule.** An account that receives at least one laundering payment and sends at least one.

**Scheme.** One laundering attempt in the patterns file.

**Laundering pattern.** The shape a scheme's payments take between accounts, e.g. fan-in or cycle,
as named by the AMLworld dataset.

**Typology.** A method of laundering, as financial crime bodies use the term, e.g. money mule
activity. It is not a laundering pattern: the project targets one typology, money mule activity,
and measures detection by laundering pattern within it.

## Accounts and transactions

**Entity.** The owner of one or more accounts.

**Account.** A bank ID plus an account number.

**Transaction.** One record in the source transactions file, identified by its transaction ID.

**Ingested transactions.** Every transaction from the raw file, with its fields as written, its
transaction ID and the raw file's hash, built once at ingestion.

**Payment.** The movement of money a transaction records: from a sending account to a receiving
account, in a payment currency and a receiving currency.

**Self-transfer.** A payment from an account to itself.

**Own-account transfer.** A payment between two accounts of the same entity at the same bank.

**Base currency.** The one currency every amount is also given in.

## Detection and its evaluation

**Ground truth.** What is known to be laundering: which transactions are laundering payments, and
which accounts are mules and when each became one. Detection never sees it; only detection
evaluation uses it.

**Alert.** An account that detection flags for investigation.

**Alert budget.** The fixed number of alerts, K, at which the alert queue is cut.

**Labels.** The records of the ground truth: the account labels say which accounts are mules and
when each became one, and the transaction labels say which transactions are laundering payments.

**Actual mule.** An account the ground truth shows to be a mule at the time being assessed.

**Actual non-mule.** An account the ground truth does not show to be a mule at the time being
assessed. It is not necessarily legitimate: it may send or receive laundering payments without
doing both.

**True positive.** An actual mule that detection alerted: a correct alert.

**False positive.** An actual non-mule that detection alerted.

**Missed mule.** An actual mule that detection did not alert.

**True negative.** An actual non-mule that detection did not alert.

**Precision.** The share of alerts that are true positives.

**Recall.** The share of actual mules that detection alerted.

**Temporal split.** The division of the data by date into a training, a validation and a test
period, so that detection is tuned and tested on different days.

**Training period.** The earliest period, where a model learns from history.

**Validation period.** The middle period, where rule thresholds and model settings are tuned and
compared.

**Test period.** The latest period, scored once for each stage's reported result.

**Observation point.** The point in time at which an account is assessed; detection sees only
transactions before it.

**Observation window.** The time before an observation point whose transactions detection uses.

**Outcome window.** The time after an observation point from which an account's label is
decided, using the ground truth.
