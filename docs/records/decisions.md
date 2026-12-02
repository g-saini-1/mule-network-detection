# Decisions

Non-trivial modelling, data and project decisions, in the order they were made. Each entry uses
this template:

```
## <date>: <decision>
- Context:
- Options considered:
- Decision and rationale:
```

Section references in older entries mean the scope document as it was when the entry was
written, and file paths are as they were then (documents moved into subject folders under `docs/`
on 2026-12-02); git history keeps those versions.

Entries from "Key transactions once at ingestion" (2026-11-29) onwards name no code or data files
(e.g. functions, `make` targets or file paths); they refer to rules, components and datasets by
name. Earlier entries are kept as written.

From 2026-12-01, titles name the decision without its values; values go in the decision and
rationale. Earlier titles are kept as written.

## 2026-10-24: Strip zero-padding from bank IDs

- **Context:** The transactions file pads bank codes inconsistently: `010` and `0010` both appear
  for bank 10. As written there are 30,528 bank codes; without padding, 30,470. The accounts file
  stores bank IDs unpadded, and no account appears under two different paddings.
- **Options considered:** keep codes as written; strip the padding and keep them as text; convert
  them to integers.
- **Decision and rationale:** Strip the padding and keep bank IDs as text
  (`load.normalise_bank_id`). This matches the accounts file and makes bank-level grouping
  correct, which Stage 4's partial-view test depends on. Account identity is unaffected either
  way. Text avoids any integer handling of identifiers.

## 2026-10-24: Name transaction columns by position

- **Context:** The transactions file header names two columns `Account` (sender, then receiver).
- **Options considered:** use pandas' automatic renaming (`Account`, `Account.1`); assign names by
  position after checking the header.
- **Decision and rationale:** Assign snake_case names by position (`from_account`, `to_account`,
  and so on). Validation first checks that the header matches the expected names in the expected
  order, and fails otherwise, so a reordered file cannot be silently mislabelled.

## 2026-10-24: Treat zero or negative amounts as a validation failure

- **Context:** A transfer amount should always be positive. The smallest amount in HI-Small is
  0.000001.
- **Options considered:** report zero or negative amounts as a warning; fail validation.
- **Decision and rationale:** Fail validation. The check never triggers on HI-Small, but it
  guards against a corrupted or changed download feeding later stages.

## 2026-10-26: Rename `make validate` to `make validate-data`

- **Context:** Stage 5 adds model validation, so a bare `validate` target would become ambiguous.
  The scope document's repository structure listed `validate` among the planned Makefile targets.
- **Options considered:** keep `validate`; rename now; rename when Stage 5 starts.
- **Decision and rationale:** Rename now to `validate-data`, while few files refer to it, and
  have `make data` run it after every download so unchecked data is never used. Later validation
  targets get their own specific names. This departs from the scope document's target list.

## 2026-10-26: Account-level mule label: receive and forward

*Superseded by "Mule label refined to receive, then pass on" below.*

- **Context:** The data flags individual payments, but the project scores accounts, so the
  payment flag has to become an account label. The EDA counted three candidates among the
  515,088 accounts that appear in at least one transaction: any involvement (6,357 accounts),
  receive and forward (1,003) and receiving side (3,984).
- **Options considered:** any involvement; receive and forward; receiving side.
- **Decision and rationale:** Receive and forward. An account is a mule if it both receives and
  sends at least one laundering transaction. This matches the project's definition of a mule
  account as one that receives and passes on illicit funds, and leaves out accounts that only
  send (likely sources) or only receive (likely end points). The cost is fewer positive examples,
  and some real mules whose onward payments are not flagged will be labelled negative. Details:
  - Laundering self-transfers are ignored when deciding whether an account receives and sends.
    On HI-Small this changes no labels (1,003 mules either way).
  - `mule_since` is the time of the account's first laundering transaction. Stage 3's leakage
    tests use it: features may only use information from before it.
  - Every account in at least one transaction is labelled; the 3,493 accounts that never transact
    are not scored.
  - Built by `make labels` into `data/processed/account_labels.parquet`
    (`src/mule_detection/data/labels.py`, tested in `tests/test_labels.py`).

## 2026-10-26: Defer pre-commit hooks

- **Context:** `scope_and_rationale.md` Section 6 lists pre-commit with ruff, nbstripout,
  end-of-file and trailing-whitespace hooks; the scaffold's `.pre-commit-config.yaml` was empty.
- **Options considered:** set up pre-commit now; defer it.
- **Decision and rationale:** Defer, and remove the empty file. `nbstripout` is installed directly
  as a git filter, which covers the rule that matters most (no notebook outputs in commits), and
  `make lint` runs ruff. Pre-commit is parked in `docs/backlog.md`.

## 2026-10-26: Mule label refined to receive, then pass on

*Superseded by "Mule label returned to both directions, order ignored" below. Its reading of the
104 "send first" accounts as organisers assumed that timestamps follow the money, which a
follow-up review showed they do not; its statement that only the 50 accounts where a cycle
starts and ends fail the rule was also inaccurate (only 40 of the 50 send the first payment in
their cycle). The context below also misdescribes the 104: they are the accounts with no
laundering send after their first receipt, not all accounts that sent first (141 mules sent
first, and some of those sent again after receiving). References to R4 and R6 below mean those
rules as worded at the time; R4 now states the order-ignored rule.*

- **Context:** An independent validator review found two problems with the first label. It
  ignored the order of payments: 104 of its 1,003 mules sent laundering money before ever
  receiving any, behaving like the start of a scheme whose money comes back (e.g. where a cycle
  begins and ends) rather than a mule passing money on. And it was built from all 18 days with
  one timestamp per account, so it could not say whether an account was a mule as at an earlier
  point in time: using only payments before 11 September, 795 accounts had both received and
  sent, against 1,003 using all the data.
- **Options considered:** keep the first rule and document the 104 accounts; require a
  laundering send after the first laundering receipt (strict); label the whole receiving side
  (3,984 accounts), which is closer to the broad way banks label mules from confirmed cases but
  also counts end-point accounts the data cannot classify.
- **Decision and rationale:** Strict. An account is a mule if it sends a laundering payment
  after its first laundering receipt (`data/README.md`, Account labels, R4), giving 899 mules of
  515,088 accounts. This matches the project's definition of a mule and keeps one behaviour
  under one label. It does not stop cycle-type schemes being detected: of the 271 accounts in
  the 54 cycle schemes, 221 meet the strict rule and only the 50 where a cycle starts and ends
  do not. The labels now also record `mule_at`, `first_laundering_at`, `first_received_at` and
  `first_sent_at`, so the 104 organiser-like accounts stay identifiable, and can be built as at
  any point in time (R6). How later stages score accounts over time is left to Stage 2.

## 2026-10-26: Mule label returned to both directions, order ignored

- **Context:** A follow-up validator review found that AMLworld does not timestamp the payments
  within a laundering scheme in the order the money moves. In the patterns file, accounts send
  before they receive within their own scheme in five of the eight typologies (counted as
  account and scheme pairs: 65 in cycle schemes, 43 in scatter-gather, 23 in gather-scatter, 15
  in stack, 3 in random). In scatter-gather schemes the middle accounts must receive before
  passing money on, yet e.g. `213952:806D47B10` sends on 1 September 08:40 and receives on
  2 September 13:04 in the same scheme. The strict rule therefore labelled some real middle accounts as non-mules because of
  a simulator artefact rather than behaviour.
- **Options considered:** keep the strict rule and describe it as "order as timestamped",
  accepting known label errors; return to the order-ignored rule.
- **Decision and rationale:** Return to the order-ignored rule: an account is a mule if it
  receives and sends at least one laundering payment, in either order (`data/README.md`, Account
  labels, R4), giving 1,003 mules of 515,088 accounts. A rule should not depend on a signal the
  data cannot support. The cost is that some accounts where a scheme starts and its money
  returns (e.g. the start of a cycle) are labelled mules; the data cannot reliably tell them
  apart, and counting them is closer to the broad way banks label mules from confirmed cases.
  The timing columns and `as_at` cut-off are kept; `mule_at` is now the later of the account's
  first laundering receipt and first laundering send. As at 11 September 00:00 there are 795
  mules, and 208 mules first meet the rule on or after 11 September. Rules R1 to R3, R6 and R7
  (`data/README.md`, Account labels) carry over unchanged from the earlier label entries.

## 2026-10-28: Adopt automated code-quality checks

- **Context:** Before Stage 2 adds rule and feature code, the only automated checks were ruff's
  default lint rules and the test suite. The 2026-10-26 entry deferred pre-commit hooks;
  `scope_and_rationale.md` Section 6 lists pytest, ruff, pre-commit and nbstripout as the dev
  tools. `pyproject.toml` allowed Python 3.11 while `.python-version` pins 3.12.
- **Options considered:** keep the current checks; add pre-commit, a wider ruff rule set, a type
  checker and CI now; add them later as needed. Type checker: mypy or pyright. Data schemas:
  `pandera` or hand-written column checks. Leakage tests: hand-picked examples only, or
  property-based tests with `hypothesis` as well.
- **Decision and rationale:** Add them now, before Stage 2, so new code starts under the
  standards rather than being brought up to them afterwards. This reverses the 2026-10-26
  deferral of pre-commit. Choices, set out in `docs/development.md`:
  - a wider ruff rule set and `ruff format`;
  - mypy on `src/`, chosen over pyright because it runs from the uv environment with no Node.js
    dependency and has mature pandas stubs (`pandas-stubs`); this adds mypy to the dev tools in
    `scope_and_rationale.md` Section 6;
  - pre-commit, with ruff and nbstripout run from the uv environment so `uv.lock` sets their
    versions;
  - GitHub Actions running `make check`;
  - Python 3.12 only, departing from the "3.11+" in `scope_and_rationale.md` Section 6; the
    project has only ever run on 3.12, and testing one version keeps CI simple.

  `pandera` (schemas at stage boundaries) and `hypothesis` (property-based leakage tests) are
  adopted from Stage 2, when the code they check is written. `pandera` checks a frame against a
  declared schema in one call, where hand-written checks would be repeated in every stage, and
  `hypothesis` tests the leakage rule over many generated cases rather than a few chosen ones.

## 2026-11-02: Keep `docs/` flat, with a naming convention

- **Context:** Adding `docs/solution_architecture.md` brings `docs/` to five documents and five
  figures. `docs/decisions.md` and `docs/backlog.md` are linked from many files, e.g.
  `scope_and_rationale.md`, which is frozen, and the Stage 1 report tagged in `v0.1`.
- **Options considered:** keep `docs/` flat with a naming convention; add sub-folders by document
  type now (e.g. `docs/explanation/`); add sub-folders by subject (e.g. `docs/architecture/`).
- **Decision and rationale:** Keep it flat, with the naming convention in `CLAUDE.md` ("Where
  information lives"). Sub-folders holding one or two files each would make documents harder to
  find, and moving the two most-linked files would break links that cannot all be fixed. The
  README's documentation table groups documents by type (explanation, plan and records,
  reference, how-to), loosely following the Diátaxis framework, so it serves as the index without
  a separate one. Revisit when the GitHub Pages site in `docs/backlog.md` is built, or if `docs/`
  grows past about ten documents; the README groups would then become the sub-folders.

## 2026-11-03: Move account labels into their own document

- **Context:** The account label rules R1 to R7, the label columns and the label counts sat in
  `data/README.md` ("Account labels") because labels were built in Stage 1, alongside data
  understanding. They define the target every later stage scores against, not a fact about the
  raw data.
- **Options considered:** keep them in `data/README.md`; move them to their own document in
  `docs/`.
- **Decision and rationale:** Move them to `docs/account_labelling_guide.md`, unchanged apart from
  headings, cross-links and table numbers (Tables 8 and 9 become Tables 1 and 2), and leave a
  pointer in `data/README.md`. References in earlier entries to "`data/README.md`, Account labels" now mean
  `docs/account_labelling_guide.md`; those entries are kept as written.

## 2026-11-19: Keep duplicate transactions and flag them

- **Context:** 9 transaction rows are exact copies of an earlier row (`data/README.md`, Table 7).
  None is laundering, a self-transfer or in the patterns file.
- **Options considered:** keep them unflagged; keep them with a flag; drop them.
- **Decision and rationale:** Keep them, with an `is_duplicate` flag on the later copies. No
  payment that might be real is deleted, the labels and rules see the same rows, and any rule can
  still exclude the flagged rows.

## 2026-11-19: Keep self-transfers and flag them

- **Context:** 591,212 transactions have the same sender and receiver account, 481,056 of them
  Reinvestment. Label rule R3 ignores laundering self-transfers, but the rules engine is a separate
  detector.
- **Options considered:** keep them unflagged; keep them with a flag; drop them.
- **Decision and rationale:** Keep them, with an `is_self_transfer` flag. Each rule's
  specification states whether it excludes them. A self-transfer neither receives money from nor
  passes money to anyone else, so pass-through rules exclude them; counting them would push money
  in and money out towards each other.

## 2026-11-19: Convert amounts to US Dollar with rates inferred from the data

- **Context:** Amounts are in 15 currencies, and 664 of 1,003 mules use more than one. The
  dataset has no exchange rates, but each cross-currency payment implies one.
- **Options considered:** compare amounts within each currency only; use published September 2022
  rates; infer rates from cross-currency payments.
- **Decision and rationale:** Infer one fixed rate per currency to US Dollar: the median rate of
  its direct pair with US Dollar, from payments of 100 or more. The simulator's rates are fixed,
  every currency has a direct pair with US Dollar, and converted paid and received amounts agree
  within 0.48% on those payments. US Dollar is the base because it is the most used currency; every
  currency has a direct pair with every other, so any base would work.

## 2026-11-19: Tag laundering payments with their scheme's typology

- **Context:** The Stage 2 plan commits to the rules and the temporal split only. A typology
  coverage matrix (`docs/backlog.md`) needs each laundering payment linked to its scheme's
  typology.
- **Options considered:** tag in data preparation now; tag later, when the coverage matrix is
  built.
- **Decision and rationale:** Tag in data preparation now, adding a scheme ID and a typology to
  each laundering payment found in the patterns file. It costs one extra step and keeps the
  prepared transactions as the single source for later stages. The tags are for evaluation only;
  the rules engine never reads them.

## 2026-11-20: Flag own-account transfers within a bank only

- **Context:** Pass-through rules can mistake an owner moving money between their own accounts
  for a mule. AMLworld links owners across all banks, but a real bank knows the owners of its own
  accounts only.
- **Options considered:** no flag; flag same-owner transfers at any bank; flag them within the
  same bank only.
- **Decision and rationale:** Flag them within the same bank only (`is_own_account_transfer`), so
  preparation uses only what a bank could know.

## 2026-11-27: Keep ground truth out of prepared transactions

- **Context:** Prepared transactions were to carry three columns for evaluation only:
  `is_laundering`, `scheme_id` and `typology`. Only a naming convention would keep them away from
  the rules engine. The solution architecture treats detection and ground truth as separate
  bounded contexts.
- **Options considered:** keep the columns in prepared transactions, marked evaluation only; move
  them to a separate transaction labels dataset keyed by `transaction_id`.
- **Decision and rationale:** Move them to a separate transaction labels dataset in the processed
  zone, built with the account labels by `make labels`. Detection's input then holds no ground
  truth, so these columns cannot leak into the rules. This supersedes the 2026-11-19 entry's point
  that prepared transactions are the single source for later stages; the typology coverage matrix
  joins the two datasets on `transaction_id`. Scheme tagging moves from the preparation rules to
  the transaction labelling rules, and the preparation rules are renumbered P1 to P8.

## 2026-11-27: Organise the package by bounded context

- **Context:** The solution architecture splits the system into bounded contexts (source data,
  payments, detection, and ground truth and evaluation), and detection must never read ground
  truth. The package was organised by technical layer, with source loading, payment rules and
  label building all under `data/`.
- **Options considered:** keep `data/` and split it into modules; one package per bounded
  context.
- **Decision and rationale:** One package per bounded context: `source/`, `payments/`,
  `detection/` and `evaluation/`, with `utils/` shared. Each context's boundary is then visible
  in the code, and the rule that detection never imports evaluation can be tested. Moving now
  costs less than later, when the rules engine adds modules. This replaces the `data/` layout
  planned in CLAUDE.md ("Architecture").

## 2026-11-27: Let source import payments, never the reverse

- **Context:** Transaction preparation in `source/` applies the payments rules (P4 to P6), so
  `source` imports `payments`. No rule said which way imports between the two may go, and an
  import in each direction would create a cycle.
- **Options considered:** allow `source` to import `payments` and never the reverse; move the
  preparation pipeline out of `source/` into a separate orchestration module.
- **Decision and rationale:** Allow `source` to import `payments`, and never the reverse. It keeps
  the agreed layout, and the payments rules stay pure functions on any transactions table. Moving
  the pipeline out of `source/` can be reconsidered when `detection/` adds a second pipeline. An
  import-boundary test covering this rule and "detection never imports evaluation" is added when
  `detection/` is created.

## 2026-11-27: Leave the laundering flag out of the duplicate comparison

- **Context:** P3 compared every column apart from `transaction_id`, so the laundering flag
  decided whether a row was a duplicate. Preparation is meant to use only what a bank could know
  (2026-11-20), and the flag is ground truth.
- **Options considered:** compare every column; compare a fixed list of source columns without
  the laundering flag.
- **Decision and rationale:** Compare a fixed list of source columns without the laundering flag,
  so a detection input never depends on ground truth and the result does not change with which
  columns happen to exist. On HI-Small the choice makes no difference: 9 rows are duplicates
  either way.

## 2026-11-27: Fail if the base currency is not US Dollar

- **Context:** The base currency is set in config, but the converted columns are named
  `amount_paid_usd` and `amount_received_usd`. Another base would silently mislabel them.
- **Options considered:** fail if the base is not US Dollar; rename the columns to a neutral
  name, e.g. `amount_paid_base`.
- **Decision and rationale:** Fail if the base is not US Dollar. The project uses US Dollar
  throughout and the currency conversion guide is written for it; a neutral name can follow if
  another base is ever needed.

## 2026-11-27: Infer exchange rates from the whole period for now

- **Context:** P6 infers rates from payments across the whole period, the test period as well,
  so amounts in earlier periods are converted with rates learned partly from later
  payments. While the simulator's rates are fixed, as the conversion consistency check tests,
  the effect is small, but it departs from point-in-time correctness.
- **Options considered:** keep whole-period rates and record the departure; infer rates from the
  train period only.
- **Decision and rationale:** Keep whole-period rates for now and record the departure in the
  currency conversion guide (Limitations). Revisit when the temporal split is built, when rates
  from the train period alone become possible.

## 2026-11-28: Use pandera for data contract checks

- **Context:** DEVELOPMENT.md ("Data") sets data contracts between contexts. The 2026-10-28
  decision adopted `pandera` after comparing it only with hand-written checks. Prepared
  transactions are written to Parquet, and whether the rules engine uses pandas or DuckDB is
  open ([backlog.md](backlog.md), Later stages).
- **Options considered:** pandera; hand-written pandas checks; Great Expectations; Pydantic;
  Soda Core; Frictionless Table Schema; the Data Contract CLI (Open Data Contract Standard).
- **Decision and rationale:** Use pandera, declaring each contract's schema as a
  `DataFrameModel`, for the checks made on pandas tables: the input to preparation and the
  prepared transactions before they are written to Parquet. It validates a whole table in one
  call, can report every failure at once, and runs inside pytest and `make check`. It supports
  pandas 3 from version 0.30.0; the installed 0.36.0 validated pandas 3.1 tables in a check on
  2026-11-28. Great Expectations and Soda Core are built for monitored pipelines and
  warehouses, Pydantic validates row by row, which is slow for millions of rows, and
  Frictionless and the Data Contract CLI add a separate YAML specification. Parquet keeps
  column names and storage types but not the contract's rules. How consumers check the
  contract when reading is left open, to be decided with the pandas or DuckDB choice for the
  rules engine.

## 2026-11-28: Name converted amounts for the base currency

- **Context:** The 2026-11-27 entry kept the converted columns as `amount_paid_usd` and
  `amount_received_usd` and failed on any other base currency. Names tied to one currency would
  have to change if the base ever changed.
- **Options considered:** keep the `_usd` names; rename to `amount_paid_base` and
  `amount_received_base` and keep US Dollar as the only allowed base; rename and allow any base.
- **Decision and rationale:** Rename to `amount_paid_base` and `amount_received_base`, and keep
  failing on any base other than US Dollar, now because it is the only base the method has been
  checked with. This supersedes the 2026-11-27 entry's choice of names; allowing another base
  would be a separate decision, with the checks re-run on it. No prepared file had been written,
  so no stored data changed.

## 2026-11-28: Reconcile prepared transactions with the raw file row by row

- **Context:** P8 was first built to compare the total amount paid and received per currency
  with the raw file, within a relative tolerance. Preparation never changes the amounts, so any difference points
  to a fault, e.g. rows dropped, duplicated or misaligned. Totals cannot catch faults that offset
  each other, e.g. two amounts swapped, and the tolerance allowed about 696 US Dollar of
  difference in the US Dollar total paid (10⁻⁹ of about 696 billion).
- **Options considered:** keep the totals with a tighter tolerance; compare each prepared row's
  amounts and currencies with its raw transaction by `transaction_id`; both.
- **Decision and rationale:** Compare row by row, exactly, with `transaction_id` required to run
  from 0 to one less than the number of raw rows. It catches everything the totals catch and
  offsetting faults as well, and needs no tolerance. On the real data the comparison itself,
  after the raw file is read, took 2.13 s against 1.72 s for the totals. Keeping the totals as
  well would add no protection, since matching rows imply matching totals.

## 2026-11-28: Write, audit, then publish the prepared transactions file

- **Context:** `make prepare-data` publishes prepared transactions, the first dataset passed
  between contexts with a data contract. A write that fails part way would leave a half-written
  file, and a failed run must not replace a good one.
  Writing to Parquet and reading back could also change a column's type without P8, which
  checks the table in memory, noticing.
- **Options considered:** write straight to the target; write to a temporary file and rename it
  (atomic write); write, audit the written file, then publish by renaming; success marker files
  or versioned outputs (e.g. Delta Lake, Apache Iceberg); lineage metadata in the file.
- **Decision and rationale:** Write, audit, publish: write to a temporary file beside the
  target, read it back and check it against the prepared transactions contract, then rename it
  onto the target, which is atomic on one file system. On the real data the audit took 0.44 to
  0.46 s (read back about 0.13 s, contract about 0.31 s) against about 1.1 s for the write.
  Success markers and versioned outputs are built for folders of many files written by many
  jobs; one file written by one job does not need them. Lineage metadata was not adopted. The
  written file is not forced to disk (`fsync`), so a power cut, unlike a failed run, could leave
  it cut short; the derived layers are rebuildable and the check on reading would reject such a
  file. `load_prepared_transactions` checks the full contract on reading, in pandas, which settles
  the consumer's check for pandas readers; for DuckDB it stays open (2026-11-28, "Use pandera for
  data contract checks").

## 2026-11-28: Measure detection effectiveness by typology in Stage 2

- **Context:** The Stage 2 plan (`scope_and_rationale.md` Section 3) commits to 3 to 5 rules, the
  temporal split and evaluation at a fixed alert budget. Precision and recall at the budget do
  not show which kinds of laundering the rules catch. The backlog held a "typology coverage
  matrix" for this, with later versions planned for Stages 3 to 5. In practice "coverage" means
  design, i.e. which typologies each rule is meant to detect, while measuring what the rules
  actually catch is effectiveness. Measuring it needs the transaction labels (T1 to T3) and a
  rule for attributing accounts to typologies: 38.01% of laundering transactions sit in no
  scheme (`data/README.md`, Patterns), and one account can sit in schemes of several typologies.
- **Options considered:** measure it in Stage 2 with the rules baseline; defer it to Stage 3 or
  to the Stage 5 detection effectiveness report.
- **Decision and rationale:** Measure detection effectiveness by typology in Stage 2, departing
  from the plan. The rules baseline is what every later stage is compared against, so measuring
  it by typology lets each later stage show which gaps it closes, not only how much better it
  scores. "Typology coverage" names the design view, which typologies each rule targets. The
  transaction labels are built first; the metrics and the attribution rule are decided with the
  evaluation harness design. This replaces the term "coverage matrix" used in earlier entries.

## 2026-11-29: Call AMLworld's scheme shapes laundering patterns, not typologies

- **Context:** The patterns file names each scheme's shape, e.g. `FAN-IN` or `CYCLE`, and the
  project called these typologies. The IBM AMLworld paper calls them patterns throughout
  ([Altman et al., 2023](https://arxiv.org/abs/2306.16424), Section 3.2), while FATF uses
  "typologies" for laundering methods and trends (seen in search results; FATF's own wording is
  not yet confirmed). Nothing in AMLworld says which method a scheme
  follows, so the data can hold a pattern for each transaction but not a typology.
- **Options considered:** keep `typology` and define it; rename to `pattern`; rename to
  `laundering_pattern`.
- **Decision and rationale:** Rename to `laundering_pattern`, the data source's own term, made
  explicit. The transaction label column becomes `laundering_pattern`, and "detection
  effectiveness by typology" (2026-11-28) becomes "detection effectiveness by laundering
  pattern", and "typology coverage", the design view of which patterns each rule targets, becomes
  "laundering pattern coverage". Typology stays a project-level term for the method the project targets, money mule
  activity. Earlier entries keep their wording.

## 2026-11-29: Key transactions once at ingestion

- **Context:** The transaction ID (P1) is each raw row's position, assigned whenever the typed
  loader reads the raw transactions file. Ground truth needs the same ID, but must match pattern
  rows on raw text, which typed transactions no longer hold: P2 strips bank ID padding and parses
  amounts. If each process recomputed P1, the IDs would match only if every run read the same
  file in the same way, and nothing checks that.
- **Options considered:** each reader recomputes P1; each reader recomputes P1 and checks the raw
  file's hash, with outputs recording that hash; P1 assigned once at ingestion into a stored
  dataset that every later process reads, with lineage recorded.
- **Decision and rationale:** Key once at ingestion, the usual data-engineering approach (e.g. the
  bronze layer of a medallion architecture, or surrogate keys assigned in a staging area).
  Ingestion runs after validation. It assigns P1 to each raw transaction and stores every
  transaction's fields as text, with its transaction ID and the raw file's hash, as the ingested
  transactions in the interim zone. Transaction preparation (P2 onwards) and ground truth (T1 to
  T3) read only the ingested transactions, so the ID is created once, and a pattern row gets an
  ID only by matching an ingested transaction. Every derived dataset records the raw file's hash,
  and anything joining datasets checks they match. P1 stays numbered P1 in the transaction
  preparation guide. This supersedes the choice not to adopt lineage metadata (2026-11-28, "Write, audit, then
  publish the prepared transactions file").

## 2026-11-30: Detection evaluation: use the days after 10 September only to see outcomes

- **Context:** Detection evaluation needs a temporal split, so that each detector is tuned and
  tested on separate periods, and every stage is compared on the same periods. The temporal data
  analysis (`docs/temporal_data_analysis.md`, question 1) asks whether the days after 10
  September should be used. Normal activity stops after 10 September. The 8 days after it hold
  1,108 transactions, 655 of them laundering, and are not a realistic evaluation period
  (`data/README.md`, Key characteristics). 208 of the 1,003 mules become mules in those days. An
  account is labelled a mule once it has both received and sent laundering money (R4, R5), so
  whether it counts as a mule depends on whether the labels can see past 10 September.
- **Options considered:** leave the days out entirely; use them only to see outcomes; make them
  the test period.
- **Decision and rationale:** Use them only to see outcomes. No observation point falls after 10
  September and detection never sees those days, but the label for an account scored earlier may
  come from them. This keeps the later mules as true positives and rewards early detection, as a
  bank learns of a mule after it decides on an account. Leaving the days out would label accounts
  already in a scheme as non-mules, and testing on them would give results no bank could match,
  with laundering 56.5% to 72.7% of each day's transactions. The outcome window is set with the
  observation points, with the same length for every period.
- **Amended 2026-11-30:** The benefit above was overstated. With the one-day outcome window chosen
  later ("observe accounts each day at 00:00 with a one-day outcome window"), no outcome window
  reaches past 10 September, so the later mules are not used and the days after 10 September are
  not used at all. The decision stands, since detection still sees only days of normal activity.

## 2026-11-30: Detection evaluation: divide 1 to 10 September into training, validation and test periods of 5, 2 and 3 days

- **Context:** The temporal data analysis (`docs/temporal_data_analysis.md`, question 2) asks how
  the 10 days of normal activity should be divided between the training, validation and test
  periods. The candidates, their figures and the principles behind the choice are in the
  detection evaluation design (Temporal split).
- **Options considered:** periods of 6, 2 and 2 days; 5, 2 and 3 days; 4, 3 and 3 days.
- **Decision and rationale:** Periods of 5, 2 and 3 days: training from Thursday 1 to Monday 5
  September, validation from Tuesday 6 to Wednesday 7, and test from Thursday 8 to Saturday 10.
  The division rests on the number of mules in each period rather than a fixed ratio such as
  80/20, because mules are rare. It gives the test period the most accounts becoming mules (335)
  while keeping training (231) and validation (229) close to each other. These counts are a
  stand-in until the observation points and outcome window are set; if those change them much, the
  division is revisited.

## 2026-11-30: Detection evaluation: keep the periods' mix of weekdays and weekends as it falls

- **Context:** The temporal data analysis (`docs/temporal_data_analysis.md`, question 3) asks
  whether each period should have a comparable mix of weekdays and weekends, since weekends have
  lower volume and a higher laundering share. Under the 5, 2 and 3 day periods, training holds two
  weekend days, validation none and test one.
- **Options considered:** accept the mix and report it; rebalance the periods by interleaving
  days; make the rules insensitive to the weekly pattern.
- **Decision and rationale:** Accept the mix and report each period's weekend days with its results.
  Balancing would need interleaved days, which breaks the time order the split relies on, and the
  effect is smaller than it looks, because detection looks back over all earlier days at an
  observation point. Making the rules insensitive to the weekly pattern, e.g. with ratios or
  thresholds relative to each day, is a choice about how each rule is built, so it is left to the
  rules engine design (detection evaluation design, Temporal split).

## 2026-11-30: Detection evaluation: count as actual mules the accounts that become mules within the outcome window

- **Context:** The temporal data analysis (`docs/temporal_data_analysis.md`, question 4) asks how
  much history an account needs before its observation point. That depends first on which accounts
  count as actual mules at an observation point, the accounts detection's alerts are checked
  against.
- **Options considered:** accounts that became mules before the observation point; accounts that
  become mules within the outcome window after it; either.
- **Decision and rationale:** Accounts that become mules within the outcome window after the
  observation point. Each period's precision and recall are then measured against its own mules,
  where the other options would mix in laundering done in earlier periods, and alerting a mule
  before it finishes its first receive-and-send counts as a true positive. An account already a
  mule at the observation point is not an actual mule there; its treatment is settled with the
  history each account needs (detection evaluation design, Temporal split).

## 2026-11-30: Detection evaluation: observe accounts each day at 00:00 with a one-day outcome window

- **Context:** How much history an account needs (temporal data analysis, question 4) depends on
  when observation points fall and how long the outcome window is. A training or validation
  outcome window must stay within its own period, so tuning is never judged on outcomes from test
  days; validation has two days, so the window is at most two days. The window has the same length
  for every period, and no observation point can fall at 1 September, 00:00, which has no history.
- **Options considered:** one observation point per period with a two-day window; daily
  observation points with a one-day window; daily observation points with a two-day window.
- **Decision and rationale:** Daily observation points at 00:00 from 2 to 10 September, each with
  a one-day outcome window. This mirrors a bank's nightly monitoring run, counts every mule from 2
  to 10 September exactly once in the period in which it becomes a mule, and uses every day of
  normal activity; the alert budget applies to each day's run. The two-day daily windows count the
  same mule at two observation points, and one point per period leaves days unused. The candidates
  and their figures are in the detection evaluation design (Temporal split).

## 2026-11-30: Detection evaluation: assess accounts with at least one transaction before the observation point

- **Context:** The temporal data analysis (`docs/temporal_data_analysis.md`, question 4) asks how
  much history an account must have before its observation point. With daily observation points
  and actual mules counted within a one-day outcome window, two choices remain: how much history
  an account needs to be assessed, and how accounts already mules at the observation point are
  treated.
- **Options considered:** for history, at least one transaction, no minimum, or a longer minimum
  such as a day; for accounts already mules, keep them in detection's ranking but out of precision
  and recall, remove them before ranking, or count them as actual non-mules.
- **Decision and rationale:** Assess accounts with at least one transaction before the observation
  point; an account not yet seen does not exist to a bank, and a longer minimum would leave out new
  accounts that rules aimed at early activity are meant to catch. Keep accounts already mules in
  detection's ranking, since removing them would mean detection reads the ground truth, but leave
  them out of precision and recall and report alerts on them separately, so detection is not
  penalised for alerting genuine mules. Actual mules without history are reported separately. The
  figures are in the detection evaluation design (Temporal split).

## 2026-12-01: Detection evaluation: apply the alert budget in evaluation, not in each detector

- **Context:** The detection evaluation design places alert selection in evaluation, while the
  rules engine design ("Prioritisation") and the solution architecture ("Rule scores") have the
  rules engine both rank accounts and cut them at the budget. Scoring, giving each account a value,
  and prioritisation, ordering accounts by it and cutting at the budget, are separate steps. In a
  bank the budget is an operational setting, reviewed against investigation capacity, and applied
  where the alert queue is managed.
- **Options considered:** evaluation applies the budget to every detector's scores; each detector
  applies it.
- **Decision and rationale:** Evaluation applies it. A detector outputs a score for each assessed
  account. The rules engine keeps the rule that turns rule hits into a score, and its
  "Prioritisation" part becomes "Scoring". Evaluation orders the accounts by score and cuts them at
  the budget, so every detector is cut the same way, and evaluation can try several budgets on the
  same scores to show how performance changes with investigation capacity. The rules engine design
  and the solution architecture change to match.

## 2026-12-01: Detection evaluation: set the alert budget from the validation period's actual mules

- **Context:** The alert budget sets the workload at which precision and recall are measured, and
  should sit near the number of actual mules at an observation point. The alert budget analysis
  counts actual mules at the training and validation observation points only, so the test period
  has no influence on the budget. They rise from 26 on 2 September to 120 on 7 September. The
  figures are in the detection evaluation design (Alert budget).
- **Options considered:** the median over all six points (74); the mean over the validation points
  (114.5); the last point (120).
- **Decision and rationale:** 115 accounts at each observation point, the mean over the validation
  points rounded: these are the most recent days before the test period, as a bank sizes capacity
  on recent volume, and two days give a firmer basis than one. Half and double the budget, 58 and
  230, are also reported, to show how results change with workload.

## 2026-12-01: Detection evaluation: pool a period's observation points for precision and recall

- **Context:** Each period has several daily observation points, so precision and recall at each
  point must be combined into one figure per period.
- **Options considered:** pool the counts (true positives, alerts, actual mules) over the period's
  points, then divide; average the daily precision and recall.
- **Decision and rationale:** Pool them. Every actual mule counts once, the rates agree with the
  counts reported beside them, and no quiet day can swing the result; averaging gives a quiet day
  with few mules as much weight as a busy one, and a day without actual mules has no recall. The
  value at each observation point is reported beside the pooled one, to show the variation pooling
  hides. The detection evaluation design (Performance metrics) has the comparison.

## 2026-12-01: Detection evaluation: work out PR-AUC and ROC-AUC at each observation point

- **Context:** PR-AUC and ROC-AUC rank accounts by score, and each period has several daily
  observation points.
- **Options considered:** rank all of a period's account scores together; rank them at each
  observation point and average over the period. For PR-AUC, average precision or the trapezoid
  form.
- **Decision and rationale:** Work them out at each observation point and average over the period,
  since alerts are chosen within an observation point and a detector never compares scores from
  different days. PR-AUC is worked out as average precision, since the trapezoid form overstates
  the area. Accounts with an empty score are ranked last, all tied. The detection evaluation design
  (Performance metrics) has the comparison.

## 2026-12-01: Detection evaluation: set the assessed accounts in evaluation and give them to every detector

- **Context:** Every detector must score the same accounts at each observation point to be
  compared like for like. The solution architecture gave the temporal split as one period and
  observation point per account, while the detection evaluation design scores every assessed
  account at every daily observation point.
- **Options considered:** detection evaluation works out the assessed accounts and publishes them
  for detectors to score; each detector works out its own, and evaluation checks them.
- **Decision and rationale:** Detection evaluation works them out from the prepared transactions,
  the same data detectors see, and publishes them; every detector scores exactly those accounts,
  so detectors cannot quietly differ. Assessed accounts come from transactions, not the ground
  truth, so detectors may read them. Detection evaluation becomes a reader of the prepared
  transactions for this purpose only. The temporal split becomes one row per observation point,
  and the solution architecture changes to match.

## 2026-12-02: Group the documents and tests into subject folders

- **Context:** `docs/` held 18 documents of different kinds side by side, and the tests sat in one
  folder, which made both hard to navigate for a reader new to the repository. The documents
  were kept flat by an earlier working rule.
- **Options considered:** keep both flat; group the documents by subject and the tests by bounded
  context; group the documents by document type (explanation, reference, records).
- **Decision and rationale:** Group the documents by subject, into domain, architecture, data and
  records folders, with the figures kept in one folder, and the tests by the bounded context of
  the module they test, mirroring the package. A reader looking for the data rules or the
  architecture finds them in one place, and a module's tests sit in the folder of its context.
  The domain primer is retired: its terms move to the glossary and the laundering cycle to the
  bank detection architecture, where the other documents already pointed.
