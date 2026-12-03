# Changelog

Releases of `duckstack-compiler`, tagged `compiler-v<version>` on `release/2.0`. [FORK_CHANGES.md](FORK_CHANGES.md) explains each ID and shows before and after.

Types: **feat** new for callers, **fix** bug fix, **refactor**, **build**, **test**, **docs**, **chore**. The release workflow copies a version's section into the GitHub release.

## Unreleased

- **test:** the compiler tests live in this repository.
- **build:** CI runs on every push and pull request. A tag builds a GitHub release with a wheel.
- **chore:** removed committed `.pyc` files.
- **docs:** `FORK_CHANGES.md`, `CHANGELOG.md`, `CONTRIBUTING.md`.

## 2.0.6 (2026-12-03)

- **fix:** the text after `STRING<tab>` and the other text commands is typed as written, as after a space (B167). **Changes bytecode, rejects some scripts.**
- **fix:** `ELSE<tab>IF` and `FUNCTION<tab>name()` compile like the form with a space (B168). **Changes bytecode, rejects some scripts.**
- **fix:** `ELSE IF` keeps its condition after a tab or `(`; `ELSE IFa` and a bare `ELSE IF` are errors (B169). **Changes bytecode, rejects some scripts.**

## 2.0.5 (2026-12-03)

- **fix:** a line of only special whitespace (no-break space, form feed) is an empty line, also in the header and stdlib (B164).
- **fix:** a tab after a command word works like a space, so `DEFINE<tab>NAME value` compiles (B166). **Changes bytecode, rejects some scripts.**
- **fix:** an unclosed block in an import is not blamed on a DEFINE of the other import (B165). Error text only.

## 2.0.4 (2026-12-03)

The tag `compiler-v2.0.4` is on the `fix/b161-b162-b163-release-2.0` branch, not on `release/2.0`. 2.0.5 contains all of it.

- **fix:** a line number in a parser message is the script's line, not the transpiled one (B161). Error text only. Callers that put lines in front of a script must number them 0.
- **fix:** an error that only `symtable` finds (`global a`, `nonlocal a`) has its line, text and source; `make_dsb_with_exception` returns it instead of raising (B162). Error text only.
- **fix:** every preprocessor error gives the line the user wrote in `error_line_str`; an unclosed block gives the line that opens it (B163). Error text only.
- **fix:** an imported DEFINE is reported on its own line, not line 1 (B165). Error text only.

## 2.0.3 (2026-12-03)

- **fix:** `error_line_str` is the line the user wrote, not the transpiled one (B64). Error text only.

## 2.0.2 (2026-12-02)

- **fix:** constants fold as the VM computes them (B24). **Changes bytecode, rejects some scripts.**
- **fix:** `KEYDOWN`/`KEYUP` keep key code 255 (B27). **Changes bytecode.**
- **fix:** `://` in a `DEFINE` value starts no comment (B30). **Changes bytecode, rejects some scripts.**
- **fix:** spaces inside command arguments (B31).
- **fix:** a printf specifier takes ASCII digits only (B62). **Changes bytecode.**
- **fix:** `KEYDOWN`/`KEYUP` map `€` and reject other characters above U+00FF (B130). **Changes bytecode, rejects some scripts.**
- **fix:** a recursive `DEFINE` in an import fails only the scripts that use it.
- **fix:** a `DEFINE` that repeats its own name (`DEFINE a a a`) is an error, not a hang.

## 2.0.1 (2026-12-02)

- **fix:** an identity `DEFINE` no longer stops the other DEFINEs on its line (B58). **Changes bytecode, rejects some scripts.**

## 2.0.0 (2026-12-02)

The first packaged release: upstream `ddcad20` without the `_DT_*` reserved variables, plus:

- **build:** installable as `duckstack-compiler`.
- **feat:** `compile_result.error_source_fn` names the source of an error (B32).
- **fix:** nested `WHILE` with `CONTINUE`/`LBREAK` (B1). **Changes bytecode.**
- **fix:** unique jump labels, and right error lines after empty blocks (B8). **Changes bytecode.**
- **fix:** import dict reuse (B2), constant `%` (B7), broken imports (B53), `DEFINE X a//b//c` (B59), `CTRL !` (B60).
- **fix:** error lines and messages (B28, B29, B51, B64 in part).
- **refactor:** no module-level compile state, no debug output on stdout (B46).
