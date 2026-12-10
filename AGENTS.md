# DuckStack compiler fork: agent rules

This is fork `msetsma/DuckStack`. It fixes compiler bugs for [msetsma/duckyPad-Configurator](https://github.com/msetsma/duckyPad-Configurator). Read [CONTRIBUTING.md](CONTRIBUTING.md) for branches, changes and releases, and [FORK_CHANGES.md](FORK_CHANGES.md) for every difference from upstream.

## Fork

- Push to `origin` only. Never push, open PRs or open issues on `upstream` (`duckyPad/DuckStack`).
- `gh` default repo is `msetsma/DuckStack`. Still pass `--repo msetsma/DuckStack` to `gh pr create`.
- No hardware access from this repo. Nothing here is tested on a duckyPad.

## Branches

- `master` has every fix and runs the tests and CI. `release/2.0` is what the Configurator installs: `master` without the `_DT_*` reserved variables.
- The Configurator pins a commit on `release/2.0` (tagged `compiler-v*`), never `master`. A fix that must ship goes to both lines: `master` first, then a `git cherry-pick -x` to `release/2.0`.
- `release/2.0` has no tests and no CI today. Run the `master` test suite against a release change by hand, and say so in the PR.

## Contracts with other repos

- **Bytecode ABI**: opcode table, opcode lengths, memory map, reserved variables, `DSVM_VERSION` (`ds_compiler/dsvm_common.py`) and `DS_VM_VERSION` (`ds_compiler/dsvm_make_bytecode.py`). Two firmware VMs read it:
  - Pro: [`firmware/dpp_fw/main/ds_vm.c`](https://github.com/msetsma/duckyPad-Pro/blob/master/firmware/dpp_fw/main/ds_vm.c) on `msetsma/duckyPad-Pro` `master`.
  - 2020: [`firmware/evo/Src/ds_vm.c`](https://github.com/msetsma/duckyPad/blob/master/firmware/evo/Src/ds_vm.c) on `msetsma/duckyPad` `master`.
- The version number is not a guard: it was not bumped on past opcode changes. The guards are the ABI goldens (`tests/fixtures/compiler/abi/*.json`) and the C tables from `print_C_opcode_def` and `print_C_opcode_len_lookup` (`ds_compiler/dsvm_common.py`).
- Never change the ABI without a matching firmware change. The firmware VM leads; the compiler follows. Example: the `_DT_*` reserved variables on `master` exist in no firmware, so `release/2.0` leaves them out.
- **Configurator pin**: [`pyproject.toml`](https://github.com/msetsma/duckyPad-Configurator/blob/master/pyproject.toml) on `msetsma/duckyPad-Configurator` `master` pins `duckstack-compiler @ https://github.com/msetsma/DuckStack/archive/<sha>.zip`. Its [`tests/fixtures/compiler/`](https://github.com/msetsma/duckyPad-Configurator/tree/master/tests/fixtures/compiler) holds a copy of the goldens.
- A `release/2.0` change needs a Configurator PR that moves the pin, with a firmware-compat check.

## IDs

- Cite the Configurator's IDs: `B<N>` from [`docs/tech-debt.md`](https://github.com/msetsma/duckyPad-Configurator/blob/master/docs/tech-debt.md), `F<N>` from [`docs/roadmap.md`](https://github.com/msetsma/duckyPad-Configurator/blob/master/docs/roadmap.md). Use them in commits, PRs and `FORK_CHANGES.md`.
- This repo has no roadmap and no bug list. Add none.

## Before you push

Run `uv run python -m pytest -n auto`. Regenerate goldens only for a deliberate output change (see CONTRIBUTING), and review every changed file.
