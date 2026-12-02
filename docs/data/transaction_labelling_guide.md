# Transaction labelling

**Status:** Draft, Stage 2.

Transaction labels hold actual facts on what is known about each payment's part in laundering: its laundering
flag and, where the patterns file covers it, its scheme and laundering pattern.

## Rules

**T1. Laundering flag.**
- Each ingested transaction's `is_laundering` is its laundering flag as
written in the raw file, 0 or 1.

**T2. Scheme tags.**
- Each block in the patterns file is one scheme. Its `scheme_id` is the
block's position in the file, starting at 1, and its `laundering_pattern` is the name after
`BEGIN LAUNDERING ATTEMPT - ` on the block's first line, up to the first `:` if the line has one,
written as in the file (e.g. `FAN-IN` or `STACK`).
- Each row in a block is matched to the ingested transaction whose fields, as written,
are the same in every field except the laundering flag. That transaction, under its
`transaction_id` (P1), then takes the block's `scheme_id` and `laundering_pattern`.
- Transactions in no block have `scheme_id` and `laundering_pattern` as empty. A laundering payment with an empty laundering pattern is one the patterns file does not cover.
- Labelling fails if a pattern row matches no ingested transaction, matches more than one,
or matches one whose laundering flag is 0. It also fails if a transaction is matched by rows in
more than one block.

**T3. Output checks.**
- Before the file is written, labelling fails unless the output matches its
declared schema (column names, types, empty values and value ranges, with `scheme_id` and
`laundering_pattern` either both filled or both empty), has one row for each ingested transaction
(`transaction_id` from 0 to one less than the number of ingested transactions, once each), and
each row's `is_laundering` equals that of its ingested transaction exactly. It also fails unless
the number of transactions with a `scheme_id` equals the number of rows in the patterns file.

## Columns

| Column | Meaning | Rule |
|---|---|---|
| `transaction_id` | The transaction's ID | P1 |
| `is_laundering` | 1 if the payment is part of a laundering scheme | T1 |
| `scheme_id` | The patterns-file block the payment belongs to; empty if none | T2 |
| `laundering_pattern` | The scheme's AMLworld laundering pattern, e.g. `FAN-IN` or `CYCLE`; empty if none | T2 |

Table 1. Columns in `data/processed/transaction_labels.parquet`.

The file records the hash of the raw file it was built from, taken from the ingested transactions
([solution_architecture.md](../architecture/solution_architecture.md), Data architecture).
