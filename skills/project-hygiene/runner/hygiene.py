"""Single-machine hygiene cycle. Run with Python 3.12; no project install needed."""

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import tomllib
import uuid
from collections.abc import Callable, Generator, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

if os.name == "nt":
    import msvcrt
else:
    import fcntl

Json = dict[str, Any]
WORKER_ENV = "BHG_HYGIENE_WORKER"
MAX_REPORT_BYTES = 128_000
PAGE_SIZE = 100
HERE = Path(__file__).resolve().parent
CONFIG = Path(".hygiene/config.json")
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
BACKGROUND = NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0


def now() -> str:
    return datetime.now(UTC).isoformat()


def read_json(path: Path) -> Json:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"expected JSON object: {path}")
    return cast(Json, value)


def write_json(path: Path, value: Any) -> None:
    """Atomic replacement, including when two worktrees share the state file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as f:
        temporary = Path(f.name)
        json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def worker_settings() -> Json:
    path = Path.home() / ".config/bhg-hygiene/worker.json"
    return read_json(path) if path.exists() else {}


def executable(name: str) -> str:
    # Prefer native binaries on Windows: avoid executing .ps1 or interpolating
    # command arguments through cmd.exe. The desktop installs codex.exe on PATH.
    if name == "codex" and (binary := worker_settings().get("binary")):
        return str(Path(binary).resolve(strict=True))
    found = shutil.which(name + ".exe") if os.name == "nt" else shutil.which(name)
    if not found:
        raise RuntimeError(f"{name} executable is unavailable on PATH")
    return found


def command(args: Sequence[str], cwd: Path, *, timeout: int = 30) -> str:
    # S603: argument arrays only; callers constrain executables and repository paths.
    result = subprocess.run(  # noqa: S603
        args,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
        check=True,
        creationflags=NO_WINDOW,
    )
    return result.stdout.strip()


def git(root: Path, *args: str) -> str:
    return command([executable("git"), *args], root)


class Busy(OSError):
    """Another process holds the clone lock."""


@contextlib.contextmanager
def exclusive(directory: Path) -> Generator[None]:
    """Kernel lock held through publication; process death releases ownership.

    A contender fails promptly. No lease expiry can displace a live worker.
    The saved run survives a dead worker and is reclaimed only under this lock.
    """
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "lock").open("a+b") as handle:
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (BlockingIOError, PermissionError) as error:
            raise Busy("another hygiene check is active") from error
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


class GitHub:
    """Host-keyring access; all API operations stay in the configured repository."""

    def __init__(self, root: Path, repository: str):
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repository):
            raise ValueError("invalid repository identity")
        self.root = root
        self.repository = repository

    def api(self, suffix: str, *, payload: Json | None = None) -> Any:
        args = [executable("gh"), "api", "--hostname", "github.com"]
        args.append(f"repos/{self.repository}{suffix}")
        if payload is None:
            return json.loads(command(args, self.root))
        # JSON on stdin preserves multiline issue bodies and never exposes credentials.
        args += ["--method", "POST", "--input", "-"]
        result = subprocess.run(  # noqa: S603 - executable and repository are constrained above.
            args,
            cwd=self.root,
            input=json.dumps(payload),
            creationflags=NO_WINDOW,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            check=True,
        )
        return json.loads(result.stdout)

    def issues(self) -> list[Json]:
        """Fetch every page, including closed issues, before deciding eligibility."""
        result: list[Json] = []
        page = 1
        while True:
            batch = self.api(f"/issues?state=all&per_page=100&page={page}")
            if not isinstance(batch, list):
                raise TypeError("incomplete GitHub issue listing")
            items = cast(list[Json], batch)
            result.extend(item for item in items if "pull_request" not in item)
            if len(items) < PAGE_SIZE:
                return result
            page += 1

    def target(self) -> str:
        branch = self.api("")["default_branch"]
        return self.api(f"/commits/{branch}")["sha"]

    def create(self, title: str, body: str, labels: list[str]) -> Json:
        return self.api(
            "/issues", payload={"title": title, "body": body, "labels": labels}
        )


def eligible(issues: list[Json], rule: Json) -> set[str]:
    result: set[str] = set()
    for issue in issues:
        labels = {label["name"] for label in issue["labels"]}
        if (
            "pull_request" not in issue
            and issue["state"] == "closed"
            and issue.get("state_reason") == rule["closed_reason"]
            and (
                not rule["implementation_labels"]
                or labels.intersection(rule["implementation_labels"])
            )
            and not labels.intersection(rule["excluded_labels"])
            and not re.search(
                rule["excluded_title_pattern"], issue["title"], re.IGNORECASE
            )
            and "<!-- project-hygiene:" not in (issue.get("body") or "")
        ):
            result.add(issue["node_id"])
    return result


def rule_identity(config: Json) -> str:
    value = {key: config[key] for key in ("repository", "eligibility")}
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def finding_marker(repository: str, finding: Json) -> str:
    keys = [
        repository,
        *[finding[key].strip().lower() for key in ("category", "area", "problem")],
    ]
    fingerprint = hashlib.sha256("\n".join(keys).encode()).hexdigest()
    return f"<!-- project-hygiene:finding={fingerprint} -->"


def validate_result(result: Json, config: Json) -> None:
    if result.get("completed") is not True:
        raise ValueError("audit incomplete")
    report = result.get("report")
    if (
        not isinstance(report, str)
        or not report.strip()
        or len(report.encode()) > MAX_REPORT_BYTES
    ):
        raise ValueError("missing or oversized audit report")
    findings = result.get("findings")
    if (
        not isinstance(findings, list)
        or len(cast(list[Any], findings)) > config["limits"]["new_issue_cap"]
    ):
        raise ValueError("invalid findings or issue cap exceeded")
    for finding in cast(list[Json], findings):
        if finding["category"] not in ("documentation", "tests", "onboarding"):
            raise ValueError("invalid finding category")
        for key in ("area", "problem", "title", "body"):
            if not isinstance(finding[key], str) or not finding[key].strip():
                raise ValueError(f"missing finding {key}")
        if type(finding["existing_issue"]) is not int or finding["existing_issue"] < 0:
            raise ValueError("invalid existing issue number")


class Cycle:
    def __init__(self, root: Path, config: Json, directory: Path):
        self.root = root
        self.config = config
        self.directory = directory
        self.path = directory / "state.json"

    def load(self) -> Json:
        state = read_json(self.path)
        if state["version"] != 1 or state["rule_identity"] != rule_identity(
            self.config
        ):
            raise ValueError(
                "eligibility changed: explicit baseline migration required"
            )
        return state

    def install(self, issues: list[Json], target: str) -> Json:
        """Reruns preserve the existing baseline, checkpoint, run, and ledger."""
        if self.path.exists():
            return self.load()
        state: Json = {
            "version": 1,
            "rule_identity": rule_identity(self.config),
            "installation": {
                "at": now(),
                "commit": target,
                "eligible_ids": sorted(eligible(issues, self.config["eligibility"])),
            },
            "consumed_ids": [],
            "last_success": None,
            "run": None,
            "publications": {},
            "diagnostic": None,
        }
        write_json(self.path, state)
        return state

    def pending(self, state: Json, issues: list[Json]) -> list[str]:
        processed = set(state["installation"]["eligible_ids"]) | set(
            state["consumed_ids"]
        )
        return sorted(eligible(issues, self.config["eligibility"]) - processed)

    def claim(self, state: Json, ids: list[str], target: str) -> Json:
        # The caller holds the kernel lock for the ENTIRE claim/audit/publication.
        run: Json | None = state.get("run")
        if run is None:
            run = {
                "id": uuid.uuid4().hex,
                "ids": ids,
                "commit": target,
                "cutoff": now(),
            }
        run.update(
            owner=uuid.uuid4().hex, pid=os.getpid(), status="running", claimed_at=now()
        )
        state["run"] = run
        state["diagnostic"] = None
        write_json(self.path, state)
        return run

    def owned(self, run: Json) -> Json:
        state = self.load()
        active: Json = state.get("run") or {}
        if active.get("owner") != run["owner"]:
            raise RuntimeError("run ownership lost; publication stopped")
        return state

    def failure(self, run: Json, error: str) -> None:
        state = self.owned(run)
        state["run"]["status"] = "failed"
        state["diagnostic"] = {"at": now(), "error": error}
        write_json(self.path, state)

    def success(self, run: Json, report: Path) -> None:
        state = self.owned(run)
        if not report.is_file():
            raise ValueError("report is missing")
        state["consumed_ids"] = sorted(set(state["consumed_ids"]) | set(run["ids"]))
        state["last_success"] = {
            **run,
            "status": "succeeded",
            "report": str(report),
            "finished_at": now(),
        }
        state["run"] = None
        state["diagnostic"] = None
        write_json(self.path, state)

    def publish(self, run: Json, result: Json, github: GitHub) -> list[str]:
        """Reconcile every intended write with all live markers before retrying."""
        links: list[str] = []
        validate_result(result, self.config)
        findings = result["findings"]
        for finding in findings:
            state = self.owned(run)
            marker = finding_marker(self.config["repository"], finding)
            issues = (
                github.issues()
            )  # Includes earlier ambiguous POSTs and manual equivalents.
            matches = [issue for issue in issues if marker in (issue.get("body") or "")]
            existing = finding["existing_issue"]
            matches += [
                issue for issue in issues if existing and issue["number"] == existing
            ]
            if existing and not matches:
                raise ValueError(f"unverified existing issue #{existing}")
            old = state["publications"].get(marker)
            if matches:
                issue = next(
                    (item for item in matches if item["state"] == "open"), matches[0]
                )
                # Dismissed findings stay suppressed. Resolved findings need explicit
                # recurrence evidence and a new marker generation reviewed by the owner.
                # Conservatively reuse/suppress all matched findings; retain new evidence in report.
            elif old:
                raise ValueError(
                    "ledger issue missing from complete GitHub listing; reconcile first"
                )
            else:
                body = f"{finding['body']}\n\n{marker}\n<!-- project-hygiene:audit={run['id']} -->\n"
                issue = github.create(
                    finding["title"], body, self.config["issue_labels"]
                )
            self.owned(run)  # Fence before saving the confirmed write.
            state["publications"][marker] = {
                "node_id": issue["node_id"],
                "url": issue["html_url"],
                "number": issue["number"],
                "run": run["id"],
                "state": issue["state"],
            }
            write_json(self.path, state)
            links.append(issue["html_url"])
        return links

    def dispatch(
        self,
        github: GitHub,
        audit: Callable[[Json, Path, list[Json]], Json],
        *,
        manual: bool = False,
        dry_run: bool = False,
        preview: bool = False,
    ) -> str:
        if os.environ.get(WORKER_ENV):
            return "audit-worker: suppressed"
        if not manual and not self.config["enabled"]:
            return "disabled"
        # The same lock protects checks and the worker for all of this clone's worktrees.
        with exclusive(self.directory):
            state = self.load()
            issues = github.issues()  # Failure leaves all checkpoint data intact.
            ids = self.pending(state, issues)
            if not manual and not state["run"] and len(ids) < self.config["threshold"]:
                return f"pending: {len(ids)}/{self.config['threshold']}"
            if dry_run:
                return f"would dispatch: {len(ids)} pending; retry={bool(state['run'])}"
            run = self.claim(
                state, ids, state["run"]["commit"] if state["run"] else github.target()
            )
            report_dir = self.directory / "runs" / run["id"]
            report_dir.mkdir(parents=True, exist_ok=True)
            try:
                result_path = report_dir / "result.json"
                # Persist intended publications BEFORE the first POST; failed publication
                # retries the exact report and marker set, not a different model response.
                if result_path.exists():
                    result = read_json(result_path)
                else:
                    result = audit(run, report_dir, issues)
                    validate_result(result, self.config)
                    write_json(result_path, result)
                if preview:
                    validate_result(result, self.config)
                    saved = self.owned(run)
                    saved["run"]["status"] = "awaiting_publication"
                    saved["diagnostic"] = None
                    write_json(self.path, saved)
                    return f"Review staged for the next check: {result_path}"
                links = self.publish(run, result, github)
                report = result["report"] + "\n\nIssues:\n" + "\n".join(links) + "\n"
                if len(report.encode()) > MAX_REPORT_BYTES:
                    raise ValueError("report exceeds bounded size")
                path = report_dir / "report.md"
                path.write_text(report, encoding="utf-8")
                self.success(run, path)
                return f"audit succeeded: {path}"
            except Exception as error:
                self.failure(run, str(error))
                raise


def context(root: Path) -> Cycle:
    config = read_json(root / CONFIG)
    if (
        config["host"] != "github.com"
        or type(config["threshold"]) is not int
        or config["threshold"] < 1
    ):
        raise ValueError(
            "this installation supports github.com and a positive threshold"
        )
    if (
        config.get("version") != 1
        or type(config.get("enabled")) is not bool
        or not 1 <= config["limits"]["new_issue_cap"] <= 3
        or not 1 <= config["limits"]["seconds"] <= 7200
    ):
        raise ValueError("invalid hygiene version, enabled flag or audit limits")
    remote = git(root, "remote", "get-url", "origin")
    if remote.removesuffix(".git") not in (
        f"https://github.com/{config['repository']}",
        f"git@github.com:{config['repository']}",
    ):
        raise ValueError("origin does not match configured repository")
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    return Cycle(root, config, common / "project-hygiene")


def skill_files() -> dict[str, Path]:
    return {
        "SKILL.md": HERE.parent / "SKILL.md",
        "cycle-contract.md": HERE.parent / "references/cycle-contract.md",
    }


def stop_process(process: subprocess.Popen[str], root: Path) -> None:
    if os.name == "nt":
        command([executable("taskkill"), "/PID", str(process.pid), "/T", "/F"], root)
    else:
        os.killpg(process.pid, signal.SIGKILL)
    process.wait(timeout=30)


def agent(root: Path, bundle: Path, prompt: str, *, seconds: int, sandbox: str) -> Json:
    env = {
        **os.environ,
        WORKER_ENV: "1",
        "STORYBUILDER_HYGIENE_WORKER": "1",
        "HYGIENE_RUN": "1",
        "NDE_DASHBOARD": "0",
    }
    # A detached CLI has no parent desktop IPC session. Keep the configured
    # Windows sandbox and approval policy, but let the CLI provision its own worker.
    for key in (
        "CODEX_WINDOWS_REGISTERED_CORE",
        "CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY",
        "CODEX_APP_RUNTIME_CLI_PATH",
        "CODEX_APP_TOOLS_PIPE_PATH",
        "CODEX_THREAD_ID",
        "CODEX_SESSION_ID",
        "CODEX_INTERNAL_ORIGINATOR_OVERRIDE",
    ):
        env.pop(key, None)
    args = [
        executable("codex"),
        "exec",
        "--ephemeral",
        *(["--model", model] if (model := worker_settings().get("model")) else []),
        "--sandbox",
        sandbox,
        "--config",
        'approval_policy="never"',
        "--color",
        "never",
        "--json",
        "--cd",
        str(root),
        "--output-schema",
        str(bundle / "schema.json"),
        "--output-last-message",
        str(bundle / "response.json"),
        "-",
    ]
    response = bundle / "response.json"
    if response.exists():
        response.rename(bundle / f"previous-{uuid.uuid4().hex}.json")
    with (bundle / "agent.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(  # noqa: S603 - native executable and argument array.
            args,
            cwd=root,
            env=env,
            stdin=subprocess.PIPE,
            stdout=log,
            stderr=log,
            text=True,
            encoding="utf-8",
            start_new_session=os.name != "nt",
            creationflags=BACKGROUND,
        )
        try:
            process.communicate(prompt, timeout=seconds)
        except subprocess.TimeoutExpired:
            stop_process(process, root)
            raise RuntimeError(
                f"audit exceeded {seconds}s; see {bundle / 'agent.log'}"
            ) from None
    if process.returncode:
        raise RuntimeError(
            f"Codex exited {process.returncode}; see {bundle / 'agent.log'}"
        )
    return read_json(response)


def prepare_bundle(
    cycle: Cycle,
    directory: Path,
    *,
    python: Path | None = None,
    uv: Path | None = None,
) -> None:
    sources = skill_files()
    for name, source in sources.items():
        shutil.copyfile(source, directory / name)
    for name in ("prompt.md", "schema.json"):
        shutil.copyfile(HERE / name, directory / name)
    write_json(directory / "config.json", cycle.config)
    settings = cycle.directory / "tools.json"
    tools = (
        read_json(settings)
        if settings.exists()
        else {
            "python": executable("python"),
            "uv": executable("uv"),
        }
    )
    if python is not None:
        tools["python"] = str(python.resolve(strict=True))
    if uv is not None:
        tools["uv"] = str(uv.resolve(strict=True))
    write_json(directory / "tools.json", tools)
    write_json(
        directory / "skill-version.json",
        {
            name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
            for name in sources
        },
    )


@contextlib.contextmanager
def staged_uv(checkout: Path, directory: Path) -> Generator[None]:
    """Grant executable access through the worker workspace, without changing host ACLs."""
    settings = directory / "tools.json"
    tools = read_json(settings)
    source = Path(tools["uv"])
    target_dir = checkout / ".bhg" / "hygiene-tools"
    target_dir.mkdir(parents=True)
    target = target_dir / source.name
    shutil.copyfile(source, target)
    with source.open("rb") as handle:
        original = hashlib.file_digest(handle, "sha256").hexdigest()
    write_json(settings, {**tools, "uv": str(target)})
    try:
        yield
    finally:
        # Remove only the exact staged executable if it has not changed. Preserve
        # agent outputs or a changed binary for diagnosis rather than force-cleaning.
        if target.is_file():
            with target.open("rb") as handle:
                unchanged = (
                    hashlib.file_digest(handle, "sha256").hexdigest() == original
                )
            if unchanged:
                target.unlink()
                if not any(target_dir.iterdir()):
                    target_dir.rmdir()
                    if not any(target_dir.parent.iterdir()):
                        target_dir.parent.rmdir()


def check_evidence(github: GitHub, commit: str) -> Json:
    """Optional exact-commit evidence. Missing checks never imply a passing suite."""
    try:
        response = github.api(f"/commits/{commit}/check-runs?per_page=100")
        runs = response["check_runs"]
        return {
            "commit": commit,
            "truncated": response["total_count"] > len(runs),
            "checks": [
                {
                    key: item.get(key)
                    for key in (
                        "name",
                        "status",
                        "conclusion",
                        "started_at",
                        "completed_at",
                        "html_url",
                    )
                }
                for item in runs
                if item["head_sha"] == commit
            ],
        }
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as error:
        return {"commit": commit, "unavailable": str(error)}


def isolated_audit(
    cycle: Cycle, run: Json, directory: Path, issues: list[Json]
) -> Json:
    # A checkout inside .git inherits protected-directory restrictions in the
    # Windows sandbox. Put isolated worktrees alongside the primary checkout.
    checkout = (
        cycle.root.parent / ".bhg-hygiene-worktrees" / cycle.root.name / run["id"]
    )
    prepare_bundle(cycle, directory)
    write_json(
        directory / "snapshot.json",
        {**run, "last_success": cycle.load()["last_success"]},
    )
    write_json(directory / "issues.json", issues)
    write_json(
        directory / "checks.json",
        check_evidence(GitHub(cycle.root, cycle.config["repository"]), run["commit"]),
    )
    recovered = cycle.directory / "recovered.md"
    if recovered.is_file() and (cycle.load().get("last_success") or {}).get("legacy"):
        shutil.copyfile(recovered, directory / "recovered.md")
    # Fetch the explicit default-branch snapshot; never change the active checkout.
    git(cycle.root, "fetch", "--no-tags", "origin", run["commit"])
    if checkout.exists():
        # An interrupted audit's checkout may contain useful diagnostics. Retain it
        # and use a new checkout, rather than resetting or deleting unknown files.
        checkout = checkout.with_name(checkout.name + "-" + uuid.uuid4().hex[:8])
    branch = "codex/hygiene-" + checkout.name
    git(cycle.root, "worktree", "add", "-b", branch, str(checkout), run["commit"])
    try:
        prompt = (directory / "prompt.md").read_text(encoding="utf-8")
        prompt += f"\nAudit inputs and bundled skills are in {directory}.\n"
        with staged_uv(checkout, directory):
            return agent(
                checkout,
                directory,
                prompt,
                seconds=cycle.config["limits"]["seconds"],
                sandbox="workspace-write",
            )
    finally:
        # Remove a clean checkout only. Preserve modifications, untracked AND ignored
        # outputs with the report; never force-delete the worker's unresolved evidence.
        dirty = git(checkout, "status", "--porcelain", "--ignored")
        if dirty:
            (directory / "retained-checkout.txt").write_text(
                f"Retained {checkout}\n{dirty}\n", encoding="utf-8"
            )
        else:
            git(cycle.root, "worktree", "remove", str(checkout))
            try:
                git(cycle.root, "branch", "-d", branch)
            except subprocess.CalledProcessError:
                (directory / "retained-branch.txt").write_text(
                    f"Retained {branch}: normal safe branch deletion refused; "
                    "verify integration before deleting.\n",
                    encoding="utf-8",
                )


def status(cycle: Cycle, github: GitHub) -> Json:
    # Intentionally read-only, including before initial installation.
    state = cycle.load() if cycle.path.exists() else None
    return {
        "enabled": cycle.config["enabled"],
        "state": str(cycle.path),
        "installation": state["installation"] if state else None,
        "last_success": state["last_success"] if state else None,
        "run": state["run"] if state else None,
        "pending_ids": cycle.pending(state, github.issues()) if state else None,
        "diagnostic": state["diagnostic"] if state else None,
    }


def preflight(
    cycle: Cycle,
    github: GitHub,
    *,
    python: Path | None = None,
    uv: Path | None = None,
) -> Json:
    """Real isolated agent/tool/authentication probe; never creates an issue."""
    write_json(cycle.directory / "preflight.json", {"completed": False, "at": now()})
    repo = github.api("")
    if not repo["permissions"].get("push"):
        raise RuntimeError("host GitHub credential lacks repository write permission")
    github.issues()
    directory = cycle.directory / "preflight" / uuid.uuid4().hex
    directory.mkdir(parents=True)
    prepare_bundle(cycle, directory, python=python, uv=uv)
    commit = github.target()
    git(cycle.root, "fetch", "--no-tags", "origin", commit)
    checkout = (
        cycle.root.parent
        / ".bhg-hygiene-worktrees"
        / cycle.root.name
        / ("preflight-" + directory.name)
    )
    git(cycle.root, "worktree", "add", "--detach", str(checkout), commit)
    try:
        tools = read_json(directory / "tools.json")
        python_version = command([tools["python"], "--version"], cycle.root)
        uv_version = command([tools["uv"], "--version"], cycle.root)
        manifest = cycle.root / "pyproject.toml"
        project = (
            tomllib.loads(manifest.read_text(encoding="utf-8"))
            if manifest.exists()
            else {}
        )
        required = (
            project.get("tool", {})
            .get("uv", {})
            .get("required-version", "")
            .removeprefix("==")
        )
        if required and uv_version.split()[1] != required:
            raise RuntimeError(
                f"uv must match project pin {required}; pass preflight --uv <path>"
            )
        with staged_uv(checkout, directory):
            result = preflight_agent(directory, checkout)
        # Verify actual successful tool output, not the model's formatting of its summary.
        output = successful_tool_output(directory / "agent.log")
        confirmed = all(
            value in output for value in (commit, python_version, uv_version)
        )
        if not result["completed"] or result["findings"] or not confirmed:
            raise RuntimeError("runner preflight response did not confirm the snapshot")
        result.update(at=now(), commit=commit, github_write_permission=True)
        write_json(cycle.directory / "tools.json", tools)
        write_json(cycle.directory / "preflight.json", result)
        return result
    finally:
        git(cycle.root, "worktree", "remove", str(checkout))


def successful_tool_output(log: Path) -> str:
    outputs: list[str] = []
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            event: Json = json.loads(line)
        except json.JSONDecodeError:
            continue  # CLI startup diagnostics are interleaved with JSON events.
        item = event.get("item", {})
        if (
            event.get("type") == "item.completed"
            and item.get("type") == "command_execution"
            and item.get("exit_code") == 0
        ):
            outputs.append(item.get("aggregated_output", ""))
    return "\n".join(outputs)


def preflight_agent(directory: Path, checkout: Path) -> Json:
    return agent(
        checkout,
        directory,
        f"This is ONLY an installation preflight, not an audit. Read README.md, "
        f"{directory / 'SKILL.md'} and {directory / 'cycle-contract.md'}. "
        f"Run git rev-parse HEAD, and run --version on the exact Python and uv paths "
        f"in {directory / 'tools.json'} (use PowerShell's & with quoted executable paths). "
        "Return completed=true only if ALL commands succeed, "
        "findings=[] and report containing the observed commit, Python version, "
        "uv version and the three audit areas named in the skill. "
        "Make no file or remote writes.",
        seconds=360,
        sandbox="workspace-write",
    )


def registration(common: Path) -> Path:
    key = hashlib.sha256(os.path.normcase(str(common.resolve())).encode()).hexdigest()
    return Path.home() / ".config/bhg-hygiene/projects" / (key + ".json")


def register(cycle: Cycle) -> None:
    write_json(
        registration(cycle.directory.parent),
        {"root": str(cycle.root), "repository": cycle.config["repository"]},
    )


def registered_root(root: Path) -> Path | None:
    # Never opt in a downloaded repository on the strength of its own files.
    common = Path(
        git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    ).resolve()
    record = registration(common)
    if not record.is_file():
        return None
    entry = read_json(record)
    main = Path(entry["root"])
    if not (main / CONFIG).is_file():
        return None
    cycle = context(main)
    if (
        cycle.directory.parent.resolve() != common
        or cycle.config["repository"] != entry["repository"]
    ):
        raise ValueError("installation moved or repository changed; repeat setup")
    return main


def spawn_check(cycle: Cycle) -> None:
    if os.environ.get(WORKER_ENV) or not cycle.config["enabled"]:
        return
    cycle.directory.mkdir(parents=True, exist_ok=True)
    probe = cycle.directory / "preflight.json"
    if (
        not cycle.path.exists()
        or not probe.exists()
        or not read_json(probe).get("completed")
    ):
        return
    with exclusive(cycle.directory):
        pass  # Skip an active audit before spawning. Dispatch takes the authoritative lock.
    with (cycle.directory / "dispatch.log").open("a", encoding="utf-8") as log:
        subprocess.Popen(  # noqa: S603 - fixed helper path; independent lifecycle, captured output.
            [
                str(Path(sys.executable).with_name("python.exe"))
                if os.name == "nt"
                else sys.executable,
                "-I",
                "-B",
                str(Path(__file__).resolve()),
                "check",
                "--root",
                str(cycle.root),
            ],
            cwd=cycle.root,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=os.name != "nt",
            creationflags=BACKGROUND,
        )


def overview(parent: Path) -> int:
    failed = False
    for path in sorted(parent.glob("*/.hygiene/config.json")):
        try:
            cycle = context(path.parents[1].resolve())
            github = GitHub(cycle.root, cycle.config["repository"])
            data = status(cycle, github)
            probe = cycle.directory / "preflight.json"
            last = data["last_success"] or {}
            print(
                json.dumps(
                    dict(
                        project=cycle.root.name,
                        enabled=data["enabled"],
                        registered=registered_root(cycle.root) == cycle.root,
                        pending=len(data["pending_ids"])
                        if data["pending_ids"] is not None
                        else None,
                        last=last.get("finished_at"),
                        run=(data["run"] or {}).get("status"),
                        diagnostic=data["diagnostic"],
                        last_preflight=read_json(probe).get("completed")
                        if probe.exists()
                        else None,
                        runner=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[
                            :12
                        ],
                        codex=command(
                            [executable("codex"), "login", "status"], cycle.root
                        )
                        or "signed in",
                        github_write=github.api("")["permissions"]["push"],
                    )
                )
            )
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            RuntimeError,
            subprocess.SubprocessError,
        ) as exc:
            failed = True
            print(f"{path}: {exc}", file=sys.stderr)
    return int(failed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=(
            "status",
            "install",
            "preflight",
            "overview",
            "hook",
            "check",
            "audit",
            "preview",
        ),
    )
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--python", type=Path, help="preflight: native Python usable in runner sandbox"
    )
    parser.add_argument(
        "--uv", type=Path, help="preflight: repository-pinned uv executable"
    )
    args = parser.parse_args()
    try:
        if os.environ.get(WORKER_ENV) and args.action in ("hook", "check", "audit"):
            return 0
        if args.action == "overview":
            return overview(args.root)
        if args.action == "hook":
            if any(
                os.environ.get(k)
                for k in ("HYGIENE_RUN", "STORYBUILDER_HYGIENE_WORKER")
            ):
                return 0
            try:
                installed = registered_root(args.root)
            except subprocess.CalledProcessError:
                return 0
            if installed is None:
                return 0
            args.root = installed
        cycle = context(args.root.resolve())
        github = GitHub(cycle.root, cycle.config["repository"])
        if args.action == "hook":
            spawn_check(cycle)
        elif args.action == "status":
            print(json.dumps(status(cycle, github), indent=2))
        elif args.action == "install":
            with exclusive(cycle.directory):
                state = cycle.install(github.issues(), github.target())
                register(cycle)
            print(json.dumps(state["installation"], indent=2))
        elif args.action == "preflight":
            with exclusive(cycle.directory):
                print(
                    json.dumps(
                        preflight(cycle, github, python=args.python, uv=args.uv),
                        indent=2,
                    )
                )
        else:
            print(
                cycle.dispatch(
                    github,
                    lambda run, directory, issues: isolated_audit(
                        cycle, run, directory, issues
                    ),
                    manual=args.action == "audit",
                    preview=args.action == "preview",
                    dry_run=args.dry_run,
                )
            )
        return 0
    except Busy:
        if args.action != "hook":
            print("another hygiene check is active")
        return 0
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as error:
        # Background failure never blocks ordinary work. Both hooks and operators
        # get an actionable message; only explicit operator commands fail.
        print(
            f"project-hygiene: {error}; checkpoint retained; retry with check",
            file=sys.stderr,
        )
        return 0 if args.action == "hook" else 1


if __name__ == "__main__":
    raise SystemExit(main())
