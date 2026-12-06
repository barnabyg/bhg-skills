# Shared project hygiene

Codex and Claude Code start the same Python supervisor on startup and resume. The supervisor reads GitHub through the host gh keyring. A sandboxed Codex CLI inspects a separate checkout and proposes findings. Only the supervisor publishes, after validating the response. A failed run retains its snapshot. The next check retries it before counting newer work.

## Windows installation

Use PowerShell 7, Python 3.12+, Git, gh, uv and a signed-in native Codex CLI. Run from the bhg-skills checkout with a stable Python installation on PATH.

```powershell
pwsh -File ./skills/project-hygiene/runner/install.ps1
```

Review **Check shared project hygiene** in Codex `/hooks` and restart Claude Code. Reinstall after moving the skills checkout. The installer preserves unrelated hooks. Remove any old project-specific hygiene hooks during migration.

If the desktop executable cannot start unattended sandbox commands, set `binary` to the absolute native standalone CLI path and optionally `model` to an available model in `~/.config/bhg-hygiene/worker.json`. Keep credentials in the normal keyrings. The detached worker drops parent desktop session routing and retains workspace-write sandboxing with approvals disabled.

## Per project

Copy [example.json](example.json) to `.hygiene/config.json`. Set repository, labels and test commands. An empty implementation label list accepts all otherwise eligible completions. Use an existing publication label. The default threshold is five and the maximum is three findings. Run from the primary project checkout.

```powershell
$runner = "$HOME/.agents/skills/project-hygiene/runner/hygiene.py"
python -I -B $runner install
python -I -B $runner preflight
python -I -B $runner status
python -I -B $runner check --dry-run
```

Install registers this clone locally and seeds only a fresh baseline. Preflight checks real permissions and sandbox commands without publishing. Supply --python and --uv when the worker needs specific executables. Set enabled to true after success. Commit the configuration. Repeat registration and preflight for a new clone. Use one clone per machine for automatic publication. Separate clones have independent locks.

Both hooks resolve the registered primary checkout through the Git common directory, even in linked worktrees. An unregistered repository cannot opt itself in. Set enabled to false to pause automatic checks. An existing worker can finish. Manual audit bypasses the threshold and enabled flag.

## Operation and recovery

Run overview --root with a parent folder to inspect its immediate configured projects. Status reads live GitHub data. Check dispatches due work, audit forces a snapshot, and preview stages a due report without writing issues. The next check can publish a staged report. Use check --dry-run for inspection without staging.

State, dispatch.log, preflight evidence and runs live under project-hygiene in the Git common directory. Each run stores its snapshot, agent.log, result and report. Inspect retained-checkout.txt before removing diagnostic outputs. A local recovered.md supplies historical evidence for revalidation. The runner includes it only while the last verified review is marked legacy. Never reset state to clear an error. Resolve the cause and retry check. Review eligibility changes against historical IDs before migrating.

For a legacy Node installation map numeric database IDs to GitHub node IDs and retain the original ledger. For a Claude installation use the opening time of the last independently verified successful review as the cutoff. Exclude control issues and recover unpublished findings. Preserve earlier reports. Existing Python state with the same eligibility fingerprint is reusable directly.

## Verification

Install requirements-dev.txt into a Python 3.12 development environment and run `pwsh -File ./verify.ps1` here. This checks formatting, lint, static types and boundary tests. The runner uses the standard library and runs from source with no package build. Live credentials and hook trust require a local preflight. To smoke-test, open each agent in a below-threshold checkout and confirm dispatch.log records the same pending count without new issues.

Each attempt collects up to 100 GitHub checks for the exact commit. Missing access is reported as unavailable. To supply additional evidence after a blocked attempt, put measured commands, results and limitations in measurements.txt in that run directory. The worker distinguishes these from tests it executed itself.
