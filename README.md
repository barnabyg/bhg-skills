# BHG Skills

Barnaby Golden's personal agent skills. This repository holds the source files;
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
| [minimax-i2va](skills/minimax-i2va/SKILL.md) | Write first-frame video prompts. |
| [minimax-ref2va](skills/minimax-ref2va/SKILL.md) | Write reference-based video prompts. |
| [minimax-t2va](skills/minimax-t2va/SKILL.md) | Write text-to-video prompts. |
| [push](skills/push/SKILL.md) | Push a branch, open or reuse a PR, merge after checks pass, and clean up. |
| [hygiene](skills/hygiene/SKILL.md) | Manually review documentation, tests and code discoverability in Codex or Claude Code. |

The push skill expects the separate `pr` skill and your global `AGENTS.md` verification and cleanup guidance.

## Manual hygiene check

In a project chat, run `$hygiene` in Codex or `/hygiene` in Claude Code.
Both review the current checkout and report up to three findings in chat by
default. No per-project setup is needed. You can narrow the review or explicitly
request GitHub issues, for example `/hygiene focus on the import tests` or
`$hygiene review this project and file confirmed findings on GitHub`.

For Claude Code, install the shared skill in `~/.agents/skills` as above, then
link the [manual Claude command](claude/hygiene/SKILL.md) from this checkout.
It passes your request to the same instructions and disables automatic invocation.
On Windows, run the following in PowerShell 7.

```powershell
New-Item -ItemType Directory -Force "$HOME/.claude/skills" | Out-Null
New-Item -ItemType Junction -Path "$HOME/.claude/skills/hygiene" -Target (Resolve-Path ./claude/hygiene).Path
```

On macOS or Linux, create `~/.claude/skills` if needed and symlink
`~/.claude/skills/hygiene` to this checkout's `claude/hygiene` directory.

### Upgrading from automatic audits

Back up settings and remove only the SessionStart entries that call
`project-hygiene/runner/hygiene.py hook` in `~/.codex/hooks.json` and
`~/.claude/settings.json`. Remove the old `project-hygiene` and
`setup-project-hygiene` links from both agents. Move any old Claude compatibility
aliases named `hygiene` and `hygiene-setup` aside before linking the new command.
Keep historical reports and checkpoints. The manual review ignores old cycle
configuration. Restart both agents to refresh their hooks and skills.

## Maintain

Edit the skill files in this checkout, then commit and push here. To update another
machine, run `git pull --ff-only` in its checkout. After adding a skill folder under
`skills/`, rerun the installer. Keep this checkout in place while its links are
installed; if you move it, remove its old links and run the installer again.

Each new skill needs its own `skills/<name>/SKILL.md`.

To uninstall, remove only this repository's symlinks from the discovery directory.
The source files remain in this checkout.
