# Workflow

How each stage is carried out. What each stage learns, builds and counts as done is set in the
stage plan in `scope_and_rationale.md`.

The model owner makes the decisions and runs every git operation. The AI coding assistant
(Claude Code) explains, proposes and implements plans under the model owner's direction,
following [CLAUDE.md](CLAUDE.md). Coding and testing standards are in
[DEVELOPMENT.md](DEVELOPMENT.md).

## Start a stage

1. **Open the stage branch** from `main`, named as in `scope_and_rationale.md` Section 6 (e.g.
   `stage-2-rules`).
2. **Learn the concepts first,** in plain language from the public sources in CLAUDE.md
   ("Personas"), and check understanding before any code is proposed.
3. **Review the parked notes** for the stage in `docs/records/backlog.md`.
4. **Plan, review, then confirm.** The plan states what will be built and which files change.
   Before it is reviewed, the tech lead checks each input, output and boundary in the plan against
   `docs/architecture/solution_architecture.md` and the rule guides. If two documents disagree, or
   the plan departs from one, the plan says so as an open question, and work stops until the model
   owner decides which document changes. That change, with a `docs/records/decisions.md` entry, is
   made before any code. The financial crime practitioner then reviews the plan for realism and
   laundering pattern coverage, and work starts once the model owner confirms.
5. **Add only the dependencies the stage needs.**

Findings from every review, here and at the close of the stage, are fixed once the model owner
approves, drafted as a `docs/records/decisions.md` entry, or parked in `docs/records/backlog.md`.

## Build

1. **Build only what the stage plan in `scope_and_rationale.md` commits to.**
2. **Settle conflicts between documents before code.** The plan for each piece of work gets the
   same check against the documents as a stage plan (Start a stage, step 4). If a conflict between
   documents appears while building, work stops and it is raised with the model owner; it is
   never resolved in code.
3. **Test alongside the code:** label logic, data validation and every feature function. Test
   design starts from [docs/architecture/test_strategy.md](docs/architecture/test_strategy.md),
   which sets what each kind of test covers, and follows the conventions in DEVELOPMENT.md
   ("Tests").
4. **Review each piece of work before it is committed:** once a rule or module and its tests pass
   `make check`, the tech lead reviews the code (CLAUDE.md, "Personas").
5. **Flag assumptions and departures from the stage plan,** each with a `docs/records/decisions.md`
   entry.
6. **Park scope creep** in `docs/records/backlog.md`.
7. **Report only numbers produced by running the code;** mark anything unverified as such.
8. **Run the documentation checks** (`.claude/skills/docs-check/SKILL.md`) whenever documentation
   changes.

## Close a stage

1. **Confirm the "Done when" item** in the stage plan in `scope_and_rationale.md` is met.
2. **Write the stage report,** `reports/stageN_<name>.md`: an executive summary for a
   non-technical reader, then what was built, what it found, what it doesn't show and what it
   means for the next stage.
3. **Update the documents that own each fact** (e.g. `data/README.md`, `docs/records/decisions.md`)
   and the README's stage table.
4. **Run the documentation checks** across every document.
5. **Run the practitioner review, then the validator review last,** each covering its remit in
   CLAUDE.md ("Personas"). Either can run in a fresh context for stronger independence.
6. **Complete the pre-merge checklist** in DEVELOPMENT.md ("Before a pull request").
7. **Merge and tag.** The model owner merges the stage branch into `main` and tags the release
   named in the stage plan (e.g. `v0.2`).
