The files above contain the prompts (under skills and agents) and the hook is just for blocking merges until the workflow is at the correct point in the workflow which means it can be easily removed if needed. The settings.json are just declaring it as an available tool. Also for a conceptual overview, its a bit messy but the drawing below is how I planned the interaction between the diff agents:
<img width="1150" height="1530" alt="image" src="https://github.com/user-attachments/assets/6180cbe8-5565-4c4c-82c7-9016937b5c6a" />


## One-command pipeline: `/autoship <issue-number>`

`/autoship 12` runs the whole flow with nobody watching: it fetches GitHub issue #12, plans it (on Fable, falling back to Opus), executes, loops review→revise up to 3 times, writes the summary with a **low / med / high / critical** rating, runs the summary's manual testing table against the locally running app (see below), and then:
- **low**: runs finish-cleanup, merges, and closes the issue.
- **med**: the same, after an extra thorough reviewer pass (callers, edge cases, test strength).
- **high**: stops before merging and labels the issue `status:needs-review`. A developer, who can be the author, does a formal review using the summary's checklist and records it as a PR comment starting `Formal review: approved`.
- **critical** (team projects only): stops before merging and marks the PR ready for review. It needs a GitHub approval from a second developer who isn't the author.
- Any stage that blocks: stops and labels the issue `status:blocked`, with a comment saying why.

Either way it sends a push notification and prints `CRITICALITY: ...` at the end. Finish-cleanup refuses to merge high or critical PRs without their review.

Every PR opens as a draft. Only **critical** PRs come out of draft for review. The rest stay in draft until finish-cleanup takes them out just before it merges.

**How the rating is decided.** Each change is scored on two axes, and the rating is the higher of the two:
- **Technical risk**: how badly users get hurt if the code is subtly wrong, and whether a rollback undoes it. Critical means a nameable harm (data exposed or lost, money moved wrongly, production down) that survives a rollback. High means expensive but reversible (additive migrations, CI/infra config, new vendors, criteria only a human can check).
- **Design decisions**: how much the change alters the *concept* of the product for users, whether or not the issue asked for it. High means a large conceptual change to a core component: the main workflow works differently, users' data is organised differently, a core feature is added, removed or reshaped, or a core default or rule changes. Med means a conceptual change to a non-core part, or a contained one to a core part that users notice but don't have to rethink. Low means no conceptual change (cosmetic, copy, bug fixes, invisible work). The test is whether a regular user would have to think about the product differently afterwards. Design decisions never reach critical on their own, because a follow-up PR can undo them.

The summary's first section shows both scores, so you can see why something stopped. When it's on the fence between two levels it takes the lower one, so the stops stay meaningful. The full rubric is in `skills/summarize/SKILL.md`.

**Solo or team.** The first `/autoship` in a project asks once whether it's a solo or team project, and records the answer in `.claude/workflow.md` (`- Team: solo | team`). Critical exists only for team projects, because it needs a second developer. In a solo project, anything meeting a critical criterion is rated high, with the irreversible risks spelled out in the review checklist.

Run it from:
- **Laptop:** `claude "/autoship 12"` in the project repo.
- **Phone:** start a Claude Code session on the project repo in the Claude app (cloud), or connect via Remote Control to a session on your laptop, and send `/autoship 12`. Claude in Chrome only works on your laptop, so use Remote Control if you want Verify to run.

It needs only `gh`, authenticated against the repo. It creates the `status:*` and `epic` labels it uses on first run.

> **ARRO products use Orbit instead of GitHub Issues.** Pass an Orbit id (`/autoship DEV-012`, `/autoship EPC-07`), or run in an ARRO repo with the Orbit tools available, and every issue/epic/sprint action goes through Orbit. The GitHub ↔ Orbit mapping is the Tracker table in `skills/autoship/SKILL.md`.

### Automated manual testing: `/verify <PR#>`

Each summary's manual testing table tags every row with a `Mode`: `browser`, `cli` or `human`. A Verify agent then works through the table as a black-box tester. It reads only the table, never the code. It starts the app from the feature worktree, runs `browser` rows in a new tab of your Chrome through the **Claude in Chrome** extension (recording a GIF of each), runs `cli` rows with the shell, and writes ✅ / ❌ / 👤 plus what it saw into the table's `Verified` column.

- **❌** goes back to Execute as a revision, which counts as a review round. If Execute thinks the expected output itself is wrong, it escalates; nobody edits an expectation to make a row pass.
- A passing row counts as covering its acceptance criterion. If a row is the *only* check of a criterion (no automated test) and it isn't ✅ (skipped, couldn't run, or a `human` row), nobody has checked that criterion, so the change becomes **high**. Other 👤 rows are just listed in the report.

**Skipping it:** `/autoship 12 --skip-verify` (or `/autoship-parallel … --skip-verify`) skips Verify for that run. To turn it off for a whole project, add `- Verify: off` to the project's `## Local verification setup` section. Skipping only costs you something for criteria that no automated test covers; those then need your formal review.

Setup per project: add a `## Local verification setup` section to the top of `docs/TESTING_AND_EVALUATION.md` (start command, readiness check, base URL, allowed hosts, test accounts). The format is in `skills/verify/SKILL.md`. For unattended runs, keep Chrome open with the extension connected, and restrict its site permissions to your local dev hosts, since it runs with your real sign-ins.

### Large features → epics

The planner first sorts each issue by size. A **large** feature isn't planned as one PR:
1. An Opus agent maps the codebase integration points, then a Fable agent defines the finished feature at both outcome and technical level, together producing `plan/epics/<slug>/scope.md`.
2. A fresh Fable agent that sees only that document splits it into atomic tasks, each with an id, title, description, dependencies and start prompt (`tasks.md`, see `skills/breakdown/SKILL.md`).
3. `/autoship` turns the original issue into the epic (label `epic`, plus a task checklist in its body) and creates one issue per task, labelled `epic:<slug>`, with dependencies recorded in the body and the parent's milestone. On Orbit it creates an epic, adds it to the current sprint, and closes the original ticket.
4. The scope and tasks merge to the base branch in a docs-only PR. Each task then runs through the normal single-issue pipeline, and a task only starts once all its dependencies have merged. A HIGH or CRITICAL task pauses only the tasks that depend on it.
5. When every task has merged, a close-out PR folds the scope into `docs/`, deletes `plan/epics/<slug>/`, and closes the epic.

- `/autoship <n>`: epic tasks run **one at a time**.
- `/autoship-parallel <n>`: independent tasks run **concurrently** (waves of up to 3, merged one by one).
- `/autoship <epic-issue-number>` (or `/autoship-parallel …`; `EPC-07` on Orbit) **resumes** an epic, e.g. after a HIGH or CRITICAL task has been reviewed and merged with `/finish-cleanup`.
