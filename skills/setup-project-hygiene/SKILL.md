---
name: setup-project-hygiene
description: Install, update, or repair a repository's recurring project hygiene cycle, including its ticket threshold, audit runner, hooks or completion trigger, and retry state. Use for project setup, not an individual audit or the resulting fixes.
---

# Set up project hygiene

Use the [shared runner](../project-hygiene/runner/README.md) and [cycle contract](../project-hygiene/references/cycle-contract.md). Keep all executable logic in bhg-skills.

1. Inspect origin, issue conventions, agent instructions, test commands, existing hooks and the Git common directory. Check both legacy configurations and live state. Preserve pending IDs, reports and confirmed publications. Stop before replacing an unknown checkpoint. Never seed over an existing cycle.
2. Install the two linked skills and user hooks once per machine. Remove only superseded hygiene entries after preserving unrelated hooks. Review Codex hook trust with the user.
3. Adapt the example to the actual GitHub repository, implementation labels, exclusions, issue labels and verified test commands. Track only `.hygiene/config.json` and a short project pointer. Start disabled.
4. From the primary checkout run install, preflight and status. Confirm GitHub write access, worker tool execution and the intended pending count. Enable the project only after success. Check dispatch with check --dry-run and confirm both agents resolve the same installation.
5. Report the baseline, pending work, enabled triggers, any remaining trust step and the status command. Setup alone does not request an immediate audit.
