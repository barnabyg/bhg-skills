"""Merge the two user startup hooks. Never write hook trust or credentials."""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

LABEL = "Check shared project hygiene"
LEGACY = 'bash "$HOME/.claude/scripts/hygiene-trigger.sh" 2>/dev/null || true'


def merge(data, command, claude):
    groups = data.setdefault("hooks", {}).setdefault("SessionStart", [])
    for group in list(groups):
        entries = group.get("hooks", [])
        kept = [
            h
            for h in entries
            if h.get("statusMessage") != LABEL
            and not (claude and h.get("command") == LEGACY)
        ]
        if len(kept) != len(entries):
            if kept:
                group["hooks"] = kept
            else:
                groups.remove(group)
    hook = {
        "type": "command",
        "command": command,
        "timeout": 15,
        "statusMessage": LABEL,
    }
    if claude:
        hook["shell"] = "bash"
    groups.append({"matcher": "^(startup|resume)$", "hooks": [hook]})
    return data


def install(home):
    runner = Path(__file__).resolve().with_name("hygiene.py")
    python = Path(sys.executable)
    if os.name == "nt":
        python = python.with_name("pythonw.exe")
    if not python.is_file():
        raise FileNotFoundError(python)
    import shlex

    command = shlex.join([python.as_posix(), "-I", "-B", runner.as_posix(), "hook"])
    for path, claude in [
        (Path(os.environ.get("CODEX_HOME") or home / ".codex") / "hooks.json", False),
        (home / ".claude/settings.json", True),
    ]:
        old = path.read_text(encoding="utf-8-sig") if path.exists() else "{}"
        data = json.loads(old)
        updated = merge(json.loads(old), command, claude)
        if data == updated:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        backup = path.with_name(path.name + ".before-shared-hygiene")
        if path.exists() and not backup.exists():
            shutil.copy2(path, backup)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf8", dir=path.parent, delete=False
        ) as f:
            json.dump(updated, f, indent=2)
            f.write("\n")
        Path(f.name).replace(path)
        print(path)


if __name__ == "__main__":
    install(Path.home())
