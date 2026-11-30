# Solution architecture

**Status:** Draft, Stage 2

How this project's own detection system is put together: its main parts, how they are grouped
into bounded contexts, and how data moves from download to reported results.
[bank_detection_architecture.md](bank_detection_architecture.md) describes the generic bank
pipeline this mirrors and which parts AMLworld covers; this document describes only what the
project builds.

The views follow the C4 model, which describes software at increasing levels of zoom: system
context (the system and what sits around it), containers (the parts that run or store data on
their own) and components (the building blocks inside one container). The domain model follows
domain-driven design: the system is split into bounded contexts, each owning one part of the
domain and its terms. The data design is a layered data architecture, in which each layer is
built only from the layer before it.

## System context

The mule detection system takes in transaction data and scores accounts. At this point its only
external system is its data source.

| External system | Role |
|---|---|
| Kaggle | Source of the AMLworld HI-Small transactions, accounts and laundering patterns, downloaded by script |

Table 1. External systems the mule detection system depends on.

## Containers

| Container | Type | Technology | Responsibility |
|---|---|---|---|
| Mule detection application | Batch application | Python, run one job at a time | Ingests and prepares data, builds labels, scores accounts and evaluates the scores |
| Raw zone | Data store | Files as downloaded | Holds the source files unchanged |
| Interim zone | Data store | Parquet files | Holds ingested transactions and prepared transactions |
| Processed zone | Data store | Parquet files | Holds account and transaction labels, the temporal split and scores |

Table 2. Containers of the mule detection system.

## Components

The mule detection application is made up of the components below. Each belongs to one bounded
context (Table 4), and the application's code is organised by context. A component's internal
design, where it has one, is in its own design document.

| Component | Responsibility | Design |
|---|---|---|
| Data ingestion and validation | Download the source files, check hashes, row counts and content, and build the ingested transactions: each raw transaction once, with its transaction ID ([transaction_preparation_guide.md](transaction_preparation_guide.md), P1) and the raw file's hash | |
| Transaction preparation | Type the ingested transactions, apply the preparation rules and write prepared transactions | |
| Payment rules | Flag self-transfers and own-account transfers, and give both amounts in the base currency ([transaction_preparation_guide.md](transaction_preparation_guide.md), P4 to P6) | |
| Rules engine | Score accounts with explainable rules | [rules_engine_design.md](rules_engine_design.md) |
| Feature pipeline | Account, velocity and graph features | |
| ML model | Train and score the account model | |
| Ground truth | Build account labels from typed transactions, and transaction labels from the ingested transactions and the patterns file ([account_labelling_guide.md](account_labelling_guide.md), [transaction_labelling_guide.md](transaction_labelling_guide.md)) | |
| Detection evaluation | Temporal split, metrics at the alert budget, costs, thresholds and stability | [detection_evaluation_design.md](detection_evaluation_design.md) |

Table 3. Components of the mule detection application.

## Domain model

Each bounded context owns one part of the domain and its terms, and passes data to another
context only through the datasets in Table 5, or through source data's typed loader, which
types the ingested transactions (P2). All four contexts run inside the mule detection
application: they are boundaries of meaning and ownership within one container, not separate
deployments. The data stores are shared and organised by how refined the data is; each dataset
belongs to the context of the component that builds it (Table 5).

| Context | Responsibility | Components |
|---|---|---|
| Source data | Turns the source files into clean, typed records: validated, keyed once at ingestion with a stable transaction ID, duplicates flagged and in time order. It is the anti-corruption layer that keeps the source's quirks out of the other contexts | Data ingestion and validation, transaction preparation |
| Payments | Holds the banking rules about payments, apart from how the source data records them: what kind of transfer each payment is, and its amounts in the base currency | Payment rules |
| Detection | Scores accounts from prepared transactions | Rules engine, feature pipeline, ML model |
| Ground truth and evaluation | Records what is known to be laundering, and measures detection against it | Ground truth, detection evaluation |

Table 4. Bounded contexts and the components in each.

![Figure 1. The bounded contexts of the mule detection system and the flows between them](figures/solution_pipeline.svg)

Figure 1. The bounded contexts and the flows between them.

Three rules govern how the contexts relate ([decisions.md](decisions.md), 2026-11-27):

- **Detection never reads ground truth.** No flow runs from ground truth to detection; only
  detection evaluation reads the labels.
- **Source data uses payments, never the reverse.** Transaction preparation applies the payment
  rules, and the payment rules depend on no other context.
- **Detection takes only observation points from evaluation.** The temporal split sets when each
  account is scored; the labels stay in evaluation.

The terms used across every context, and their meanings, are in [glossary.md](glossary.md).

## Data architecture

![Figure 2. The project's data layers and the lineage between them](figures/data_layers.svg)

Figure 2. Arrows show lineage: the datasets each one is built from.

Five principles shape the layers:

- **Immutable raw zone.** Files stay as downloaded and are checked against their expected file
  hashes and row counts ([data/README.md](../data/README.md), Validation).
- **Keyed once at ingestion, with lineage.** Each raw transaction gets its transaction ID once,
  when it is ingested, and every later dataset takes it from there. Every derived dataset records
  the hash of the raw file it was built from, and a process joining datasets checks that the
  hashes match ([decisions.md](decisions.md), 2026-11-29).
- **Rebuildable derived layers.** Every interim and processed dataset is rebuilt by script from
  earlier layers and never edited by hand, so the derived layers can be deleted and rebuilt
  without loss.
- **Data contracts between contexts.** Each dataset passed from one bounded context to another
  is checked against its data contract: its schema and quality rules
  ([DEVELOPMENT.md](../DEVELOPMENT.md), Data).
- **Only aggregates are committed.** No data file enters the repository
  ([scope_and_rationale.md](../scope_and_rationale.md) Section 4); reports hold summary results.

The raw datasets, their entities and the relationships between them are described in
data/README.md, with an entity relationship diagram under Structure.

| Dataset | Zone | Contents | Built by | Used by |
|---|---|---|---|---|
| Transactions | Raw | Source file as downloaded | Data ingestion and validation | Data ingestion and validation only |
| Accounts and patterns | Raw | Source files as downloaded | Data ingestion and validation | Transaction preparation (accounts), ground truth (patterns) |
| Download manifest | Raw | Record of each download | Data ingestion and validation | Data ingestion and validation |
| Ingested transactions | Interim | Every raw transaction with its fields as text, its transaction ID and the raw file's hash | Data ingestion and validation | Transaction preparation, ground truth |
| Prepared transactions | Interim | Transactions standardised for detection ([transaction_preparation_guide.md](transaction_preparation_guide.md)) | Transaction preparation | Rules engine, feature pipeline |
| Account labels | Processed | One row per account: whether it is a mule, and when it was first involved in laundering | Ground truth | Detection evaluation |
| Transaction labels | Processed | One row per transaction: whether it is laundering, and its scheme and laundering pattern where known ([transaction_labelling_guide.md](transaction_labelling_guide.md)) | Ground truth | Detection evaluation |
| Temporal split | Processed | Each account's period (train, validation or test) and its observation point | Detection evaluation | Rules engine, ML model, detection evaluation |
| Rule scores | Processed | For each account and period: the rules that fired, the values that triggered them, and the account's rank against the alert budget | Rules engine | Detection evaluation |

Table 5. Datasets: what each holds, which component builds it and which use it.

## Cross-cutting concerns

| Concern | How it is handled | Where it is set out |
|---|---|---|
| Configuration | Values live in `configs/*.yaml`, read with `load_config()` and resolved with `repo_path()` | [DEVELOPMENT.md](../DEVELOPMENT.md), Code |
| Reproducibility | File hashes and row counts, and a release tag per stage | [data/README.md](../data/README.md), Validation |
| Quality | `make check` runs a format check, lint, type checks and tests, locally and in CI | DEVELOPMENT.md, Checks and tooling |
| Currency | Amounts are kept as recorded and also given in one base currency; rule thresholds state their currency | [currency_conversion_guide.md](currency_conversion_guide.md) |
| Data security and licence | No data or credentials committed; credentials stay at `~/.kaggle/access_token` | [scope_and_rationale.md](../scope_and_rationale.md) Section 4 |
| Change control | A branch per stage, reviews before merge, and a decision log | [WORKFLOW.md](../WORKFLOW.md) |

Table 6. Cross-cutting concerns and where each is set out.

## Architecture decisions

[decisions.md](decisions.md) is the project's decision log, in the style of architecture decision
records: each entry gives the context, the options considered and the rationale. This document
shows the resulting design and links to entries rather than restating them.
