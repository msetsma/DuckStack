# Working on this fork

This fork exists to fix compiler bugs for [msetsma/duckyPad-Configurator](https://github.com/msetsma/duckyPad-Configurator). New language features are out of scope for now.

## Branches

| Branch | Purpose | Changed by |
|---|---|---|
| `master` | Upstream plus every fix. Always passes the tests. | Pull requests |
| `release/2.0` | What the Configurator installs: `master` without the `_DT_*` variables | Cherry-picks from `master` and version bumps, by pull request |
| `fix/...`, `feat/...`, `docs/...`, `chore/...` | One change each | Deleted after the merge |
| `sync/upstream-<date>` | Brings in upstream | Merged into `master` with a merge commit |

Rules:

1. A fix goes to `master` first, then to `release/2.0` with `git cherry-pick -x`, so the commit names its origin. Merge a pull request to `release/2.0` with **Rebase and merge**, not **Squash and merge**: a squash folds the cherry-picks into one commit and drops the `(cherry picked from ...)` lines. Releases 2.0.5 and 2.0.6 were squashed; their single commits list the bugs instead.
2. Never rewrite `master` or `release/*`, and never move or delete a `compiler-v*` tag.
3. Open pull requests against `msetsma/DuckStack`, never `duckyPad/DuckStack`. GitHub and `gh` offer the upstream repository by default, so set this once per clone: `gh repo set-default msetsma/DuckStack`.
4. Write `B130`, not `#130`, for bug numbers. Do not write `duckyPad/<repo>#<number>` or links to upstream issues, pull requests or commits in commits and pull requests: GitHub can show them on the upstream page.

To take upstream changes:

```
git fetch https://github.com/duckyPad/DuckStack.git master
git switch -c sync/upstream-2027-01 origin/master
git merge --no-ff FETCH_HEAD
```

Then update the base commit in `FORK_CHANGES.md`.

## A change

1. Write a test that fails, then the fix.
2. Run `uv run python -m pytest -n auto`.
3. Add a row to `FORK_CHANGES.md` and a line under "Unreleased" in `CHANGELOG.md`. Say if bytecode changes or scripts are rejected.
4. Use a commit type from the changelog: `fix: what changed (B130)`.

`tests/fixtures/compiler/` holds scripts and the exact output expected for each. If a fix changes output on purpose, regenerate with `DUCKYPAD_REGEN_GOLDENS=1 uv run python -m pytest` (PowerShell: `$env:DUCKYPAD_REGEN_GOLDENS = '1'; uv run python -m pytest; Remove-Item Env:DUCKYPAD_REGEN_GOLDENS`) and review every changed file. The `abi/` files are the opcodes and memory map the firmware shares: do not change them without a firmware check.

The same tests pass on `master` and `release/2.0`. The tests allow the `_DT_*` variables to be all present or all absent.

## A release

Two steps, so the Configurator tests the exact build before it is final:

1. **Candidate.** In a pull request to `release/2.0`, cherry-pick the fixes, set `version = "2.0.7rc1"` in `pyproject.toml`, run `uv lock`, and in `CHANGELOG.md` put `## 2.0.7 (<date>)` below `## Unreleased`, above the lines being released, so an empty `## Unreleased` stays on top. Merge it, then tag **the merged commit**:
   ```
   git fetch origin
   git tag compiler-v2.0.7rc1 origin/release/2.0
   git push origin compiler-v2.0.7rc1
   ```
   The `release` workflow checks the tag, runs the tests and publishes a pre-release with the wheel and `SHA256SUMS`. Test it in a Configurator pull request.
2. **Final.** Set `version = "2.0.7"`, run `uv lock`, merge, tag `compiler-v2.0.7` the same way, and move the Configurator's pin to it. Then make the same `CHANGELOG.md` change on `master` in a pull request, before the next cherry-pick. Fixes that are only on `master` stay under `## Unreleased`.

The workflow refuses a tag that does not match the version, is on no `release/*` branch, or has no changelog section. Never tag or pin a pull request's head commit, and never stack a release pull request on another one: squash and rebase merges give the merged commit another hash, and the old one is then on no branch. This happened to `compiler-v2.0.4`: it points to `e1377e7`, which is only on the `fix/b161-b162-b163-release-2.0` branch. Keep that branch so the tag's commit is easy to find; 2.0.5 contains everything in 2.0.4.

The Configurator pins a commit archive today. From the first release with a wheel it can pin the wheel instead:

```
duckstack-compiler @ https://github.com/msetsma/DuckStack/releases/download/compiler-v2.0.7/duckstack_compiler-2.0.7-py3-none-any.whl
```

A wheel needs no build at install time, and the URL shows the version. `COMPILER_URL` in the Configurator's `tests/test_requirements.py` must allow it.
