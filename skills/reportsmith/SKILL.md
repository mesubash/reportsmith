---
name: reportsmith
description: Write work reports (standup, daily, weekly, monthly, changelog, release notes, or a custom kind) for any period and any folder scope, from git, local coding-agent sessions (Claude Code, Codex, opencode), agent memory, PRs, tickets and notes, then optionally publish them through MCP, a webhook or a command. Use when the user asks for a standup, status update, daily log, weekly or monthly report, worklog, changelog, release notes, or "what did I do".
---

# reportsmith

Report maker. It gathers what the user did in a period and a folder scope, writes it up with a template, shows a preview, then saves or publishes it only when asked. It runs only when asked and stores nothing between runs.

Files in this skill's folder, read when the step needs them:
- `sources.md`: how to read each source
- `publishing.md` and `destinations/`: how to publish
- `templates/`: default report templates
- `config.example.yml`: every config key with its default
- `scripts/sessions.py`: agent-session reader (Python 3 stdlib)

## 1. Load config

Read whichever exist; later ones override earlier ones key by key:

1. Defaults (`config.example.yml` in this folder)
2. `~/.reportsmith/config.yml`
3. `.reportsmith.yml` in the current repo root

No config is fine. Ignore unknown keys, and mention them once. If `version` is higher than the one in `config.example.yml`, the config was written for a newer reportsmith: say so, and use only the keys you know.

## 2. Work out the request

From the user's words first, then `reports.<kind>` in config, then these defaults:

| Field | Default |
|---|---|
| kind | `standup` |
| period | see below |
| scope | config `scope`, else the current repo |
| audience | `team` (`manager`, `team`, `public`, `self`) |
| format | `text` (`markdown`, `slack`, `email`); `plain` means `text` |
| length | `medium` (`short` ≈ 5 items, `medium` ≈ 10, `long` no cap) |
| items | `all` (`untracked`, `ticketed`); see "Ticket filter" |

Default period per kind: standup = last working day and today · daily = today · weekly = current week · monthly = current month · changelog and release-notes = last tag to HEAD.

### Ask for what is missing

In an interactive run, before gathering, ask once for the fields that neither the user's words nor the config settle. One round, at most four questions, each with the default marked as recommended, so a single confirmation is enough. Use the agent's question tool if it has one (multiple choice); otherwise one short numbered list. Typical questions:

- **Kind and period:** standup (yesterday and today), daily (today), weekly (this week), other
- **Scope:** the folders from config, the current repo, or another folder
- **Audience and format:** team in text, manager in text, self in markdown, Slack
- **Tickets:** all work, only work outside tickets, only ticket work

Don't ask about a field the user already gave ("weekly for my manager" settles kind, period and audience), and don't ask again later in the run. Skip this step when `prefs.ask` is `never`, or in an unattended run.

### Period

Resolve the user's words to an inclusive `from`/`to` date range in `prefs.timezone`. Take today's date and every weekday name from the system, never from memory:

```sh
date +%F                                   # today
python3 -c "import datetime as d; print(d.date.fromisoformat('2026-11-18').strftime('%a'))"   # weekday of a date
```

| User says | Range |
|---|---|
| `yesterday`, `today`, `2026-11-03`, `Nov 3`, `last Friday` | that day |
| `this week`, `last week`, `week 45`, `week of Nov 3` | that week (`prefs.week_starts`) |
| `this month`, `last month`, `October`, `2026-10` | that month |
| `Q3`, `last quarter`, `2026` | that quarter or year |
| `last 10 days`, `past 2 weeks` | ending today |
| `Nov 1 to Nov 15`, `2026-11-01..2026-11-15`, `since Nov 1` | that range (`since` ends today) |

- For a standup, if "yesterday" was a weekend day with no activity, use the last working day and say so.
- A future range, or `from` after `to`: ask.
- Put the resolved range and the scope in the report header.

**Threshold.** A range longer than `limits.max_days` (default 92): say how long it is and ask to confirm or narrow it. More than `limits.max_items` (default 40) items gathered: roll up instead of listing, by week for ranges over 14 days and by month over 62 days, keeping the top items per group.

### Scope

Which work counts, decided by folder: "for ~/work", "only ~/work/api", or config:

```yaml
scope:
  include: [~/work]
  exclude: [~/work/archive]
```

Only repos and agent sessions under `include`, and not under `exclude`, count. This keeps work, side projects and clients in separate reports.

### Ticket filter

For teams whose tracker already shows ticket work. Set by `reports.<kind>.items`, or by the user's words ("only work outside tickets", "just the ticket work").

- `untracked`: keep only work a ticket tracker would not show. Drop an item when its work is a ticket's implementation (commits, PRs or sessions citing that ticket) or a change made in the tracker itself (ticket created, commented, assigned, moved). Keep incidents, deploys, server and database work, PR reviews, support and communication that left no ticket. Checks and lookups stay out here too (see "What counts"). A ticket ID may appear as context ("the double charge behind HGNCTG-473"), but the item must be work the ticket does not record.
- `ticketed`: the opposite; only ticket work.
- Decisions, blockers and next steps follow the same filter.
- Say which filter applied in the header ("Outside tickets only").

## 3. Gather

Read every available source for the period and scope; `sources.md` says how. Skip a source that is missing or not configured without comment, and list the sources used in one line under the header.

Run `sessions.py` even if agent sessions are off (`--agents none`): its first line, `Period: 2026-12-11 (Fri)`, is the header date.

**Run each shell command as its own call:** one `git`, `python3`, `find` or `gh` command per call, with no `cd`, no `;`, `&&` or pipes chaining several commands, and no `VAR=value` prefix. Use `git -C <repo>` and absolute paths instead of changing directory. Permission allowlists such as `Bash(git:*)` match only single commands, so a chained call gets refused, and in unattended runs nobody is there to approve it.

| Source | Gives |
|---|---|
| git | commits in every repo under the scope |
| agent sessions | work done with Claude Code, Codex or opencode, including work with no commit |
| agent memory | memory MCP such as claude-mem, if connected |
| PRs and reviews | via `gh`, if installed and signed in |
| tickets | issue-tracker MCP (Jira, Linear, Plane, GitHub Issues), if connected |
| notes | `sources.notes` file: the user's own lines for work no tool saw |
| conversation | what the user said in this session |
| previous report | the last saved report of this kind, for carry-over (see `sources.md`) |

### What counts

A report lists work that changed something or that someone else received. Before drafting, drop:

- **Checks and lookups:** reading an audit or a doc, checking status, logs, health or what is deployed, asking how something works, exploring code. A session marked `no edits` with no commit, PR, ticket change or message sent is a lookup.
- **Housekeeping:** chore, lint, formatting, merge, version-bump and CI-only commits; branch syncs and cherry-picks of work already listed; tickets only created or moved, including tickets filed for bugs an audit found (the bugs go in Next when they are planned); routine steps of a listed item, such as a backup before a migration or the deploy itself.
- **Agent chatter:** planning the agent did, questions asked of it, its own reviews of its output.

Keep a check only when it found a real problem that is now fixed, or ended in a decision someone acted on; then report the result in one line, not the check. When in doubt, leave it out: a short report the user can extend beats a long one they must prune.

**Redact before drafting.** Remove secrets and tokens, private keys, passwords, IP addresses, internal hostnames and absolute home paths, plus any pattern in `redact.patterns`. Never put raw transcript text in a report.

## 4. Draft

Template lookup, first found wins: `<templates_dir>/<kind>.md` · `~/.reportsmith/templates/<kind>.md` · `templates/<kind>.md` here. A kind with no template: use the `weekly.md` structure and say the user can add one. Templates are written in markdown; the format conversion happens last. Placeholders: `{{period}}` = the resolved range as shown in the header (`2026-11-18 (Wed)` or `2026-11-10 to 2026-11-16`), `{{date}}` = today, `{{week}}` = ISO week, `{{scope}}`, `{{version}}`, `{{title}}`, and any `prefs` key such as `{{name}}`. Prose instructions and `<!-- comments -->` in a template are for you; don't copy them into the output.

Rules:

- **Never invent.** Every line traces to a gathered source, and that includes risks, blockers, next steps and reasons: write them only when a source states them, never as your own inference. Something an agent was asked to do counts as done only if a commit, the agent's final answer, or the user confirms it; otherwise it goes under in progress or to confirm. Unsure: leave it out or ask.
- **Outcomes over activity.** "Fixed login timeout for mobile users", not "changed auth.ts".
- **One item per piece of work.** A session, its commits, its PR and its ticket are one item. Each item appears in one section only; a summary or highlights section names items in a few words and leaves the detail to the section that holds them.
- **One sentence per item,** about 25 words at most: what is now true, and why it matters if that is not obvious. `long` or `self` audience may add a second sentence. No trail of how it shipped.
- **References: ticket IDs only,** once per item, in parentheses at the end. Leave out `[project]` tags, commit hashes, branch names, PR numbers, file and class names, test counts and test-run figures, which environments it reached, deploy times and health checks unless the user asks for them.
- **Access and security changes** (accounts, sudo, roles, keys, firewall): say what changed in general terms, "tightened who can settle insurer payments". No usernames, host or server names, or commands.
- **Work outside tickets** (PR reviews, DB changes, incidents, support) goes in its own section when the template has one.
- **Audience.** `manager`: outcomes, risks, decisions needed; no code or file names. `team`: plus useful technical detail. `public`: user-facing wording, no internal names. `self`: everything.
- **Plan and Next** come from the plan sources in `sources.md` (started tickets, open PRs, unfinished work, notes, carry-over). Each line is a deliverable for the next working day, with its ticket ID: "Fix Khalti return forgery (HGNCTG-795)". Not chores (commit, push, rerun a command, clean up, tidy docs) and not a ticket range: from "HGNCTG-792..799" name the one or two to start with. Nothing found: drop the section.
- **Blockers** are one sentence: what is waiting, and on whom. No commands, steps or troubleshooting notes.
- Drop empty sections. Convert to the requested format last (see "Formats").

### Formats

- `text` (default): plain text that pastes anywhere. Title on the first line, then a blank line. Section names as their own line (`Done`, `Next`), no `#`. Items as `- ` bullets. No `**`, `_` or backticks. One blank line between sections.
- `markdown`: `#`/`##` headings, `- ` bullets.
- `slack`: see `destinations/slack.md`.
- `email`: a subject line, then the `text` body.

The header is the title line only (kind, period, scope if not the current repo, and the ticket filter if one applied). Sources used, sources missing and left-out items go in the preview message, not in the report.

### Writing style

People read these reports, and wording that sounds machine-written makes them trust the content less. Write the way a busy engineer writes a status update.

**The user's own style comes first.** If `style.sample` lists reports the user wrote, read them before drafting and match their structure, voice and wording. A sample does not bring back what "What counts" drops, the references the rules leave out, or items longer than the length rule allows. If `style.rules` points to a rules file, apply it on top of the rules below; where they disagree, the user's file wins. Precedence: never invent > what counts > `style.sample` > `style.rules` > the rules below.

**Voice** (`style.voice`, default `terse`): `terse` = "Fixed double charge on card payments." · `first-person` = "I fixed…" · `team` = "We fixed…". Past tense for done work, present tense for ongoing work.

**Plain words.** Don't use: successfully, robust, seamless, leverage, utilize, enhance, streamline, comprehensive, crucial, key (as an adjective), pivotal, significant, various, ensure, delve, showcase, meticulous, "in order to". Write "is" or "has", not "serves as", "represents" or "features".

**No inflation.** Call something critical or major only if an incident, ticket priority or the user did. Keep the specific detail (ticket ID, number, name) rather than a general claim.

**No templates.** No "not just X but Y", no lists padded to three, no opening or closing summary, no sentence starting with "Additionally", "Moreover" or "Furthermore". End a sentence at the fact, without a trailing ", ensuring…" or ", improving…". No stacked hedges. Use the same term for the same thing throughout.

**Results, not process.** "Removed the unused legacy payment endpoint", not "Reviewed the codebase and identified…". Leave out how the agent worked.

**Formatting.** No bold, no `Label:` prefixes on bullets. No emoji, no horizontal rules, no tables unless the content is tabular, sentence-case headings. No em dashes: use commas, colons, parentheses or full stops. No `A → B → C` chains in place of a sentence.

**No assistant residue.** No "I hope this helps", "Let me know if…" or "It's important to note", and no mention of AI unless the template asks for it.

**Final check.** Reread the draft against the gathered sources, and go through this list item by item:

- The header date and weekday are the `Period:` line from `sessions.py` (or `date`), copied as is.
- Every item is one sentence. Cut the second and third.
- No item appears in two sections. A decision that repeats a Done item goes.
- No `[tags]`, hashes, branches, environments, usernames, host names or commands.
- Next has deliverables only, no chores.
- Nothing is a lookup, a filed ticket or a routine step.

Then delete any line that loses nothing when removed, any claim you can't trace to a source, and any sentence that breaks the rules above.

## 5. Preview

Show the report. Under it, outside the report, one line with the sources used and one with what was left out ("Left out: 4 lookups, 2 chore commits"). Then ask what to do next, as options: change something, copy as is (done), save to a file, publish (name the configured destinations, e.g. "team-chat (#standup), wiki"). Apply edits and show it again until the user is happy.

## 6. Save

Only when the user asks, or when the kind has `reports.<kind>.output` set, or `output.save` is `true`. Otherwise the report stays in the conversation and nothing is written.

Write to `reports.<kind>.output` if set, otherwise `<output.dir>/<kind>-<from>[_<to>].<ext>`, where `<ext>` is `txt` for `text` and `email`, `md` otherwise (default `~/.reportsmith/out`). Create missing folders, and ask before overwriting. Output patterns may use `{{kind}}`, `{{from}}`, `{{to}}`, `{{yyyy}}`, `{{mm}}`, `{{dd}}`, `{{week}}` (ISO week), `{{Mon}}`, `{{to_Mon}}`, `{{to_dd}}`, and any `prefs` key such as `{{name}}`. Print the path.

## 7. Publish

Only if the kind has `reports.<kind>.publish` destinations or the user names one. Follow `publishing.md`. With "dry run", show the exact calls and make none.

## Unattended runs

When run non-interactively (cron, CI, a scheduled agent) with `publish.confirm: false`:
- skip the preview and the questions
- save only under the same conditions as step 6
- never ask; where you would ask, stop and say why
- publish, and print one line per destination with its link or error

If the scope, the range or a required MCP server is missing, exit with a clear message rather than guessing.
