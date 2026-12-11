# Changelog

All notable changes. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.3.1] - 2026-12-11

### Fixed
- Wrong weekday in the header: `sessions.py` now prints the period with weekdays from the calendar, and the header copies it.
- Next lists deliverables only, never chores (commit, push, rerun) or ticket ranges. Blockers are one sentence.
- `[project]` tags, environments, test-run figures, usernames, host names and commands are left out; access changes are described in general terms.
- Filed tickets and routine steps (a backup before a migration, a deploy) count as housekeeping.
- A final checklist before the preview: one sentence per item, no item in two sections.

## [0.3.0] - 2026-12-11

### Changed
- Default format is `text` (plain text that pastes anywhere); saved as `.txt`. `plain` still works.
- Shorter items: one sentence each, ticket IDs only. Commit hashes, branches, PR numbers, file names, test counts and deploy details are left out unless asked for. No bold labels.
- Lookups and housekeeping are no longer reported: reading an audit or doc, status and health checks, questions to the agent, chore and merge commits, branch syncs. The session digest marks sessions that edited nothing (`no edits`).
- Sources used and left-out items are shown in the preview, not in the report header.
- Reports are no longer saved by default. Save from the preview, set `output.save: true`, or set `reports.<kind>.output`.
- Before gathering, an interactive run asks once for the options the request leaves open (kind and period, scope, audience and format, ticket filter), with defaults marked. `prefs.ask: never` turns this off.

### Added
- Plan and carry-over: Today, Next and Next week are filled from the previous saved report, open tickets, open PRs, unfinished agent work and `next:` lines in notes. Items still open from earlier reports are marked "(carried over)".
- Ticket filter: `items: untracked` reports only work no ticket tracker shows (incidents, deploys, server work, reviews, support); `ticketed` the opposite. Also from the request: "only work outside tickets".

## [0.2.1] - 2026-11-19

### Fixed
- Shell commands are run one per call. Chained commands (`cd …; git …`) were refused by permission allowlists, which broke unattended runs.
- The git author is looked up per repo, so separate work and personal emails both work.
- Risks, blockers and next steps are reported only when a source states them.
- An item appears in one section only; weekly highlights are a one-line summary instead of repeated bullets.

### Added
- Second end-to-end eval: folder scope over a week (included and excluded folders, a side project outside the scope, a Codex session with no commit).

## [0.2.0] - 2026-11-19

### Added
- opencode session reader (reads its SQLite store read-only).
- Publishing through any connected MCP server, a webhook or a shell command, with dry run, confirmation, and update-instead-of-duplicate.
- Destination recipes for Slack, Notion, GitHub, Plane, Google Drive and Discord, plus a generic recipe for any MCP server.
- Sources: PRs and reviews via `gh`, tickets via any issue-tracker MCP, and a plain notes file for work no tool saw.
- Templates: daily, monthly, release-notes, brag and incident.
- Writing rules that keep reports in plain human wording, plus `style.sample`, `style.voice` and `style.rules` to match the user's own style.
- `templates_dir` and per-kind output path patterns.
- Redaction before drafting, with extra patterns from config.
- Unattended runs for cron and CI.
- Claude Code plugin packaging.
- End-to-end eval (`claude plugin eval`): a fixture repo and agent session for one day, graded on sources, period, dedupe and honesty.

### Changed
- Config format is now versioned (`version: 1`) with a stability promise.
- The skill moved to `skills/reportsmith/`. Reinstall or update your symlink.
- `SKILL.md` is now the workflow only; source and publishing detail moved to `sources.md` and `publishing.md`.

## [0.1.0] - 2026-11-19

### Added
- Reports for any period (day, week, month, quarter, year, rolling or explicit range) with a threshold that rolls long ranges up by week or month.
- Folder scope: every git repo under the chosen folders is found automatically.
- Agent sessions as a source: Claude Code and Codex logs on disk, filtered by folder and period, summarised and redacted.
- Agent memory as a source (e.g. claude-mem).
- Standup, weekly and changelog templates, overridable per user.
- YAML config, global or per repo. Preview before saving.

### Fixed
- Commits copied to several branches or worktrees are counted once.
- Single-day reports include the whole day.

[Unreleased]: https://github.com/mesubash/reportsmith/compare/v0.3.1...HEAD
[0.3.1]: https://github.com/mesubash/reportsmith/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/mesubash/reportsmith/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/mesubash/reportsmith/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/mesubash/reportsmith/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/mesubash/reportsmith/releases/tag/v0.1.0
