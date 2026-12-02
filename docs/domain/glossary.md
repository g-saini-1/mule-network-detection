# Glossary

Terms with one meaning across the project. They are grouped by subject, from the business
problem to how detection is measured, and within each group each term builds on those before it.

## Money laundering and mules

**Fraud.** Dishonestly obtaining a gain or benefit, or causing a loss, by deception or other means
([Commonwealth Fraud and Corruption Control Framework](https://www.counterfraud.gov.au/library/framework-2024/fraud-and-corruption-guidance)).

**Scam.** Deceiving someone into handing over their money or personal information
([ACMA](https://www.acma.gov.au/phone-scams)).

**Money laundering.** Processing the proceeds of crime to disguise their illegal origin
([FATF](https://www.fatf-gafi.org/en/pages/frequently-asked-questions.html)).

**Money mule.** A person who moves illegally acquired money on behalf of someone else, putting
distance between the criminals and the crime
([AUSTRAC](https://www.austrac.gov.au/business/how-comply-guidance-and-resources/guidance-resources/combating-exploitation-international-students-money-mules)).
The project's mule label is given to an account, not a person (see Mule).

**Laundering payment.** A payment whose transaction has a laundering flag of 1.

**Mule.** An account that receives at least one laundering payment and sends at least one.

**Scheme.** One laundering attempt in the patterns file.

**Laundering pattern.** The shape a scheme's payments take between accounts, e.g. fan-in or cycle,
as named by the AMLworld dataset.

**Typology.** A method of laundering, as financial crime bodies use the term, e.g. money mule
activity. It is not a laundering pattern: the project targets one typology, money mule activity,
and measures detection by laundering pattern within it.

**Suspicious matter report.** The report a business regulated by AUSTRAC must submit when it
suspects a customer or transaction is linked to crime, e.g. money laundering
([AUSTRAC](https://www.austrac.gov.au/glossary/suspicious-matter-report-smr)).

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

**Labels.** The records of the ground truth: the account labels say which accounts are mules and
when each became one, and the transaction labels say which transactions are laundering payments.

**Detector.** A component that scores accounts to find mules, e.g. the rules engine or the ML
model.

**Training.** Learning a model's parameters from past data. The rules are not trained.

**Tuning.** Choosing a detector's rule thresholds or model settings to give the best results.

**Backtesting.** Running a detector over past data to measure how it would have performed.

**Temporal split.** The division of the data by date into a training, a validation and a test
period, so that a detector is trained and tuned on different days from those it is tested on.

**Training period.** The earliest period, the data a detector is built from: a model is trained on
it, and the rules are designed on it.

**Validation period.** The middle period, where a detector is tuned: its rule thresholds or model
settings are chosen.

**Test period.** The latest period, where the final detector, fixed, runs once for its reported
results.

**Observation point.** The point in time at which accounts are assessed; a detector sees only
transactions before it.

**Observation window.** The time before an observation point whose transactions a detector uses.

**Assessed account.** An account with at least one transaction before an observation point.

**Score.** The value a detector gives each assessed account at an observation point. It may be
empty, meaning the detector does not flag the account.

**Alert budget.** The fixed number of accounts, K, alerted at each observation point. Detection
evaluation applies it to every detector's scores.

**Alert.** An assessed account whose score is among the highest at an observation point, up to the
alert budget.

**Outcome window.** The time after an observation point in which an account becoming a mule makes
it an actual mule.

**Actual mule.** An assessed account that becomes a mule within the outcome window after an
observation point.

**Actual non-mule.** An assessed account that does not become a mule within the outcome window
after an observation point. It is not necessarily legitimate: it may send or receive laundering
payments without doing both.

**Account already a mule.** An assessed account that became a mule before an observation point. A
detector still scores it.

**True positive.** An actual mule that a detector alerted: a correct alert.

**False positive.** An actual non-mule that a detector alerted.

**Missed mule.** An actual mule that a detector did not alert.

**True negative.** An actual non-mule that a detector did not alert.

**Alert outcome.** Whether an alert was a true positive or a false positive.

**Precision.** The share of alerts that are true positives.

**Recall.** The share of actual mules that a detector alerted.

**Performance metrics.** The measures by which a detector is evaluated: precision and recall at the
alert budget and PR-AUC, with accuracy and ROC-AUC as secondary measures.
