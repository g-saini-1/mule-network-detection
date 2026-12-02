# Money mule detection

Detecting money mule accounts (bank accounts that receive and pass on illicit funds, e.g. scam
proceeds) in bank transfer networks, using AMLworld, IBM's synthetic dataset of bank
transactions with known laundering.

**Status:** self-directed learning project. Stage 1 (data understanding) is complete; Stage 2
(rules baseline) is in progress. Results come from synthetic data and are illustrative only, not
claims of production performance.

![A bank's mule detection pipeline, marked by what this project's data covers and which stage builds each part](docs/figures/detection_pipeline.svg)

Figure 1. A typical bank mule-detection pipeline, marked by what the AMLworld dataset covers.
Stage tags (S2 to S5) mark the parts this project builds; dashed boxes have no equivalent in the
dataset.

**How banks detect mule accounts, and what this dataset can and can't show:** [the full
walkthrough](docs/domain/bank_detection_architecture.md) covers the detection pipeline, what
AMLworld stands in for, and why one bank sees only part of a laundering chain.

## Stages

| Stage | Focus | Status | Report |
|---|---|---|---|
| 1 | Data understanding | Complete (`v0.1`) | [reports/stage1_data_understanding.md](reports/stage1_data_understanding.md) |
| 2 | Rules baseline | In progress | *Pending* |
| 3 | Machine learning model | Not started | *Pending* |
| 4 | Graph features | Not started | *Pending* |
| 5 | Validation and business case | Not started | *Pending* |

Table 1. Project stages.

## Data

AMLworld is a synthetic dataset from IBM Research
([Altman et al., NeurIPS 2023](https://arxiv.org/abs/2306.16424)) in which every laundering
payment is known. That makes it useful for learning, and means results here are likely to
overstate real-world performance. The project uses the HI-Small version, downloaded from Kaggle
by script; no data is committed to this repository. Files, structure, validation results and
limitations are described in [data/README.md](data/README.md), and the account-level mule label
in [docs/data/account_labelling_guide.md](docs/data/account_labelling_guide.md).

## Setup

Requires [uv](https://docs.astral.sh/uv/) and a Kaggle API token saved at
`~/.kaggle/access_token` (outside the repository).

```bash
make setup          # create .venv with Python 3.12 and install dependencies
make data           # download HI-Small into data/raw (about 510 MB), validate it, then ingest it
make ingest         # ingest the raw transactions again, giving each its transaction ID
make labels         # build the account and transaction labels
make prepare-data   # prepare the transactions for the detection rules
make test           # run the test suite
make check          # format check, lint, type check and tests (what CI runs)
```

Contributors install the pre-commit hooks once per clone with `uv run pre-commit install`.

The exploratory analysis is in [notebooks/01_eda.ipynb](notebooks/01_eda.ipynb); run it with the
`.venv` interpreter after `make data`.

## Documentation

| Type | Document | Contents |
|---|---|---|
| Explanation | [docs/domain/bank_detection_architecture.md](docs/domain/bank_detection_architecture.md) | How a bank detects mule accounts, and what the dataset covers (start here) |
| Explanation | [docs/architecture/solution_architecture.md](docs/architecture/solution_architecture.md) | How this project's parts, bounded contexts and data layers fit together |
| Explanation | [docs/architecture/rules_engine_design.md](docs/architecture/rules_engine_design.md) | The internal design of the rules engine |
| Explanation | [docs/architecture/detection_evaluation_design.md](docs/architecture/detection_evaluation_design.md) | How detection evaluation backtests the detectors: point-in-time scoring, tuning kept apart from testing, champion and challenger |
| Explanation | [docs/data/currency_conversion_guide.md](docs/data/currency_conversion_guide.md) | Why amounts in different currencies are converted to one base currency, and the limits of the approach |
| Plan and records | [scope_and_rationale.md](scope_and_rationale.md) | Rationale, stage plan and evaluation approach, fixed at the start |
| Analysis | [docs/data/temporal_data_analysis.md](docs/data/temporal_data_analysis.md) | How transactions, laundering and mules are spread over the 18 days, and the questions this raises for the temporal split |
| Plan and records | [docs/records/decisions.md](docs/records/decisions.md) | Data and modelling decisions, with the options considered and why |
| Plan and records | [docs/records/backlog.md](docs/records/backlog.md) | Parked ideas and open questions for later stages |
| Reference | [docs/domain/glossary.md](docs/domain/glossary.md) | Terms with one meaning across the project, and their definitions |
| Reference | [data/README.md](data/README.md) | Dataset source, structure, validation and limitations |
| Reference | [docs/data/account_labelling_guide.md](docs/data/account_labelling_guide.md) | How each account gets its mule label: rules R1 to R7, label columns and counts |
| Reference | [docs/data/transaction_preparation_guide.md](docs/data/transaction_preparation_guide.md) | How raw transactions are prepared for detection: rules P1 to P8 and the prepared columns |
| Reference | [docs/data/transaction_labelling_guide.md](docs/data/transaction_labelling_guide.md) | How each transaction gets its laundering flag and scheme tags: rules T1 to T3 and the label columns |
| Reference | [DEVELOPMENT.md](DEVELOPMENT.md) | Coding, testing and reproducibility standards |
| Reference | [docs/architecture/test_strategy.md](docs/architecture/test_strategy.md) | How the system is tested: principles, test levels, test types, test data and quality gates |
| How-to | [WORKFLOW.md](WORKFLOW.md) | The steps each stage follows, from branch to release |

Table 2. Project documentation, grouped by type.

## Licence

The code and documentation are released under the [MIT License](LICENSE). The data is not part
of this repository: AMLworld is published by IBM on Kaggle under the Community Data License
Agreement - Sharing - Version 1.0 (see [data/README.md](data/README.md)).
