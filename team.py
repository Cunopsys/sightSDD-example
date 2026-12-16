"""Replay two agents contributing tests to one feature. All repositories are disposable."""

import importlib.util
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = "feat-favorites"
DOCS = Path("SDD/specs") / SPEC
RESOURCE = "cmp:favorites"
IMAGE = "postgres:18-alpine"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


@contextmanager
def database():
    """Publish a random loopback port and remove only the container created by this run."""
    password = secrets.token_hex(24)
    host = (
        not os.getenv("DOCKER_CONTEXT") and os.getenv("DOCKER_HOST")
    ) or subprocess.check_output(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], text=True
    ).strip()
    require(host.startswith(("unix://", "npipe://")), "Use a local Docker engine")
    container = subprocess.check_output(
        [
            "docker",
            "run",
            "--rm",
            "-d",
            "--pull=never",
            "-p",
            "127.0.0.1::5432",
            "-e",
            "POSTGRES_PASSWORD",
            IMAGE,
        ],
        env=dict(os.environ, POSTGRES_PASSWORD=password),
        text=True,
    ).strip()
    require(re.fullmatch("[0-9a-f]{64}", container), "No container ID")
    try:
        addr = subprocess.check_output(["docker", "port", container, "5432/tcp"], text=True).strip()
        require(re.fullmatch(r"127\.0\.0\.1:\d+", addr), "Expected a private loopback port")
        yield f"postgresql://postgres:{password}@{addr}/postgres"
    finally:
        subprocess.run(["docker", "rm", "-f", container], check=True, stdout=subprocess.DEVNULL)


def run(repo, *cmd, expected=0, stderr=False):
    result = subprocess.run(
        cmd,
        cwd=repo,
        check=False,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if result.returncode != expected:
        # Never echo credentials or raw CLI output from the temporary environment.
        label = "unittest" if cmd[0] == sys.executable else " ".join(cmd[:2])
        raise RuntimeError(
            f"{repo.name}: {label} returned {result.returncode}, expected {expected}"
        )
    return (result.stderr if stderr else result.stdout).strip()


def tests(repo, total):
    report = run(repo, sys.executable, "-m", "unittest", "discover", "-s", "tests", stderr=True)
    require(
        re.search(rf"^Ran {total} tests? in ", report, re.MULTILINE) and report.endswith("\nOK"),
        "Check test count and skips",
    )


def git(repo, *args):
    return run(repo, "git", *args)


def cli(repo, *args, **kwargs):
    return run(repo, "sdd", *args, **kwargs)


def coord(repo, *args, expected=0):
    return json.loads(cli(repo, "coord", *args, expected=expected))


def configure(repo, name):
    for key, value in {
        "user.name": name,
        "user.email": name + "@example.invalid",
        "core.hooksPath": "githooks",
        "merge.ours.driver": "true",
    }.items():
        git(repo, "config", key, value)
    agent = repo / ".sdd/agent"
    agent.parent.mkdir(exist_ok=True)
    agent.write_text(name + "\n", encoding="ascii")


def commit(repo, message, lease=None, spec=SPEC):
    git(repo, "add", "-A")
    trailers = f"spec: {spec}" + (f"\nLease: {lease}" if lease else "")
    git(repo, "commit", "-qm", message, "-m", trailers)


def prepare(root):
    main = root / "shop"
    cli(root, "init", "shop", "--owner", "designer", "--no-vendor", "--lang", "en")
    git(main, "init", "-q", "-b", "main")
    configure(main, "designer")
    git(main, "add", "--chmod=+x", "githooks/*")
    coord(main, "init", "--wait", "60")
    shutil.copy(HERE / "favorites.py", main)
    registry = main / "SDD/specs/resources.md"
    registry.write_text(
        registry.read_text("utf-8")
        .replace("{{COMPONENT_SLUG}}", "favorites")
        .replace("{{COMPONENT}}", "Favorites")
        .replace("{{RESPONSIBILITY}}", "Saved products")
        .replace("{{OWNER}}", "designer"),
        encoding="utf-8",
    )
    # Bootstrap the spec before there is a remote. Agent clones use shop/main as their origin.
    cli(main, "new", "feat", "favorites", "--owner", "designer", "--no-coord")
    docs = main / DOCS
    req = docs / "requirements.md"
    header = req.read_text("utf-8").split("---", 2)[1].replace("status: draft", "status: in-review")
    req.write_text(
        "---" + header + "---\n\n" + (HERE / "spec/requirements.md").read_text("utf-8"),
        encoding="utf-8",
    )
    for filename in ("plan.md", "tasks.md"):
        shutil.copy(HERE / "spec" / filename, docs)
    commit(main, "Set up the store and propose two checks", spec="none")
    configure(main, "maintainer")
    cli(main, "approve", "registry", "--by", "maintainer")
    for gate in ("gate2", "gate3"):
        cli(main, "approve", SPEC, gate, "--by", "maintainer")
        commit(main, "Approve " + gate)
    cli(main, "validate")
    return main


def clone(main, name):
    repo = main.parent / name
    git(main.parent, "clone", "-q", "--no-local", str(main), str(repo))
    configure(repo, name)
    return repo


def claim(repo, task):
    result = coord(repo, "claim", f"task:{SPEC}#{task}")
    require(
        result["ok"] is True
        and result["lease_id"]
        and result["target"] == f"task:{SPEC}#{task}"
        and result["footprint_source"] == "derived",
        "Lease was not issued",
    )
    print(repo.name, task, "claim OK")
    return result["lease_id"]


def contribute(repo, main, task, test, lease):
    branch = f"spec/{SPEC}/{task}"
    git(repo, "switch", "-qc", branch)
    (repo / "tests").mkdir(exist_ok=True)
    shutil.copy(HERE / "tests" / test, repo / "tests")
    tests(repo, 1 if task == "T-01" else 2)
    commit(repo, "Add " + test, lease)
    released = coord(repo, "release", lease, "--outcome", "done")
    require(released["ok"] is True and released["outcome"] == "done", "Lease release failed")
    git(main, "fetch", "-q", str(repo), f"{branch}:{branch}")
    merged = json.loads(cli(main, "integrate", branch))
    tasks = (main / DOCS / "tasks.md").read_text("utf-8")
    target = f"task:{SPEC}#{task}"
    require(
        merged["ok"] is True
        and merged["marked"] == [target]
        and merged["leases"] == [lease]
        and not merged["skipped"]
        and f"- [x] {task} " in tasks,
        "Integration did not mark " + task,
    )
    print(repo.name, task, "release(done) + integrate OK")


def accept(main):
    gate = ("approve", SPEC, "gate4", "--by", "maintainer")
    refused = cli(main, *gate, expected=1)
    require(
        "[ERROR]" in refused and "unit" in refused and not git(main, "status", "--porcelain"),
        "Unexpected early approval result",
    )
    print("maintainer: Gate 4 blocked (missing unit evidence)")
    review = clone(main, "reviewer")
    for author, test in (("alice", "test_save.py"), ("bob", "test_remove.py")):
        path = Path("tests") / test
        require(git(review, "log", "-1", "--format=%an", "--", str(path)) == author, "Wrong author")
        require(
            (review / path).read_text("utf-8") == (HERE / path).read_text("utf-8"),
            "Unexpected test",
        )
    tests(review, 2)
    cli(review, "task", "evidence", SPEC, "unit 2/2")
    cli(
        review,
        "task",
        "evidence",
        SPEC,
        "review ok (automated: compared test files and reran both tests)",
    )
    commit(review, "Record the automated review of both changes")
    git(main, "fetch", "-q", str(review), "main")
    git(main, "merge", "--ff-only", "FETCH_HEAD")
    print("reviewer: both tests OK")
    req = main / DOCS / "requirements.md"
    items = json.loads(cli(main, "dod", SPEC, "--json", expected=1))["items"]
    require(len(items) == 4 and all(i["state"] == "ok" for i in items), "Unverified criteria")
    req.write_text(req.read_text("utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
    commit(main, "Confirm acceptance criteria")
    require(json.loads(cli(main, "dod", SPEC, "--json"))["ok"] is True, "Incomplete criteria")
    cli(main, *gate)
    commit(main, "Accept both tests")
    cli(main, "validate")
    require("\nstatus: done\n" in req.read_text("utf-8"), "Missing final status")
    require(not git(main, "status", "--porcelain"), "Uncommitted files")
    print("maintainer: Gate 4 OK, status done")


def replay(root):
    main = prepare(root)
    alice, bob = clone(main, "alice"), clone(main, "bob")
    holder = coord(alice, "status")["holder"]
    require(
        holder and holder != coord(bob, "status")["holder"], "Expected distinct agent identities"
    )
    first = claim(alice, "T-01")
    refused = coord(bob, "claim", f"task:{SPEC}#T-02", expected=2)
    (blocker,) = refused["blocked_by"]
    require(
        refused["ok"] is False
        and blocker["holder"] == holder
        and blocker["target"] == f"task:{SPEC}#T-01"
        and blocker["overlap"] == [RESOURCE],
        "Expected a conflict on the shared resource",
    )
    print("bob T-02 blocked by alice T-01 on", RESOURCE)
    contribute(alice, main, "T-01", "test_save.py", first)
    git(bob, "pull", "-q", "--ff-only")
    second = claim(bob, "T-02")
    contribute(bob, main, "T-02", "test_remove.py", second)
    require(second != first, "Expected a new lease")
    require(not coord(main, "list")["leases"], "An active lease remains")
    accept(main)


if __name__ == "__main__":
    for key in list(os.environ):
        if key.startswith(("SDD_", "GIT_", "FALKOR_", "COORD_", "PYTHONPATH")):
            del os.environ[key]
    os.environ.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_ALLOW_PROTOCOL="file",
        GIT_TERMINAL_PROMPT="0",
        PYTHONUTF8="1",
        SDD_LANG="en",
    )
    os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]
    for tool in ("git", "sdd", "docker"):
        require(shutil.which(tool), f"Install {tool} first (see README)")
    require(importlib.util.find_spec("psycopg"), "Install sightSDD with the coord extra")
    with tempfile.TemporaryDirectory() as work, database() as dsn:
        os.environ["SDD_COORD_DSN"] = dsn
        replay(Path(work))
