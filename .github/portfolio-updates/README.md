# Four daily portfolio updates

Runs on `main` at 12:00 PM (noon) in `America/Toronto`, beginning December 6, 2026.
GitHub Actions may start scheduled runs late during platform congestion:
https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule

| Earliest date | Update |
| --- | --- |
| December 6, 2026 | Change current third-year student bios to fourth-year student bios. |
| December 7, 2026 | Set the current role to Cloud and DevOps Engineer Intern at TD and align TD titles. Preserve past research experience. |
| December 8, 2026 | Publish the provided resume and fix the outdated experience-page resume link. |
| December 9, 2026 | Remove the Interstellar UI, component, timers, styles, documentation, and unused images. Preserve the dark-theme starfield. |

`resume.pdf` is the supplied input, stored outside `public` until Day 3. Its
SHA-256 checksum is recorded in `state.json`; the PDF is published unchanged.

Each scheduled run uses a clean checkout, pulls `main` with `--ff-only`, and
selects only the next unfinished update. A successful `npm run build` is
required before committing. The change and its dated completion record are
committed together and pushed without force. Only a record present on GitHub
counts, so failed builds or pushes never advance the remote schedule. A later
run retries the unfinished task, with at most one completed task per Eastern
calendar day. Failed days shift later tasks; they are never combined.

Each task becomes eligible at noon Eastern on its original earliest date.
After that instant it stays eligible, including when a delayed scheduled run
starts before noon on a later date. The current day's clock does not reset an
overdue task's eligibility. The completion record still prevents applying two
updates on the same Eastern calendar day.

After all four commits are verified on the remote branch, the workflow disables
itself through the GitHub API. If disabling fails, later runs retry disabling
without making website changes. No local computer is needed.

Commits use **Devansh Jain <devansh_jain@outlook.com>** and pushes authenticate
as **Devansh015** through the encrypted `PORTFOLIO_PUSH_TOKEN` repository
secret. The workflow verifies the account and performs a dry-run push before
making website changes. A missing or wrong-account secret fails the run
instead of falling back to the bot. The built-in workflow token has
`contents: read` and `actions: write` and is used to disable the workflow after
the final successful push.

Manual **Run workflow** runs validate the tests and current website build by
default. Select **Apply the next due update** to start a due update manually;
this still enforces each task's original due time, order, and one-update-per-day
limit. Inspect `state.json` and its Git history for completed tasks and the
corresponding build run links.

Select **Update TD experience to September 2026 - Present** for the separately
requested TD date correction. It changes the homepage and experience page,
builds the website, pushes the edit, and verifies that GitHub maps both the
author and committer to `Devansh015`. It does not advance the daily completion
record. The two manual modes cannot be combined.

The scripts fail if expected content has changed, rather than guessing at a
new edit. To pause the schedule, disable **Daily portfolio updates** in Actions.
