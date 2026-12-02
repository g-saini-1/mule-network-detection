# Money mule detection

[![CI](https://github.com/g-saini-1/mule-network-detection/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/g-saini-1/mule-network-detection/actions/workflows/ci.yml)

Detecting money mule accounts (bank accounts that receive and pass on illicit funds, e.g. scam
proceeds) in bank transfer networks, using AMLworld, IBM's synthetic dataset of bank
transactions with known laundering.

## The problem

Australians reported losses of over $2.18 billion to scams in 2025
([National Anti-Scam Centre, *Targeting Scams Report 2025*](https://www.nasc.gov.au/system/files/targeting-scams-report-2025.pdf)),
and criminals move such proceeds through money mule accounts to distance the money from the crime
([AUSTRAC](https://www.austrac.gov.au/business/how-comply-guidance-and-resources/guidance-resources/combating-exploitation-international-students-money-mules)).
A bank has to find those accounts among far more legitimate ones, raising only as many alerts
each day as its investigators can review.

![A bank's mule detection pipeline, marked by what this project's data covers and which stage builds each part](docs/figures/detection_pipeline.svg)

Figure 1. A typical bank mule-detection pipeline, marked by what the AMLworld dataset covers.
Stage tags (S2 to S5) mark the parts this project builds; dashed boxes have no equivalent in the
dataset.

**How banks detect mule accounts, and what this dataset can and can't show:** [the full
walkthrough](docs/domain/bank_detection_architecture.md) covers the detection pipeline, what
AMLworld stands in for, and why one bank sees only part of a laundering chain.

**Status:** self-directed project. Stage 1 (data understanding) is complete; Stage 2 (rules
baseline) is in progress, with its designs in draft and no detection results yet.

## Key findings so far

1. **The data's timestamps don't follow the money.** Within a laundering scheme, AMLworld's
   timestamps don't show the order in which money moved. A stricter mule label, requiring an
   account to send after it first received, cut the mules from 1,003 to 899 by mislabelling real
   middle accounts, so it was withdrawn and the label now ignores payment order
   ([account labelling guide](docs/data/account_labelling_guide.md),
   [Stage 1 report](reports/stage1_data_understanding.md)).
2. **The last eight days are not normal banking activity.** After 10 September normal activity
   stops while laundering continues, at between 56.5% and 72.7% of each day's transactions.
   Those days are left out of training, validation and testing, so they cannot inflate results
   ([temporal data analysis](docs/data/temporal_data_analysis.md)).

## Key work

- **A backtesting design**, testing a detector as a bank would before it goes live: accounts are
  scored each day only from the transactions before that day, tuning is kept apart from testing,
  a daily alert budget stands in for investigator capacity, and the metrics suit rare events
  ([detection evaluation design](docs/architecture/detection_evaluation_design.md)).
- **Labels for accounts and transactions** built by written, tested rules: R1 to R7 for which
  accounts are mules ([account labelling guide](docs/data/account_labelling_guide.md)), and T1 to
  T3 for which transactions are laundering and in which scheme
  ([transaction labelling guide](docs/data/transaction_labelling_guide.md)).
- **A decision log and a tested data pipeline.** Every material choice is recorded with the
  options considered and why one was chosen ([decisions](docs/records/decisions.md)). Raw data is
  keyed once on arrival, and each dataset is checked against its expected structure and quality
  rules before the next step uses it
  ([solution architecture](docs/architecture/solution_architecture.md)).

**Built with:** Python 3.12, pandas, pandera (data contracts), pyarrow, matplotlib, pytest, ruff,
mypy, uv and pre-commit, with GitHub Actions running every check.

## Stages

| Stage | Focus | Status | Report |
|---|---|---|---|
| 1 | Data understanding | Complete (`v0.1`) | [reports/stage1_data_understanding.md](reports/stage1_data_understanding.md) |
| 2 | Rules baseline | In progress | *Pending* |
| 3 | Machine learning model | Not started | *Pending* |
| 4 | Graph features | Not started | *Pending* |
| 5 | Validation and business case | Not started | *Pending* |

Table 1. Project stages.

**Stage 2 so far:**

- **Built:** data ingestion and preparation (rules P1 to P8) and transaction labels (T1 to T3),
  each checked against its expected structure and quality rules.
- **Designed, in draft:** detection evaluation (the temporal split, alert budget and performance
  metrics); the rules engine design is under way.
- **Next:** the rules engine and the evaluation code, then the first detection results.

## Data

AMLworld is a synthetic dataset from IBM Research
([Altman et al., NeurIPS 2023](https://arxiv.org/abs/2306.16424)) in which every laundering
payment is known. Its labels are complete, immediate and certain, unlike a bank's, and it shows
payments between every bank, while a real bank sees only its own side
([how one bank's view differs](docs/domain/bank_detection_architecture.md#the-biggest-difference-what-one-bank-can-see)).
Results here are therefore likely to overstate what a bank would achieve. The project uses the
HI-Small version, downloaded from Kaggle by script; no data is committed to this repository. Files, structure,
validation results and limitations are described in [data/README.md](data/README.md), and the
account-level mule label in
[docs/data/account_labelling_guide.md](docs/data/account_labelling_guide.md).

## Setup

Requires [uv](https://docs.astral.sh/uv/) and a Kaggle API token saved at
`~/.kaggle/access_token` (outside the repository).

```bash
make setup          # create .venv with Python 3.12 and install dependencies
make data           # download HI-Small into data/raw, validate it, then ingest it
make ingest         # ingest the raw transactions again, giving each its transaction ID
make labels         # build the account and transaction labels
make prepare-data   # prepare the transactions for the detection rules
make test           # run the test suite
make check          # format check, lint, type check and tests (what CI runs)
```

Contributors install the pre-commit hooks once per clone with `uv run pre-commit install`.

The analysis notebooks run with the `.venv` interpreter after `make data` and `make labels`:

- [notebooks/01_eda.ipynb](notebooks/01_eda.ipynb): exploratory analysis of the dataset.
- [notebooks/temporal_data_analysis.ipynb](notebooks/temporal_data_analysis.ipynb): how
  transactions, laundering and mules are spread over time.
- [notebooks/alert_budget_analysis.ipynb](notebooks/alert_budget_analysis.ipynb): actual mules
  at each observation point, behind the alert budget.

## Documentation

The documents linked under Key work are the main ones to read. Every document is listed below,
grouped by area.

<details>
<summary>All documents</summary>

| Area | Document | Contents |
|---|---|---|
| Domain | [docs/domain/bank_detection_architecture.md](docs/domain/bank_detection_architecture.md) | How a bank detects mule accounts, the laundering cycle, and what the dataset covers |
| Domain | [docs/domain/glossary.md](docs/domain/glossary.md) | Terms with one meaning across the project, and their definitions |
| Architecture | [docs/architecture/solution_architecture.md](docs/architecture/solution_architecture.md) | How the system's parts and data layers fit together |
| Architecture | [docs/architecture/detection_evaluation_design.md](docs/architecture/detection_evaluation_design.md) | How detectors are backtested: the temporal split, alert budget and performance metrics |
| Architecture | [docs/architecture/rules_engine_design.md](docs/architecture/rules_engine_design.md) | The internal design of the rules engine |
| Architecture | [docs/architecture/test_strategy.md](docs/architecture/test_strategy.md) | How the system is tested: principles, test levels, test types, test data and quality gates |
| Data | [data/README.md](data/README.md) | Dataset source, structure, validation and limitations |
| Data | [docs/data/account_labelling_guide.md](docs/data/account_labelling_guide.md) | How each account gets its mule label: rules R1 to R7, label columns and counts |
| Data | [docs/data/transaction_preparation_guide.md](docs/data/transaction_preparation_guide.md) | How raw transactions are prepared for detection: rules P1 to P8 and the prepared columns |
| Data | [docs/data/transaction_labelling_guide.md](docs/data/transaction_labelling_guide.md) | How each transaction gets its laundering flag and scheme tags: rules T1 to T3 and the label columns |
| Data | [docs/data/currency_conversion_guide.md](docs/data/currency_conversion_guide.md) | Why amounts in different currencies are converted to one base currency, and the limits of the approach |
| Data | [docs/data/temporal_data_analysis.md](docs/data/temporal_data_analysis.md) | How transactions, laundering and mules are spread over the 18 days, and the questions this raises for the temporal split |
| Records | [docs/records/decisions.md](docs/records/decisions.md) | Data and modelling decisions, with the options considered and why |
| Records | [docs/records/backlog.md](docs/records/backlog.md) | Parked ideas and open questions for later stages |
| Project | [scope_and_rationale.md](scope_and_rationale.md) | Rationale, stage plan and evaluation approach, fixed at the start |
| Project | [WORKFLOW.md](WORKFLOW.md) | The steps each stage follows, from branch to release |
| Project | [DEVELOPMENT.md](DEVELOPMENT.md) | Coding, testing and reproducibility standards |

Table 2. Project documents, grouped by area.

</details>

## How it's built

The project owner set the scope, chose or approved each logged decision and reviewed every change;
Claude Code, an AI coding assistant, drafted code and documents under the review steps in
[WORKFLOW.md](WORKFLOW.md). Every number comes from running the code or from a cited source.

## Licence

The code and documentation are released under the [MIT License](LICENSE). The data is not part
of this repository: AMLworld is published by IBM on Kaggle under the Community Data License
Agreement - Sharing - Version 1.0 (see [data/README.md](data/README.md)).
