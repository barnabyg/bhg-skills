---
name: lessons-learned
description: Review a session for reusable lessons or maintain previously recorded guidance. Propose targeted improvements and wait for explicit approval before changing anything.
---

# Lessons learned

Run only on explicit invocation. Both modes start read-only. Keep drafts in chat. Until the user approves specific proposals after seeing them, make no changes, including notes, memory updates, candidate logs, temporary files or external actions. Invocation and permission for the original task do not count as approval.

## Session review — `$lessons-learned`

Review the current conversation and relevant available evidence, including failed attempts, user corrections, surprising tool behaviour, missing guidance, effective techniques and repeated manual work. Use another session only if the user identifies it. Flag material gaps in the available history.

For each promising lesson, identify what happened, the likely cause, and what a future agent should do differently under which conditions. Separate observed facts from hypotheses. Check relevant guidance and existing safeguards for overlap or conflict. If a clear rule was ignored, look for a way to make it easier to follow instead of repeating it.

Keep only improvements likely to matter again. A single explicit preference or reproducible constraint can justify a scoped change. Avoid generalising from one workaround. Omit secrets, raw transcripts and incidental personal details.

## Maintenance — `$lessons-learned maintain`

Review existing candidates and related guidance in the requested scope, defaulting to the current project and applicable personal guidance. Check against current evidence. Propose merging duplicates, resolving conflicts, removing obsolete advice or promoting supported candidates. Include retiring a candidate in the proposal that promotes it. Age alone is insufficient grounds for removal. Run maintenance only when requested.

## Choose the smallest effective change

Prefer revising or deleting existing text. Choose one authoritative home where the lesson will affect the next decision.

- Put stable cross-project preferences in the user's global `AGENTS.md`.
- Put project constraints in the nearest relevant `AGENTS.md` or maintained project documentation.
- Improve an existing skill for reusable procedures. Suggest a new skill only for a distinct recurring workflow.
- Prefer a focused test, lint rule or automation when it can reliably prevent a repeated error.
- For a promising but uncertain observation, propose a dated candidate with scope, evidence and what would confirm or disprove it. Use an existing candidate log or propose `~/.codex/lessons-candidates.md`. Keep candidates separate from active instructions. Check this log for related entries during review and maintenance.

## Approval and follow-through

If nothing merits a change, briefly explain why and stop. Otherwise, present a short numbered list in priority order. For each item give the evidence, expected benefit, exact target path and proposed wording or concrete implementation and verification scope. Make deletions explicit. Group dependent edits together.

Ask which numbers to apply, allowing all, a subset or none. **Stop and wait.** Silence, ambiguous feedback or a request to revise a proposal gives no permission to apply it. Show revised proposals for approval.

After explicit approval, recheck the targets and apply only the approved items. If circumstances require a materially different change, pause that item for fresh approval. Follow applicable project guidance, verify the changes and report what changed, what was skipped and any verification gaps. Leave no record of declined or pending proposals outside the conversation. Commits and publication require separate authorization.
