---
name: batch
description: Coordinate several coding tickets in one session when asked to work through them together. Plan parallel agent assignments, group tickets into reviewable PRs, and verify their interactions.
---

# Batch

## Plan the work

Start with the tickets the user selected. When choosing from a backlog, three to five is a useful starting size. For each ticket, identify its acceptance criteria, dependencies, and intended PR. Group tickets when a reviewer can assess the combined change and the tickets can ship together. Split a PR when urgency, review scope, or independent rollback warrants it.

## Dispatch and integrate

Use subagents for independent work under the global [parallel agent and worktree rules](https://github.com/barnabyg/codex-config/blob/main/AGENTS.md#parallel-agents-and-git-worktrees). Give each writer its ticket, acceptance criteria, base commit, and ownership of the files or interfaces it will change. Sequence competing edits. If several tickets need a shared interface, integrate its defining commit first and give dependent workers that commit as their base.

Have each worker return the ticket ID, local commit SHA, focused check results, and assumptions that another ticket relies on. Integrate ready commits in dependency order. If a ticket stalls, check whether the ready subset meets its acceptance criteria and can ship independently before splitting it out.

## Verify and publish

Before implementation, consult the [verification policy](https://github.com/barnabyg/codex-config/blob/main/agent-guidance/verification.md). On the combined branch, identify the union of affected tests and exercise interactions the workers could only test in isolation. Use the global [commits and publishing rules](https://github.com/barnabyg/codex-config/blob/main/AGENTS.md#commits-and-publishing) to determine which checks run locally and which run in CI.

When publishing is in scope, push the assembled branch and open one PR per planned group. Map its tickets to their commits and describe the combined behaviour reviewers should check. The coordinator follows CI on the pushed revision, assigns any fix, integrates it, and rechecks the affected behaviour. After an authorised merge, apply the global [post-merge cleanup rules](https://github.com/barnabyg/codex-config/blob/main/AGENTS.md#post-merge-cleanup) to the integration and worker worktrees for that PR.
