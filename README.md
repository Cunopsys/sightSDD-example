# sightSDD example · A shopper’s favorites

**English** · [Русский](README.ru.md)

Sam saves a blue backpack twice. On the next visit, the list should show one blue backpack. If Sam removes it, Lee should still see the one they saved.

## Try it with Python

In the root of this example, run these commands with Python 3.11 or later. No installation or Docker is needed.

```sh
python favorites.py
python -m unittest discover -s tests -v
```

```text
saved: ['blue', 'green']
removed blue: ['green']
```

Each operation opens a fresh connection to a temporary SQLite file. The [save test](tests/test_save.py) checks persistence and duplicates. The [removal test](tests/test_remove.py) checks that the other account and the other product are unaffected. Expect `Ran 2 tests` and `OK`.

## Let two agents claim the work

The [requirements](spec/requirements.md) lead to [two tasks](spec/tasks.md) with no dependency between them. The tests live in separate files, but the [plan](spec/plan.md) assigns both tasks the same component, `cmp:favorites`. What happens when Bob asks to work on it while Alice holds it?

You’ll need Git and a running local Docker engine for this part. Download [sightSDD Edition 2](https://github.com/Cunopsys/sightSDD/releases/latest) and unpack it next to this example so `../sightSDD/pyproject.toml` exists. Use a fresh virtual environment. Run `python -m venv .venv`, then activate it with `source .venv/bin/activate` on Linux or macOS, `source .venv/Scripts/activate` in Git Bash or `.\.venv\Scripts\Activate.ps1` in PowerShell.

Before running `docker pull`, check `docker context show` and `docker context inspect`. Confirm that the active engine is local, including any `DOCKER_HOST` override.

```sh
python -m pip install "../sightSDD[coord]"
docker pull postgres:18-alpine
python team.py
```

[team.py](team.py) runs the actual `sdd` CLI. It starts with the store and no tests, then adds the supplied tests from two Git clones with distinct agents. All roles are scripted, including the review. No AI account or hosted Git service is needed. The script creates its own PostgreSQL container on a random loopback port. It removes the container and temporary repositories on normal exit and on handled errors. Forcibly terminating the process can leave them behind.

## Expected output

```text
alice T-01 claim OK
bob T-02 blocked by alice T-01 on cmp:favorites
alice T-01 release(done) + integrate OK
bob T-02 claim OK
bob T-02 release(done) + integrate OK
maintainer: Gate 4 blocked (missing unit evidence)
reviewer: both tests OK
maintainer: Gate 4 OK, status done
```

Two refusals are expected. The first `sdd coord claim` for T-02 must return code 2 and identify Alice’s T-01 and the shared component. Bob retries after Alice releases her lease and `sdd integrate` merges her work. The second refusal comes from Gate 4, the final acceptance check. The reviewer verifies both Git authors and test files in a clean clone, reruns the tests and records the results. Only then does the maintainer confirm all four criteria and accept the work.

Tested with sightSDD 0.2.3. [Platform guide](https://github.com/Cunopsys/sightSDD/blob/main/README.md) · [Apache-2.0](LICENSE)
