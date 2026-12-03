# What this fork changes

`msetsma/DuckStack` is a fork of [`duckyPad/DuckStack`](https://github.com/duckyPad/DuckStack). This file lists every difference from upstream commit `ddcad20` (2026-11-19). [CHANGELOG.md](CHANGELOG.md) lists the same changes by release.

The fork fixes compiler bugs. It adds no language features. The opcodes, `DS_VM_VERSION` (2), the C VM (`ds_c_vm/`) and the sample scripts are upstream's. The memory map is upstream's too, except for the `_DT_*` names on `release/2.0` (see [below](#only-on-release20)).

See every change yourself:

```
git fetch https://github.com/duckyPad/DuckStack.git master
git diff FETCH_HEAD...origin/master
```

## How to read the tables

- **ID**: the bug number in the Configurator's [`docs/tech-debt.md`](https://github.com/msetsma/duckyPad-Configurator/blob/master/docs/tech-debt.md), which has the full analysis.
- **Type**: `fix` (wrong behaviour corrected), `feat` (something new for callers), `refactor` (same behaviour, other code), `build`, `test`, `docs`, `chore`.
- **Effect**: what a script sees.
  - **bytes**: some scripts that compiled before give different bytecode.
  - **compiles**: some scripts that failed or hung before now compile.
  - **rejects**: some scripts that compiled before now fail.
  - **errors**: only error text, line or source changes.
- **Commit**: on `master`. Up to `268b17c` the same commits are on `release/2.0`; later ones are cherry-picks there with other hashes. 2.0.5 and 2.0.6 are one squashed commit each on `release/2.0` (`744d717`, `c97653d`).
- **Since**: the first release with the change.

## Compiler changes

| ID | Type | Before | Now | Effect | Commit | Since |
|---|---|---|---|---|---|---|
| B1 | fix | `CONTINUE`/`LBREAK` after a nested `WHILE` jumped to the inner loop, often forever | It targets its own loop | bytes | `3ed1aea` | 2.0.0 |
| B2 | fix | A second compile with the same import dict failed (`Unknown symbol`) | Each compile works on its own copy | compiles | `d8f5add` | 2.0.0 |
| B7 | fix | A constant `%` crashed (`name 'math' is not defined`) | It folds; `% 0` stays for the device | compiles | `597c4fb` | 2.0.0 |
| B8 | fix | After an empty block, error lines were off. Two blocks could share a jump label: after an empty block, or with the same line number in two imports | Lines are numbered after the `pass` lines are added; labels are unique per compile | bytes, errors | `d8f5add` | 2.0.0 |
| B24 | fix | Constants folded as unlimited Python integers; `3 ** 1000000000` hung | They fold as the VM's signed 32-bit math. Division by zero, `INT32_MIN / -1` and shifts outside 0..31 stay for the device | bytes, compiles, rejects | `0bc4dca` | 2.0.2 |
| B27 | fix | `KEYDOWN ÿ` sent code 0 | It sends 255 | bytes | `75e3193` | 2.0.2 |
| B28 | fix | An error could name the line of the previous compile | It names its own compile's line | errors | `d8f5add` | 2.0.0 |
| B29 | fix | `REPEAT` reused one line object, so an earlier error had the wrong line | It appends copies | errors | `d8f5add` | 2.0.0 |
| B30 | fix | `DEFINE U https://x.com` was cut to `https:` | `://` starts no comment in a `DEFINE` | bytes, compiles, rejects | `5e4a440` | 2.0.2 |
| B31 | fix | `DELAY 10 + 5` was an error | Spaces inside an argument work if there is one way to split the line | compiles | `41a7964` | 2.0.2 |
| B32 | feat | An error in an import did not say which import | `compile_result.error_source_fn` is `main`, the import name, or `''` if unknown | errors | `3425cae` | 2.0.0 |
| B46 | refactor | Every compile printed debug output | Nothing is printed unless `should_print` is set; diagnostics go to `logging` at DEBUG | none | `d8f5add` | 2.0.0 |
| B51 | fix | A script `DEFINE` that clashes with an import was blamed on the import | The script's own line is named | errors | `3425cae` | 2.0.0 |
| B53 | fix | A broken header or stdlib stopped every compile (`KeyError`) | Only scripts that use it fail | compiles | `896ea7d` | 2.0.0 |
| B58 | fix | `DEFINE X X` stopped other DEFINEs on the same line | They are replaced | bytes, compiles, rejects | `b1444be` | 2.0.1 |
| B59 | fix | `DEFINE X a//b//c` failed as "already defined" | The comment starts at the first `//` | compiles | `268b17c` | 2.0.0 |
| B60 | fix | `CTRL !` was "Invalid combo character" | `!` is a key on a combo line | compiles | `268b17c` | 2.0.0 |
| B62 | fix | A non-ASCII digit in a printf specifier was dropped | A specifier takes ASCII digits only; the rest is text | bytes | `6507e8b` | 2.0.2 |
| B64 | fix | `invalid syntax`, with the transpiled Python line as text | `Unknown command or invalid syntax`, with the line the user wrote | errors | `268b17c`, `69b852e` | 2.0.0, 2.0.3 |
| B130 | fix | `KEYDOWN €` and `KEYDOWN Ł` pressed unrelated keys | `€` is code 0x80; any other character above U+00FF is an error | bytes, rejects | `e0dccf6` | 2.0.2 |
| B161 | fix | A number in a parser message (`on line 3`, `(detected at line 3)`) was a line of the transpiled Python, wrong once lines were dropped or added before it | It is the script's line. It is cut when it names an import or compiler line, when the message has several numbers, or after a bare CR | errors | `27b2ce7` | 2.0.4 |
| B162 | fix | `global a` or `nonlocal a` gave line 0, no text, no source and `(ds2py, line 2)`; `make_dsb_with_exception` raised `SyntaxError` | The error has the user's line, text and source; `make_dsb_with_exception` returns the failed result | errors | `27b2ce7` | 2.0.4 |
| B163 | fix | A preprocessor error gave the rewritten line (`FUNCTION 1f()` as `FUN 1f()`); an unclosed block gave no text | `error_line_str` is the line the user wrote, in imports too. An unclosed block gives the line that opens it | errors | `27b2ce7` | 2.0.4 |
| B164 | fix | A line of only special whitespace (no-break space, form feed) failed with `list index out of range`; in the header or stdlib it failed every script | It is an empty line, and line numbers stay right. In a `STRING_BLOCK` it is typed text | compiles | `27b2ce7` | 2.0.5 |
| B165 | fix | An imported DEFINE was always on line 1 of its import | It has its own line number and text. 2.0.5 also stops blaming an unclosed block on a DEFINE of the other import with the same number, which 2.0.4 reported with source `''` | errors | `27b2ce7` | 2.0.4 |
| B166 | fix | `DEFINE<tab>Y 7` never compiled. `REM`, `REPEAT`, `INJECT_MOD`, key combos, `PREV_PROFILE` and `NEXT_PROFILE` followed by a tab failed too | A tab ends a command word like a space; a DEFINE value keeps its exact text. Text commands followed by a tab are B167 | bytes, compiles, rejects | `27b2ce7` | 2.0.5 |
| B167 | fix | The text after `STRING<tab>` was rewritten like code: `STRING<tab>a!b//c` typed `a not b`, and long text was not split. The same for `STRINGLN`, `OLED_*PRINT`, `GOTO_PROFILE`; `KEYUP<tab>!` was `Invalid Key: not` | The tab after a text command is a space, so the text is typed as written. Lines inside STRING, STRINGLN and REM blocks keep their tabs | bytes, compiles, rejects | `ef7f36d` | 2.0.6 |
| B168 | fix | `ELSE<tab>IF` failed (`extra stuff at end`) or became a plain `ELSE`; `FUNCTION<tab>name()` failed (`Invalid indent level`) | Both compile like the form with a space. `FUNCTION<tab>name` inside a Python string stays text | bytes, compiles, rejects | `ef7f36d` | 2.0.6 |
| B169 | fix | `ELSE IF<tab>a`, `ELSE IF(a)`, `ELSE IFa` and a bare `ELSE IF` compiled as a plain `ELSE`, so a following `ELSE` failed | After a tab, `(`, another sign or a no-break space the condition is kept. `ELSE IFa` is `No space after ELSE IF`; a bare `ELSE IF` is `Missing condition after ELSE IF` | bytes, compiles, rejects | `ef7f36d` | 2.0.6 |
| none | fix | A recursive `DEFINE` in an import stopped every compile | Only scripts that use the import fail; the error has its real line | compiles, errors | `0ddb702` | 2.0.2 |
| none | fix | `DEFINE a a a` hung when `a` was used | "Recursive DEFINE" once a line grows by more than 1,000,000 characters | errors | `5e4a440` | 2.0.2 |

### Scripts that compiled upstream and now fail

- **Two URLs under one name** (B30). `DEFINE U http://a.com` and `DEFINE U http://b.com`: "U is already defined". Both used to be cut to `http:`, so they did not differ. It fails even if `U` is never used, and also between a header and a script.
- **A URL that holds its own name** (B30). `DEFINE github https://github.com/me`: "Recursive DEFINE" when the name is used. The same goes for two DEFINEs whose URLs name each other.
- **A comment straight after a colon** (B30). `DEFINE L LOOP0:// c` now keeps `// c` in the value. `DEFINE X Name:// c` still compiles, but types `Name:// c`.
- **Characters above U+00FF in `KEYDOWN`/`KEYUP`**, except `€` (B130).
- **An expression that compiled only because all of it folded** (B24), such as `1<<32 || 'ab'`.
- **An identity DEFINE that hid a recursive one** (B58): `DEFINE LONGNAME LONGNAME` with `DEFINE CC x CC`, both used on one line.
- **A tab after a command word in a function that is never called** (B166). Such a line compiled to nothing if it was valid Python. Now it is a command: `FUN f()` / `REPEAT<tab>` / `END_FUN` is `Invalid REPEAT count`, `CTRL<tab>- ab` is `Invalid combo character`. In the user header it fails every key that uses the header. A header of only `INJECT_MOD<tab>// x` is now empty, so `USE_UH` is an unknown symbol.
- **`KEYDOWN<tab>` or `KEYUP<tab>` with `$` or `//` after the key** (B167): `KEYDOWN<tab>$a`, `KEYDOWN<tab>a//c` are `Invalid Key`, as with a space.
- **`ELSE<tab>IF` with a `//` from a DEFINE** (B168). It compiled as a plain `ELSE`; now it fails as the form with a space does.
- **A bare `ELSE IF`, `ELSE IFa`, or `ELSE IF` with a bad condition after a tab or `(`** (B169), also in a function that is never called or in the header. They compiled as a plain `ELSE`.

### Python API

- **Unchanged:** `make_dsb_no_exception`, `make_dsb_with_exception`, `make_list_of_ds_line_obj_from_str_listing`, `preprocess_import_str_dict`, `compile_duckyscript` and `compile_duckyscript_from_str` keep their signatures.
- **Added:** `compile_result.error_source_fn`, `ds_line.orig_content` (also an optional constructor argument), `dsvm_preprocessor.RecursiveDefineError`.
- **Removed:** `dsvm_make_bytecode.global_context_dict` and `print_asm`, `dsvm_preprocessor.already_imported_header_set`, `dsvm_common.get_orig_ds_line_from_orig_ds_lnum_sf1`.
- **Renamed:** `replace_DEFINE` is `replace_defines` and takes the line object.
- **Changed:** `get_import_lineobjs` needs a third argument. `print_assembly_list` prints only with `print_asm=True`.
- **Added in 2.0.4 to 2.0.6:** `dsvm_ds2py.map_line_reference` and `PY_LINE_REFERENCE` (B161), `dsvm_make_bytecode.syntax_error_result` (B162), `dsvm_preprocessor.find_define_lines` (B165), `get_first_word` (B166), `replace_command_tab`, `is_function_tab`, `check_else_ifs`, `else_if_problem` (B167 to B169), `dsvm_common.get_else_if_rest`.
- **Changed in 2.0.4:** `make_dsb_with_exception` returns a failed `compile_result` for an error only `symtable` finds, instead of raising `SyntaxError` (B162). `dsvm_preprocessor.find_source_fn` is now `find_block_start` and returns `(source_fn, line text)` (B163).
- **Callers that add lines in front of a script must number them 0** (B161). The compiler maps line numbers in messages to the script, so a line numbered from 1 shifts them. The Configurator's Save numbers its `$_ALLOW_ABORT`/`$_DONT_REPEAT` lines 0 since 2.0.4.
- **`ELSE IF` errors come from `make_dsb_*`, not `dsvm_preprocessor.run_all` alone** (B169): `_make_dsb` runs `check_else_ifs` after it.

## Repository changes

| Type | Change | Commit | Since |
|---|---|---|---|
| build | `pyproject.toml`, `.gitignore` and a README section: the compiler installs as the package `duckstack-compiler` | `8c69a61` | 2.0.0 |
| test | `tests/`: the compiler tests, copied from the Configurator; `.gitattributes`, `.python-version`, `uv.lock` and the pytest settings in `pyproject.toml` support them | this change | unreleased |
| build | `.github/workflows/`: tests on every push and pull request; a tag makes a release | this change | unreleased |
| chore | Removed six `.pyc` files that `d8f5add` had committed; `.gitignore` covers build output | this change | unreleased |
| docs | This file, `CHANGELOG.md`, `CONTRIBUTING.md`, a note in `README.md` | this change | unreleased |

## Only on `release/2.0`

Upstream `e3054d2` ("added more reserved variables", 2026-03-20) is reverted there: `_DT_BASELINE_MM`, `_DT_LATEST_READING_MM`, `_DT_SW_POS`, `_DT_VBAT_STATE` and `_DT_RANGE_STATUS`. They are new memory-map slots that have not been checked against the firmware the Configurator supports. `VAR a = _DT_SW_POS` is an error there, and `STRING $_DT_SW_POS` types the name.

## How this was checked

On 2026-12-03, upstream `ddcad20` and fork `master` `69b852e` compiled the same 18,345 scripts. All 899 scripts with different bytecode traced to a fix above. `master` and 2.0.3 gave the same results for all 18,345. 1,500 constant expressions ran in the C VM: the fork's folded results all matched the unfolded ones, upstream's differed in 123. For 2.0.4 to 2.0.6, every row above was checked by compiling probe scripts with the tagged trees of 2.0.3, 2.0.4, 2.0.5 and 2.0.6. Pull request #11 reports 1,235 byte changes, 1,320 scripts that now compile and 273 that now fail, from 116,109 compiles of 2.0.5 against 2.0.6. Nothing was tested on a duckyPad.
