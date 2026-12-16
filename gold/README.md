# Gold set

The frozen gold question set lives in one place only:
[`../eval/gold-questions.yaml`](../eval/gold-questions.yaml), frozen
as `gold-v1` before Chapter 9 scoring (2026-12-15). The book and the
chapter code (Chapters 9, 11, and 13) read that path, so this folder
deliberately holds no second copy to drift apart.

The set holds 72 questions: 18 single-version facts, 10 exact
numbers and dates, 8 exclusions, 10 cross-version comparisons, 8
multi-hop questions, 6 refusals, 6 clarifications, and 6 induced
wrong-version questions. Each question labels the expected product,
versions, and clause ids, machine-checkable answer points, and
whether the system should refuse or clarify. The book's appendix
prints the full labelling rules.

## Amendments

After freezing, questions, expected clauses, and answer points are
append-only. A labelling error is recorded in
[`amendments.md`](amendments.md) with the question id, the original
label, the correction, the reason, and the date; scoring applies the
amendment openly. New questions take new ids from G073 onward.
Published scorecards are never recomputed backwards; a later
scorecard names the gold version it ran against.
