# Backlog

Ideas and follow-ups parked outside the current stage. The scope document's own post-`v1.0`
items (GNN, simulated scam payments, BAF fairness audit, LI robustness check) are in
`scope_and_rationale.md` Section 3 and are not repeated here.

## Project tooling

- **`make docs-check` at the start of Stage 2.** A script for the mechanical documentation checks:
  links and section anchors resolve, file paths and `make` targets exist, house-style patterns
  (em-dashes, "include", common American spellings), personal email addresses and local paths,
  and placeholder words such as TODO or TBD.
- **Command sandbox for Claude Code.** Revisit when either trigger applies: running third-party
  code (e.g. the IBM Multi-GNN repository), or switching to a permission mode with fewer prompts.

## Publishing

- **Project site on GitHub Pages.** Generate the site from the repository's Markdown with a
  documentation site generator (e.g. MkDocs), rebuilt on every push, so there is no second copy
  to maintain. Open decisions: making the repository public, publishing now or at `v1.0`, and
  which documents appear on the site.
- **Portfolio.** A personal GitHub Pages hub with one card per project, project sites for depth,
  and LinkedIn posts and articles adapted from the project site, which stays the canonical copy.
- **"How this was built" in the README at `v1.0`.** A short paragraph on how Claude Code was used
  as an assistant under a written working agreement (plans approved before code, every number
  verified by running code, independent reviews at each stage), since the agreement itself is
  kept locally and not committed.
- **Results chart for the README at `v1.0`.** Recall at a fixed alert budget, compared across the
  rules baseline, ML and ML with graph features.

## Later stages

- **Stage 2: the tail after 10 September.** Normal activity stops after 10 September, and the
  remaining days are mostly laundering, so the temporal split must not use them as a realistic
  test period (see `data/README.md`, Key characteristics).
- **Stage 2: when accounts are scored.** Labels can be built as at any point in time
  (`docs/account_labelling_guide.md`, R6). Decide one observation point rule for every account,
  mules and non-mules alike; giving only mules a cut-off would let a model learn from how much
  history each class has rather than from behaviour.
- **Stage 2: split by owner.** 637 of the 945 entities that own a mule account also own non-mule
  accounts, so a split by account could put one owner on both sides; consider splitting by owner.
- **Stage 2: write the rules in SQL.** Express each rule as a SQL query over the transactions, run
  from Python (e.g. with DuckDB), so the rules read like the detection scenarios bank monitoring
  teams write and tune. Needs a `docs/decisions.md` entry (tooling choice, new dependency) and
  tests that run each query on small fixture tables.
- **Stage 2: explain account labelling in financial crime.** Add an explanation of how account
  labels work in financial crime to `docs/account_labelling_guide.md`.
- **Stage 2: review the account labelling tests.**
- **Stage 2 and 3: which label timestamp marks the leakage cut-off.** The first label version
  named one timestamp for leakage tests (`mule_since`, the first laundering payment). The final
  labels have both `mule_at` and `first_laundering_at`, and no decision yet says which one
  features must precede.
- **Stage 2: a "no scheme" group in detection effectiveness by laundering pattern.** 38.01% of
  laundering transactions sit in no scheme (`data/README.md`, Patterns). Reporting only the
  eight named patterns would hide whether the rules catch them, so the detection evaluation design
  should give them a group of their own. At account level the group is small: only 2 to 11 actual
  mules per period have laundering only outside a scheme (detection evaluation design, Table 4).
- **Stage 2: measure detection by scheme as well as by account.** `scheme_id` makes it possible
  to ask whether each scheme was caught at all, e.g. at least one of its accounts alerted. Find a
  public source on how banks measure detection at network or case level before it shapes the
  detection evaluation design.
- **Stage 2: patterns the mule label cannot measure.** Fan-in and fan-out hub accounts only
  receive or only send, so R4 does not label them mules, and some schemes contain no mule at all.
  Measured only through mule labels, those patterns would look poorly detected because of the
  label, not the rules. The detection evaluation design should say which patterns the mule label
  can measure, and report the schemes with no mule for each pattern.
- **Stage 2: fragment schemes and schemes across the split.** Some schemes have only one or two
  transactions, too few to show their pattern, and some have payments on both sides of the
  temporal split. The detection evaluation design should decide how fragment schemes count, how a
  scheme is assigned to a period, and show each pattern's results with the number of schemes
  behind them.
- **Stage 2: lineage of both label files.** The transaction labels record the raw transactions
  file's hash but not the patterns file's, and the account labels record no hash. Record both
  before detection evaluation joins the label files, so it can check they come from the same
  inputs.
- **Stage 3: simulator artefacts.** ACH, Wire, Reinvestment and cross-currency signals are cleaner
  than real behaviour is likely to be; compare model performance with and without payment format
  and currency features.
- **Stage 3: add the model to detection effectiveness by laundering pattern,** on the same split,
  alert budget and laundering pattern attribution as Stage 2, to show which gaps the model closes.
- **Stage 4: add ML with graph features to detection effectiveness by laundering pattern,** for
  both the full and the partial view, to show which laundering patterns network context helps
  with and how much of that survives when one bank sees only part of the network.
- **Stage 4: whose view a caught scheme is.** Most schemes involve several banks, so a scheme
  counted as caught at network level may be invisible to any single bank. Detection by scheme
  should state whether it is measured from the whole network or from one bank's view.
- **Stage 5: detection effectiveness report.** A one-page report generated from the code: for each
  detection approach (rules, ML, ML with graph features), alert volume at the budget, precision,
  recall, the false positive ratio (false positives per true mule) and the final detection
  effectiveness by laundering pattern. Section 3 commits Stage 5 to `model_card.md` and
  `business_case.md` only, so a `docs/decisions.md` entry should settle whether this is a
  separate report or a section of the business case.
- **Stage 5: scheme-starting accounts in the mule label.** The label cannot separate mules from
  accounts where a scheme starts and its money returns (e.g. the start of a cycle), because
  AMLworld's timestamps do not follow the money. If an error analysis needs them, identify them
  from the patterns file's scheme structure rather than from timestamps.
- **Backlog GNN: IBM Multi-GNN on Apple Silicon.** The repository's `env.yml` requires CUDA. A
  CPU environment for macOS would use Python 3.10, PyTorch and PyTorch Geometric from pip, and the
  PyG extension wheels for the matching PyTorch version; untested.
