# Ledger

Append one entry per cycle. Include the date, base, outcome, cause, prediction, evidence, calls and next check. Record a later merge in the next entry.

## Cycle 0 · 2026-12-18 · Release 1.0.0 (candidate)

Base a8984ab. Two implementation passes with one independent review between them. No real store read and no paid calls. O1–O3 make the preview a family member. Prediction — the suite passes on Python 3.9, old records stay readable and Kurama's memory test passes against this checkout. Offline results support this. No claim about plan quality.

After five runs with memory, count packets per run, failed checks and stale facts found in review. Check O4, O5 and O6 with the responsible owners.

## Release sync · 2026-12-19 (merged)

Base a1aa319. Cycle 0 merged as #1. Cause of this entry: the pre-release review of the family by Fable 5.2 and Astra 6.3, which found no defect in Omokage. Change: text only. The walkthrough names where the `kurama` command comes from, the release date is the tag date, and `.gitignore` drops a rule with no user and ignores `.shogun/` like the siblings. No real store read and no paid calls. Evidence: `make test`, and Kurama's suite with its memory test against this checkout. Next check: as in Cycle 0.

## The limits of `impact` and a tool ban · 2026-12-23 (candidate)

Base aebb0c7, outside a cycle. Issue #3 and O8, from the review of the seven projects on 2026-12-23. No real store read and no paid calls. Cause: `impact` reads the cases of a personal store, and the personal actions of the CLI are `remember`, `recall` and `impact`, so none writes a case. The skill asks the operator to inspect `impact` before a correction, and the README described the list without this limit. The skill also banned no tool. Found by reading the code, not in a run. Change: text and one header line. The README and step 3 of the skill say that `impact` shows only the references that a store already holds, that this CLI writes none, and that an empty list is no proof. The header of the skill denies `Edit`, `Write` and `NotebookEdit`; by the documentation of Claude Code that holds from the start of the skill to the end of that turn. The README names the limit: shell and read access stay. `omokage.py` is unchanged. Evidence: `test_impact_knows_only_the_cases_that_a_store_holds` remembers two revisions of a fact and finds no case and an empty list; it states what the code already did and passes before this change too. `test_the_skill_asks_for_itself_and_edits_nothing` asserts both header lines and fails on aebb0c7. `test_separate_domains_and_read_only_restore`, unchanged, puts two case records into a store and reads them through `impact` after a restore, which is the check that a store with older case records keeps working. `make test`: 14 tests. `make test-callers`: Kurama's 92 tests with this checkout as Omokage, none skipped, so its memory test ran. Not checked: a `/omokage` session under the new header. Next check: none.
