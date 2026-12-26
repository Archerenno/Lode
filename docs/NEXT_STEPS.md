# Next steps

_Last updated: 2026-12-11_

## Status: ready to start building

Setup is complete:
- `dev` branch created; it's the base branch for all feature work (`main` is untouched).
- `.claude/` workflow files are tracked in git; `.claude/workflow.md` records a **solo** project.
- Backlog created as GitHub issues **#1–#28**. **Issue number = priority order** (no priority labels, no milestones).
- #28 (pinned) is a standing learning/accuracy issue; never run it through `/autoship`.

## Start here next session

1. Done: #1, the test harness and the single `MARGIN_OF_SAFETY = 0.30` setting. Every later fix relies on it for regression tests.
2. Then the bugs, **#3, #5 and #6** (#2, the dividend crash, and #4, dividends carrying over between stocks, are done). #5 and #6 are maths bugs that distort current scan results (CAPM sign reversed, Graham units), so **don't trust scan output until they're merged**.
3. Then continue in issue order, checking each issue's "Depends on" line first.

## Open decisions (made inside the relevant issue when it's reached)

- #21: does an N/A criterion shrink the "3 of 5" to "3 of 4"? Should rising free cash flow be mandatory?
- #9 / #12: which economics data source to use, and the fallback for countries without AAA corporate yield data.
- Optional: a `shortlist` label on #20–#26 for filtering.

## Expected to become epics when run

#9, #17, #19, #26, and possibly #13 and #20. `/autoship` decides this itself.
#27 is a research spike first.
