# Changelog

All notable changes. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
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

[Unreleased]: https://github.com/mesubash/reportsmith/compare/v0.2.1...HEAD
[0.2.1]: https://github.com/mesubash/reportsmith/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/mesubash/reportsmith/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/mesubash/reportsmith/releases/tag/v0.1.0
