# BHG Skills

Barnaby Golden's personal Codex skills. This repository holds the source files;
local installations link directly to them, so edits and Git updates take effect
without copying files again.

## Install

Requires Git and Bash on macOS or Linux.

```sh
git clone https://github.com/barnabyg/bhg-skills.git
cd bhg-skills
./scripts/install.sh
```

The installer links each skill into `~/.agents/skills`, Codex's documented personal
skill directory. It is safe to rerun and refuses to replace existing directories,
files, or links to other locations. If a conflict is reported, inspect that
existing installation and move it aside yourself before retrying.

To use another discovery directory:

```sh
./scripts/install.sh --target /absolute/path/to/skills
```

Codex detects skill changes automatically. Restart Codex if they do not appear.
See the [official skill documentation](https://learn.chatgpt.com/docs/build-skills)
for discovery locations and symlink support.

On Windows, run this in PowerShell from the checkout after cloning or pulling.
It links missing skills and leaves existing installations alone. Compare any
existing copies before replacing them. Keep only one installation per skill
across `~/.codex/skills` and `~/.agents/skills`.

```powershell
$target = New-Item -ItemType Directory -Force -Path "$HOME/.agents/skills"
foreach ($skill in Get-ChildItem ./skills -Directory) {
    $link = Join-Path $target.FullName $skill.Name
    if (!(Test-Path $link) -and !(Test-Path "$HOME/.codex/skills/$($skill.Name)")) {
        New-Item -ItemType Junction -Path $link -Target $skill.FullName
    }
}
```

## Available skills

| Skill | Purpose |
| --- | --- |
| [batch](skills/batch/SKILL.md) | Coordinate multiple tickets and integrate parallel work. |
| [implement-ticket](skills/implement-ticket/SKILL.md) | Implement a ticket or specification. |
| [lessons-learned](skills/lessons-learned/SKILL.md) | Review session lessons or maintain guidance, with approval before edits. |
| [minimax-i2va](skills/minimax-i2va/SKILL.md) | Write first-frame video prompts. |
| [minimax-ref2va](skills/minimax-ref2va/SKILL.md) | Write reference-based video prompts. |
| [minimax-t2va](skills/minimax-t2va/SKILL.md) | Write text-to-video prompts. |
| [push](skills/push/SKILL.md) | Push a branch, open or reuse a PR, merge after checks pass, and clean up. |
| [setup-project-hygiene](skills/setup-project-hygiene/SKILL.md) | Install and verify a project-specific hygiene cycle after five completed implementation tickets. |
| [project-hygiene](skills/project-hygiene/SKILL.md) | Audit documentation, tests, and agent onboarding, then file actionable GitHub backlog issues. |

The push skill expects the separate `pr` skill and your global `AGENTS.md` verification and cleanup guidance.

In a project chat, ask:

```text
Use $setup-project-hygiene to set up the hygiene cycle for this project.
```

For a manual audit:

```text
Use $project-hygiene to audit this project and add evidence-backed hygiene issues to GitHub.
```

Installing these skills makes the workflows available. It does not enable a
project's automatic audits; run the setup skill in each project for that.

See the [shared hygiene runner guide](skills/project-hygiene/runner/README.md) for both agents, project registration and recovery.

## Maintain

Edit the skill files in this checkout, then commit and push here. To update another
machine, run `git pull --ff-only` in its checkout. After adding a skill folder under
`skills/`, rerun the installer. Keep this checkout in place while its links are
installed; if you move it, remove its old links and run the installer again.

Keep both hygiene skills installed together: setup uses the audit skill's shared
cycle contract. Each new skill needs its own `skills/<name>/SKILL.md`.

To uninstall, remove only this repository's symlinks from the discovery directory.
The source files remain in this checkout.
